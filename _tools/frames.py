"""Frames of a preset's references: scene-by-scene images for Figma, and frames, strips and colours for the study.

    vp frames dump <preset> [Pxx ...|--all] [--redo]         every scene of a reference as an image file
    vp frames grab <preset> Pxx <seconds> [...] [--png] [--exact] [--grid]
    vp frames strip <preset> Pxx <from> <to> [--fps N]       a keyframe sheet of a move
    vp frames pick <preset> Pxx <seconds> <x,y> [...]        the hex colour at points of a frame
    vp frames palette <preset> Pxx [--k 8]                   the main colours of a reference's scenes
    vp frames crop <preset> Pxx <seconds> --box x,y,w,h --out fonts/<name>     a sample crop for the lookbook

What `dump` calls a scene: a new scene starts at every camera cut, and also inside a shot whenever
something designed leaves the screen (a caption page is replaced, an overlay goes away). While things
are only added, it is the same scene building up. Each settled picture is a "state"; the last state of
a scene is its hero (the finished design). Heroes go to frames/Pxx/ (images only, for the person to drag
into Figma); the earlier states go to frames-more/Pxx/. Names sort by time and carry reference and time:
P03_S012a_00m14.3s.jpg (a = hero; b, c = earlier states of the same scene).

How it is found: cuts come from ffmpeg's scene score. Inside a shot the picture is sampled 12 times a
second at a small size; hard edges that stay perfectly still (text, shapes, UI) are tracked, because a
talking person never holds still but a caption does. Where that set of edges stops changing there is a
hold; a hold that differs from the last one kept is a new state; its sharpest frame is saved.
"""
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import refs
import ws

AF = 12           # analysis samples per second
SHORT = 270       # analysis picture: px on the short side
EDGE = 300        # Sobel strength that counts as a hard edge (text, shapes, UI; soft footage stays under it)
STILL = 20        # how far a pixel's brightness may wander inside a window and still count as still (0-255)
WIN = 3           # samples per window: 0.25 s
CHANGE = 0.0035   # share of the picture whose still, hard edges must appear or vanish to count as a change
LOSS = 0.0015     # a smaller loss still ends the scene when it is not dwarfed by what was added (one word replaced)
CUT = 0.27        # ffmpeg scene score that counts as a camera cut
MIN_SHOT = 0.3    # cuts closer together than this are one transition (flash frames, glitch cuts)
TAIL = 1.5        # an emptied screen shorter than this is the tail of its scene, not a scene of its own
CAP = 1080        # saved frames: at most this many px on the short side
CHUNK = 3000      # longest run of samples analysed in one piece (250 s)


# ---------- small helpers ----------

def clockname(t):
    """14.26 -> 00m14.3s : sorts as text, reads as a time, survives as a Figma layer name."""
    t = round(t, 1)
    return f"{int(t // 60):02d}m{t % 60:04.1f}s"


def font(size):
    for f in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def meta(preset, pid):
    s = refs.source(preset, pid)
    if not s:
        ws.stop(f"{pid} has no source.json. Add the reference first: python _tools/vp.py refs add {preset} ...")
    return s


def cap_filter(s):
    """Scale filter that keeps native size up to CAP px on the short side."""
    if min(s["width"], s["height"]) <= CAP:
        return None
    return f"scale={CAP}:-2:flags=lanczos" if s["width"] <= s["height"] else f"scale=-2:{CAP}:flags=lanczos"


def frame_time(f, fps):
    """A seek time that lands on frame f: just before its timestamp."""
    return max(0.0, (f - 0.4) / fps)


