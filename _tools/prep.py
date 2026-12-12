"""Stage 05: turn one raw clip into the clip the edit is built on.

    vp prep words  "<client>" "<project>" [--clip "<file name>"] [--cpu] [--redo]
    vp prep accept "<client>" "<project>" <id> [<id> ...]
    vp prep cut    "<client>" "<project>" [--keep 12.4-40.1,55-71.2] [--gap 0.2] [--pad 0.03] [--target SECONDS]
                   [--no-cut | --tidy] [--redo]
    vp prep frame  "<client>" "<project>" [--layout thirds|centre] [--smooth 0.5] [--words-only] [--redo]

Everything is written to the project's 05_prep/ folder. The raw clip is only read.

words   picks the raw clip (--clip when the project has more than one), makes the working copy source.mp4
        (constant frame rate at the format's fps, 8-bit bt709, a keyframe every second, 48 kHz audio:
        phone footage is often variable-rate, HDR or 60 fps, and the cut maths needs a constant rate),
        times every word, finds where the voice really is, finds the shots and counts the faces in each.
        -> source.mp4, source.json, words.source.json, speech.json, transcript.md, listen.json,
           source.md (the cutting sheet: sentences in source seconds with pauses and camera angles),
           shots.json, shots/, shots.jpg
accept  keeps listen notes as said. Only on the person's decision.
cut     keeps the --keep ranges (source seconds; default all, or the ranges a short got from hook fishing;
        a rearranged short's play its hook first, so they may run back in the source, and cut.md says where)
        and drops every silence longer than --gap, leaving --pad around speech. Joins land on whole frames and
        get a 5 ms audio fade. Refuses while listen notes are open.
        The length aimed for is the record's target_seconds (stage 03), else the format's max_seconds
        (0 = no limit). Too short for the target: the gap is relaxed up to 0.5 s so natural pauses stay; speech
        is never slowed or stretched. --no-cut (the default when the record says the person cut the silences
        themselves) keeps the ranges whole and only measures. --tidy is the light tidy for a hand-cut clip:
        only pauses longer than 0.6 s come out, each left about 0.3 s long, so the person's rhythm stays.
        A hand-cut clip has no length asked in stage 03: the cut measures it. --target then is the length the
        person asked for after seeing it (it is recorded); the clip can be made shorter, never longer.
        -> cut.mp4, cut.json, cut.md (length, how far over the limit, what was left out)
frame   follows the speaker's nose through cut.mp4 and crops to the format's size with the nose on the
        vertical centre line. --layout thirds (one speaker): eyes on the upper third line. --layout
        centre (interview): full height. Left out, it is chosen from the shot list. When the source already
        has the format's shape (9:16 in and out, or 16:9 in and out) the picture is only scaled, never cropped.
        -> clip.mp4, track.json, words.json (the final words, on clip.mp4's own timeline),
           transcript.md (rewritten for the final clip)

Silences are found in the sound, not in the word times: Whisper stretches a word over the pause that
follows it, so the gaps between its words are not the pauses. A voice detector marks where speech is
(speech.json); the words say which of it to keep and where each word lands after the cut.

The format's width, height, fps and max_seconds come from _shared/formats/<format>.md; the route, who cuts the
silences, the target length and a short's keep ranges come from the project record.
"""
import argparse
import bisect
import json
import os
import re
import shutil
import subprocess
import wave
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import transcribe
import ws

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")   # before cv2 is imported: no warnings in command output

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".mxf"}
MODEL = Path(__file__).resolve().parent / "models" / "face_detection_yunet_2023mar.onnx"
SR = 48000              # audio sample rate of the working copy and everything cut from it
TOLERANCE = 1.0         # seconds a cut may land from the target length
RELAX = (0.3, 0.4, 0.5) # gaps tried, in order, when the cut is too short for the target
TIDY_GAP = 0.6          # --tidy: only pauses longer than this come out ...
TIDY_PAD = 0.15         # ... and this much stays each side of speech, so such a pause becomes about 0.3 s
DETECT_W = 640          # faces are found on a frame scaled to this width
SCENE = 0.30            # ffmpeg scene score that counts as a camera change
NOSE_AT = 0.365         # thirds layout: the nose this far down the frame, eyes on the upper third line
MIN_ZOOM = 0.6          # thirds layout: never crop tighter than this share of the full height
HDR = {"smpte2084", "arib-std-b67"}
SENT_END = re.compile(r"[.?!…。！？।؟][\"'”’»)\]]*$")   # sentence ends in more scripts than Latin
NTSC = {29.97: Fraction(30000, 1001), 23.976: Fraction(24000, 1001), 23.98: Fraction(24000, 1001),
        59.94: Fraction(60000, 1001)}


# ---------- the project, its format, its files ----------

def context(client, project, stage="05_prep"):
    """The project folder, its stage folder (05_prep; 04_hooks times the long video's words the same way), the
    format's numbers, the client's language and what the record says about the route."""
    pdir = ws.project_dir(client, project)
    cdir = pdir.parent
    rec, _ = ws.read_fm(pdir / "CONTEXT.md")
    name = rec.get("format")
    if not name:
        ws.stop(f"{pdir.name} has no format yet. Stage 03 sets it (stages/03_route/CONTEXT.md).")
    ffile = ws.SHARED / "formats" / f"{name}.md"
    if not ffile.is_file():
        ws.stop(f"no format file {ws.rel(ffile)}.")
    f, _ = ws.read_fm(ffile)
    try:
        fps = NTSC.get(round(float(f["fps"]), 3)) or Fraction(f["fps"]).limit_denominator(1001)
        fmt = SimpleNamespace(name=name, width=int(f["width"]), height=int(f["height"]), fps=fps,
                              max=float(f["max_seconds"]))
    except (KeyError, ValueError):
        ws.stop(f"{ws.rel(ffile)} needs width, height, fps and max_seconds in its frontmatter.")
    crec, _ = ws.read_fm(cdir / "CONTEXT.md")
    out = pdir / stage
    out.mkdir(exist_ok=True)
    route = rec.get("route") or ""
    try:
        target = float(rec.get("target_seconds") or 0)
    except ValueError:
        ws.stop(f"target_seconds in {pdir.name}'s record is not a number: '{rec.get('target_seconds')}'.")
    limit = 0.0 if route == "horizontal" else (target or fmt.max)   # 0: no limit
    if fmt.max and limit > fmt.max:
        print(f"note: the target {limit:g} s is longer than the {fmt.max:g} s the format allows; the format's limit is used.")
        limit = fmt.max
    return SimpleNamespace(pdir=pdir, cdir=cdir, out=out, fmt=fmt, title=rec.get("title") or pdir.name,
                           language=crec.get("language") or "auto", vocab=cdir / "vocab.txt",
                           args=f'"{cdir.name}" "{pdir.name}"', route=route, silences=rec.get("silences") or "agent",
                           target=target, limit=limit, keep=rec.get("keep") or "", parent=rec.get("parent") or "",
                           manual=(rec.get("silences") or "agent") == "manual", order=rec.get("order") or "source",
                           bridge=rec.get("bridge") or "",
                           group="hooks" if stage == "04_hooks" else "prep")


def against_limit(c, length, limit=None):
    """(seconds over, a phrase) for a length against the project's limit. A limit of 0 is no limit."""
    limit = c.limit if limit is None else limit
    if not limit:
        return 0.0, "no length limit (16:9 long-form)"
    over = length - limit
    if over > TOLERANCE:
        return over, f"**{over:.1f} s over** the {limit:g} s target"
    if over < -TOLERANCE and c.target:
        return over, f"**{-over:.1f} s short of** the {limit:g} s target"
    return over, f"within {TOLERANCE:g} s of the {limit:g} s target" if c.target else f"within the {limit:g} s limit"


