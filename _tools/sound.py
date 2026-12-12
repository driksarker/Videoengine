"""Sound for stage 11: the effect audit, Earshot takes, licensed music, the mix and the master.

    vp sound find "<words>" [--n 20]                       search Earshot's bank and catalogue for a sound id
    vp sound preview "<client>" "<project>" <id> [<id> ...]  Earshot takes for the planning page's sound options
                                                           (07_plan/sound-previews/, with provenance)
    vp sound kit [calm|crisp|minimal|launch]               Earshot's own palettes: role, sound, level
    vp sound audit "<client>" "<project>" [--check]        the cue table (11_sound/audit.md)
    vp sound set "<client>" "<project>" <cue> <sound> <dB> [--dur S --apex S --pitch P --align A --seed N]
    vp sound sfx "<client>" "<project>" [--cue Q07 [--seed N] | --all] [--force]
    vp sound music list
    vp sound music add <file> --title T --author A --licence L --url U [--provider P --bpm N --mood M ...]
    vp sound music loop <bed/warm|bed/playful|bed/8bit>    an Earshot loop on the shelf (tests, last resort)
    vp sound music previews "<client>" "<project>" [--track ID "WHY" ...] [--loops]
    vp sound music pick "<client>" "<project>" <n|none> [--start S]
    vp sound mix "<client>" "<project>"                    11_sound/mix.wav, stems, mix.md
    vp sound master "<client>" "<project>"                 11_sound/master.mp4, qa.md, CREDITS.md
    vp sound lint ["<client>" "<project>"]                 no code here makes a sound
    vp sound verify "<client>" "<project>" [--cue Q07 | --all]

The one door (_shared/sound.md): this module never makes a sample. A sound effect is rendered by the
Earshot program (its own executable, called with an argument list); music is a licensed recording
filed on the shelf `_shared/music/`; the voice is the clip's own audio. ffmpeg only trims, delays,
levels, ducks, limits and sums files that already exist, and every file it is given must match an
entry in `11_sound/provenance.json` by hash.
"""
import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import ws

SR = 48000
STAGE = "11_sound"
EARSHOT_LOOPS = ("bed/warm", "bed/playful", "bed/8bit")

# Working defaults (stages/11_sound/references/levels.md). A preset overrides any of them with the same
# key in the frontmatter of presets/<preset>/sound.md.
LEVELS = {
    "master_lufs": -14.0,        # integrated loudness of the master
    "true_peak_max": -1.0,       # dBTP ceiling of the master
    "voice_lufs": -15.0,         # the voice alone, before the master gain
    "music_lufs": -29.0,         # the music alone, before ducking
    "duck_threshold_db": -24.0,  # the voice level above which the music is pulled down
    "duck_ratio": 3.0,
    "duck_attack_ms": 15.0,
    "duck_release_ms": 350.0,
    "music_fade_out_s": 0.8,
    "sfx_max_db": -8.0,          # audit --check warns above this
    "sync_tolerance_ms": 34.0,   # one frame at 30 fps
}

# Bank sounds whose loudest moment, not their first sound, belongs on the cue.
PEAK_KINDS = {"whoosh", "swell", "suck", "zip"}
PEAK_CATEGORIES = {"riser", "pro_riser"}

# Licence policy for client work, after Earshot's real-sound skill (references/licences.md there).
LICENCE_OK = [
    (r"\bcc0\b|cc-0|creative commons 0|publicdomain/zero|public domain", "public domain", False),
    (r"mixkit", "Mixkit free licence", False),
    (r"pixabay", "Pixabay Content License", False),
    (r"(?:\bby\b|attribution)[^0-9]{0,24}[2-4](?:\.[05])?", "CC BY", True),
]
LICENCE_NO = [
    (r"disputed", "the sources disagree about the licence"),
    (r"\bnc\b|non-?commercial", "NonCommercial: client work is commercial"),
    (r"\bnd\b|no-?deriv", "NoDerivatives: cutting music to picture is a derivative"),
    (r"\bsa\b|share-?alike", "ShareAlike: the whole video would have to carry the same licence"),
    (r"sampling", "Sampling licences are retired and restrictive"),
    (r"personal", "personal use only"),
    (r"editorial", "editorial use only"),
    (r"all rights reserved", "all rights reserved"),
]

# lint-patterns-begin  (the lint skips these lines when it reads this file; everything else is scanned)
PY, JS, ANY = "py", "js", "any"
GENERATORS = [
    ("numpy waveform maths", r"\b(?:np|numpy)\.(?:sin|cos|sinc)\s*\(", PY),
    ("scipy signal generator", r"\b(?:chirp|sawtooth|gausspulse|sweep_poly|unit_impulse)\s*\(|scipy\.signal\.square", PY),
    ("ffmpeg generated source", r"lavfi|\bsine=(?:f|frequency|b|beep_factor|r|sample_rate|d|duration|\d)|anoisesrc|aevalsrc|\bflite=|afirsrc|anullsrc", ANY),
    ("browser audio synthesis", r"AudioContext|OscillatorNode|createOscillator|createBufferSource|AudioWorklet|\bTone\.\w+", JS),
    ("text to speech", r"speechSynthesis|SpeechSynthesisUtterance|pyttsx3|\bgTTS\b|edge_tts|elevenlabs|text[-_]to[-_]speech", ANY),
    ("generated music", r"musicgen|audiocraft|\bsuno\b|stable[-_]audio|riffusion", ANY),
    ("synthesis library", r"pydub\.generators|\bpyo\b|sounddevice|simpleaudio|fluidsynth|pretty_midi|\bmido\b", PY),
    ("sample writer", r"wave\.open\(.*[\"']wb?[\"']|\bsf\.write\s*\(|soundfile\.write\s*\(|wavfile\.write\s*\(|torchaudio\.save\s*\(", PY),
    ("Earshot imported or its synthesis authoring", r"^\s*(?:import|from)\s+earshot\b|earshot(?:\.exe)?[\"',\s]+(?:forge|fit)\b", ANY),
]
# A line that carries this comment, with a reason after it, is reported as waived instead of failing.
WAIVER = "sound-lint: ok"
# Known and read: (file from the workspace root, rule) -> why it is not a generator.
WAIVED_FILES = {
    ("_tools/prep.py", "sample writer"): "stage 05 cuts the clip's own voice end to end (trim and 5 ms fades of existing audio)",
}
# lint-patterns-end
LINT_EXT = {".py": PY, ".js": JS, ".mjs": JS, ".cjs": JS, ".ts": JS, ".tsx": JS, ".jsx": JS, ".html": JS,
            ".sh": ANY, ".ps1": ANY, ".bat": ANY, ".cmd": ANY}
LINT_SKIP = {"node_modules", "__pycache__", ".venv", "models", "dist", "build", "out", ".cache", ".git"}


# ---------- small helpers ----------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sdir(pdir):
    d = pdir / STAGE
    d.mkdir(exist_ok=True)
    return d


def num(x, unit=""):
    return "not measurable" if x is None else f"{x:.1f}{unit}"


def levels(pdir):
    """The working defaults, with any key the project's preset sets in its sound.md frontmatter."""
    lv = dict(LEVELS)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    f = ws.PRESETS / (fm.get("preset") or "-") / "sound.md"
    used = []
    if f.is_file():
        pfm, _ = ws.read_fm(f)
        for k in lv:
            if pfm.get(k) not in (None, ""):
                try:
                    lv[k] = float(pfm[k])
                    used.append(k)
                except ValueError:
                    ws.stop(f"{ws.rel(f)}: '{k}: {pfm[k]}' is not a number.")
    lv["_from"] = f"{ws.rel(f)} sets {', '.join(used)}" if used else "working defaults"
    return lv


def project_format(pdir):
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    f = ws.SHARED / "formats" / f"{fm.get('format') or '-'}.md"
    if not f.is_file():
        ws.stop(f"{pdir.name} has no format set (stage 03).")
    ffm, _ = ws.read_fm(f)
    return {"name": f.stem, "width": int(ffm["width"]), "height": int(ffm["height"]), "fps": float(ffm["fps"]),
            "max_seconds": float(ffm.get("max_seconds") or 0)}


# ---------- Earshot: the only door for an effect ----------

_EARSHOT = {}


def earshot_exe():
    exe = shutil.which("earshot") or str(Path.home() / ".local" / "bin" / "earshot.exe")
    if not Path(exe).is_file():
        ws.stop("the Earshot program is not on PATH. It is installed as a uv tool: see _shared/sound.md.")
    return exe


def earshot(args, check=True):
    """Run Earshot with an argument list and return its JSON answer (or the text when it has none)."""
    cmd = [earshot_exe(), *[str(a) for a in args]]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "").strip()
    if r.returncode:
        if not check:
            return None
        tail = ((r.stderr or "").strip() or out).splitlines()[-3:]
        ws.stop("Earshot refused: " + " ".join(tail))
    i = out.find("{")
    if i >= 0:
        try:
            return json.loads(out[i:])
        except json.JSONDecodeError:
            pass
    return {"summary": out}


def earshot_version():
    if "version" not in _EARSHOT:
        r = ws.run([earshot_exe(), "--version"], capture=True)
        _EARSHOT["version"] = (r.stdout or r.stderr).strip().replace("earshot ", "")
    return _EARSHOT["version"]


def earshot_list(name, args, fresh=False):
    """One of Earshot's own lists (they take seconds to print), kept for half a day beside the temp files."""
    if name in _EARSHOT and not fresh:
        return _EARSHOT[name]
    f = Path(tempfile.gettempdir()) / "vp-sound" / f"earshot-{earshot_version()}-{name}.json"
    d = None
    if not fresh and f.is_file() and time.time() - f.stat().st_mtime < 12 * 3600:
        d = ws.read_json(f)
    if not d or not d.get("sounds"):
        d = earshot(args)
        ws.write_json(f, d)
    _EARSHOT[name] = d
    return d


def bank(fresh=False):
    """Earshot's film bank: {id: entry} and the bank version."""
    d = earshot_list("bank", ["sfx", "list", "--json"], fresh)
    return {s["id"]: s for s in d["sounds"]}, d.get("version", "")


def catalogue(fresh=False):
    """Everything `earshot make` can make by id: {id: entry}."""
    return {s["id"]: s for s in earshot_list("catalogue", ["sounds", "--json"], fresh)["sounds"]}


def extras():
    """Which of Earshot's listening tools are installed: {'listen': bool, 'measure': bool, ...}."""
    if "extras" not in _EARSHOT:
        d = earshot(["doctor", "--json"], check=False) or {}
        _EARSHOT["extras"] = d.get("extras") or {}
    return _EARSHOT["extras"]