def sharpness(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def save_sharpest(video, s, f, out, spread=1, png=False):
    """Write the sharpest of frames f-spread..f+spread to `out`. Returns the frame number kept."""
    last = max(0, s["frames"] - 1)
    f0 = max(0, min(f - spread, last))
    n = min(f + spread, last) - f0 + 1
    vf = ",".join(x for x in (f"fps={s['fps']:g}", cap_filter(s)) if x)
    ext = "png" if png else "jpg"
    with tempfile.TemporaryDirectory(prefix="vpframes_") as tmp:
        cmd = [ws.tool("ffmpeg"), "-v", "error", "-y", "-ss", f"{frame_time(f0, s['fps']):.4f}", "-i", video,
               "-vf", vf, "-frames:v", str(max(n, 1))]
        cmd += [] if png else ["-q:v", "2"]
        ws.run(cmd + [str(Path(tmp) / f"%02d.{ext}")], capture=True)
        got = sorted(Path(tmp).glob(f"*.{ext}"))
        if not got:
            ws.stop(f"ffmpeg wrote no frame at f{f} of {ws.rel(video)}.")
        best = max(range(len(got)), key=lambda i: sharpness(cv2.imread(str(got[i])))) if len(got) > 1 else 0
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(got[best]), str(out))
    return f0 + best


# ---------- finding scenes ----------

def find_cuts(video, s):
    """Times where ffmpeg's scene score says the picture was replaced, read on a small copy."""
    r = ws.run([ws.tool("ffmpeg"), "-v", "error", "-i", video, "-an", "-vf",
                f"scale=320:-2,select='gt(scene,{CUT})',metadata=print:file=-", "-f", "null", "-"], capture=True)
    cuts = [float(m.group(1)) for m in re.finditer(r"pts_time:([\d.]+)", r.stdout or "")]
    out = []
    for t in cuts:
        if t < MIN_SHOT or t > s["duration"] - 0.1:
            continue
        if out and t - out[-1] < MIN_SHOT:
            out[-1] = t  # a burst of cuts is one transition; the picture settles after the last
        else:
            out.append(t)
    return out


def analysis_size(s):
    k = SHORT / min(s["width"], s["height"])
    return max(2, int(round(s["width"] * k / 2)) * 2), max(2, int(round(s["height"] * k / 2)) * 2)


def read_samples(video, s):
    """The whole video as small grey pictures, AF per second, straight from ffmpeg's pipe."""
    w, h = analysis_size(s)
    p = subprocess.Popen([ws.tool("ffmpeg"), "-v", "error", "-i", str(video), "-an", "-vf",
                          f"fps={AF},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = w * h
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w)
    p.stdout.close()
    p.wait()


def hard_edges(f):
    g = f.astype(np.float32)
    return ((np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))) > EDGE)


KERNEL = np.ones((3, 3), np.uint8)


def moved(a, b):
    """Share of the picture where still edges of `a` are gone in `b`, and where `b` has new ones."""
    lost = int((a & ~cv2.dilate(b, KERNEL).astype(bool)).sum())
    gained = int((b & ~cv2.dilate(a, KERNEL).astype(bool)).sum())
    return lost / a.size, gained / a.size


def hero_sample(F, a, b):
    """The sharpest sample from the middle of a run of samples."""
    third = (b - a) // 3
    return max(range(a + third, b - third + 1), key=lambda k: sharpness(F[k]))


def fullest_sample(F, E, st, before, end, start=None):
    """The sample that shows a state's design at its fullest.

    A hold only says which edges stood still. Around it, the next word may already be fading in and the
    last page may still be fading out. So: take the samples where this state's own design is whole, count
    what each shows beyond the state before it, keep the stretch that shows the most (a word that arrived
    just before the page changed counts, a ghost of the page before does not), and from the middle of that
    stretch take the sharpest."""
    own = st["map"].astype(bool)
    if own.sum() < 0.0005 * own.size:  # nothing designed on screen: any sharp frame from the middle will do
        return hero_sample(F, st["a"], st["b"])
    old = cv2.dilate(before, KERNEL).astype(bool) if before is not None else np.zeros(own.shape, bool)
    seen = []
    for k in range(st["a"] if start is None else start, end):
        e = E[k]
        if (own & ~cv2.dilate(e.astype(np.uint8), KERNEL).astype(bool)).sum() > 0.05 * own.sum():
            if seen and k > st["b"]:
                break  # its own design has started to leave
            continue
        seen.append((k, int((e & ~old).sum())))
    if not seen:
        return hero_sample(F, st["a"], st["b"])
    top = max(c for _, c in seen)
    best = next(i for i, (_, c) in enumerate(seen) if c == top)
    lo = hi = best
    while lo > 0 and seen[lo - 1][1] >= 0.97 * top and seen[lo - 1][0] == seen[lo][0] - 1:
        lo -= 1
    while hi + 1 < len(seen) and seen[hi + 1][1] >= 0.97 * top and seen[hi + 1][0] == seen[hi][0] + 1:
        hi += 1
    return hero_sample(F, seen[lo][0], seen[hi][0])