def hand_cut(c, length, target, tidied_from=None):
    """What to tell the person about a clip they cut themselves: its length, and what can be done with it. Stage 03
    asks no length for such a clip; target is the length the person asked for after seeing it (0: none yet);
    tidied_from is the kept ranges' length before a light tidy."""
    said = f"Your clip is {length:.1f} s" + (f" after the light tidy (it was {tidied_from:.1f} s)" if tidied_from else "")
    cap = c.fmt.max
    warn = (f" It is over the {cap:g} s a {c.fmt.name.replace('x', ':')} video may run (Reels, Shorts), so it has to "
            f"be made shorter." if cap and length > cap + TOLERANCE else "")
    if target and length > target + TOLERANCE:
        return (f"{said}, {length - target:.1f} s over the {target:g} s the person asked for. Choose the sentences to "
                f"drop (step 4), show the person, and cut again with --keep.")
    if target and length < target - TOLERANCE:
        return (f"{said}, {target - length:.1f} s short of the {target:g} s the person asked for. It stays this length: "
                f"speech is never slowed or stretched, so a clip cannot be made longer. Tell the person.")
    if target:
        return f"{said}, within {TOLERANCE:g} s of the {target:g} s the person asked for."
    if tidied_from:
        return f"{said}.{warn} Show the person the tidied clip."
    if warn:
        return (f"{said}.{warn} Ask the person how many seconds it should be; a light tidy (--tidy: only pauses over "
                f"{TIDY_GAP:g} s shortened) can come first, if they want it.")
    return (f"{said}. Ask the person: keep it as it is, make it shorter (they give a length), or a light tidy "
            f"(--tidy: only pauses over {TIDY_GAP:g} s shortened, their rhythm stays).")


def fps_arg(fps):
    return f"{fps.numerator}/{fps.denominator}"


def need(c, name, step):
    p = c.out / name
    if not p.exists():
        ws.stop(f"no {c.out.name}/{name} for {c.pdir.name}. Run `python _tools/vp.py {c.group} {step} {c.args}` first.")
    return p


def redo_gate(c, redo, what):
    """An approved clip is not replaced by accident."""
    if ws.passed(c.out):
        if not redo:
            ws.stop(f"{c.out.name} is already approved for {c.pdir.name}. {what} replaces what the person approved; "
                    "add --redo to do it (the approval is cleared and the clip is checked again).")
        (c.out / "check.md").unlink()
        print(f"note: the earlier approval of {c.out.name} was cleared; the person checks it again.")


def clear(c, names):
    """Remove later steps' output so the folder never shows a clip made from older choices."""
    for n in names:
        p = c.out / n
        if p.is_file():
            p.unlink()


def ts(t):
    return f"{int(t // 60)}:{t % 60:06.3f}"


def sentences(words, pauses=None):
    """Index ranges (first, last) of sentences. A sentence ends at punctuation; a pause or 28 words ends
    one too, so a language or a speaker without full stops still reads as lines."""
    out, start = [], 0
    for i, w in enumerate(words):
        last = i == len(words) - 1
        n = i - start + 1
        pause = pauses[i] if pauses else (0.0 if last else words[i + 1]["t0"] - w["t1"])
        if last or SENT_END.search(w["w"]) or n >= 28 or (n >= 4 and pause >= 0.6):
            out.append((start, i))
            start = i + 1
    return out


# ---------- where the voice is ----------