def sound_problem(ref):
    """Why a cue's sound cannot be rendered by Earshot, or None when it can."""
    if not ref or not isinstance(ref, str):
        return "no sound chosen"
    if ref.startswith("make:"):
        return None if ref[5:] in catalogue() else f"'{ref[5:]}' is not in Earshot's catalogue (vp sound find)"
    ids, _ = bank()
    if ref in ids:
        return None
    members = sorted(i for i in ids if i.startswith(ref + "/"))
    if members:
        return f"'{ref}' is a category; pick a member: {', '.join(members[:8])}"
    if ref in catalogue():
        return f"'{ref}' is in the catalogue, not the bank: write it as make:{ref}"
    return f"'{ref}' is not in Earshot's bank (vp sound find)"


def align_of(cue):
    """Which measured point of the take lands on the cue's frame."""
    if cue.get("align") in ("onset", "peak", "end"):
        return cue["align"]
    ref = cue.get("sound") or ""
    entry = (catalogue() if ref.startswith("make:") else bank()[0]).get(ref[5:] if ref.startswith("make:") else ref, {})
    kinds = entry.get("kinds") or [entry.get("kind") or ""]
    if entry.get("category") in PEAK_CATEGORIES or any(str(k).split(".")[0] in PEAK_KINDS for k in kinds):
        return "peak"
    return "onset"


# ---------- the project's timeline ----------

def load_edit(pdir):
    p = pdir / "remotion" / "src" / "edit.json"
    edit = ws.read_json(p)
    if not edit:
        ws.stop(f"{ws.rel(p)} is missing: stage 08 writes it (_shared/edit-json.md).")
    return edit, p


def load_words(pdir):
    p = pdir / "05_prep" / "words.json"
    d = ws.read_json(p)
    if not d or not d.get("words"):
        ws.stop(f"{ws.rel(p)} is missing or empty: stage 05 writes it.")
    return d["words"]


def cue_rows(edit, words):
    """Every cue with its time on the clip, snapped to a frame, in the order they play."""
    fps = float(edit.get("fps") or 30)
    rows, seen = [], set()
    for c in edit.get("cues") or []:
        cid = c.get("id")
        if not cid or cid in seen:
            ws.stop(f"edit.json cues: an id is missing or used twice ({cid!r}).")
        seen.add(cid)
        wi = c.get("word")
        if not isinstance(wi, int) or not 0 <= wi < len(words):
            ws.stop(f"cue {cid}: word {wi!r} is not an index into 05_prep/words.json (0..{len(words) - 1}).")
        t = max(0.0, float(words[wi]["t0"]) + float(c.get("offset") or 0))
        frame = int(t * fps + 0.5)  # half up, like the picture (JavaScript's Math.round); t is never negative
        rows.append({"cue": c, "id": cid, "frame": frame, "t": frame / fps, "word": words[wi]["w"]})
    rows.sort(key=lambda r: (r["frame"], r["id"]))
    return rows, fps


def filled(cue):
    return bool(cue.get("sound")) and isinstance(cue.get("gain_db"), (int, float))


def duration(pdir, edit):
    """The length the mix must have: the muted picture's, else the timeline's, else the clip's."""
    pic = pdir / STAGE / "picture.mp4"
    if pic.is_file():
        return ws.probe(pic)["duration"]
    if edit.get("durationInFrames"):
        return round(edit["durationInFrames"] / float(edit.get("fps") or 30), 3)
    return ws.probe(pdir / "05_prep" / "clip.mp4")["duration"]


# ---------- provenance ----------

def prov_path(pdir):
    return sdir(pdir) / "provenance.json"


def prov_load(pdir):
    return ws.read_json(prov_path(pdir)) or {
        "about": "Every sound file this project's mix may use. One entry per file; a re-render replaces its entry. "
                 "Written by vp sound; the mix refuses a file whose hash is not here.",
        "entries": []}


def prov_put(pdir, entry):
    prov = prov_load(pdir)
    prov["entries"] = [e for e in prov["entries"] if e.get("file") != entry["file"]] + [entry]
    ws.write_json(prov_path(pdir), prov)
    return entry


def prov_require(pdir, files):
    """Stop, naming the file, when an input has no provenance entry with its hash."""
    known = {e["sha256"]: e for e in prov_load(pdir)["entries"]}
    out = []
    for f in files:
        if not Path(f).is_file():
            ws.stop(f"{ws.rel(f)} is missing.")
        h = sha256(f)
        if h not in known:
            ws.stop(f"{ws.rel(f)} has no provenance entry (sha256 {h[:12]}...). The mix only takes the clip's voice, "
                    f"Earshot renders made by `vp sound sfx`, and music filed with `vp sound music add`. "
                    f"Nothing was mixed.")
        out.append({"file": ws.rel(f), "sha256": h, "origin": known[h]["origin"]})
    return out


def register_voice(pdir):
    clip = pdir / "05_prep" / "clip.mp4"
    if not clip.is_file():
        ws.stop(f"{ws.rel(clip)} is missing: stage 05 writes it.")
    if not ws.probe(clip)["audio"]:
        ws.stop(f"{ws.rel(clip)} has no audio: there is no voice to mix.")
    prov_put(pdir, {"file": ws.rel(clip), "sha256": sha256(clip), "origin": "clip",
                    "what": "the voice: the audio of the client's own clip, as stage 05 cut it", "recorded": ws.today()})
    return clip


# ---------- measuring existing files (ffmpeg) ----------