def states_of_shot(F):
    """Settled pictures inside one shot. F: list of grey samples. Returns a list of states, each
    {a, b (first and last sample of the hold), hero (sample), new_scene (bool), cleared (bool)}."""
    n = len(F)
    if n < 2 * WIN + 1:
        return [{"a": 0, "b": n - 1, "hero": max(range(n), key=lambda k: sharpness(F[k])), "new_scene": True}]
    E = [hard_edges(f) for f in F]
    P = []
    for i in range(n - WIN + 1):
        w = np.stack(F[i:i + WIN])
        still = (w.max(0).astype(np.int16) - w.min(0)) < STILL
        e = E[i]
        for j in range(1, WIN):
            e = e & E[i + j]
        P.append((e & still).astype(np.uint8))
    calm = [False] * (n + 1)
    for i in range(WIN, n - WIN + 1):
        lost, gained = moved(P[i - WIN], P[i])
        calm[i] = lost < CHANGE and gained < CHANGE
    holds, i = [], WIN
    while i <= n - WIN:
        if not calm[i]:
            i += 1
            continue
        j = i
        while j + 1 <= n - WIN and calm[j + 1]:
            j += 1
        votes = np.mean(np.stack(P[i - WIN:j + 1]), axis=0)
        holds.append({"a": i - WIN, "b": j + WIN - 1, "map": (votes >= 0.6).astype(np.uint8)})
        i = j + 1
    if not holds:  # never still for half a second: one picture from late in the shot
        lo = int(n * 0.6)
        return [{"a": 0, "b": n - 1, "hero": max(range(lo, n), key=lambda k: sharpness(F[k])), "new_scene": True}]
    kept = []
    for h in holds:
        if not kept:
            kept.append({**h, "new_scene": True})
            continue
        last = kept[-1]
        lost, gained = moved(last["map"], h["map"])
        if lost < CHANGE and gained < CHANGE:
            last["b"] = h["b"]  # the same picture after something passed over it
            continue
        # something left the screen: a new scene. Things were only added: the same scene, further built.
        left = lost >= CHANGE or (lost >= LOSS and lost >= 0.2 * gained)
        kept.append({**h, "new_scene": left, "emptied": lost >= CHANGE and gained < 0.0005,
                     "lost": round(lost * 100, 3), "gained": round(gained * 100, 3)})
    end = kept[-1]
    if len(kept) > 1 and end.get("emptied") and (end["b"] - end["a"] + 1) / AF < TAIL:
        end.update(new_scene=False, cleared=True)  # the screen emptied just before the cut: the scene's tail
    for j, k in enumerate(kept):
        nxt = kept[j + 1] if j + 1 < len(kept) else None
        ends_scene = nxt is None or nxt["new_scene"]
        # the finished design may only appear after the hold, just before the page is replaced
        end = (nxt["a"] if nxt else n) if ends_scene else k["b"] + 1
        # an earlier state is taken from the second half of its hold, clear of the page it replaced
        start = None if ends_scene else k["a"] + (k["b"] - k["a"]) // 2
        k["hero"] = fullest_sample(F, E, k, kept[j - 1]["map"] if j else None, max(end, k["b"] + 1), start)
    for k in kept:
        k.pop("map")
    return kept