def speech_islands(media):
    """[[start, end], ...] in seconds: where someone is speaking, judged from the sound (Silero voice
    detector, the one that ships with faster-whisper), each edge then let out to where the sound has
    died away so a soft word ending is not clipped. None when the detector cannot run."""
    audio, sr, hop = transcribe.decode(media), 16000, 160
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        found = get_speech_timestamps(audio, VadOptions(threshold=0.5, min_silence_duration_ms=100, speech_pad_ms=0,
                                                        min_speech_duration_ms=90))
    except Exception as e:
        print(f"note: the voice detector could not run ({type(e).__name__}: {str(e)[:120]}); silences are judged from word times only")
        return None
    isl = [[t["start"] / sr, t["end"] / sr] for t in found]
    n = len(audio) // hop
    if not isl or n < 10:
        return isl
    db = 10 * np.log10((audio[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)   # loudness every 10 ms
    voiced = np.zeros(n, bool)
    for s, e in isl:
        voiced[int(s * 100):int(e * 100) + 1] = True
    if (~voiced).sum() >= 30:
        thr = np.percentile(db[~voiced], 20) + 10                 # 10 dB above the room's own noise
        for k, (s, e) in enumerate(isl):
            stop_at = min(e + 0.12, isl[k + 1][0] if k + 1 < len(isl) else n / 100)
            i = int(round(e * 100))
            while i < n and i / 100 < stop_at and db[i] > thr:
                i += 1
            isl[k][1] = max(e, min(i / 100, stop_at))
            stop_at = max(s - 0.06, isl[k - 1][1] if k else 0.0)
            i = int(round(s * 100)) - 1
            while i >= 0 and i / 100 >= stop_at and db[i] > thr:
                i -= 1
            isl[k][0] = min(s, max((i + 1) / 100, stop_at))
    return [[round(s, 3), round(e, 3)] for s, e in isl]


def islands_in(islands, t0, t1):
    """The parts of the speech islands that fall inside one span."""
    j = max(bisect.bisect_right(islands, [t0, float("inf")]) - 1, 0)
    out = []
    while j < len(islands) and islands[j][0] < t1:
        s, e = max(islands[j][0], t0), min(islands[j][1], t1)
        if e - s > 0.001:
            out.append([s, e])
        j += 1
    return out


def word_pauses(words, islands):
    """For each word, the silence that follows it: the longest gap in the voice that starts inside the word."""
    if islands is None:
        return [0.0 if i == len(words) - 1 else max(words[i + 1]["t0"] - w["t1"], 0.0) for i, w in enumerate(words)]
    ends = [e for _, e in islands]
    out = []
    for w in words:
        best, j = 0.0, bisect.bisect_left(ends, w["t0"])
        while j + 1 < len(islands) and islands[j][1] < w["t1"]:
            best = max(best, islands[j + 1][0] - islands[j][1])
            j += 1
        out.append(round(best, 3))
    return out


# ---------- words: the raw clip, the working copy ----------

def raw_clips(c):
    d = ws.raw_clips_dir(c.pdir)
    return sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in VIDEO) if d.is_dir() else []


def pick_clip(c, name):
    clips = raw_clips(c)
    if not clips:
        ws.stop(f"no raw video clip in {ws.rel(ws.raw_clips_dir(c.pdir))}/. Stage 02 brings them in.")
    listing = ", ".join(f'"{f.name}"' for f in clips)
    if name:
        hit = [f for f in clips if f.name.lower() == name.lower()] or [f for f in clips if f.stem.lower() == name.lower()]
        if len(hit) != 1:
            ws.stop(f"no raw clip named '{name}'. Clips: {listing}.")
        return hit[0]
    if len(clips) == 1:
        return clips[0]
    before = (ws.read_json(c.out / "source.json", {}) or {}).get("clip")
    hit = [f for f in clips if f.name == before]
    if hit:
        print(f"using the clip chosen before: {before}")
        return hit[0]
    ws.stop(f"this project has {len(clips)} raw clips. Ask the person which one, then add --clip \"<file name>\". Clips: {listing}.")


def raw_info(raw):
    """What ffprobe says about the raw clip's picture. Its frame rate is reported, never trusted."""
    p = ws.probe(raw)
    if "width" not in p:
        ws.stop(f"{raw.name} has no picture.")
    if not p["audio"]:
        ws.stop(f"{raw.name} has no audio, so there are no words to time.")
    r = ws.run([ws.tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                "stream=color_transfer,color_space,pix_fmt", "-of", "json", raw], capture=True)
    s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    p.update(transfer=s.get("color_transfer") or "unknown", matrix=s.get("color_space") or "unknown",
             pix_fmt=s.get("pix_fmt") or "", hdr=(s.get("color_transfer") in HDR))
    return p


def working_copy(c, raw, info):
    """source.mp4: the raw clip at a constant frame rate, 8-bit bt709, both streams starting at zero."""
    fmt, dest = c.fmt, c.out / "source.mp4"
    even = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    chain = [f"fps={fps_arg(fmt.fps)}:start_time=0"]
    if info["hdr"]:   # HDR (PQ or HLG) is tone-mapped down to standard range
        chain += ["zscale=t=linear:npl=100", "format=gbrpf32le", "zscale=p=bt709", "tonemap=tonemap=hable:desat=0",
                  "zscale=t=bt709:m=bt709:r=tv", even]
    else:             # an untagged picture is read the usual way: HD is bt709, smaller is bt601
        known = info["matrix"] not in ("unknown", "", "reserved", "gbr")
        matrix = "auto" if known else ("bt709" if info["height"] >= 720 or info["width"] >= 1280 else "bt601")
        chain += [f"{even}:in_color_matrix={matrix}:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int"]
    chain += ["format=yuv420p"]
    gop = str(max(1, round(float(fmt.fps))))
    need_gb = info["duration"] * info["width"] * info["height"] / (1920 * 1080) * 2.5e6 / 1e9   # generous: ~20 Mbit/s at 1080p
    free_gb = shutil.disk_usage(c.out).free / 1e9
    if need_gb + 2 > free_gb:
        ws.stop(f"not enough disk space for the working copy: about {need_gb:.1f} GB needed, {free_gb:.1f} GB free.")
    print(f"making the working copy at a constant {float(fmt.fps):g} fps ({info['duration']:.1f} s of video)...")
    ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", raw, "-map", "0:v:0", "-map", "0:a:0", "-sn", "-dn",
            "-map_metadata", "-1", "-map_chapters", "-1", "-vf", ",".join(chain),
            "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-g", gop, "-keyint_min", gop, "-sc_threshold", "0",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-af", "aresample=async=1:first_pts=0", "-ar", str(SR), "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", dest], capture=True)
    p = ws.probe(dest)
    want = float(fmt.fps)
    if p.get("variable_fps") or abs(p.get("fps", 0) - want) > 0.01 or abs(p["frames"] - p["duration"] * want) > 2:
        ws.stop(f"the working copy is not at a constant {want:g} fps (ffprobe: {p.get('fps')} avg, {p.get('r_fps')} base, "
                f"{p['frames']} frames in {p['duration']} s). Send this line to whoever maintains the workspace.")
    return p


def write_source_md(c, src, words, shots, islands):
    """The cutting sheet: every sentence in source seconds, pauses marked, camera angle per sentence, the shots."""
    def angle_at(t):
        for s in shots:
            if s["t0"] <= t < s["t1"]:
                return s.get("angle", "?")
        return shots[-1].get("angle", "?") if shots else "?"

    def spoken(t0, t1):   # seconds of voice in a span: about what it adds to the clip once silences are out
        return sum(e - s for s, e in islands_in(islands, t0, t1)) if islands is not None else t1 - t0
    pauses = word_pauses(words, islands)
    lines = []
    for i0, i1 in sentences(words, pauses):
        parts = []
        for i in range(i0, i1 + 1):
            parts.append(words[i]["w"])
            if pauses[i] >= 0.3:
                parts.append(f"⟨{pauses[i]:.1f} s⟩")
        angles = "".join(dict.fromkeys(angle_at(words[i]["t0"]) for i in range(i0, i1 + 1)))
        t0, t1 = words[i0]["t0"], words[i1]["t1"]
        lines.append(f"- `{t0:.2f}-{t1:.2f}` [{angles}] {spoken(t0, t1):.1f} s spoken: {' '.join(parts)}")
    shot_lines = [f"- shot {s['i']}: `{s['t0']:.2f}-{s['t1']:.2f}` angle {s.get('angle', '?')}, "
                  f"{s.get('faces', 0)} face(s), `{s.get('frame', '')}`" for s in shots]
    _, limit = against_limit(c, src["duration"])
    limit += f" (format `{c.fmt.name}`)"
    voice = f" About {spoken(0, src['duration']):.1f} s of it is voice; the rest is silence the cut takes out." if islands is not None else ""
    text = [f"# Cutting sheet: {c.title}", "",
            f"Source `{src['clip']}`: {src['duration']:.1f} s, {limit}.{voice} Generated by `vp prep words`.", "",
            "Times are source seconds: the numbers `--keep` takes. `[A]` is the camera angle a sentence is on "
            "(`[AB]`: it changes inside the sentence). `⟨x s⟩` is a pause after that word. Per-word times: `words.source.json`.", "",
            f"## Sentences ({len(words)} words)", "", *lines, "",
            f"## Shots ({len(shots)} shot(s), {len({s.get('angle') for s in shots})} camera angle(s); pictures in `shots.jpg`)", "",
            *shot_lines]
    (c.out / "source.md").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")


def source_transcript(c, data, clip_name):
    """transcript.md and listen.json for the source, from words.source.json."""
    n = transcribe.write_transcript(c.out, data, c.title, clip_name, f"python _tools/vp.py {c.group} accept {c.args} <id>")
    p = c.out / "transcript.md"
    p.write_text(p.read_text(encoding="utf-8").replace("`words.json`", "`words.source.json`"), encoding="utf-8", newline="\n")
    return n


# ---------- faces and shots ----------

def detector():
    import cv2
    if not MODEL.is_file():
        ws.stop(f"the face model is missing: {ws.rel(MODEL)}. Run: python _tools/vp.py doctor")
    return cv2.FaceDetectorYN.create(str(MODEL), "", (320, 320), 0.7, 0.3, 50)


def faces(det, frame):
    """Faces in a BGR frame, biggest first: [{"x","y","w","h","nose":[x,y],"mouth","score"}] in frame pixels."""
    import cv2
    h, w = frame.shape[:2]
    k = DETECT_W / w if w > DETECT_W else 1.0
    small = cv2.resize(frame, (round(w * k), round(h * k))) if k != 1.0 else frame
    det.setInputSize((small.shape[1], small.shape[0]))
    _, found = det.detect(small)
    out = []
    for f in (found if found is not None else []):
        x, y, fw, fh = (float(v) / k for v in f[:4])
        out.append({"x": x, "y": y, "w": fw, "h": fh, "nose": [float(f[8]) / k, float(f[9]) / k],
                    "mouth": [[float(f[10]) / k, float(f[11]) / k], [float(f[12]) / k, float(f[13]) / k]],
                    "score": round(float(f[14]), 3)})
    return sorted(out, key=lambda f: -f["w"] * f["h"])


def find_shots(src, duration):
    r = ws.run([ws.tool("ffmpeg"), "-v", "info", "-i", src, "-an", "-vf",
                f"scale=320:-2,select='gt(scene,{SCENE})',showinfo", "-f", "null", "-"], capture=True)
    times = [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr or "")]
    edges = [0.0] + [t for t in times if t > 0.2] + [duration]
    return [{"i": i + 1, "t0": round(a, 3), "t1": round(b, 3)} for i, (a, b) in enumerate(zip(edges, edges[1:])) if b - a > 0.05]