def loudness(path, start=None, dur=None, as_mixed=False):
    """Integrated loudness (LUFS), loudness range and true peak (dBTP) of an existing file, by ffmpeg ebur128.
    as_mixed measures a mono file as the two equal channels the mix makes of it (3 LU louder than the bare file)."""
    cmd = [ws.tool("ffmpeg"), "-hide_banner", "-nostats"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    pre = to_stereo(audio_info(path)["channels"]) + "," if as_mixed else ""
    cmd += ["-i", str(path), "-map", "0:a:0", "-af", pre + "ebur128=peak=true:framelog=quiet", "-f", "null", "-"]
    r = ws.run(cmd, capture=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else r.stderr

    def num(label):
        m = re.search(label + r":\s*(-?(?:\d+\.?\d*|inf))", tail)
        return float(m.group(1)) if m and m.group(1) != "-inf" else None

    out = {"lufs": num(r"\bI"), "lra": num("LRA"), "true_peak": num("Peak")}
    if out["lufs"] is None or out["lufs"] < -69:
        out["lufs"] = None      # digital silence, or too short to measure
    return out


def audio_info(path):
    r = ws.run([ws.tool("ffprobe"), "-v", "error", "-select_streams", "a:0", "-show_entries",
                "stream=channels,sample_rate,codec_name,bit_rate", "-of", "json", path], capture=True)
    s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    return {"channels": int(s.get("channels") or 0), "sample_rate": int(s.get("sample_rate") or 0),
            "codec": s.get("codec_name", ""), "bit_rate": int(s.get("bit_rate") or 0)}


def to_stereo(channels):
    """Filter text that brings any input to 48 kHz stereo without changing its level."""
    lay = "pan=stereo|c0=c0|c1=c0," if channels == 1 else ""
    return f"aresample={SR},{lay}aformat=sample_fmts=fltp:channel_layouts=stereo"


def envelope(path):
    """The absolute level of an existing file, mono, sample by sample (read only: for checking sync)."""
    import numpy as np
    r = subprocess.run([ws.tool("ffmpeg"), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True)
    if r.returncode:
        ws.stop("ffmpeg could not read " + ws.rel(path))
    return np.abs(np.frombuffer(r.stdout[:len(r.stdout) // 2 * 2], dtype="<i2").astype(np.float32)) / 32768.0


def measure_point(env, start_s, take, align):
    """Where a placed take's onset or peak really is in a rendered stem, in seconds (Earshot's definitions)."""
    import numpy as np
    a = max(0, int(round(start_s * SR)))
    b = min(len(env), a + int(round(take["dur_s"] * SR)) + SR // 100)
    seg = env[a:b]
    if len(seg) < SR // 200 or float(seg.max()) <= 0:
        return None
    if align == "peak":
        win = SR * 5 // 1000                              # the loudest 5 ms, 1 ms hop
        hop = SR // 1000
        power = np.convolve(seg ** 2, np.ones(win, dtype=np.float32), mode="valid")[::hop]
        return (a + int(power.argmax()) * hop + win / 2) / SR
    hop = SR // 1000                                       # 1 ms envelope: first point within 30 dB of its maximum
    n = len(seg) // hop
    e = seg[:n * hop].reshape(n, hop).max(axis=1)
    first = int(np.argmax(e >= e.max() * 10 ** (-30 / 20)))
    return (a + first * hop) / SR


# ---------- find, kit ----------

def find_ids(words):
    """Earshot ids for a description, best first: the catalogue's own search, then the bank by its own words.
    A catalogue id is returned as `make:<id>`, ready for a cue."""
    ids, _ = bank()
    ranked = [s["id"] for s in (earshot(["sounds", "--search", words, "--json"]).get("sounds") or [])]
    terms = [t for t in re.split(r"[^a-z0-9_./]+", words.lower()) if t]
    for i, s in ids.items():                                  # the bank by its own words: id, kinds, notes
        hay = " ".join([i, " ".join(s.get("kinds") or []), s.get("notes") or ""]).lower()
        if i not in ranked and all(t in hay for t in terms):
            ranked.append(i)
    return ranked


def cmd_find(a):
    ids, version = bank()
    cat = catalogue()
    words = " ".join(a.words).strip()
    ranked = find_ids(words)
    if not ranked:
        print(f"Earshot has nothing for '{words}'. Try other words, or `earshot sounds --search` for the whole catalogue.")
        return 1
    print(f"Earshot {earshot_version()}, bank {version}: best matches for '{words}' first.")
    print("| Earshot id (write this in the cue) | s | lands on | kinds | what it is |")
    print("|---|---|---|---|---|")
    for i in ranked[:a.n]:
        b, c = ids.get(i), cat.get(i)
        what = ((c or {}).get("says") or [(b or {}).get("notes", "")])[0]
        if b:
            pk = "peak" if align_of({"sound": i}) == "peak" else "onset"
            knobs = [k for k in ("dur", "apex", "pitch") if (b.get("knobs") or {}).get(k)]
            print(f"| `{i}` | {b['dur_s']:.2f} | {pk} ({b[pk + '_s'] * 1000:.0f} ms in) | {', '.join(b.get('kinds') or [])}"
                  f"{'; knobs ' + ' '.join(knobs) if knobs else ''} | {what} |")
        else:
            print(f"| `make:{i}` | {c.get('dur_s', 0):.2f} | {align_of({'sound': 'make:' + i})} | {c.get('kind', '')} | {what} |")
    print("A plain id is rendered from the film bank (`earshot sfx render`); `make:` ids by `earshot make --sound`.")


def cmd_kit(a):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "kit.json"
        earshot(["kit", "init", "--preset", a.preset, "-o", f])
        kit = ws.read_json(f) or {}
    print(f"Earshot's '{a.preset}' palette (earshot kit init --preset {a.preset}). level_db is Earshot's balance between "
          f"roles, loudest = 0; it is not this workspace's gain_db.")
    print("| role | Earshot id | level_db | note |")
    print("|---|---|---|---|")
    for role, r in (kit.get("roles") or {}).items():
        if not r:
            print(f"| {role} | off | | {(kit.get('off') or {}).get(role, '')} |")
            continue
        print(f"| {role} | `{r.get('sound')}` | {r.get('level_db', '')} | {(r.get('note') or '')[:110]} |")


# ---------- audit ----------

def sound_plan(pdir):
    """The person's sound plan from the planning page (07_plan): [(beat n, t0, t1, their words, the option used)]."""
    out = pdir / "07_plan"
    page, ans = ws.read_json(out / "page.json"), ws.read_json(out / "answers.json", {}) or {}
    if not page:
        return [], None
    rows = []
    for b in page["beats"]:
        a = (ans.get("beats") or {}).get(b["id"]) or {}
        if (a.get("sound") or "").strip():
            used = next((s for s in b.get("sound_options") or [] if s["id"] == a.get("sound_used")), None)
            rows.append((b["n"], b["t0"], b["t1"], " ".join(a["sound"].split()), used["earshot"] if used else ""))
    return rows, (ans.get("music") or "").strip()


def cmd_preview(a):
    """Render Earshot takes to offer on the planning page. They are previews: the mix renders its own takes."""
    pdir = ws.project_dir(a.client, a.project)
    out = pdir / "07_plan" / "sound-previews"
    out.mkdir(parents=True, exist_ok=True)
    exe = earshot_exe()
    prov = ws.read_json(out / "provenance.json", {"files": {}}) or {"files": {}}
    for ref in a.ids:
        why = sound_problem(ref)
        if why:
            ws.stop(why)
        made = ref.startswith("make:")
        name = re.sub(r"[^A-Za-z0-9_.]+", "-", ref[5:] if made else ref) + ".wav"
        argv = [exe] + (["make", "--sound", ref[5:]] if made else ["sfx", "render", ref]) + ["-o", str(out / name), "--json"]
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not (out / name).is_file():
            ws.stop(f"Earshot refused {ref}: " + " ".join(((r.stderr or r.stdout) or "").strip().splitlines()[-2:]))
        prov["files"][name] = {"origin": "earshot", "sound": ref, "argv": argv, "sha256": sha256(out / name),
                               "earshot": earshot_version(), "use": "planning-page preview only; never mixed"}
        print(f"{ref} -> {ws.rel(out / name)}")
    ws.write_json(out / "provenance.json", prov)
    print("give each file to plan.json as a sound option's \"preview\" (stages/07_plan/references/plan-json.md)")


def cmd_audit(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "10_scenes")
    edit, _ = load_edit(pdir)
    rows, fps = cue_rows(edit, load_words(pdir))
    if not rows:
        ws.stop("edit.json has no cues. Add one cue for every moment something happens on screen (_shared/edit-json.md).")
    lv = levels(pdir)
    if a.check:                                            # the check asks Earshot itself, not a kept list
        bank(fresh=True)
        catalogue(fresh=True)
    problems, lines, used, unready = [], [], {}, set()
    takes = (ws.read_json(sdir(pdir) / "takes.json") or {"cues": {}})["cues"]
    for n, r in enumerate(rows, 1):
        c = r["cue"]
        why = sound_problem(c.get("sound")) if c.get("sound") else "no sound chosen"
        gain = c.get("gain_db")
        if why:
            problems.append(f"{r['id']} ({r['t']:.2f} s, {c.get('event', '')}): {why}")
        elif not isinstance(gain, (int, float)):
            problems.append(f"{r['id']}: no gain_db")
        elif gain > 0:
            problems.append(f"{r['id']}: gain_db {gain} is over full scale")
        elif gain > lv["sfx_max_db"]:
            problems.append(f"{r['id']}: gain_db {gain} is louder than {lv['sfx_max_db']:.0f} (sfx_max_db): the voice must stay on top")
        if problems and problems[-1].startswith(r["id"]):
            unready.add(r["id"])
        take = takes.get(r["id"]) if not why else None
        fresh = take and take.get("sound") == c.get("sound") and (sdir(pdir) / take["file"]).is_file()
        sound = f"`{c['sound']}`" if c.get("sound") and not why else ("**CHOOSE**" if not c.get("sound") else f"**{c['sound']}?**")
        knobs = " ".join(f"{k} {c[k]}" for k in ("dur", "apex", "pitch") if c.get(k) is not None)
        if c.get("sound") and not why:
            used[c["sound"]] = used.get(c["sound"], 0) + 1
        lines.append(f"| {n} | {r['id']} | {r['t']:.2f} s (f{r['frame']}) | {c.get('event') or '**what happens here?**'} "
                     f"(on \"{r['word']}\") | {sound}{' · ' + knobs if knobs else ''} | "
                     f"{gain if isinstance(gain, (int, float)) else '**?**'} | "
                     f"{'`' + take['file'] + '`' if fresh else '-'} |")
    total = duration(pdir, edit)
    head = [f"# Sound audit: {pdir.name}", "",
            f"Generated by `vp sound audit` from `remotion/src/edit.json`; edit the cues there (or with `vp sound set`), "
            f"never this file. {len(rows)} cues over {total:.1f} s ({len(rows) / max(total, 0.1) * 10:.1f} per 10 s). "
            f"Levels: {lv['_from']}.", "",
            "dB is the effect's peak in dBFS in the mix, before the master gain. A hit lands its first sound on the "
            "frame; a whoosh, riser or swell lands its loudest moment on it.", "",
            "| # | Cue | Time | What happens on the screen | Sound effect (Earshot id) | dB | Take |",
            "|---|---|---|---|---|---|---|"]
    tail = ["", "Sounds used: " + (", ".join(f"`{k}` x{v}" for k, v in sorted(used.items())) or "none yet") + "."]
    planned, music_feel = sound_plan(pdir)
    if planned or music_feel:
        tail += ["", "## The person's sound plan (from the planning page)", "",
                 "Every cue near one of these beats follows what the person wrote. The table above starts from it.", ""]
        tail += [f"- beat {n} ({t0:.2f}-{t1:.2f} s): {text}" + (f" · from Earshot `{eid}`" if eid else "")
                 for n, t0, t1, text, eid in planned]
        if music_feel:
            tail += ["", f"Music feel: {music_feel}"]
    if problems:
        tail += ["", "## To settle before the effects are rendered", ""] + [f"- {p}" for p in problems]
    out = sdir(pdir) / "audit.md"
    out.write_text("\n".join(head + lines + tail) + "\n", encoding="utf-8", newline="\n")
    print(f"{ws.rel(out)}: {len(rows)} cues, {len(rows) - len(unready)} ready, {len(problems)} to settle.")
    for p in problems:
        print(f"  - {p}")
    if a.check:
        if problems:
            print("audit check: fail")
            return 1
        print("audit check: pass (every cue has a sound Earshot can render, and a level)")


def cmd_set(a):
    pdir = ws.project_dir(a.client, a.project)
    edit, path = load_edit(pdir)
    cue = next((c for c in edit.get("cues") or [] if c.get("id") == a.cue), None)
    if not cue:
        ws.stop(f"no cue '{a.cue}' in {ws.rel(path)}. Cues: {', '.join(c.get('id', '?') for c in edit.get('cues') or [])}.")
    why = sound_problem(a.sound)
    if why:
        ws.stop(why)
    if a.gain_db > 0:
        ws.stop("the level is a peak in dBFS: 0 or less.")
    cue["sound"], cue["gain_db"] = a.sound, a.gain_db
    for k in ("dur", "apex", "pitch", "align", "seed"):
        v = getattr(a, k)
        if v is not None:
            cue[k] = v
    ws.write_json(path, edit)
    print(f"{a.cue}: {a.sound} at {a.gain_db} dB ({align_of(cue)} on the frame). Next: vp sound audit, then vp sound sfx.")


# ---------- effects: Earshot renders ----------

def render_take(out_dir, exe, row, nth, seed_override=None):
    """One Earshot render for one cue. Returns the take's record and the exact command; writes only the WAV."""
    c, cid = row["cue"], row["id"]
    ref = c["sound"]
    made = ref.startswith("make:")
    name = f"{cid}_{re.sub(r'[^A-Za-z0-9_.]+', '-', ref[5:] if made else ref)}.wav"
    out = out_dir / "takes" / name
    explicit = seed_override if seed_override is not None else c.get("seed")
    # the first use of a sound is Earshot's own take; a repeat is a new take of the same sound
    seeds = [explicit] if explicit is not None else ([None] if nth == 0 else [1000 + nth, 2000 + nth, 3000 + nth])
    meta, argv, checks = None, None, {}
    for s in seeds:                                        # a repeat that fails Earshot's audit is rolled again, as a kit does
        argv = [exe] + (["make", "--sound", ref[5:]] if made else ["sfx", "render", ref]) + ["-o", str(out), "--json"]
        if s is not None:
            argv += ["--seed", str(s)]
        for k in ("dur", "pitch") + (() if made else ("apex",)):
            if c.get(k) is not None:
                argv += [f"--{k}", str(c[k])]
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode or "{" not in r.stdout:
            return {"error": f"{cid}: Earshot refused {ref}: " + " ".join(((r.stderr or r.stdout) or "").strip().splitlines()[-2:])}
        d = json.loads(r.stdout[r.stdout.find("{"):])
        meta = (d.get("takes") or [{}])[0] if made else d["meta"]
        checks = meta.get("checks") or {}
        if checks.get("ok", True):
            break
    info = audio_info(out)
    dur_s = float(meta.get("dur_s") or ws.probe(out)["duration"])
    return {"file": f"takes/{name}", "sound": ref, "seed": meta.get("seed"), "dur": c.get("dur"), "apex": c.get("apex"),
            "pitch": c.get("pitch"), "onset_s": float(meta.get("onset_s") or 0.0), "peak_s": float(meta.get("peak_s") or 0.0),
            "end_s": float(meta.get("end_s") or dur_s), "dur_s": dur_s,
            "peak_db": float(meta.get("peak_db", meta.get("peak_dbfs", -1.0))), "channels": info["channels"],
            "earshot_audit": "clean" if checks.get("ok", True) else "; ".join(w.get("code", "?") for w in checks.get("warnings") or []),
            "sha256": sha256(out), "argv": argv}


def cmd_sfx(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "10_scenes")
    edit, _ = load_edit(pdir)
    rows, _ = cue_rows(edit, load_words(pdir))
    todo = [r for r in rows if filled(r["cue"])]
    bad = [f"{r['id']}: {sound_problem(r['cue'].get('sound'))}" for r in todo if sound_problem(r["cue"].get("sound"))]
    if bad:
        ws.stop("these cues name a sound Earshot does not have:\n  " + "\n  ".join(bad))
    nth, counts = {}, {}
    for r in todo:                                         # repeats of one sound get their own take, in playing order
        nth[r["id"]] = counts.get(r["cue"]["sound"], 0)
        counts[r["cue"]["sound"]] = nth[r["id"]] + 1
    if a.cue:
        todo = [r for r in todo if r["id"] == a.cue]
        if not todo:
            ws.stop(f"cue '{a.cue}' is not filled in (or does not exist). Fill it first: vp sound set.")
    tj = sdir(pdir) / "takes.json"
    takes = ws.read_json(tj) or {"cues": {}}
    known = {e["sha256"] for e in prov_load(pdir)["entries"]}

    def current(r):
        t, c = takes["cues"].get(r["id"]), r["cue"]
        f = sdir(pdir) / t["file"] if t else None
        return bool(t and f.is_file() and t["sound"] == c["sound"] and all(t.get(k) == c.get(k) for k in ("dur", "apex", "pitch"))
                    and (c.get("seed") is None or t.get("seed") == c.get("seed")) and sha256(f) == t["sha256"] and t["sha256"] in known)

    work = [r for r in todo if a.force or a.cue or not current(r)]
    kept = len(todo) - len(work)
    print(f"Earshot {earshot_version()}: rendering {len(work)} take(s)" + (f", keeping {kept} that are current" if kept else "") + ".")
    errors = []
    exe, version, bank_version, out_dir = earshot_exe(), earshot_version(), bank()[1], sdir(pdir)
    (out_dir / "takes").mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(render_take, out_dir, exe, r, nth[r["id"]], a.seed if a.cue else None): r for r in work}
        results = {futs[f]["id"]: f.result() for f in concurrent.futures.as_completed(futs)}
    for r in work:                                         # recorded in playing order, after every render is back
        rec = results[r["id"]]
        if "error" in rec:
            errors.append(rec["error"])
            continue
        argv = rec.pop("argv")
        rec["align"] = align_of(r["cue"])
        takes["cues"][r["id"]] = rec
        prov_put(pdir, {"file": ws.rel(out_dir / rec["file"]), "sha256": rec["sha256"], "origin": "earshot",
                        "earshot": version, "bank": bank_version, "argv": argv, "sound": rec["sound"], "seed": rec["seed"],
                        "dur": rec["dur"], "apex": rec["apex"], "pitch": rec["pitch"], "onset_s": rec["onset_s"],
                        "peak_s": rec["peak_s"], "end_s": rec["end_s"], "dur_s": rec["dur_s"], "peak_db": rec["peak_db"],
                        "earshot_audit": rec["earshot_audit"], "cue": r["id"], "recorded": ws.today()})
        note = "" if rec["earshot_audit"] == "clean" else f"  Earshot's audit: {rec['earshot_audit']}"
        print(f"  {r['id']} {rec['sound']} seed {rec['seed']}: {rec['dur_s']:.3f} s, onset {rec['onset_s'] * 1000:.1f} ms, "
              f"peak {rec['peak_s'] * 1000:.1f} ms, end {rec['end_s'] * 1000:.0f} ms -> {rec['file']}{note}")
    live = {r["id"] for r in rows if filled(r["cue"])}
    takes["cues"] = {k: v for k, v in takes["cues"].items() if k in live}
    ws.write_json(tj, takes)
    named = {ws.rel(out_dir / t["file"]) for t in takes["cues"].values()}
    prov = prov_load(pdir)                                 # a take no cue names any more goes, with its entry
    for e in [e for e in prov["entries"] if e.get("origin") == "earshot" and e.get("cue") and e["file"] not in named]:
        (ws.ROOT / e["file"]).unlink(missing_ok=True)
        prov["entries"].remove(e)
        print(f"  removed {Path(e['file']).name}: no cue uses it now")
    ws.write_json(prov_path(pdir), prov)
    if errors:
        ws.stop("some takes were not rendered:\n  " + "\n  ".join(errors))
    print(f"{len(takes['cues'])} take(s) in {ws.rel(sdir(pdir) / 'takes')}/ ; every one is in {ws.rel(prov_path(pdir))}.")
    cmd_audit(argparse.Namespace(client=a.client, project=a.project, check=False))   # the table now names each take


# ---------- music: the shelf, previews, the person's pick ----------

def music_dir():
    return ws.SHARED / "music"


def tracks():
    """Every filed track: its record's frontmatter plus the folder and the audio file."""
    out = []
    for d in sorted(p for p in music_dir().iterdir() if p.is_dir()) if music_dir().is_dir() else []:
        rec = d / "CONTEXT.md"
        if not rec.is_file():
            continue
        fm, body = ws.read_fm(rec)
        if fm.get("type") != "music-track":
            continue
        fm["id"], fm["path"] = d.name, d / (fm.get("file") or "")
        m = re.search(r"^## Credit line\s*\n+(.+)$", body, re.M)   # kept in the body, word for word
        fm["attribution"] = m.group(1).strip() if m else ""
        out.append(fm)
    return out


def classify_licence(text):
    s = (text or "").lower().replace("_", " ")
    for pat, why in LICENCE_NO:
        if re.search(pat, s):
            return "forbidden", why, False
    for pat, name, credit in LICENCE_OK:
        if re.search(pat, s):
            return "allowed", name, credit
    return "ask", "not a licence on the allowed list", False


def write_track(tid, fields, title, notes, credit):
    """A track's record. The credit line sits in the body, exactly as the author asks for it."""
    d = music_dir() / tid
    body = f"# {tid} - {title}\n\n{notes}\n\n## Credit line\n\n{' '.join(str(credit).split())}"
    lines = ["---", "type: music-track"] + [f"{k}: {v}" for k, v in fields.items() if v not in (None, "")] + ["---", body]
    (d / "CONTEXT.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    subprocess.run([sys.executable, "-I", str(ws.ROOT / "_tools" / "index.py"), str(music_dir())], capture_output=True)


def one_line(text):
    """One line, with straight double quotes made curly: a record's reader strips straight quotes at the ends."""
    return re.sub(r'"([^"]*)"', "\u201c\\1\u201d", re.sub(r"\s+", " ", str(text or "")).strip()).replace('"', "")


def cmd_music_add(a):
    src = Path(a.file.strip('"')).expanduser()
    if not src.is_file():
        ws.stop(f"nothing at {a.file}.")
    if not one_line(a.licence) or not one_line(a.url):
        ws.stop("a track is filed only with its licence and the page the licence was read on (--licence, --url).")
    if not re.match(r"^https?://", a.url.strip()):
        ws.stop("--url must be the web page of the track itself, where its licence is shown.")
    status, why, credit = classify_licence(a.licence)
    if status == "forbidden":
        ws.stop(f"'{a.licence}' cannot be used for client work ({why}). Find another track.")
    if status == "ask" and not a.confirmed_by:
        ws.stop(f"'{a.licence}' is {why} (CC0, public domain, CC BY, Mixkit, Pixabay). A paid or custom licence needs the "
                f"person: file it with --confirmed-by \"<who>, <what they hold: invoice or licence id>\".")
    p = ws.probe(src)
    if not p["audio"] or p["duration"] < 1:
        ws.stop(f"{src.name} has no audio ffprobe can read.")
    tid = ws.slug(a.id or f"{a.author}-{a.title}")[:60].strip("-")
    d = music_dir() / tid
    if d.exists():
        ws.stop(f"_shared/music/{tid}/ already exists. Pick another --id, or remove the folder if this replaces it.")
    d.mkdir(parents=True)
    dest = d / f"{tid}{src.suffix.lower()}"
    shutil.copy2(src, dest)
    by = re.search(r"([2-4])(?:\.([05]))?", a.licence) if why == "CC BY" else None
    lic_url = a.licence_url or ("https://creativecommons.org/publicdomain/zero/1.0/" if re.search(r"cc-?0|zero", a.licence, re.I) else
                                f"https://creativecommons.org/licenses/by/{by.group(1)}.{by.group(2) or 0}/" if by else "")
    attribution = " ".join(a.attribution.split()) or (f"\"{one_line(a.title)}\" by {one_line(a.author)} ({a.url.strip()}), "
                                                      f"licensed under {one_line(a.licence)}" + (f" ({lic_url})" if lic_url else ""))
    loud = loudness(dest)
    write_track(tid, {
        "title": one_line(a.title), "author": one_line(a.author), "origin": "licensed",
        "provider": one_line(a.provider) or re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", a.url.strip()),
        "url": a.url.strip(), "licence": one_line(a.licence), "licence_url": lic_url,
        "credit_required": "yes" if credit else "no",
        "licence_seen": one_line(a.seen) or f"read on the track's page {ws.today()}",
        "confirmed_by": one_line(a.confirmed_by), "file": dest.name, "sha256": sha256(dest),
        "duration": p["duration"], "lufs": loud["lufs"], "bpm": a.bpm, "mood": one_line(a.mood),
        "loop": "yes" if a.loop else "no", "start_s": a.start, "added": ws.today(),
        "description": one_line(f"{a.mood or 'music'}; {str(a.bpm) + ' bpm; ' if a.bpm else ''}{p['duration']:.0f} s; {a.licence}"),
    }, one_line(a.title), one_line(a.notes) or "A licensed recording. The file beside this record is the download, unchanged.", attribution)
    print(f"filed: _shared/music/{tid}/ ({p['duration']:.1f} s, {a.licence}; credit {'required' if credit else 'not required'})")


def cmd_music_loop(a):
    if a.sound not in EARSHOT_LOOPS:
        ws.stop(f"Earshot's music loops are: {', '.join(EARSHOT_LOOPS)}. It makes no music tracks.")
    tid = "earshot-" + ws.slug(a.sound)
    d = music_dir() / tid
    if d.exists():
        ws.stop(f"_shared/music/{tid}/ already exists.")
    d.mkdir(parents=True)
    dest = d / f"{tid}.wav"
    argv = [earshot_exe(), "make", "--sound", a.sound, "-o", str(dest), "--json"]
    r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not dest.is_file():
        shutil.rmtree(d, ignore_errors=True)
        ws.stop("Earshot refused: " + " ".join(((r.stderr or r.stdout) or "").strip().splitlines()[-2:]))
    meta = (json.loads(r.stdout[r.stdout.find("{"):]).get("takes") or [{}])[0]
    says = (catalogue().get(a.sound, {}).get("says") or [a.sound])[0]
    p = ws.probe(dest)
    write_track(tid, {
        "title": f"Earshot loop {a.sound}", "author": "Earshot", "origin": "earshot", "provider": "earshot",
        "url": "https://github.com/Leonxlnx/earshot", "licence": "rendered by Earshot (MIT), no recording used",
        "credit_required": "no",
        "earshot": earshot_version(), "argv": json.dumps(argv), "seed": meta.get("seed"), "file": dest.name,
        "sha256": sha256(dest), "duration": p["duration"], "lufs": loudness(dest)["lufs"], "mood": one_line(says),
        "loop": "yes", "start_s": 0, "added": ws.today(),
        "description": one_line(f"Earshot's own loop, not a licensed track: {says}"),
    }, f"Earshot loop {a.sound}",
       "One of Earshot's three short loops, rendered through the door. A stand-in for tests, and a last resort when the "
       "person asks for it by name. It is not offered in previews unless `--loops` is given.",
       f"Music loop rendered with Earshot {earshot_version()} ({a.sound})")
    print(f"filed: _shared/music/{tid}/ ({p['duration']:.1f} s loop, origin earshot)")


def cmd_music_list(a):
    ts = tracks()
    if not ts:
        print("The music shelf is empty. Source tracks: stages/11_sound/references/music.md")
        return
    print("| id | title | author | origin | licence | bpm | s | mood |")
    print("|---|---|---|---|---|---|---|---|")
    for t in ts:
        print(f"| {t['id']} | {t.get('title', '')} | {t.get('author', '')} | {t.get('origin', '')} | {t.get('licence', '')} | "
              f"{t.get('bpm', '-') or '-'} | {float(t.get('duration') or 0):.0f} | {t.get('mood', '')} |")
    print(f"{len(ts)} track(s): {len([t for t in ts if t.get('origin') == 'licensed'])} licensed, "
          f"{len([t for t in ts if t.get('origin') == 'earshot'])} Earshot loop(s).")


def check_track(t):
    if not t["path"].is_file():
        ws.stop(f"_shared/music/{t['id']}/ has no audio file '{t.get('file')}'.")
    if sha256(t["path"]) != t.get("sha256"):
        ws.stop(f"_shared/music/{t['id']}/{t['path'].name} is not the file that was filed (its hash changed). "
                f"File it again with `vp sound music add`.")


def busiest(words, cues, total, span=10.0):
    """The start of the 10 seconds with the most going on: words spoken, and cues counted double."""
    if total <= span:
        return 0.0, total
    best, at = -1, 0.0
    for i in range(int((total - span) / 0.5) + 1):
        s = i * 0.5
        score = sum(1 for w in words if s <= w["t0"] < s + span) + 2 * sum(1 for c in cues if s <= c["t"] < s + span)
        if score > best:
            best, at = score, s
    return at, span


def music_chain(t, lv, start, dur, gain, key, out):
    """Filter text: one track trimmed, levelled, faded and ducked under the voice (label `key`)."""
    info = audio_info(t["path"])
    fo = min(lv["music_fade_out_s"], dur / 4)
    thr = 10 ** (lv["duck_threshold_db"] / 20)
    return (f"{to_stereo(info['channels'])},atrim=start={start:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,"
            f"volume={gain:.2f}dB,afade=t=in:st=0:d=0.03,afade=t=out:st={dur - fo:.3f}:d={fo:.3f}[mpre];"
            f"[mpre][{key}]sidechaincompress=threshold={thr:.5f}:ratio={lv['duck_ratio']:g}:attack={lv['duck_attack_ms']:g}:"
            f"release={lv['duck_release_ms']:g}:makeup=1:knee=2.8[mduck];[mduck]apad,atrim=duration={dur:.3f}{out}")


def music_plan(t, lv, total, start=None):
    """Where the track is cut and how loud it is set for a video of this length."""
    start = float(t.get("start_s") or 0) if start is None else float(start)
    tdur = float(t.get("duration") or ws.probe(t["path"])["duration"])
    loop = t.get("loop") == "yes" and tdur - start < total
    if start >= tdur:
        ws.stop(f"_shared/music/{t['id']} is {tdur:.1f} s long; it cannot start at {start:.1f} s.")
    seg = min(total, tdur - start)
    m = loudness(t["path"], start, seg, as_mixed=True)["lufs"]
    if m is None:
        ws.stop(f"_shared/music/{t['id']}: the part from {start:.1f} s is silent.")
    return {"start_s": start, "length_s": total if loop else seg, "loop": loop, "measured_lufs": m,
            "gain_db": round(lv["music_lufs"] - m, 2)}


def voice_gain(pdir, lv):
    clip = pdir / "05_prep" / "clip.mp4"
    m = loudness(clip, as_mixed=True)["lufs"]
    if m is None:
        ws.stop(f"{ws.rel(clip)}: the audio is silent.")
    return m, round(lv["voice_lufs"] - m, 2)


def cmd_music_previews(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "10_scenes")
    lv = levels(pdir)
    edit, _ = load_edit(pdir)
    words = load_words(pdir)
    rows, _ = cue_rows(edit, words)
    clip = register_voice(pdir)
    lib = {t["id"]: t for t in tracks()}
    why = {}
    if a.track:
        chosen = []
        for tid, reason in a.track:
            if tid not in lib:
                ws.stop(f"no track '{tid}' on the shelf. vp sound music list")
            chosen.append(lib[tid])
            why[tid] = reason
    else:
        chosen = [t for t in lib.values() if t.get("origin") == "licensed"]
        if a.loops:
            chosen += [t for t in lib.values() if t.get("origin") == "earshot"]
    if len(chosen) > 10:
        ws.stop(f"{len(chosen)} tracks: name the ten that fit, each with --track ID \"why it fits\".")
    if not chosen:
        ws.stop("no candidate tracks. The shelf has no licensed track yet: stages/11_sound/references/music.md says how to "
                "source them (Earshot's loops are offered only with --loops).")
    total = duration(pdir, edit)
    w0, span = busiest(words, rows, total)
    picture = pdir / STAGE / "picture.mp4"                 # the clean picture; before it exists, the latest draft
    if not picture.is_file():
        drafts = sorted((pdir / "10_scenes").glob("draft*.mp4"), key=lambda f: f.stat().st_mtime)
        picture = drafts[-1] if drafts else picture
    if not picture.is_file():
        ws.stop("no picture to put under the previews: neither a draft in 10_scenes/ nor 11_sound/picture.mp4.")
    vm, vg = voice_gain(pdir, lv)
    vch = audio_info(clip)["channels"]
    odir = sdir(pdir) / "music" / "options"
    odir.mkdir(parents=True, exist_ok=True)
    for old in odir.glob("[0-9][0-9]_*.mp4"):
        old.unlink()
    limit = 10 ** ((lv["true_peak_max"] - 1.3) / 20)
    options, lines = [], []
    for n, t in enumerate(chosen, 1):
        check_track(t)
        plan = music_plan(t, lv, total)
        mstart = plan["start_s"] + (w0 % max(float(t.get("duration") or 1) - plan["start_s"], 1) if plan["loop"] else
                                    min(w0, max(0.0, plan["length_s"] - span)))
        name = f"{n:02d}_{ws.slug(t.get('title') or t['id'])[:40]}.mp4"
        graph = (f"[1:a]{to_stereo(vch)},volume={vg:.2f}dB,apad,atrim=duration={span:.3f},asplit=2[voice][key];"
                 f"[2:a]{music_chain(t, lv, mstart, span, plan['gain_db'], 'key', '[music]')};"
                 f"[voice][music]amix=inputs=2:normalize=0:dropout_transition=0,"
                 f"alimiter=limit={limit:.4f}:attack=5:release=50:level=false:latency=true[a]")
        cmd = [ws.tool("ffmpeg"), "-v", "error", "-y", "-ss", f"{w0:.3f}", "-t", f"{span:.3f}", "-i", picture,
               "-ss", f"{w0:.3f}", "-t", f"{span:.3f}", "-i", clip]
        cmd += (["-stream_loop", "-1"] if plan["loop"] else []) + ["-i", t["path"]]
        cmd += ["-filter_complex", graph, "-map", "0:v:0", "-map", "[a]", "-vf", "scale=540:-2", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                "-t", f"{span:.3f}", "-movflags", "+faststart", odir / name]
        ws.run(cmd, capture=True)
        options.append({"n": n, "id": t["id"], "file": f"music/options/{name}", "plan": plan})
        reason = why.get(t["id"]) or f"(say why it fits) {t.get('mood', '')}"
        lines.append(f"| {n} | {t.get('title', t['id'])} | {t.get('author', '')} | {t.get('licence', '')} | {t.get('bpm') or '-'} | "
                     f"{reason} | `{name}` |")
        print(f"  {n:02d} {t.get('title', t['id'])}: music {plan['gain_db']:+.1f} dB to {lv['music_lufs']:.0f} LUFS, ducked under the voice -> {name}")
    ws.write_json(sdir(pdir) / "music" / "options.json", {"window": [w0, w0 + span], "picture": ws.rel(picture), "options": options})
    head = [f"# Music options: {pdir.name}", "",
            f"Generated by `vp sound music previews`. Each file is {span:.0f} seconds of the video, {w0:.1f} s to {w0 + span:.1f} s "
            f"(its busiest stretch), with the voice at {lv['voice_lufs']:.0f} LUFS and the track at {lv['music_lufs']:.0f} LUFS, "
            f"pulled down further while the voice speaks. No effects are in the previews.", "",
            "The person picks one, or none. Record it: `python _tools/vp.py sound music pick \"<client>\" \"<project>\" <n|none>`.", "",
            "| # | Title | Author | Licence | bpm | Why it fits | File (in `music/options/`) |", "|---|---|---|---|---|---|---|"]
    (sdir(pdir) / "music" / "options.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(options)} preview(s) in {ws.rel(odir)}/ ; table: {ws.rel(sdir(pdir) / 'music' / 'options.md')}")


def cmd_music_pick(a):
    pdir = ws.project_dir(a.client, a.project)
    pick_file = sdir(pdir) / "music" / "pick.json"
    pick_file.parent.mkdir(exist_ok=True)
    if a.n.lower() == "none":
        ws.write_json(pick_file, {"pick": "none", "by": "the person", "date": ws.today()})
        print("music: none, as the person chose. The mix will be voice and effects.")
        return
    opts = (ws.read_json(sdir(pdir) / "music" / "options.json") or {}).get("options") or []
    o = next((o for o in opts if str(o["n"]) == a.n.lstrip("0")), None)
    if not o:
        ws.stop(f"no option '{a.n}'. Options: {', '.join(str(o['n']) for o in opts) or 'none yet (vp sound music previews)'}, or none.")
    t = next((t for t in tracks() if t["id"] == o["id"]), None)
    if not t:
        ws.stop(f"track '{o['id']}' is no longer on the shelf.")
    check_track(t)
    if a.start is not None and not 0 <= a.start < float(t.get("duration") or 0):
        ws.stop(f"the track is {float(t.get('duration') or 0):.1f} s long; --start must be inside it.")
    ws.write_json(pick_file, {"pick": o["id"], "n": o["n"], "title": t.get("title"), "start_s": a.start,
                              "by": "the person", "date": ws.today()})
    print(f"music: option {o['n']}, {t.get('title')} by {t.get('author')} ({t.get('licence')})"
          + (f", from {a.start:.1f} s" if a.start is not None else "") + f". Recorded in {ws.rel(pick_file)}.")


def picked_track(pdir, lv, total):
    """The person's pick as a mix input (or None for 'none'); writes its provenance entry with the trim used."""
    pick = ws.read_json(sdir(pdir) / "music" / "pick.json")
    if not pick:
        ws.stop("the person has not picked the music yet (or said none). Show the previews, then: vp sound music pick.")
    prov = prov_load(pdir)                                 # only the picked track stays among the project's sounds
    prov["entries"] = [e for e in prov["entries"] if not e.get("track")]
    ws.write_json(prov_path(pdir), prov)
    if pick["pick"] == "none":
        return None
    t = next((t for t in tracks() if t["id"] == pick["pick"]), None)
    if not t:
        ws.stop(f"the picked track '{pick['pick']}' is not on the shelf.")
    check_track(t)
    plan = music_plan(t, lv, total, pick.get("start_s"))
    entry = {"file": ws.rel(t["path"]), "sha256": t["sha256"], "origin": t.get("origin", "licensed"), "track": t["id"],
             "title": t.get("title"), "author": t.get("author"), "provider": t.get("provider"), "url": t.get("url"),
             "licence": t.get("licence"), "licence_url": t.get("licence_url"), "attribution": t.get("attribution"),
             "credit_required": t.get("credit_required"), "trim": plan, "picked_by": pick.get("by"), "recorded": ws.today()}
    if t.get("origin") == "earshot":
        entry.update({"earshot": t.get("earshot"), "argv": json.loads(t.get("argv") or "[]"), "seed": t.get("seed")})
    prov_put(pdir, entry)
    return {"track": t, "plan": plan}


# ---------- lint: no code here makes a sound ----------

def lint_files(pdir=None):
    roots = [(ws.ROOT / "_tools", True), (ws.RUNTIME / "remotion" / "src", True), (ws.RUNTIME / "remotion", False),
             (ws.TEMPLATES, True)]
    if pdir:
        roots.append((pdir / "remotion" / "src", True))
    for root, deep in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*") if deep else root.glob("*.mjs")):
            if f.is_file() and f.suffix.lower() in LINT_EXT and not LINT_SKIP & set(f.relative_to(root).parts[:-1]):
                yield f


def lint(pdir=None):
    """(hits, waived, files scanned): every line that looks like it makes, speaks or writes a sound."""
    hits, waived, n = [], [], 0
    me = Path(__file__).resolve()
    for f in lint_files(pdir):
        n += 1
        lang = LINT_EXT[f.suffix.lower()]
        skipping = False
        for ln, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if f.resolve() == me:                          # this file's own pattern table is not code that runs sound
                if "lint-patterns-begin" in line:
                    skipping = True
                if "lint-patterns-end" in line:
                    skipping = False
                    continue
                if skipping:
                    continue
            for rule, pat, where in GENERATORS:
                if where not in (ANY, lang) or not re.search(pat, line, re.I if where != PY else 0):
                    continue
                at = f"{ws.rel(f)}:{ln}"
                why = WAIVED_FILES.get((ws.rel(f), rule))
                if WAIVER in line:
                    why = line.split(WAIVER, 1)[1].strip(" :-") or "no reason given"
                (waived if why else hits).append((at, rule, why or line.strip()[:120]))
    return hits, waived, n


def run_lint(pdir=None, quiet=False):
    hits, waived, n = lint(pdir)
    if not quiet or hits:
        for at, rule, why in waived:
            print(f"  waived  {at}  {rule}: {why}")
        for at, rule, text in hits:
            print(f"  {at}  {rule}: {text}")
    if hits:
        print(f"sound lint: fail. {len(hits)} line(s) in {n} files look like code that makes a sound. Rule 2 "
              f"(_shared/rules.md): Earshot is the only source of sound. Remove them; a line that is not sound code "
              f"can carry the comment `{WAIVER} <reason>`.")
        return 1
    if not quiet:
        print(f"sound lint: pass ({n} files, {len(waived)} waived line(s))")
    return 0


def cmd_lint(a):
    return run_lint(ws.project_dir(a.client, a.project) if a.client and a.project else None)


# ---------- the mix ----------

def plan_signature(pdir):
    """What a mix depends on besides its files: every cue's frame, sound and level, and the music pick."""
    edit, _ = load_edit(pdir)
    rows, _ = cue_rows(edit, load_words(pdir))
    pick = ws.read_json(sdir(pdir) / "music" / "pick.json") or {}
    pick = [pick.get("pick"), pick.get("start_s")]
    text = json.dumps([[r["id"], r["frame"], r["cue"].get("sound"), r["cue"].get("gain_db"), r["cue"].get("align")] for r in rows] + [pick])
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def cmd_mix(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "10_scenes")
    if run_lint(pdir, quiet=True):
        ws.stop("the lint failed, so nothing was mixed.")
    lv = levels(pdir)
    edit, _ = load_edit(pdir)
    rows, fps = cue_rows(edit, load_words(pdir))
    out_dir = sdir(pdir)
    total = duration(pdir, edit)
    clip = register_voice(pdir)
    clip_len = ws.probe(clip)["duration"]
    if abs(clip_len - total) > 1.5 / fps:
        print(f"note: the clip is {clip_len:.3f} s and the picture {total:.3f} s; the mix follows the picture.")
    unfilled = [r["id"] for r in rows if not filled(r["cue"])]
    if unfilled:
        ws.stop(f"cues without a sound or a level: {', '.join(unfilled)}. Finish the audit first (vp sound audit --check).")
    takes = (ws.read_json(out_dir / "takes.json") or {"cues": {}})["cues"]
    placements = []
    for r in rows:
        t = takes.get(r["id"])
        if not t or t.get("sound") != r["cue"]["sound"]:
            ws.stop(f"{r['id']} has no take of {r['cue']['sound']}. Run: vp sound sfx.")
        align = align_of(r["cue"])
        start = r["t"] - t[f"{align}_s"]                    # the take's measured point lands on the cue's frame
        placements.append({"id": r["id"], "t": r["t"], "frame": r["frame"], "take": t, "align": align, "start": start,
                           "head": max(0.0, -start), "gain_db": float(r["cue"]["gain_db"]), "file": out_dir / t["file"]})
    music = picked_track(pdir, lv, total)
    inputs = prov_require(pdir, [clip] + [p["file"] for p in placements] + ([music["track"]["path"]] if music else []))
    strays = sorted(f.name for f in (out_dir / "takes").glob("*") if f.is_file() and f"takes/{f.name}" not in {t["file"] for t in takes.values()}) \
        if (out_dir / "takes").is_dir() else []

    vm, vg = voice_gain(pdir, lv)
    stems = out_dir / "stems"
    stems.mkdir(exist_ok=True)
    for old_stem in stems.glob("*.wav"):                   # a stem from an earlier mix never outlives it
        old_stem.unlink()
    cmd = [ws.tool("ffmpeg"), "-v", "error", "-y", "-i", ws.rel(clip)]
    n_split = 2 + (1 if music else 0)
    graph = [f"[0:a]{to_stereo(audio_info(clip)['channels'])},volume={vg:.2f}dB,apad,atrim=duration={total:.3f},"
             f"asplit={n_split}[voice][vstem]" + ("[key]" if music else "")]
    for i, p in enumerate(placements, 1):
        cmd += ["-i", ws.rel(p["file"])]
        head = f",atrim=start={p['head']:.4f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.003" if p["head"] > 0 else ""
        delay = int(round(max(0.0, p["start"]) * SR))
        graph.append(f"[{i}:a]{to_stereo(p['take']['channels'])}{head},volume={p['gain_db'] - p['take']['peak_db']:.2f}dB,"
                     f"adelay={delay}S:all=1[fx{i}]")
    if placements:
        labels = "".join(f"[fx{i}]" for i in range(1, len(placements) + 1))
        mixer = f"amix=inputs={len(placements)}:normalize=0:dropout_transition=0," if len(placements) > 1 else ""
        graph.append(f"{labels}{mixer}apad,atrim=duration={total:.3f},asplit=2[fx][fxstem]")
    if music:
        cmd += (["-stream_loop", "-1"] if music["plan"]["loop"] else []) + ["-i", ws.rel(music["track"]["path"])]
        graph.append(f"[{len(placements) + 1}:a]" + music_chain(music["track"], lv, music["plan"]["start_s"], total,
                                                               music["plan"]["gain_db"], "key", ",asplit=2[music][mstem]"))
    buses = "[voice]" + ("[fx]" if placements else "") + ("[music]" if music else "")
    n_bus = 1 + bool(placements) + bool(music)
    graph.append(f"{buses}" + (f"amix=inputs={n_bus}:normalize=0:dropout_transition=0," if n_bus > 1 else "") +
                 f"atrim=duration={total:.3f}[pre]")
    script = stems / "graph.txt"
    script.write_text(";\n".join(graph) + "\n", encoding="utf-8", newline="\n")
    wav = ["-c:a", "pcm_s24le", "-ar", str(SR), "-t", f"{total:.3f}"]
    flt = ["-c:a", "pcm_f32le", "-ar", str(SR), "-t", f"{total:.3f}"]   # stems are float: a peak over full scale is kept for the limiter
    cmd += ["-/filter_complex", ws.rel(script), "-map", "[vstem]", *flt, ws.rel(stems / "voice.wav")]
    if placements:
        cmd += ["-map", "[fxstem]", *flt, ws.rel(stems / "sfx.wav")]
    if music:
        cmd += ["-map", "[mstem]", *flt, ws.rel(stems / "music.wav")]
    cmd += ["-map", "[pre]", *flt, ws.rel(stems / "premix.wav")]
    ws.run(cmd, capture=True, cwd=ws.ROOT)

    # the master gain is measured, not guessed: lift the sum to the target, limit, measure again
    pre = loudness(stems / "premix.wav")
    gain, limit_db = lv["master_lufs"] - pre["lufs"], lv["true_peak_max"] - 1.3
    mix, final = out_dir / "mix.wav", None
    for _ in range(4):
        ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", stems / "premix.wav", "-af",
                f"volume={gain:.2f}dB,alimiter=limit={10 ** (limit_db / 20):.4f}:attack=5:release=50:level=false:latency=true",
                *wav, mix], capture=True)
        final = loudness(mix)
        miss, over = lv["master_lufs"] - final["lufs"], final["true_peak"] - lv["true_peak_max"]
        if abs(miss) <= 0.2 and over <= 0:
            break
        gain += miss if abs(miss) > 0.2 else 0
        limit_db -= over + 0.1 if over > 0 else 0

    # what was measured: each stem's loudness, and where every effect really landed
    stem_l = {"voice": loudness(stems / "voice.wav")["lufs"]}
    sync, worst = [], 0.0
    if placements:
        stem_l["sfx"] = loudness(stems / "sfx.wav")["lufs"]
        env = envelope(stems / "sfx.wav")
        for i, p in enumerate(placements):
            alone = all(q is p or q["start"] + q["take"]["dur_s"] < p["start"] or q["start"] > p["start"] + p["take"]["dur_s"]
                        for q in placements)
            got = measure_point(env, max(0.0, p["start"]), p["take"], p["align"]) if p["head"] == 0 else None
            err = None if got is None else (got - p["t"]) * 1000
            if err is not None and alone:
                worst = max(worst, abs(err))
            sync.append({"id": p["id"], "t": p["t"], "frame": p["frame"], "align": p["align"], "sound": p["take"]["sound"],
                         "gain_db": p["gain_db"], "measured_s": got, "error_ms": err, "alone": alone, "head_trim_s": p["head"]})
    if music:
        stem_l["music"] = loudness(stems / "music.wav")["lufs"]
    cues_file = out_dir / "cues.json"                       # the cue frames in the form Earshot's timeline reads
    ws.write_json(cues_file, {"fps": fps, "events": [{"f": p["frame"], "kind": p["take"]["sound"], "id": p["id"]} for p in placements]})
    report = {"date": ws.today(), "duration_s": total, "plan": plan_signature(pdir), "levels": {k: v for k, v in lv.items()}, "inputs": inputs,
              "voice": {"measured_lufs": vm, "gain_db": vg}, "music": music and {"track": music["track"]["id"], **music["plan"]},
              "premix_lufs": pre["lufs"], "master_gain_db": round(gain, 2), "limiter_db": round(limit_db, 2),
              "mix": {"file": "mix.wav", "sha256": sha256(mix), **final}, "stems_lufs": stem_l, "sync": sync,
              "worst_sync_ms": round(worst, 1), "graph": "stems/graph.txt"}
    ws.write_json(out_dir / "mix.json", report)
    ok_sync = worst <= lv["sync_tolerance_ms"]
    md = [f"# Mix report: {pdir.name}", "", f"Generated by `vp sound mix` on {ws.today()}. Levels: {lv['_from']}.", "",
          "| What | Measured | Target |", "|---|---|---|",
          f"| Mix, integrated loudness | {final['lufs']:.1f} LUFS | {lv['master_lufs']:.0f} LUFS |",
          f"| Mix, true peak | {final['true_peak']:.1f} dBTP | at most {lv['true_peak_max']:.0f} dBTP |",
          f"| Mix, loudness range | {num(final['lra'], ' LU')} | |",
          f"| Voice stem | {stem_l['voice']:.1f} LUFS | {lv['voice_lufs']:.0f} LUFS (clip was {vm:.1f}, moved {vg:+.1f} dB) |"]
    if "sfx" in stem_l:
        md.append(f"| Effects stem | {num(stem_l['sfx'], ' LUFS')} | well under the voice |")
    if music:
        md.append(f"| Music stem, after ducking | {stem_l['music']:.1f} LUFS | set to {lv['music_lufs']:.0f} LUFS, then ducked |")
    md += [f"| Master gain | {gain:+.1f} dB, limiter at {limit_db:.1f} dBFS | |", f"| Length | {total:.3f} s, {SR} Hz | the picture |", ""]
    if sync:
        md += ["## Where each effect landed", "", "Measured in `stems/sfx.wav`. An effect that overlaps another cannot be "
               "measured alone and is marked.", "", "| Cue | Frame time | Sound | dB | Lands | Measured | Off by |", "|---|---|---|---|---|---|---|"]
        for s in sync:
            got = "-" if s["measured_s"] is None else f"{s['measured_s']:.3f} s"
            err = ("head trimmed" if s["head_trim_s"] else "-") if s["error_ms"] is None else f"{s['error_ms']:+.1f} ms" + ("" if s["alone"] else " (overlaps)")
            md.append(f"| {s['id']} | {s['t']:.3f} s (f{s['frame']}) | `{s['sound']}` | {s['gain_db']:g} | {s['align']} | {got} | {err} |")
        md += ["", f"Worst, effects measured alone: {worst:.1f} ms (one frame is {1000 / fps:.1f} ms): {'pass' if ok_sync else 'CHECK'}."]
    if strays:
        md += ["", "Files in `takes/` that no cue uses (not mixed): " + ", ".join(f"`{s}`" for s in strays) + "."]
    (out_dir / "mix.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"{ws.rel(mix)}: {total:.3f} s, {SR} Hz, {final['lufs']:.1f} LUFS, true peak {final['true_peak']:.1f} dBTP "
          f"(master gain {gain:+.1f} dB).")
    print("stems: " + ", ".join(f"{k} {v:.1f} LUFS" if v is not None else f"{k} too sparse to measure" for k, v in stem_l.items()))
    if sync:
        print(f"{len(sync)} effect(s) placed; worst measured offset {worst:.1f} ms ({'within' if ok_sync else 'MORE THAN'} one frame). Table: {ws.rel(out_dir / 'mix.md')}")
    if strays:
        print(f"note: {len(strays)} file(s) in takes/ are not used by any cue and were not mixed: {', '.join(strays)}")
    if music is None:
        print("music: none (the person's choice).")
    return 0 if ok_sync else 1


# ---------- the master ----------

def cmd_master(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "10_scenes")
    if run_lint(pdir, quiet=True):
        ws.stop("the lint failed, so nothing was mastered.")
    out_dir = sdir(pdir)
    lv = levels(pdir)
    fmt = project_format(pdir)
    picture, mix, rep = out_dir / "picture.mp4", out_dir / "mix.wav", ws.read_json(out_dir / "mix.json")
    if not picture.is_file():
        ws.stop(f"{ws.rel(picture)} is missing. Run: python _tools/vp.py render picture \"<client>\" \"<project>\"")
    if not mix.is_file() or not rep:
        ws.stop("there is no mix yet. Run: vp sound mix.")
    if sha256(mix) != rep["mix"]["sha256"]:
        ws.stop(f"{ws.rel(mix)} is not the file `vp sound mix` wrote (its hash changed). Mix again.")
    if rep.get("plan") != plan_signature(pdir):
        ws.stop("the cues or the music pick changed after the mix. Mix again.")
    for i in rep["inputs"]:                                 # the mix is still the mix of these files
        f = ws.ROOT / i["file"]
        if not f.is_file() or sha256(f) != i["sha256"]:
            ws.stop(f"{i['file']} changed after the mix. Mix again.")
    if ws.probe(picture)["audio"]:
        ws.stop(f"{ws.rel(picture)} carries audio; the picture must be muted (vp render picture).")
    master = out_dir / "master.mp4"
    ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", picture, "-i", mix, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", master], capture=True)

    r = ws.run([ws.tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", master], capture=True)
    d = json.loads(r.stdout)
    vs = [s for s in d["streams"] if s["codec_type"] == "video"]
    aud = [s for s in d["streams"] if s["codec_type"] == "audio"]
    p = ws.probe(master)
    loud = loudness(master)
    checks = [
        ("One video and one audio stream", f"{len(vs)} video, {len(aud)} audio", len(vs) == 1 and len(aud) == 1),
        (f"Size {fmt['width']}x{fmt['height']} ({fmt['name']})", f"{p.get('width')}x{p.get('height')}", (p.get("width"), p.get("height")) == (fmt["width"], fmt["height"])),
        (f"Frame rate {fmt['fps']:g}", f"{p.get('fps')}", abs(p.get("fps", 0) - fmt["fps"]) < 0.01),
        (f"Length at most {fmt['max_seconds']:g} s", f"{p['duration']:.3f} s", not fmt["max_seconds"] or p["duration"] <= fmt["max_seconds"] + 0.05),
        ("Picture and sound the same length", f"video {float(vs[0].get('duration') or 0):.3f} s, audio {float(aud[0].get('duration') or 0):.3f} s",
         abs(float(vs[0].get("duration") or 0) - float(aud[0].get("duration") or 0)) <= 0.05),
        ("Audio AAC, 48 kHz", f"{aud[0].get('codec_name')}, {aud[0].get('sample_rate')} Hz, {int(aud[0].get('bit_rate') or 0) // 1000} kb/s",
         aud[0].get("codec_name") == "aac" and aud[0].get("sample_rate") == str(SR)),
        (f"Integrated loudness {lv['master_lufs']:.0f} LUFS, within 1", f"{loud['lufs']:.1f} LUFS", abs(loud["lufs"] - lv["master_lufs"]) <= 1.0),
        (f"True peak at most {lv['true_peak_max']:.0f} dBTP", f"{loud['true_peak']:.1f} dBTP", loud["true_peak"] <= lv["true_peak_max"] + 0.05),
        (f"Effects on their frames, within {lv['sync_tolerance_ms']:.0f} ms", f"worst {rep['worst_sync_ms']} ms over {len(rep['sync'])} effect(s)",
         rep["worst_sync_ms"] <= lv["sync_tolerance_ms"]),
        ("Voice is the loudest stem", ", ".join(f"{k} {v:.1f}" if v is not None else f"{k} too sparse" for k, v in rep["stems_lufs"].items()) + " LUFS",
         all(v is None or v < rep["stems_lufs"]["voice"] - 6 for k, v in rep["stems_lufs"].items() if k != "voice")),
        ("Every mixed file has a provenance entry", f"{len(rep['inputs'])} file(s): " + ", ".join(sorted({i['origin'] for i in rep['inputs']})), True),
    ]
    fails = [c for c in checks if not c[2]]
    qa = [f"# QA: {pdir.name}", "", f"Generated by `vp sound master` on {ws.today()}. Measured on `master.mp4` with ffprobe and "
          f"ffmpeg's ebur128 (the sound as a player decodes it).", "", f"Result: **{'pass' if not fails else 'fail'}**"
          f"{'' if not fails else ' (' + '; '.join(c[0] for c in fails) + ')'}. These are measurements. Whether it sounds "
          f"right is the person's call when they watch the master.", "", "| Check | Measured | |", "|---|---|---|"]
    qa += [f"| {c[0]} | {c[1]} | {'pass' if c[2] else '**FAIL**'} |" for c in checks]
    qa += ["", f"Loudness range {num(loud['lra'], ' LU')}. Mix before the AAC encode: {rep['mix']['lufs']:.1f} LUFS, "
           f"{rep['mix']['true_peak']:.1f} dBTP. Levels: {lv['_from']}.", "", "## Earshot's listening tools", ""]
    qa += earshot_listen(out_dir, master, mix)
    (out_dir / "qa.md").write_text("\n".join(qa) + "\n", encoding="utf-8", newline="\n")
    write_credits(pdir, rep)
    print(f"{ws.rel(master)}: {p.get('width')}x{p.get('height')}, {p.get('fps')} fps, {p['duration']:.3f} s, "
          f"{loud['lufs']:.1f} LUFS, true peak {loud['true_peak']:.1f} dBTP.")
    print(f"qa: {'pass' if not fails else 'FAIL: ' + '; '.join(c[0] + ' (' + c[1] + ')' for c in fails)}  ->  {ws.rel(out_dir / 'qa.md')}, CREDITS.md")
    return 1 if fails else 0


def earshot_listen(out_dir, master, mix):
    """Earshot's own measurements and listening notes, when its extras are installed. Never stops the master."""
    ex = extras()
    lines = []
    if not ex.get("measure") and not ex.get("listen"):
        return ["Not installed on this PC (`earshot doctor` shows the listen and measure extras off), so nothing here was "
                "listened to by a tool. Loudness above is from ffmpeg; the person's ears are the judge. "
                "To add them: `_shared/sound.md`, The Earshot install."]
    jobs = []
    if ex.get("measure") or ex.get("listen"):
        jobs.append(("measure", ["measure", mix, "--light", "--json"]))
    if ex.get("listen"):
        jobs.append(("timeline", ["timeline", master, "--cues", out_dir / "cues.json", "--detail", "low", "--json"]))
        jobs.append(("critique", ["critique", mix, "--video", master, "--json"]))
    for name, args in jobs:
        try:
            r = subprocess.run([earshot_exe(), *[str(x) for x in args]], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=1800)
            out = (r.stdout or "").strip()
            (out_dir / f"earshot_{name}.json").write_text(out[out.find("{"):] if "{" in out else out, encoding="utf-8", newline="\n")
            summary = json.loads(out[out.find("{"):]).get("summary") if r.returncode == 0 and "{" in out else None
            lines += [f"**earshot {name}** (full answer: `earshot_{name}.json`)", "",
                      str(summary) if summary else f"did not run: {((r.stderr or out).strip().splitlines() or ['no output'])[-1]}", ""]
        except Exception as e:                              # a listening tool never blocks the master
            lines += [f"**earshot {name}** did not run: {e}", ""]
    return lines


def write_credits(pdir, rep):
    prov = {e["file"]: e for e in prov_load(pdir)["entries"]}
    used = [prov[i["file"]] for i in rep["inputs"] if i["file"] in prov]
    music = [e for e in used if e.get("track")]
    fx = [e for e in used if e["origin"] == "earshot" and not e.get("track")]
    lines = [f"# Credits: {pdir.name}", "", "Generated by `vp sound master` from `provenance.json`. Paste the music credit into "
             "the video's description when the licence asks for credit.", "", "## Music", ""]
    if not music:
        lines.append("No music in this video.")
    for e in music:
        lines += [f"- {e.get('attribution') or e.get('title')}",
                  f"  - Licence: {e.get('licence')}" + (f" ({e['licence_url']})" if e.get("licence_url") else ""),
                  f"  - Source: {e.get('url')}  ·  credit {'required' if e.get('credit_required') == 'yes' else 'not required'}",
                  f"  - Used: from {e['trim']['start_s']:.1f} s for {e['trim']['length_s']:.1f} s"
                  f"{', looped' if e['trim']['loop'] else ''}; trimmed, levelled and lowered under the voice."]
    lines += ["", "## Sound effects", ""]
    if fx:
        sounds = sorted({e["sound"] for e in fx})
        lines.append(f"{len(fx)} effect(s) rendered with Earshot {fx[0].get('earshot')} (https://github.com/Leonxlnx/earshot, MIT): "
                     + ", ".join(f"`{s}`" for s in sounds) + ". No recording was used; no credit is required.")
    else:
        lines.append("No sound effects in this video.")
    lines += ["", "## Voice", "", "The client's own recording (`05_prep/clip.mp4`)."]
    (sdir(pdir) / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# ---------- verify ----------

def cmd_verify(a):
    pdir = ws.project_dir(a.client, a.project)
    takes = (ws.read_json(sdir(pdir) / "takes.json") or {"cues": {}})["cues"]
    prov = {e["file"]: e for e in prov_load(pdir)["entries"]}
    ids = [a.cue] if a.cue else sorted(takes) if a.all else sorted(takes)[:1]
    if not ids or any(i not in takes for i in ids):
        ws.stop(f"no take for {a.cue or 'any cue'}. Takes: {', '.join(sorted(takes)) or 'none (vp sound sfx)'}.")
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for cid in ids:
            f = sdir(pdir) / takes[cid]["file"]
            e = prov.get(ws.rel(f))
            if not e or not e.get("argv"):
                print(f"{cid}: {ws.rel(f)} has no recorded command: FAIL")
                bad += 1
                continue
            again = Path(tmp) / f.name
            argv = [earshot_exe()] + [str(again) if i > 0 and e["argv"][i - 1] == "-o" else x for i, x in enumerate(e["argv"])][1:]
            r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
            now = sha256(f) if f.is_file() else None
            if r.returncode or not again.is_file():
                print(f"{cid}: Earshot could not render it again: {((r.stderr or r.stdout).strip().splitlines() or ['?'])[-1]}: FAIL")
                bad += 1
            elif now != e["sha256"]:
                print(f"{cid}: {ws.rel(f)} is not the file that was recorded (hash {str(now)[:12]} vs {e['sha256'][:12]}): FAIL")
                bad += 1
            elif sha256(again) == e["sha256"]:
                print(f"{cid}: {e['sound']} seed {e.get('seed')} rendered again from its recorded command: identical (sha256 {e['sha256'][:12]}...)")
            else:
                same_ver = e.get("earshot") == earshot_version() and e.get("bank") == bank()[1]
                m = json.loads(r.stdout[r.stdout.find("{"):]) if "{" in r.stdout else {}
                m = m.get("meta") or (m.get("takes") or [{}])[0]
                close = abs(float(m.get("dur_s") or 0) - e["dur_s"]) < 0.001 and abs(float(m.get("peak_s") or 0) - e["peak_s"]) <= 0.005
                print(f"{cid}: rendered again but not bit-identical. Recorded with Earshot {e.get('earshot')} bank {e.get('bank')}; "
                      f"now {earshot_version()} bank {bank()[1]}. " +
                      ("Earshot or its bank changed since: the take on disk is still the recorded one." if not same_ver else
                       "Same version: Earshot only promises bit-exact renders on one machine and one set of numeric libraries. ") +
                      f"Length and peak time {'match' if close else 'DIFFER'} (Earshot's own tolerance: length exact, peak within 5 ms): "
                      f"{'ok' if close else 'FAIL'}")
                bad += 0 if close else 1
    return 1 if bad else 0


# ---------- command line ----------

def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp sound", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def project(name):
        p = sub.add_parser(name)
        p.add_argument("client")
        p.add_argument("project")
        return p

    p = sub.add_parser("find")
    p.add_argument("words", nargs="+")
    p.add_argument("--n", type=int, default=20)
    p = sub.add_parser("kit")
    p.add_argument("preset", nargs="?", default="launch", choices=["calm", "crisp", "minimal", "launch"])
    p = project("preview")
    p.add_argument("ids", nargs="+", help="Earshot bank ids, or make:<catalogue id>")
    project("audit").add_argument("--check", action="store_true")
    p = project("set")
    p.add_argument("cue")
    p.add_argument("sound")
    p.add_argument("gain_db", type=float)
    p.add_argument("--dur", type=float)
    p.add_argument("--apex", type=float)
    p.add_argument("--pitch")
    p.add_argument("--align", choices=["onset", "peak", "end"])
    p.add_argument("--seed", type=int)
    p = project("sfx")
    p.add_argument("--cue")
    p.add_argument("--seed", type=int)
    p.add_argument("--all", action="store_true")
    p.add_argument("--force", action="store_true")
    project("mix")
    project("master")
    p = sub.add_parser("lint")
    p.add_argument("client", nargs="?")
    p.add_argument("project", nargs="?")
    p = project("verify")
    p.add_argument("--cue")
    p.add_argument("--all", action="store_true")
    m = sub.add_parser("music").add_subparsers(dest="mcmd", required=True)
    m.add_parser("list")
    p = m.add_parser("add")
    p.add_argument("file")
    for flag in ("--title", "--author", "--licence", "--url"):
        p.add_argument(flag, required=flag in ("--title", "--author"), default="")
    for flag in ("--licence-url", "--provider", "--attribution", "--seen", "--confirmed-by", "--mood", "--notes", "--id"):
        p.add_argument(flag, default="")
    p.add_argument("--bpm", type=float)
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--loop", action="store_true")
    p = m.add_parser("loop")
    p.add_argument("sound")
    p = m.add_parser("previews")
    p.add_argument("client")
    p.add_argument("project")
    p.add_argument("--track", nargs=2, action="append", metavar=("ID", "WHY"))
    p.add_argument("--loops", action="store_true")
    p = m.add_parser("pick")
    p.add_argument("client")
    p.add_argument("project")
    p.add_argument("n")
    p.add_argument("--start", type=float)
    a = ap.parse_args(argv)
    if a.cmd == "music":
        return {"list": cmd_music_list, "add": cmd_music_add, "loop": cmd_music_loop, "previews": cmd_music_previews,
                "pick": cmd_music_pick}[a.mcmd](a)
    return {"find": cmd_find, "kit": cmd_kit, "preview": cmd_preview, "audit": cmd_audit, "set": cmd_set, "sfx": cmd_sfx, "mix": cmd_mix,
            "master": cmd_master, "lint": cmd_lint, "verify": cmd_verify}[a.cmd](a)