def find_scenes(video, s):
    """Scenes and their states for one reference, in seconds and frames."""
    fps, dur = s["fps"], s["duration"]
    cuts = find_cuts(video, s)
    edges = [0.0] + cuts + [dur]
    shots = [(edges[i], edges[i + 1], i > 0) for i in range(len(edges) - 1)]
    scenes, samples, k = [], read_samples(video, s), 0
    for t0, t1, is_cut in shots:
        k0 = 0 if t0 == 0 else int(np.ceil(t0 * AF + 0.5))  # half a sample clear of the cut on both sides
        k1 = int(np.floor(t1 * AF - 0.5))
        F = []
        while k <= k1:
            fr = next(samples, None)
            if fr is None:
                break
            if k >= k0:
                F.append(fr)
            k += 1
        if not F:
            continue  # a shot too short to sample: its time falls to the scene before it
        offset = k0
        for pi in range(0, len(F), CHUNK):
            sts = states_of_shot(F[pi:pi + CHUNK])
            for j, st in enumerate(sts):
                if j:
                    start = (offset + sts[j - 1]["b"] + 1) / AF  # where the hold before it ended
                else:
                    start = t0 if pi == 0 else offset / AF
                state = {"t0": round(start, 3), "hold": [round((offset + st["a"]) / AF, 3), round((offset + st["b"] + 1) / AF, 3)],
                         "t": round((offset + st["hero"]) / AF, 3), "cleared": bool(st.get("cleared"))}
                if st["new_scene"] or not scenes:
                    scenes.append({"t0": state["t0"], "t1": t1, "cut": bool(is_cut and j == 0 and pi == 0), "states": []})
                scenes[-1]["states"].append(state)
            offset += len(F[pi:pi + CHUNK])
    for i, sc in enumerate(scenes):  # close each scene and state where the next begins
        sc["t1"] = scenes[i + 1]["t0"] if i + 1 < len(scenes) else dur
        for j, st in enumerate(sc["states"]):
            st["t1"] = sc["states"][j + 1]["t0"] if j + 1 < len(sc["states"]) else sc["t1"]
    last = max(0, s["frames"] - 1)
    for sc in scenes:
        for x in [sc] + sc["states"]:
            x["f0"] = min(last, int(round(x["t0"] * fps)))
            x["f1"] = min(last, max(x["f0"], int(round(x["t1"] * fps)) - 1))
    return cuts, scenes


# ---------- contact sheets (for the agent, never for Figma) ----------

def layout(s, kind):
    """Columns, tile width and rows per sheet for a reference's shape."""
    tall = s["height"] > s["width"]
    if kind == "scenes":
        return (5, 288, 2) if tall else (3, 480, 4)
    return (6, 240, 3) if tall else (4, 360, 5)