def shot_frames(out, src, shots):
    """One frame per shot: saved, faces counted, a camera-angle letter given, and all of them on one sheet."""
    import cv2
    from PIL import Image, ImageDraw
    det = detector()
    if (out / "shots").is_dir():
        shutil.rmtree(out / "shots")
    (out / "shots").mkdir()
    cap = cv2.VideoCapture(str(src))
    thumbs, looks = [], []   # looks: one small grey picture per camera angle seen so far
    for s in shots:
        mid = (s["t0"] + s["t1"]) / 2
        cap.set(cv2.CAP_PROP_POS_MSEC, mid * 1000)
        ok, frame = cap.read()
        if not ok:
            s.update(faces=0, frame="", angle="?")
            continue
        # the same camera angle looks alike from shot to shot: compare a tiny blurred grey copy
        tiny = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(frame, (48, 27)), cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(float)
        diffs = [np.abs(tiny - lk).mean() for lk in looks]
        if diffs and min(diffs) < 16:
            s["angle"] = chr(65 + int(np.argmin(diffs)))
        else:
            looks.append(tiny)
            s["angle"] = chr(65 + len(looks) - 1) if len(looks) <= 26 else "?"
        found = [f for f in faces(det, frame) if f["score"] >= 0.8]
        s["faces"] = len(found)
        s["face_x"] = [round(f["nose"][0] / frame.shape[1], 3) for f in found]
        name = f"shots/{s['i']:03d}-{mid:07.2f}.jpg"
        cv2.imwrite(str(out / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        s["frame"] = name
        tw = 320 if frame.shape[1] >= frame.shape[0] else 180
        im = Image.fromarray(cv2.cvtColor(cv2.resize(frame, (tw, round(tw * frame.shape[0] / frame.shape[1]))), cv2.COLOR_BGR2RGB))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, tw, 18], fill=(0, 0, 0))
        dr.text((4, 3), f"{s['i']} {ts(s['t0'])} {s['angle']} {s['faces']}f", fill=(255, 255, 0))
        thumbs.append(im)
    cap.release()
    if thumbs:
        cols = 6
        tw, th = thumbs[0].size
        sheet = Image.new("RGB", (min(cols, len(thumbs)) * tw, ((len(thumbs) + cols - 1) // cols) * th))
        for k, im in enumerate(thumbs):
            sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
        sheet.save(out / "shots.jpg", quality=85)


def cmd_words(a, stage="05_prep"):
    c = context(a.client, a.project, stage)
    redo_gate(c, a.redo, "Timing the words again")
    raw = pick_clip(c, a.clip)
    info = raw_info(raw)
    st = raw.stat()
    before = ws.read_json(c.out / "source.json", {}) or {}
    same = (before.get("clip") == raw.name and before.get("raw_size") == st.st_size and before.get("raw_mtime") == int(st.st_mtime)
            and before.get("fps_exact") == fps_arg(c.fmt.fps) and (c.out / "source.mp4").is_file())
    notes = [n for n, on in (("variable frame rate", info.get("variable_fps")), ("HDR, tone-mapped to standard range", info["hdr"]),
                             (f"{info['fps']:g} fps, brought to {float(c.fmt.fps):g}", abs(info["fps"] - float(c.fmt.fps)) > 0.01)) if on]
    print(f"raw clip: {raw.name}, {info['width']}x{info['height']}, {info['fps']:g} fps, {info['duration']:.1f} s"
          + (f" ({'; '.join(notes)})" if notes else ""))
    clear(c, ["cut.mp4", "cut.json", "cut.md", "clip.mp4", "track.json", "words.json", "words.prev.json"])
    if same:
        print(f"working copy: {c.out.name}/source.mp4 is already made from this clip; kept")
        p = ws.probe(c.out / "source.mp4")
    else:
        p = working_copy(c, raw, info)
    src = {"clip": raw.name, "raw": ws.rel(raw), "raw_size": st.st_size, "raw_mtime": int(st.st_mtime),
           "raw_video": {k: info[k] for k in ("width", "height", "fps", "r_fps", "variable_fps", "codec", "duration", "hdr", "transfer")},
           "format": c.fmt.name, "width": p["width"], "height": p["height"], "fps": float(c.fmt.fps),
           "fps_exact": fps_arg(c.fmt.fps), "frames": p["frames"], "duration": p["duration"]}
    ws.write_json(c.out / "source.json", src)
    print(f"working copy: {p['width']}x{p['height']}, constant {p['fps']:g} fps, {p['frames']} frames, {p['duration']:.1f} s")

    hints = transcribe.read_vocab(c.vocab)
    print(f"timing every word (language: {c.language}; {len(hints)} spelling hint(s) from vocab.txt)...")
    data, _ = transcribe.transcribe_to(c.out / "source.mp4", c.out, c.title, c.language, hints, cpu=a.cpu)
    (c.out / "words.json").replace(c.out / "words.source.json")   # words.json is the final clip's; frame writes it
    clear(c, ["words.prev.json"])
    if not data["words"]:
        ws.stop("no words were heard in this clip. Check that it is the right file and that the speaker can be heard.")
    n = source_transcript(c, data, raw.name)
    islands = speech_islands(c.out / "source.mp4")
    ws.write_json(c.out / "speech.json", {"how": "voice detector, edges let out to where the sound dies away" if islands is not None
                                          else "not available: silences are judged from word times", "islands": islands})

    print(f"{len(data['words'])} words ({data.get('device', '?')}, language {data.get('language', '?')}). finding the shots...")
    shots = find_shots(c.out / "source.mp4", p["duration"])
    shot_frames(c.out, c.out / "source.mp4", shots)
    ws.write_json(c.out / "shots.json", shots)
    write_source_md(c, src, data["words"], shots, islands)
    angles = len({s.get("angle") for s in shots})
    most = max((s.get("faces", 0) for s in shots), default=0)
    print(f"{len(shots)} shot(s), {angles} camera angle(s), at most {most} face(s) in a shot -> {c.out.name}/shots.jpg")
    voiced = sum(e - s for s, e in islands) if islands is not None else p["duration"]
    voice = f" ({voiced:.1f} s of it is voice)" if islands is not None else ""
    over, phrase = against_limit(c, voiced if c.silences == "agent" else p["duration"])
    own = c.manual and c.group != "hooks" and not c.keep        # a clip the person cut: measured, no clipping yet
    if own:
        print(f"length: {p['duration']:.1f} s{voice}; the person cut the silences themselves, so it stays whole -> "
              + hand_cut(c, p["duration"], min(c.target, c.fmt.max or c.target)))
    elif c.group == "hooks":
        what = f"hook fishing finds shorts of about {c.limit:g} s in it"
        phrase = f"{voiced:.1f} s of voice"
    elif c.keep:
        what = f"this short's ranges come from hook fishing ({c.parent}): `prep cut` uses them; no clipping questions"
    elif over > TOLERANCE:
        what = "the agent chooses what to drop (stage 05 step 4) and shows the person first"
    elif over < -TOLERANCE:
        what = "the material is shorter than the target: say so; speech is never slowed or stretched"
    else:
        what = "no clipping questions"
    if not own:
        print(f"length: {p['duration']:.1f} s{voice}; once the silences are out: {phrase.replace('**', '')} -> {what}")
    print(f"listen notes: {n} open" + (f" -> the person decides each one ({c.out.name}/transcript.md, Listen)" if n else ""))
    print(f"-> {ws.rel(c.out)}/transcript.md, source.md, words.source.json")
    return c, data, islands


def cmd_accept(a, stage="05_prep"):
    c = context(a.client, a.project, stage)
    data = ws.read_json(need(c, "words.source.json", "words"))
    transcribe.accept(c.out, a.ids)
    src = ws.read_json(c.out / "source.json", {}) or {}
    if (c.out / "clip.mp4").is_file():   # transcript.md is the final clip's by now: only the notes are refreshed
        notes, _ = transcribe.open_notes(c.out, data)
        ws.write_json(c.out / "listen.json", notes)
        n = len(notes)
    else:
        n = source_transcript(c, data, src.get("clip", ""))
    print(f"listen notes still open: {n}")


# ---------- cut ----------

def parse_keep(text, dur, any_order=False):
    """Keep ranges in play order. any_order: a rearranged short (its hook from later, played first) may list a range
    before an earlier one; ranges still never overlap."""
    if not text:
        return [(0.0, dur)]
    out = []
    for part in text.split(","):
        m = re.fullmatch(r"\s*([\d.]+)\s*-\s*([\d.]+)\s*", part)
        if not m:
            ws.stop(f"--keep wants ranges like 12.4-40.1,55-71.2 (source seconds); got '{part}'.")
        a0, a1 = float(m.group(1)), float(m.group(2))
        if a1 <= a0:
            ws.stop(f"--keep range {part} ends before it starts.")
        if a0 >= dur:
            ws.stop(f"--keep range {part} starts after the source ends ({dur:.1f} s).")
        out.append((a0, min(a1, dur)))
    srt = sorted(out)
    if any(b[0] < a[1] for a, b in zip(srt, srt[1:])):
        ws.stop("--keep ranges must not overlap.")
    if not any_order and out != srt:
        ws.stop("--keep ranges must be in source order. Only a rearranged short from hook fishing (order: hook-first "
                "in its record) may play a later range first.")
    return out


def speech_segments(words, islands, keep, gap, pad, dur):
    """Runs of speech inside the keep ranges; a silence longer than gap splits a run.

    Speech is the voice found in the sound, taken only where a kept word lies over it. A word the voice
    detector missed keeps its own first half second. Returns the runs and the indices of the words kept."""
    segs, kept = [], []
    for k0, k1 in keep:
        pieces = []
        for i, w in enumerate(words):
            if not (w["t0"] >= k0 - 0.05 and w["t1"] <= k1 + 0.05):
                continue
            kept.append(i)
            if islands is None:
                pieces.append([w["t0"], w["t1"]])
            else:
                pieces += islands_in(islands, w["t0"], w["t1"]) or [[w["t0"], min(w["t1"], w["t0"] + 0.5)]]
        runs = []
        for s, e in sorted(pieces):
            if runs and s - runs[-1][1] <= gap:
                runs[-1][1] = max(runs[-1][1], e)
            else:
                runs.append([s, e])
        segs += [[max(s - pad, k0, 0.0), min(e + pad, k1, dur)] for s, e in runs]
    merged = []
    for s in segs:                                # pieces that touch going forward join; a jump back never does
        if merged and merged[-1][0] <= s[0] <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], s[1])
        elif s[1] > s[0]:
            merged.append(s)
    return merged, kept


def on_grid(segs, fps, total):
    """Segments as whole frames (first, one past last), in play order and never overlapping."""
    out = []
    for s0, s1 in segs:
        f0, f1 = int(round(s0 * fps)), min(int(round(s1 * fps)), total)
        if out and out[-1][0] <= f0 <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], f1))
        elif f1 > f0:
            out.append((f0, f1))
    return out


def select_pass(src, frames, rate, script, dest, wav=None):
    """The picture of these source frames end to end, in one ffmpeg pass (the frames go forward in the source);
    with wav, its sound is laid under it."""
    fps = float(rate)
    span0, eps = frames[0][0] / fps, 0.5 / fps
    sel = "+".join(f"between(t,{f0 / fps - span0 - eps:.5f},{f1 / fps - span0 - eps:.5f})" for f0, f1 in frames)
    script.write_text(f"select='{sel}',setpts=N/FRAME_RATE/TB", encoding="utf-8")
    try:
        ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-ss", f"{span0:.5f}", "-i", src, *(["-i", wav] if wav else []),
                "-/filter:v", script, "-map", "0:v:0", *(["-map", "1:a:0"] if wav else ["-an"]), "-r", fps_arg(rate),
                "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", "-g", str(max(1, round(fps))),
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                *(["-c:a", "aac", "-b:a", "192k"] if wav else []), "-movflags", "+faststart", dest], capture=True)
    finally:
        script.unlink(missing_ok=True)


def cut_audio(src, frames, fps, dest):
    """The kept pieces of the source's audio, end to end, each with a 5 ms fade so a join does not click."""
    fade = int(SR * 0.005)
    ramp = np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    groups = [[frames[0]]]                       # decode in groups, so far-apart ranges do not load what lies between
    for f in frames[1:]:                          # a jump back (rearranged short) also starts a new group
        if f[0] < groups[-1][-1][1] or (f[0] - groups[-1][-1][1]) / fps > 20:
            groups.append([f])
        else:
            groups[-1].append(f)
    done = 0                                     # frames written so far: sample counts follow the picture exactly
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        for g in groups:
            g0, g1 = g[0][0] / fps, g[-1][1] / fps
            r = subprocess.run([ws.tool("ffmpeg"), "-v", "error", "-ss", f"{g0:.5f}", "-t", f"{g1 - g0 + 0.1:.5f}", "-i", str(src),
                                "-vn", "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True)
            if r.returncode:
                ws.stop("ffmpeg could not read the audio: " + r.stderr.decode(errors="replace").strip()[-300:])
            audio = np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], np.int16).reshape(-1, 2)
            for f0, f1 in g:
                a0 = int(round((f0 / fps - g0) * SR))
                n = int(round((done + f1 - f0) / fps * SR)) - int(round(done / fps * SR))
                piece = audio[a0:a0 + n].astype(np.float32)
                if len(piece) < n:
                    piece = np.vstack([piece, np.zeros((n - len(piece), 2), np.float32)])
                if n > 2 * fade:
                    piece[:fade] *= ramp
                    piece[-fade:] *= ramp[::-1]
                w.writeframes(np.clip(piece, -32768, 32767).astype(np.int16).tobytes())
                done += f1 - f0


def words_on_cut(words, kept, segs, pad):
    """The kept words on the cut's own timeline. A word lands in the piece that holds most of it; where a
    stretched word reaches over a removed pause into the next piece, the next word starts where that
    piece's speech starts."""
    offsets, acc = [], 0.0
    for s0, s1 in segs:
        offsets.append(acc)
        acc += s1 - s0
    by_start = sorted(range(len(segs)), key=lambda j: segs[j][0])   # segs are in play order; a rearranged short's are not sorted
    starts = [segs[j][0] for j in by_start]
    out, last_seg = [], None
    for i in kept:
        w = words[i]
        k = max(bisect.bisect_right(starts, w["t0"]) - 1, 0)
        best, over = None, 0.0
        while k < len(by_start) and segs[by_start[k]][0] < w["t1"]:
            j = by_start[k]
            o = min(segs[j][1], w["t1"]) - max(segs[j][0], w["t0"])
            if o > over:
                best, over = j, o
            k += 1
        if best is None:
            continue
        s0, s1 = segs[best]
        r0, r1 = max(w["t0"], s0), min(w["t1"], s1)
        if (out and last_seg is not None and best > last_seg and s0 > segs[last_seg][0]
                and words[out[-1]["src"]]["t1"] > s0):
            r0 = min(r0, s0 + pad)
        out.append({"w": w["w"], "t0": round(r0 - s0 + offsets[best], 3), "t1": round(r1 - s0 + offsets[best], 3),
                    "p": w["p"], "src": i, "src_t0": w["t0"]})
        last_seg = best
    return out, acc