def sheet(tiles, out, cols, tile_w, rows):
    """tiles: [(PIL image, line 1, line 2, highlight)] -> numbered sheet files next to `out` (..._01.jpg)."""
    for old in out.parent.glob(out.name + "_*.jpg"):
        old.unlink()
    if not tiles:
        return []
    th = int(round(tiles[0][0].height * tile_w / tiles[0][0].width))
    lab, per, made = 46, cols * rows, []
    f1, f2 = font(19), font(15)
    for n, i in enumerate(range(0, len(tiles), per), 1):
        part = tiles[i:i + per]
        r = (len(part) + cols - 1) // cols
        im = Image.new("RGB", (cols * tile_w, r * (th + lab)), (22, 22, 22))
        d = ImageDraw.Draw(im)
        for k, (pic, a, b, hi) in enumerate(part):
            x, y = (k % cols) * tile_w, (k // cols) * (th + lab)
            im.paste(pic.convert("RGB").resize((tile_w, th), Image.LANCZOS), (x, y))
            d.text((x + 5, y + th + 3), a, fill=(255, 225, 60) if hi else (235, 235, 235), font=f1)
            d.text((x + 5, y + th + 25), b, fill=(170, 170, 170), font=f2)
        path = out.parent / f"{out.name}_{n:02d}.jpg"
        im.save(path, quality=88)
        made.append(path)
    return made


def frames_by_number(video, s, numbers, width):
    """{frame number: PIL image at `width`} in one pass over the video."""
    want = sorted(set(max(0, min(int(n), max(0, s["frames"] - 1))) for n in numbers))
    if not want:
        return {}
    h = int(round(s["height"] * width / s["width"] / 2)) * 2
    p = subprocess.Popen([ws.tool("ffmpeg"), "-v", "error", "-i", str(video), "-an", "-vf",
                          f"fps={s['fps']:g},scale={width}:{h}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out, size, n, wi = {}, width * h * 3, 0, 0
    last_img = None
    while wi < len(want):
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        if n == want[wi]:
            last_img = Image.frombuffer("RGB", (width, h), buf, "raw", "RGB", 0, 1).copy()
            out[n] = last_img
            wi += 1
        n += 1
    p.stdout.close()
    p.kill()
    p.wait()
    if last_img is not None:
        for missing in want[wi:]:  # the container promised more frames than it held
            out[missing] = last_img
    return out


def scene_of(scenes, t):
    for sc in scenes:
        if sc["t0"] <= t < sc["t1"]:
            return sc
    return scenes[-1] if scenes else None


def word_sheets(preset, pid, s, scenes):
    folder = refs.ref_dir(preset, pid)
    words = (ws.read_json(folder / "words.json") or {}).get("words", [])
    cols, tw, rows = layout(s, "words")
    nums = [int(round(w["t0"] * s["fps"])) for w in words]
    pics = frames_by_number(folder / "video.mp4", s, nums, tw)
    last = max(0, s["frames"] - 1)
    tiles = []
    for i, (w, f) in enumerate(zip(words, nums), 1):
        f = min(f, last)
        sc = scene_of(scenes, w["t0"])
        tiles.append((pics[f], f"#{i} {w['w']}"[:int(tw / 11)], f"{w['t0']:.2f}  f{f}  S{sc['n'] if sc else '?'}", False))
    return sheet(tiles, folder / "sheets" / "words", cols, tw, rows)


# ---------- dump ----------

def extract(video, s, numbers, folder):
    """Full-size JPEGs of the given frame numbers, in as few passes over the video as possible.
    Returns {frame number: file}. (Starting ffmpeg costs seconds here, so one pass beats one seek per frame.)"""
    runs = []
    for n in sorted(set(numbers)):
        if runs and n <= runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    out = {}
    for ci in range(0, len(runs), 60):  # ffmpeg's expression parser gives up on much longer sums
        part = runs[ci:ci + 60]
        expr = "+".join(f"between(n,{a},{b})" for a, b in part)
        vf = ",".join(x for x in (f"fps={s['fps']:g}", f"select='{expr}'", cap_filter(s)) if x)
        ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", video, "-an", "-vf", vf, "-fps_mode", "passthrough",
                "-q:v", "2", str(folder / f"c{ci:04d}_%05d.jpg")], capture=True)
        nums = [n for a, b in part for n in range(a, b + 1)]
        out.update(zip(nums, sorted(folder.glob(f"c{ci:04d}_*.jpg"))))
    return out


def dump_one(preset, pid, redo=False):
    s = meta(preset, pid)
    run = refs.run_dir(preset)
    folder, video = refs.ref_dir(preset, pid), refs.video(preset, pid)
    heroes, more = run / "frames" / pid, run / "frames-more" / pid
    if (folder / "scenes.json").is_file() and not redo:
        print(f"{pid}: frames are already made ({ws.rel(heroes)}/). Use --redo to make them again.")
        return
    for d in (heroes, more):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    (folder / "sheets").mkdir(exist_ok=True)
    print(f"{pid}: finding scenes ...")
    cuts, scenes = find_scenes(video, s)
    last = max(0, s["frames"] - 1)
    saved = []
    for n, sc in enumerate(scenes, 1):
        sc["n"], sc["id"] = n, f"S{n:03d}"
        shown = [st for st in sc["states"] if not st["cleared"]] or sc["states"][-1:]
        for st in sc["states"]:
            st["k"], st["file"] = "-", None  # "-" = timed, not saved (an emptied screen, or a twin of the next state)
            if st not in shown:
                continue
            st["hero"] = st is shown[-1]
            f = min(last, int(round(st["t"] * s["fps"])))
            lo, hi = max(0, sc["f0"]), min(last, sc["f1"])  # never a frame of the scene before or after
            st["try"] = [x for x in (f - 1, f, f + 1) if lo <= x <= hi] or [min(max(f, lo), hi)]
            saved.append((sc, st))
    tiles = []
    cols, tw, rows = layout(s, "scenes")
    with tempfile.TemporaryDirectory(prefix="vpframes_") as tmp:
        got = extract(video, s, [x for _, st in saved for x in st["try"]], Path(tmp))
        for sc, st in saved:
            cands = [x for x in st.pop("try") if x in got]
            if not cands:
                ws.stop(f"ffmpeg wrote no frame for {pid} {sc['id']} (around {st['t']} s).")
            st["f"] = max(cands, key=lambda x: sharpness(cv2.imread(str(got[x]))))  # the sharpest of three
            st["t"] = round(st["f"] / s["fps"], 3)
        near = max(2, int(round(s["fps"] * 0.12)))
        letters = {}
        for k, (sc, st) in enumerate(saved):
            hero = st.pop("hero")
            nxt = saved[k + 1] if k + 1 < len(saved) and saved[k + 1][0] is sc else None
            if not hero and nxt and abs(nxt[1]["f"] - st["f"]) <= near:
                continue  # the same picture as the next state, a frame or two earlier
            st["k"] = "a" if hero else next(letters.setdefault(sc["id"], iter("bcdefghijklmnopqrstuvwxyz")), "z")
            out = (heroes if hero else more) / f"{pid}_{sc['id']}{st['k']}_{clockname(st['t'])}.jpg"
            shutil.copyfile(got[st["f"]], out)
            st["file"] = ws.rel(out)
            with Image.open(out) as im:
                small = im.copy()
                small.thumbnail((tw * 2, tw * 2))
            tiles.append((small, f"{sc['id']}{st['k']}  {ws.clock(st['t'])}  f{st['f']}",
                          ("hero" if hero else "earlier state") + f" · scene f{sc['f0']}-{sc['f1']}"
                          + (" · cut" if sc["cut"] else ""), hero))
    ws.write_json(folder / "scenes.json", {
        "id": pid, "fps": s["fps"], "frames": s["frames"], "duration": s["duration"],
        "found_with": {"samples_per_second": AF, "cut_score": CUT, "edge": EDGE, "still": STILL, "change": CHANGE, "loss": LOSS},
        "cuts": [round(c, 3) for c in cuts], "scenes": scenes})
    made = sheet(tiles, folder / "sheets" / "scenes", cols, tw, rows)
    made_w = word_sheets(preset, pid, s, scenes)
    n_more = sum(1 for sc in scenes for st in sc["states"] if st["k"] not in ("a", "-"))
    print(f"{pid}: {len(scenes)} scenes ({len(cuts)} cuts) -> {len(scenes)} frames in {ws.rel(heroes)}/, "
          f"{n_more} more in {ws.rel(more)}/; sheets: {len(made)} scenes, {len(made_w)} words")


def cmd_dump(a):
    preset = refs.preset_name(a.preset)
    ids = refs.ok_ids(preset) if a.all or not a.refs else [refs.get(preset, r)["id"] for r in a.refs]
    if not ids:
        ws.stop("no reference with a video yet. Add them first: python _tools/vp.py refs add ...")
    for pid in ids:
        dump_one(preset, pid, a.redo)
    run = refs.run_dir(preset)
    print(f"frames for Figma: {ws.rel(run / 'frames')}/  (one folder per reference, images only)")
    refs.report(preset)


# ---------- grab, strip, pick, palette, crop ----------

def grab_one(preset, pid, t, png=False, exact=False, out=None):
    s = meta(preset, pid)
    f = min(max(0, int(round(t * s["fps"]))), max(0, s["frames"] - 1))
    folder = refs.ref_dir(preset, pid)
    ext = "png" if png else "jpg"
    tmp = folder / "grabs" / f"_grab.{ext}"
    got = save_sharpest(refs.video(preset, pid), s, f, tmp, spread=0 if exact else 2, png=png)
    dest = out or folder / "grabs" / f"{pid}_{clockname(got / s['fps'])}_f{got}.{ext}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp.replace(dest)
    return dest, got


def add_grid(path, step=100):
    """A copy of a frame with a labelled pixel grid, so sizes and positions are read, not guessed."""
    im = Image.open(path).convert("RGB")
    d, f = ImageDraw.Draw(im, "RGBA"), font(16)
    for x in range(0, im.width, step):
        d.line([(x, 0), (x, im.height)], fill=(255, 255, 0, 150 if x % 500 == 0 else 70), width=1)
        d.text((x + 3, 2), str(x), fill=(255, 255, 0, 255), font=f)
    for y in range(0, im.height, step):
        d.line([(0, y), (im.width, y)], fill=(0, 255, 255, 150 if y % 500 == 0 else 70), width=1)
        d.text((3, y + 2), str(y), fill=(0, 255, 255, 255), font=f)
    out = path.with_name(path.stem + "_grid.jpg")
    im.save(out, quality=90)
    return out


def cmd_grab(a):
    preset = refs.preset_name(a.preset)
    pid = refs.get(preset, a.ref)["id"]
    s = meta(preset, pid)
    for t in a.seconds:
        dest, got = grab_one(preset, pid, t, a.png, a.exact)
        print(f"{ws.rel(dest)}  (f{got}, {got / s['fps']:.2f} s" + ("" if a.exact else ", sharpest of 5 frames") + ")")
        if a.grid:
            print(f"{ws.rel(add_grid(dest))}  (the same frame with a 100 px grid)")


def make_strip(video, s, t_from, t_to, out, fps=None, tile_w=None, cols=8):
    """A keyframe sheet of a move: every frame when it is 1.5 s or shorter, otherwise 8 a second.
    Each tile carries its frame number and time under the picture. Returns (frames shown, fps used)."""
    if t_to <= t_from:
        ws.stop("the strip's end must be after its start.")
    native = s["fps"]
    use = fps or (native if t_to - t_from <= 1.5 else 8)
    use = min(use, native)
    step = max(1, int(round(native / use)))
    f0, f1 = int(round(t_from * native)), min(int(round(t_to * native)), max(0, s["frames"] - 1))
    nums = list(range(f0, f1 + 1, step))
    while len(nums) > 96:  # keep the sheet readable
        step += 1
        nums = list(range(f0, f1 + 1, step))
    tile_w = tile_w or (192 if s["height"] > s["width"] else 384)
    cols = cols if s["height"] > s["width"] else 4
    pics = frames_by_number(video, s, nums, tile_w)
    th = next(iter(pics.values())).height
    lab = 24
    rows = (len(nums) + cols - 1) // cols
    im = Image.new("RGB", (cols * tile_w, rows * (th + lab)), (16, 16, 16))
    d, f = ImageDraw.Draw(im), font(15)
    for k, n in enumerate(nums):
        x, y = (k % cols) * tile_w, (k // cols) * (th + lab)
        im.paste(pics[n], (x, y))
        d.text((x + 4, y + th + 3), f"f{n}  {n / native:.2f}", fill=(255, 225, 60), font=f)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    return nums, native / step


def cmd_strip(a):
    preset = refs.preset_name(a.preset)
    pid = refs.get(preset, a.ref)["id"]
    s = meta(preset, pid)
    f0, f1 = int(round(a.start * s["fps"])), int(round(a.end * s["fps"]))
    out = refs.ref_dir(preset, pid) / "strips" / f"{pid}_f{f0}-f{f1}.jpg"
    nums, used = make_strip(refs.video(preset, pid), s, a.start, a.end, out, a.fps)
    print(f"{ws.rel(out)}  ({len(nums)} frames, f{nums[0]}-f{nums[-1]}, {used:.3g} a second)")


def hexof(bgr):
    b, g, r = (int(round(float(v))) for v in bgr)
    return f"#{r:02X}{g:02X}{b:02X}"


def cmd_pick(a):
    preset = refs.preset_name(a.preset)
    pid = refs.get(preset, a.ref)["id"]
    dest, got = grab_one(preset, pid, a.seconds, png=True, exact=True)
    img = cv2.imread(str(dest))
    h, w = img.shape[:2]
    print(f"{ws.rel(dest)}  (f{got}, {w}x{h})")
    for pt in a.points:
        m = re.match(r"^(\d+),(\d+)$", pt)
        if not m:
            ws.stop(f"'{pt}' is not a point. Write it as x,y in px of the frame, for example 540,1200.")
        x, y = int(m.group(1)), int(m.group(2))
        if not (0 <= x < w and 0 <= y < h):
            ws.stop(f"{pt} is outside the frame ({w}x{h}).")
        patch = img[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3)
        print(f"{pt} -> {hexof(np.median(patch, axis=0))}  (median of 5x5 px)")


def cmd_palette(a):
    preset = refs.preset_name(a.preset)
    pid = refs.get(preset, a.ref)["id"]
    files = sorted((refs.run_dir(preset) / "frames" / pid).glob("*.jpg"))
    if not files:
        ws.stop(f"{pid} has no frames yet. Run: python _tools/vp.py frames dump {preset} {pid}")
    px = []
    for f in files:
        im = cv2.imread(str(f))
        k = 96 / max(im.shape[:2])
        px.append(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).reshape(-1, 3))
    data = np.float32(np.concatenate(px))
    cv2.setRNGSeed(7)
    _, labels, centers = cv2.kmeans(data, a.k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5), 4,
                                    cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=a.k) / len(labels)
    order = np.argsort(-share)
    sw = Image.new("RGB", (a.k * 170, 150), (20, 20, 20))
    d, f = ImageDraw.Draw(sw), font(18)
    print(f"{pid}: the {a.k} main colours across {len(files)} scene frame(s) (share of the picture). Small accents such as a")
    print("caption colour do not show up here: read those with `vp frames pick`.")
    for i, c in enumerate(order):
        hx = hexof(centers[c])
        b, g, r = (int(v) for v in centers[c])
        d.rectangle([i * 170 + 8, 8, i * 170 + 162, 100], fill=(r, g, b))
        d.text((i * 170 + 10, 106), hx, fill=(235, 235, 235), font=f)
        d.text((i * 170 + 10, 126), f"{share[c] * 100:.0f}%", fill=(170, 170, 170), font=f)
        print(f"  {hx}  {share[c] * 100:4.1f}%")
    out = refs.ref_dir(preset, pid) / "palette.png"
    sw.save(out)
    print(f"swatches: {ws.rel(out)}")