def cmd_cut(a):
    c = context(a.client, a.project)
    redo_gate(c, a.redo, "Cutting again")
    src = need(c, "source.mp4", "words")
    info = ws.read_json(need(c, "source.json", "words"))
    data = ws.read_json(need(c, "words.source.json", "words"))
    if info.get("fps_exact") != fps_arg(c.fmt.fps):
        ws.stop(f"05_prep/source.mp4 was made for {info.get('fps')} fps but the format is now {float(c.fmt.fps):g} fps. "
                f"Run `python _tools/vp.py prep words {c.args}` again.")
    notes, _ = transcribe.open_notes(c.out, data)
    if notes:
        ws.stop(f"{len(notes)} listen note(s) are open in 05_prep/transcript.md. Each one is the person's call: fix the word in "
                f"05_prep/words.source.json, or keep it as said with `python _tools/vp.py prep accept {c.args} <id>`.\n  "
                + "\n  ".join(f"[{ts(n['t'])}] ({n['id']}) {n['note']}" for n in notes))
    words = data["words"]
    speech = ws.read_json(c.out / "speech.json")
    if speech is None:
        speech = {"islands": speech_islands(src)}
        ws.write_json(c.out / "speech.json", speech)
    islands = speech["islands"]
    if a.tidy and (a.no_cut or a.gap is not None):
        ws.stop("--tidy sets its own gap; give it without --gap or --no-cut.")
    if a.target is not None and c.manual and not c.parent:   # the length the person asked for after seeing their clip
        ws.write_fm(c.pdir / "CONTEXT.md", {"target_seconds": f"{a.target:g}"})
        c.target = a.target
        print(f"recorded: the person wants the clip {a.target:g} s (target_seconds in the record)")
    limit = a.target if a.target is not None else c.limit
    fps, dur = float(c.fmt.fps), info["duration"]
    keep_text = a.keep if a.keep is not None else c.keep
    if keep_text and a.keep is None:
        print(f"keep ranges from hook fishing ({c.parent}): {keep_text}")
    keep = parse_keep(keep_text, dur, any_order=c.order == "hook-first")
    no_cut = a.no_cut or (c.manual and a.gap is None and not a.tidy)
    if a.tidy:
        a.gap, a.pad = TIDY_GAP, TIDY_PAD
        print(f"--tidy: only pauses longer than {TIDY_GAP:g} s come out, each left about {2 * TIDY_PAD:g} s long")
    if no_cut:
        print("the person cut the silences themselves: the kept ranges stay whole; this only measures"
              if not a.no_cut else "--no-cut: the kept ranges stay whole")
        a.gap = 0.0
        runs = [[k0, k1] for k0, k1 in keep]
        kept = [i for i, w in enumerate(words) if any(w["t0"] >= k0 - 0.05 and w["t1"] <= k1 + 0.05 for k0, k1 in keep)]
    else:
        gap_asked = a.gap is not None or a.tidy
        a.gap = a.gap if a.gap is not None else 0.2
        runs, kept = speech_segments(words, islands, keep, a.gap, a.pad, dur)
        if limit and c.target and not gap_asked:   # too short for the target: keep more of the natural pauses
            def est(r):
                return sum(f1 - f0 for f0, f1 in on_grid(r, fps, info["frames"])) / fps
            first = est(runs)
            for g in RELAX:
                if est(runs) >= limit - TOLERANCE:
                    break
                a.gap = g
                runs, kept = speech_segments(words, islands, keep, a.gap, a.pad, dur)
            if est(runs) > first + 0.05:
                print(f"the cut was short of the {limit:g} s target: pauses up to {a.gap:g} s are kept "
                      f"({first:.1f} s -> {est(runs):.1f} s)")
            elif a.gap != 0.2:
                a.gap = 0.2                      # relaxing kept nothing more: the usual gap, so cut.md stays plain
                runs, kept = speech_segments(words, islands, keep, a.gap, a.pad, dur)
    frames = on_grid(runs, fps, info["frames"])
    if not frames:
        ws.stop("no speech inside the --keep ranges.")
    clear(c, ["clip.mp4", "track.json", "words.json"])

    blocks = [[frames[0]]]                        # runs that go forward in the source; a rearranged short has more than one
    for f in frames[1:]:
        (blocks[-1].append(f) if f[0] >= blocks[-1][-1][1] else blocks.append([f]))
    wav = c.out / "cut.wav"
    cut_audio(src, frames, fps, wav)
    print(f"{len(frames)} piece(s) of speech" + (f" in {len(blocks)} blocks (rearranged: the hook plays first)"
                                                  if len(blocks) > 1 else "") + "; cutting the picture...")
    parts = [c.out / f"cut.part{k}.mp4" for k in range(len(blocks))] if len(blocks) > 1 else []
    listing = c.out / "cut.parts.txt"
    try:
        if not parts:
            select_pass(src, frames, c.fmt.fps, c.out / "select.txt", c.out / "cut.mp4", wav)
        else:                                     # ffmpeg's select keeps source order: each block apart, then joined
            for b, part in zip(blocks, parts):
                select_pass(src, b, c.fmt.fps, c.out / "select.txt", part)
            listing.write_text("".join(f"file '{part.name}'\n" for part in parts), encoding="utf-8")
            ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing.name, "-i", wav.name,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "cut.mp4"], capture=True, cwd=c.out)
    finally:
        for f in [wav, listing, *parts]:
            f.unlink(missing_ok=True)
    want = sum(f1 - f0 for f0, f1 in frames)
    got = ws.probe(c.out / "cut.mp4")["frames"]
    if abs(got - want) > 1:
        ws.stop(f"cut.mp4 has {got} frames where the cut asked for {want}, so the word times would not match the picture. "
                "Send this line to whoever maintains the workspace.")

    segs = [(f0 / fps, f1 / fps) for f0, f1 in frames]
    new_words, length = words_on_cut(words, kept, segs, a.pad)
    jumps, at = [], 0.0                           # where a rearranged short jumps back in the source, on the cut's timeline
    for k, (s0, s1) in enumerate(segs):
        if k and s0 < segs[k - 1][0]:
            jumps.append(round(at, 3))
        at += s1 - s0
    in_cut = {w["src"] for w in new_words}
    ends = {i1 for _, i1 in sentences(words, word_pauses(words, islands))}
    lines, start = [], 0                          # the cut's lines: the source's sentences, and a new line at every jump
    for j, w in enumerate(new_words):
        if j == len(new_words) - 1 or w["src"] in ends or new_words[j + 1]["src"] != w["src"] + 1 or j - start >= 27:
            lines.append([start, j])
            start = j + 1
    dropped, run_ = [], []                        # what was said in the source and is not in the cut
    for i, w in enumerate(words):
        if i not in in_cut:
            run_.append(w)
        if run_ and (i in in_cut or i == len(words) - 1):
            dropped.append({"t0": run_[0]["t0"], "t1": run_[-1]["t1"], "text": " ".join(x["w"] for x in run_)})
            run_ = []
    kept_s = sum(k1 - k0 for k0, k1 in keep)
    over, phrase = against_limit(c, length, limit)
    over = round(over, 3)
    ws.write_json(c.out / "cut.json", {
        "keep": [[round(k0, 3), round(k1, 3)] for k0, k1 in keep], "gap": a.gap, "pad": a.pad, "fps": fps, "max": limit,
        "target": c.target, "silences": ("kept whole (cut by the person)" if no_cut else
                                         f"tidied: pauses over {TIDY_GAP:g} s shortened" if a.tidy else "cut"),
        "length": round(length, 3), "over": max(over, 0.0) if limit else 0.0, "frames": [list(f) for f in frames],
        "segments": [[round(s0, 3), round(s1, 3)] for s0, s1 in segs], "jumps": jumps, "bridge": c.bridge if jumps else "",
        "lines": lines, "dropped": dropped, "words": new_words})
    if c.manual and (no_cut or a.tidy):
        target = a.target if a.target is not None else c.target
        verdict = hand_cut(c, length, min(target, c.fmt.max) if c.fmt.max and target else target,
                           tidied_from=sum(k1 - k0 for k0, k1 in keep) if a.tidy else None)
    elif limit and over > TOLERANCE:
        verdict = (f"{phrase}. Choose what to keep with `--keep` (source seconds from `source.md`), show the person, "
                   "and cut again.")
    elif limit and over < -TOLERANCE and c.target:
        verdict = (f"{phrase}. There is only this much speech in the kept ranges; speech is never slowed or stretched. "
                   "Tell the person.")
    else:
        verdict = phrase[0].upper() + phrase[1:] + "."
    how = ("the silences were cut by the person, so the ranges are kept whole" if no_cut else
           f"once pauses over {a.gap:g} s were shortened (light tidy, about {2 * a.pad:g} s left of each)" if a.tidy else
           f"once silences over {a.gap:g} s came out ({a.pad * 1000:.0f} ms left each side of speech)")
    md = [f"# Cut: {c.title}", "",
          f"{dur:.1f} s source, {kept_s:.1f} s kept by `--keep`, **{length:.1f} s** {how}. {len(segs)} piece(s). {verdict}", "",
          "Kept ranges (source seconds, in play order): " + ", ".join(f"`{k0:.2f}-{k1:.2f}`" for k0, k1 in keep), "",
          *([f"**Rearranged:** the hook plays first; the short jumps back in the source at "
             + ", ".join(f"**{ts(j)}**" for j in jumps) + " of the cut. The person's instruction for the jump: "
             + (f"\"{c.bridge}\"" if c.bridge else "not given yet: ask them before stage 07.") + "", ""] if jumps else []),
          "## In the cut", ""]
    md += [f"[{ts(new_words[i0]['t0'])}] " + " ".join(w["w"] for w in new_words[i0:i1 + 1]) for i0, i1 in lines]
    md += ["", "## Left out (said in the source, not in the cut)", ""]
    md += [f"- `{d['t0']:.2f}-{d['t1']:.2f}` {d['text']}" for d in dropped] or ["Nothing: only silences came out."]
    (c.out / "cut.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"{dur:.1f} s -> {length:.1f} s, {len(new_words)} of {len(words)} words kept. {verdict.replace('**', '')}"
          + (f" Rearranged: it jumps back at {', '.join(ts(j) for j in jumps)}"
             + (f"; the person's instruction for the jump: \"{c.bridge}\"." if c.bridge else
                "; the person has not said how to bridge the jump yet: ask them.") if jumps else "")
          + f" -> {ws.rel(c.out)}/cut.mp4, cut.md")


# ---------- frame ----------

def mouth_patch(gray, f):
    """A small grey picture of the mouth, from the two mouth corners."""
    import cv2
    (x1, y1), (x2, y2) = f["mouth"]
    span = max(abs(x2 - x1), f["w"] * 0.25)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 + span * 0.15
    x0, y0 = int(max(cx - span * 0.8, 0)), int(max(cy - span * 0.5, 0))
    x9, y9 = int(min(cx + span * 0.8, gray.shape[1])), int(min(cy + span * 0.6, gray.shape[0]))
    if x9 - x0 < 4 or y9 - y0 < 4:
        return None
    return cv2.resize(gray[y0:y9, x0:x9], (24, 14)).astype(float)


def speaker_path(per_frame, fps, W):
    """One shot: follow whoever is talking. per_frame[i] = [(nose_x, mouth_motion)].

    Faces are joined into tracks by position. With one steady face it is that face. With two or more, the one
    whose mouth moves most (smoothed over 0.8 s) is followed; a switch needs it to lead clearly and the last
    switch to be at least 1 s old, so the frame does not flick between people."""
    n = len(per_frame)
    tracks = []
    for i, fs in enumerate(per_frame):
        used = set()
        for x, act in fs:
            near = [(abs(t["x"] - x), k) for k, t in enumerate(tracks) if k not in used and abs(t["x"] - x) < 0.08 * W]
            k = min(near)[1] if near else None
            if k is None:
                tracks.append({"x": x, "xs": {}, "act": {}})
                k = len(tracks) - 1
            used.add(k)
            t = tracks[k]
            t["x"] = x
            t["xs"][i] = x
            if act is not None:
                t["act"][i] = act
    people = []   # two tracks never seen in the same frame are one person who moved while out of sight
    for t in tracks:
        same = next((p for p in people if not (p["xs"].keys() & t["xs"].keys())), None)
        if same:
            same["xs"].update(t["xs"])
            same["act"].update(t["act"])
        else:
            people.append(t)
    tracks = people
    steady = [t for t in tracks if len(t["xs"]) >= 0.3 * n]
    if not steady:
        return [fs[0][0] if fs else None for fs in per_frame], 0
    if len(steady) == 1:
        return [steady[0]["xs"].get(i) for i in range(n)], 0
    win = max(1, int(round(0.8 * fps))) | 1
    A = []
    for t in steady:
        row = np.array([t["act"].get(i, 0.0) for i in range(n)])
        A.append(np.convolve(np.pad(row, win // 2, mode="edge"), np.ones(win) / win, mode="valid"))
    A = np.array(A)
    cur = int(np.argmax(A[:, :max(1, int(fps))].mean(axis=1)))
    hold, last, out, switches = int(fps), -10 ** 9, [], 0
    for i in range(n):
        b = int(np.argmax(A[:, i]))
        if b != cur and A[b, i] > 1.3 * A[cur, i] and i - last >= hold:
            cur, last, switches = b, i, switches + 1
        out.append(steady[cur]["xs"].get(i))
    return out, switches


def follow(values, n, fps, smooth, size):
    """A smooth path for one shot: gaps filled, held still when it barely moves."""
    xs = np.array([np.nan if v is None else v for v in values], dtype=float)
    if np.all(np.isnan(xs)):
        return [None] * n
    idx = np.arange(n)
    ok = ~np.isnan(xs)
    xs = np.interp(idx, idx[ok], xs[ok])
    if np.percentile(xs, 95) - np.percentile(xs, 5) < 0.03 * size:
        return [float(np.median(xs))] * n
    win = max(1, int(round(smooth * fps)) | 1)
    return list(np.convolve(np.pad(xs, win // 2, mode="edge"), np.ones(win) / win, mode="valid"))


def choose_layout(c, asked, W, H):
    if asked:
        return asked, "as asked"
    tw, th = c.fmt.width, c.fmt.height
    if abs(W / H - tw / th) < 0.02 * tw / th:
        return "centre", "the source already has the format's shape, so the whole picture is kept"
    shots = ws.read_json(c.out / "shots.json", []) or []
    if any(s.get("faces", 0) > 1 for s in shots) or len({s.get("angle") for s in shots}) > 1:
        return "centre", "the shot list shows several people or camera angles"
    return "thirds", "the shot list shows one speaker on one camera angle"


def final_words(c, clip):
    """words.json and transcript.md for clip.mp4, from words.source.json and the cut. clip.mp4 has cut.mp4's timeline."""
    cut = ws.read_json(need(c, "cut.json", "cut"))
    data = ws.read_json(need(c, "words.source.json", "words"))
    src_words, dur, prev = data["words"], clip["duration"], 0.0
    words = []
    for w in cut["words"]:
        text = src_words[w["src"]]["w"] if w.get("src") is not None and w["src"] < len(src_words) else w["w"]   # a spelling fixed since the cut
        t0 = min(max(w["t0"], prev), dur)
        t1 = min(max(w["t1"], t0), dur)
        words.append({"w": text, "t0": round(t0, 3), "t1": round(t1, 3), "p": w["p"]})
        prev = t0
    ws.write_json(c.out / "words.json", {"language": data.get("language", ""), "model": data.get("model", ""), "words": words})
    _, resolved = transcribe.open_notes(c.out, data)
    _, phrase = against_limit(c, dur)
    md = [f"# Transcript: {c.title}", "",
          f"The final clip `clip.mp4`: {dur:.1f} s ({phrase}), {clip['width']}x{clip['height']}, {clip['fps']:g} fps, {len(words)} words, language "
          f"`{data.get('language', '?')}`. Times are on the clip's own timeline. Word timings are in `words.json`; this file is "
          "generated from it.", ""]
    md += [f"[{ts(words[i0]['t0'])}] " + " ".join(w["w"] for w in words[i0:i1 + 1]) for i0, i1 in cut.get("lines") or sentences(words)]
    md += ["", "## Left out of the clip", "",
           "Said in the source, not in the clip (source seconds)."
           + (f" Silences longer than {cut['gap']:g} s came out too." if cut.get("gap") else ""), ""]
    md += [f"- `{d['t0']:.2f}-{d['t1']:.2f}` {d['text']}" for d in cut.get("dropped", [])] or ["Nothing: only silences came out."]
    if resolved:
        md += ["", f"{len(resolved)} listen note(s) kept as said, by the person's decision (`resolved.json`)."]
    (c.out / "transcript.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    return words


def cmd_frame(a):
    import cv2
    c = context(a.client, a.project)
    cut = need(c, "cut.mp4", "cut")
    if a.words_only:
        clip = ws.probe(need(c, "clip.mp4", "frame"))
        words = final_words(c, clip)
        print(f"{len(words)} words -> {ws.rel(c.out)}/words.json, transcript.md (clip.mp4 was not touched)")
        return
    redo_gate(c, a.redo, "Framing again")
    meta = ws.read_json(need(c, "cut.json", "cut"))
    tw, th, fps = c.fmt.width, c.fmt.height, float(c.fmt.fps)
    info = ws.probe(cut)
    W, H = info["width"], info["height"]
    layout, why = choose_layout(c, a.layout, W, H)
    same = abs(W / H - tw / th) < 0.02 * tw / th and not a.layout
    print(f"layout: {layout} ({why})." + (" scaling only, no tracking..." if same else " finding the nose in every frame..."))
    det = None if same else detector()
    joins, acc = set(), 0
    for f0, f1 in meta.get("frames", [])[:-1]:
        acc += f1 - f0
        joins.add(acc)

    # pass 1: faces, mouths and picture changes in every frame
    cap = cv2.VideoCapture(str(cut))
    per_frame, heights, edges, prev, prev_hist, i = [], [], {0} | joins, [], None, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if same:            # the source already has the format's shape: nothing to follow, only count the frames
            per_frame.append([])
            heights.append([])
            i += 1
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        found = [f for f in faces(det, frame) if f["score"] >= 0.7]
        if found:   # people, not faces in a thumbnail on a screen behind them
            big = found[0]["w"] * found[0]["h"]
            found = [f for f in found if f["w"] * f["h"] >= 0.35 * big]
        here = []
        for f in found:
            patch = mouth_patch(gray, f)
            x = f["nose"][0]
            before = [p for px, p in prev if abs(px - x) < 0.05 * W and p is not None]
            act = float(np.abs(patch - before[0]).mean()) if patch is not None and before else None
            here.append((x, act, patch))
        prev = [(x, p) for x, _, p in here]
        per_frame.append([(x, act) for x, act, _ in here])
        heights.append([(f["nose"][0], f["nose"][1], f["h"]) for f in found])
        hist = cv2.calcHist([cv2.cvtColor(cv2.resize(frame, (128, 128)), cv2.COLOR_BGR2HSV)], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        if prev_hist is not None and cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA) > 0.4:
            edges.add(i)   # a camera change inside a piece
        prev_hist = hist
        i += 1
    cap.release()
    n = len(per_frame)
    if not n:
        ws.stop("cut.mp4 has no frames that could be read.")
    edges = sorted(e for e in edges if e < n) + [n]

    # the widest crop of the format's shape that fits the source
    if W / H > tw / th:
        full_w, full_h = H * tw / th, float(H)
    else:
        full_w, full_h = float(W), W * th / tw
    boxes, noses, switches, shot_notes = [], [], 0, []   # boxes: per frame (x0, y0, cw, ch) in source pixels
    for e0, e1 in zip(edges, edges[1:]):
        if e1 <= e0:
            continue
        raw_x, sw = speaker_path(per_frame[e0:e1], fps, W)
        switches += sw
        path = follow(raw_x, e1 - e0, fps, a.smooth, W)
        ypath = [None] * (e1 - e0)
        if layout == "thirds":
            # the followed face's nose height in every frame, smoothed like the side-to-side follow
            ys = [min(heights[e0 + k], key=lambda f: abs(f[0] - x))[1] if x is not None and heights[e0 + k] else None
                  for k, x in enumerate(raw_x)]
            if any(v is not None for v in ys):
                ypath = follow(ys, e1 - e0, fps, a.smooth, H)
                ny = float(np.median([v for v in ypath if v is not None]))
                shot_notes.append({"from": round(e0 / fps, 2), "nose_y": round(ny / H, 3)})
        last, lasty = W / 2, None
        for v, vy, rx in zip(path, ypath, raw_x):
            last = v if v is not None else last
            lasty = vy if vy is not None else lasty
            if layout == "thirds" and lasty is not None:
                # the largest crop that puts the nose at NOSE_AT of its height: zoom in only as far as needed
                ch = max(min(full_h, (H - lasty) / (1 - NOSE_AT), lasty / NOSE_AT), MIN_ZOOM * full_h)
                cw = ch * tw / th
                y0 = min(max(lasty - NOSE_AT * ch, 0), H - ch)
            else:
                cw, ch, y0 = full_w, full_h, (H - full_h) / 2
            boxes.append((min(max(last - cw / 2, 0), W - cw), y0, cw, ch))
            noses.append(rx)

    # how far the nose ends up from the centre line of the finished frame, in the frames where it was found
    off = [abs((x - b[0]) * tw / b[2] - tw / 2) for x, b in zip(noses, boxes) if x is not None]
    found_share = sum(bool(fs) for fs in per_frame) / n
    centre = {"mean_px": round(float(np.mean(off)), 1), "p95_px": round(float(np.percentile(off, 95)), 1)} if off else None

    print(f"nose found in {found_share:.0%} of {n} frames, {len(edges) - 1} shot(s), {switches} switch(es) between speakers. "
          f"writing {tw}x{th}...")
    # pass 2: crop every frame. The picture stays in YUV from decoder to encoder and the raw frames are
    # labelled bt709 on the way in, so no colour is converted (unlabelled, ffmpeg would treat them as bt601
    # and shift every colour a little).
    dest = c.out / "clip.mp4"
    tags = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    dec = subprocess.Popen([ws.tool("ffmpeg"), "-v", "error", "-i", str(cut), "-map", "0:v:0", "-f", "rawvideo",
                            "-pix_fmt", "yuv444p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen([ws.tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv444p", "-s", f"{tw}x{th}",
                            "-r", fps_arg(c.fmt.fps), *tags, "-i", "-", "-i", str(cut), "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-g", str(max(1, round(fps))), *tags,
                            "-c:a", "copy", "-movflags", "+faststart", str(dest)], stdin=subprocess.PIPE)
    wrote = 0
    try:
        for k in range(n):
            buf = dec.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            frame = np.ascontiguousarray(np.frombuffer(buf, np.uint8).reshape(3, H, W).transpose(1, 2, 0))
            x0, y0, cw, ch = boxes[k]
            sx, sy = cw / tw, ch / th
            if sx <= 1.25:   # same size or enlarging: a sub-pixel crop, so a slow follow glides instead of stepping
                m = np.float32([[sx, 0, x0 + 0.5 * sx - 0.5], [0, sy, y0 + 0.5 * sy - 0.5]])
                out = cv2.warpAffine(frame, m, (tw, th), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            else:            # shrinking a big source: average the pixels
                crop = frame[int(round(y0)):int(round(y0 + ch)), int(round(x0)):int(round(x0 + cw))]
                out = cv2.resize(crop, (tw, th), interpolation=cv2.INTER_AREA)
            enc.stdin.write(np.ascontiguousarray(out.transpose(2, 0, 1)).tobytes())
            wrote += 1
    except BrokenPipeError:
        pass
    finally:
        dec.stdout.close()
        dec.kill()
        dec.wait()
        enc.stdin.close()
    if enc.wait() or wrote != n:
        ws.stop(f"ffmpeg failed writing clip.mp4 ({wrote} of {n} frames written).")

    clip = ws.probe(dest)
    if (clip["width"], clip["height"]) != (tw, th) or abs(clip["fps"] - fps) > 0.01 or abs(clip["frames"] - n) > 1:
        ws.stop(f"clip.mp4 came out as {clip['width']}x{clip['height']} at {clip['fps']} fps with {clip['frames']} frames; "
                f"the format wants {tw}x{th} at {fps:g} fps and the cut has {n} frames.")
    ws.write_json(c.out / "track.json", {
        "size": [tw, th], "source": [W, H], "layout": layout, "why": why, "fps": fps, "frames": n,
        "faces_found": round(found_share, 3), "shots": len(edges) - 1, "speaker_switches": switches,
        "nose_from_centre": centre, "thirds": shot_notes, "boxes": [[round(v, 1) for v in b] for b in boxes]})
    words = final_words(c, clip)
    _, phrase = against_limit(c, clip["duration"])
    print(f"clip: {tw}x{th}, {clip['fps']:g} fps, {clip['duration']:.1f} s, {len(words)} words. {phrase.replace('**', '')}")
    if all(b[2] >= W - 1 for b in boxes):
        print("the whole width of the source is kept, so the speaker sits where the source has them")
    elif centre:
        print(f"nose to centre line: {centre['mean_px']} px on average, within {centre['p95_px']} px in 95% of frames")
    if found_share < 0.6 and not same:
        print(f"note: a face was found in only {found_share:.0%} of the frames. Look at the clip closely; the framing holds "
              "its last position where no face is found.")
    print(f"-> {ws.rel(c.out)}/clip.mp4, words.json, transcript.md, track.json")
    print(f"the person watches clip.mp4 and reads transcript.md (the raw clip review); then: python _tools/vp.py check pass {c.args} 05_prep")


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp prep", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name):
        p = sub.add_parser(name)
        p.add_argument("client")
        p.add_argument("project")
        return p
    p = add("words")
    p.add_argument("--clip", help="the raw clip's file name, when the project has more than one")
    p.add_argument("--cpu", action="store_true", help="time the words on the CPU (slow; the GPU is tried first without this)")
    p.add_argument("--redo", action="store_true", help="replace an already approved clip")
    p = add("accept")
    p.add_argument("ids", nargs="+", help="listen note ids from transcript.md")
    p = add("cut")
    p.add_argument("--keep", help="source-second ranges to keep, e.g. 12.4-40.1,55-71.2 (default: all)")
    p.add_argument("--gap", type=float, help="silences longer than this come out (default 0.2 s; relaxed up to 0.5 s when "
                                             "the cut is short of the target)")
    p.add_argument("--pad", type=float, default=0.03, help="kept on each side of speech (default 0.03 s = 30 ms)")
    p.add_argument("--target", "--max", dest="target", type=float,
                   help="the length aimed for, in seconds (default: target_seconds in the record, else the format's limit). "
                        "For a clip the person cut, the length they asked for after seeing it: it is recorded")
    p.add_argument("--no-cut", action="store_true", help="keep the ranges whole: the person cut the silences themselves "
                                                         "(the default when the record says silences: manual)")
    p.add_argument("--tidy", action="store_true", help=f"light tidy of a hand-cut clip: only pauses over {TIDY_GAP:g} s "
                                                       f"come out, each left about {2 * TIDY_PAD:g} s long")
    p.add_argument("--redo", action="store_true", help="replace an already approved clip")
    p = add("frame")
    p.add_argument("--layout", choices=["thirds", "centre"],
                   help="thirds (one speaker): eyes on the upper third line. centre (interview): full height. "
                        "Left out: chosen from the shot list")
    p.add_argument("--smooth", type=float, default=0.5, help="seconds the follow is smoothed over (default 0.5)")
    p.add_argument("--words-only", action="store_true", help="rebuild words.json and transcript.md without rendering clip.mp4")
    p.add_argument("--redo", action="store_true", help="replace an already approved clip")
    a = ap.parse_args(argv)
    {"words": cmd_words, "accept": cmd_accept, "cut": cmd_cut, "frame": cmd_frame}[a.cmd](a)
    return 0