def cmd_crop(a):
    preset = refs.preset_name(a.preset)
    pid = refs.get(preset, a.ref)["id"]
    m = re.match(r"^(\d+),(\d+),(\d+),(\d+)$", a.box)
    if not m:
        ws.stop("--box is x,y,w,h in px of the frame, for example 120,1180,840,260.")
    x, y, w, h = (int(v) for v in m.groups())
    name = re.sub(r"[^A-Za-z0-9/_-]+", "-", a.out.replace("\\", "/")).strip("-/")
    if name.endswith("-png"):
        name = name[:-4]
    out = ws.PRESETS / preset / "Lookbook" / f"{name}.png"
    if not (ws.PRESETS / preset).is_dir():
        ws.stop(f"no preset folder presets/{preset}/.")
    dest, got = grab_one(preset, pid, a.seconds, png=True, exact=True)  # the frame asked for: the box was measured on it
    im = Image.open(dest)
    if x + w > im.width or y + h > im.height or w < 8 or h < 8:
        ws.stop(f"the box does not fit the frame ({im.width}x{im.height}).")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.crop((x, y, x + w, y + h)).save(out)
    print(f"{ws.rel(out)}  ({w}x{h} from {pid} f{got})")


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp frames", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("dump")
    p.add_argument("preset")
    p.add_argument("refs", nargs="*")
    p.add_argument("--all", action="store_true")
    p.add_argument("--redo", action="store_true")
    p = sub.add_parser("grab")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("seconds", nargs="+", type=float)
    p.add_argument("--png", action="store_true")
    p.add_argument("--exact", action="store_true")
    p.add_argument("--grid", action="store_true")
    p = sub.add_parser("strip")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("start", type=float)
    p.add_argument("end", type=float)
    p.add_argument("--fps", type=float)
    p = sub.add_parser("pick")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("seconds", type=float)
    p.add_argument("points", nargs="+")
    p = sub.add_parser("palette")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("--k", type=int, default=8)
    p = sub.add_parser("crop")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("seconds", type=float)
    p.add_argument("--box", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(refs.flags_first(argv, {"--fps", "--k", "--box", "--out"}))
    return {"dump": cmd_dump, "grab": cmd_grab, "strip": cmd_strip, "pick": cmd_pick, "palette": cmd_palette,
            "crop": cmd_crop}[a.cmd](a)
