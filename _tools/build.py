"""Stages 08 to 10: the project's Remotion entry, the timeline check, captions, storyboard, scenes and renders.

    vp build init      "<client>" "<project>"                    stamp remotion/, link the clip, copy words.json, start edit.json
    vp build words     "<client>" "<project>"                    every word with its index and time, a phrase per line
    vp build check     "<client>" "<project>" [--no-types]       validate edit.json, the scenes and the asset log
    vp captions split  "<client>" "<project>" [--beat B02 ...] [--max-words 4] [--max-chars 22] [--redo]
    vp captions sheet  "<client>" "<project>" [--pages C01 C07 ... | --pages all] [--seconds 8]
    vp storyboard build "<client>" "<project>" [--beat B03 ...] [--guides]
    vp scene           "<client>" "<project>" <beat>
    vp render draft    "<client>" "<project>"
    vp render picture  "<client>" "<project>" [--with-placeholders]
    vp studio          "<client>" "<project>" [--port 3000]

Every picture is drawn by the Remotion engine in _runtime/remotion/ through its one entry, run.mjs, which is
handed a job file (never a quoted command line). ffmpeg only muxes the clip's own voice under a preview.

init     needs 07_plan passed. Makes clients/<Client>/<project>/remotion/ from _templates/remotion/:
         public/aroll.mp4 (a hard link to 05_prep/clip.mp4, or a copy on another drive), src/words.json and a
         starter src/edit.json (format values; the look the person picked and their plan per beat, read from
         07_plan/answers.json and page.json when they are there). Run again later, it only refreshes the clip
         link and words.json.
check    edit.json against _shared/edit-json.md: beats cover every word in order, captions sit inside their beat,
         key beats have keyWord and scene, scene files exist, colours and fonts come from the look, every asset
         and font is in public/ with a row in 08_captions/assets.md or is listed there as "needs from you".
split    first-pass caption pages for beats that have none (breaks at sentence ends, pauses, the limits).
sheet    -> 08_captions/caption-sheet.png and captions-preview.mp4 (half size, with the voice)
build    needs 07 passed. -> 09_storyboard/storyboard/NN-<beat>.png (full size), storyboard.png, storyboard.md
         --guides also writes 09_storyboard/guides/NN-<beat>.jpg: the same frames with the safe zones drawn, for
         the agent's own look before the sheet is sent.
scene    needs 08 passed. -> 10_scenes/review/<beat>.png, <beat>_pair.jpg, <beat>.mp4 (half size, with the voice)
draft    needs 08 passed. -> 10_scenes/draft_vNN.mp4 (half size, timecode and beat id burned in, with the voice)
picture  needs 09 passed. -> 11_sound/picture.mp4 (full size, crf 16, yuv420p bt709, no audio). Refuses while a
         placeholder is still on screen, unless --with-placeholders (a picture to time sound against, not a master).
studio   Remotion Studio on this project, to look at a scene while writing it.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import ws

ENGINE = ws.RUNTIME / "remotion"
CACHE = ws.RUNTIME / ".cache"
KINDS = ("aroll", "overlay", "cutaway")
PALETTE = ("special", "shapes", "text", "ground")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
NEEDS = "needs from you"


# ---------- the project's files ----------

def rdir(pdir):
    return pdir / "remotion"


def project_format(pdir):
    """The format's numbers, from the project record and _shared/formats/<format>.md."""
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    name = fm.get("format")
    if not name:
        ws.stop(f"{pdir.name} has no format yet (stages/03_route/CONTEXT.md).")
    path = ws.SHARED / "formats" / f"{name}.md"
    if not path.is_file():
        ws.stop(f"no format file _shared/formats/{name}.md.")
    f, _ = ws.read_fm(path)
    try:
        return {"name": name, "width": int(f["width"]), "height": int(f["height"]), "fps": int(f["fps"]),
                "max_seconds": int(f["max_seconds"]),
                "safe": {k: int(f[f"safe_{k}"]) for k in ("top", "bottom", "left", "right")}}
    except (KeyError, ValueError) as e:
        ws.stop(f"_shared/formats/{name}.md is missing a number ({e}).")


def sync(pdir, quiet=False):
    """Keep remotion/public/aroll.mp4 and remotion/src/words.json the same as 05_prep's. Returns the clip's probe."""
    clip, words = pdir / "05_prep" / "clip.mp4", pdir / "05_prep" / "words.json"
    for f in (clip, words):
        if not f.is_file():
            ws.stop(f"no {ws.rel(f)}. Stage 05 makes it (stages/05_prep/CONTEXT.md).")
    r = rdir(pdir)
    aroll = r / "public" / "aroll.mp4"
    aroll.parent.mkdir(parents=True, exist_ok=True)
    same = aroll.is_file() and (os.path.samefile(aroll, clip) or
                                (aroll.stat().st_size == clip.stat().st_size and int(aroll.stat().st_mtime) == int(clip.stat().st_mtime)))
    if not same:
        aroll.unlink(missing_ok=True)
        try:
            os.link(clip, aroll)
            how = "hard link"
        except OSError:  # another drive, or a file system without hard links
            shutil.copy2(clip, aroll)
            how = "copy"
        if not quiet:
            print(f"clip: {ws.rel(aroll)} ({how} of 05_prep/clip.mp4)")
    dest = r / "src" / "words.json"
    if not dest.is_file() or dest.read_bytes() != words.read_bytes():
        again = dest.is_file()
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(words, dest)
        if not quiet or again:
            print(f"words: {ws.rel(dest)} " + ("copied again: 05_prep/words.json changed, so every timing follows it" if again else "copied from 05_prep/words.json"))
    return ws.probe(clip)


def load(pdir):
    """edit.json and the words, or a plain stop."""
    r = rdir(pdir)
    if not (r / "src" / "index.ts").is_file():
        ws.stop(f"{pdir.name} has no remotion/ folder yet. Run: python _tools/vp.py build init \"{pdir.parent.name}\" \"{pdir.name}\"")
    ep = r / "src" / "edit.json"
    try:
        edit = ws.read_json(ep)
    except json.JSONDecodeError as e:
        ws.stop(f"{ws.rel(ep)} is not valid JSON: {e}")
    if not isinstance(edit, dict):
        ws.stop(f"no {ws.rel(ep)}. `vp build init` writes its start.")
    words = (ws.read_json(r / "src" / "words.json") or {}).get("words") or []
    if not words:
        ws.stop(f"{ws.rel(r / 'src' / 'words.json')} has no words.")
    return edit, words


# ---------- time: the same rules as _runtime/remotion/src/lib/time.ts ----------

class Timeline:
    def __init__(self, edit, words):
        self.fps, self.total, self.words, self.beats = edit["fps"], edit["durationInFrames"], words, edit["beats"]

    def fr(self, t):
        return int(math.floor(t * self.fps + 0.5))  # JavaScript's Math.round

    def word(self, i):
        return self.words[max(0, min(len(self.words) - 1, i))]

    def word_frame(self, i):
        return max(0, min(self.total - 1, self.fr(self.word(i)["t0"])))

    def word_end(self, i):
        return max(0, min(self.total, self.fr(self.word(i)["t1"])))

    def beat_range(self, b):
        i = self.beats.index(b)
        a = 0 if i == 0 else self.word_frame(b["w0"])
        z = self.total if i == len(self.beats) - 1 else self.word_frame(self.beats[i + 1]["w0"])
        return a, z

    def key_frame(self, b):
        a, z = self.beat_range(b)
        kw = b.get("keyWord")
        if kw is None:
            kw = int(math.floor((b["w0"] + b["w1"]) / 2 + 0.5))
        at = self.fr(self.word(kw)["t1"] + (b.get("keyOffset") or 0)) - 1
        return max(a, min(max(a, z - 1), at))

    def line(self, b, limit=0):
        text = " ".join(w["w"] for w in self.words[b["w0"]:b["w1"] + 1])
        return text if not limit or len(text) <= limit else text[:limit - 1].rstrip() + "…"


def sec(frame, fps):
    return ws.clock(frame / fps)


# ---------- the asset log (08_captions/assets.md) ----------

def read_assets(pdir):
    """Rows of 08_captions/assets.md as {file: {"kind", "what", "source", "licence", "needs"}}; file is under remotion/public/."""
    path = pdir / "08_captions" / "assets.md"
    rows, cols = {}, None
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip().startswith("|"):
            cols = None if not line.strip() else cols
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "file" in low and any(c in ("licence", "license") for c in low):
            cols = low
            continue
        if cols is None or all(set(c) <= set("-: ") for c in cells) or len(cells) < len(cols):
            continue
        row = dict(zip(cols, cells))
        f = row.get("file", "").strip("` ").replace("\\", "/")
        f = re.sub(r"^(remotion/)?public/", "", f)
        if not f or f == "-":
            f = f"(no file) {row.get('what', '')}"
        lic = row.get("licence", row.get("license", ""))
        rows[f] = {"kind": row.get("kind", ""), "what": row.get("what", ""), "source": row.get("source", row.get("source url", "")),
                   "licence": lic, "needs": NEEDS in (row.get("source", "") + " " + lic + " " + row.get("source url", "")).lower()}
    return rows


# ---------- the check ----------

def strip_comments(code):
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    return re.sub(r"(?m)(^|[^:\"'`])//.*$", r"\1", code)


def validate(pdir, edit, words, fmt, clip=None, need="none", only_scene=None, final=False):
    """Everything wrong with edit.json and what hangs on it. Returns (errors, notes).

    need: which scene files must exist: "none" (stage 08), "key" (from the storyboard on), "all" (drafts, the picture).
    final: the picture for the master: anything still waiting on the person is an error, not a note.
    """
    err, note = [], []
    r = rdir(pdir)
    public = r / "public"
    n = len(words)

    # format values
    for k in ("fps", "width", "height"):
        if edit.get(k) != fmt[k]:
            err.append(f"{k} is {edit.get(k)!r}; the format {fmt['name']} says {fmt[k]}.")
    total = edit.get("durationInFrames")
    if not isinstance(total, int) or total < 1:
        err.append("durationInFrames must be a whole number of frames.")
        return err, note
    if not err:
        spoken = int(math.floor(words[-1]["t1"] * fmt["fps"] + 0.5))
        if fmt["max_seconds"] and total > fmt["max_seconds"] * fmt["fps"]:   # 0 = no limit (16:9 long-form)
            err.append(f"durationInFrames {total} is longer than the format's {fmt['max_seconds']} s.")
        if total < spoken:
            err.append(f"durationInFrames {total} ends before the last word does (frame {spoken}).")
        if clip and clip.get("frames") and total != clip["frames"]:
            note.append(f"durationInFrames is {total}; the clip has {clip['frames']} frames" +
                        (" (its last frame is held to the end)." if total > clip["frames"] else " (the video ends before the clip does)."))
    aroll = edit.get("aroll")
    if not aroll or not (public / str(aroll)).is_file():
        err.append(f"aroll {aroll!r} is not in remotion/public/.")

    assets = read_assets(pdir)

    # the look
    look = edit.get("look") if isinstance(edit.get("look"), dict) else {}
    pal = look.get("palette") if isinstance(look.get("palette"), dict) else {}
    for k in PALETTE:
        if not HEX.match(str(pal.get(k, ""))):
            err.append(f"look.palette.{k} is {pal.get(k, '')!r}: copy the person's choice from 07_plan/plan.md as a hex value.")
    for k, v in pal.items():
        if k not in PALETTE and not HEX.match(str(v)):
            err.append(f"look.palette.{k} is {v!r}, not a hex colour.")
    fonts = look.get("fonts") if isinstance(look.get("fonts"), dict) else {}
    for k in ("regular", "special"):
        f = fonts.get(k) if isinstance(fonts.get(k), dict) else {}
        if not f.get("family"):
            err.append(f"look.fonts.{k}.family is empty: copy the person's choice from 07_plan/plan.md.")
            continue
        file = f.get("file")
        if not file:
            err.append(f"look.fonts.{k} ({f['family']}) has no file: put the font in remotion/public/fonts/ and name it here "
                       "(stages/08_captions/references/assets.md).")
        elif not (public / file).is_file():
            if assets.get(file, {}).get("needs"):
                (err if final else note).append(f"look.fonts.{k}: {file} is listed as \"{NEEDS}\"; text is set in a fallback font until it arrives.")
            else:
                err.append(f"look.fonts.{k}.file {file} is not in remotion/public/ and not listed as \"{NEEDS}\" in 08_captions/assets.md.")

    # beats
    beats = edit.get("beats")
    if not isinstance(beats, list) or not beats:
        err.append("edit.json has no beats yet: write them from 07_plan/plan.md, one per beat of the plan, covering every word.")
        return err, note
    ids, expect, bad_shape = set(), 0, False
    for i, b in enumerate(beats):
        bid = b.get("id") if isinstance(b, dict) else None
        if not isinstance(bid, str) or not re.match(r"^B\d{2,}$", bid):
            err.append(f"beat {i + 1}: id {bid!r} must look like B01.")
            bad_shape = True
            continue
        if bid in ids:
            err.append(f"{bid}: the id is used twice.")
        ids.add(bid)
        w0, w1 = b.get("w0"), b.get("w1")
        if not isinstance(w0, int) or not isinstance(w1, int) or isinstance(w0, bool) or isinstance(w1, bool):
            err.append(f"{bid}: w0 and w1 must be word indices (whole numbers).")
            bad_shape = True
            continue
        if w0 > w1 or w1 >= n:
            err.append(f"{bid}: words {w0}-{w1} are not a range inside the {n} words (0-{n - 1}).")
            bad_shape = True
        if w0 != expect:
            err.append(f"{bid}: starts at word {w0}, but the word after the last beat is {expect}" +
                       (" (a gap: every word belongs to a beat)." if w0 > expect else " (an overlap, or beats out of order)."))
        expect = w1 + 1
        if b.get("kind") not in KINDS:
            err.append(f"{bid}: kind {b.get('kind')!r} must be one of {', '.join(KINDS)}.")
        if b.get("key"):
            kw = b.get("keyWord")
            if not isinstance(kw, int) or not (w0 <= kw <= w1):
                err.append(f"{bid}: a key beat needs keyWord, a word index inside {w0}-{w1} (where its design is settled).")
            if not b.get("scene"):
                err.append(f"{bid}: a key beat needs a scene (the component's file name in remotion/src/scenes/).")
            if not str(b.get("plan") or "").strip():
                note.append(f"{bid}: a key beat with no plan text. Copy the person's words for it from 07_plan/plan.md.")
        if b.get("keyOffset") is not None and not isinstance(b.get("keyOffset"), (int, float)):
            err.append(f"{bid}: keyOffset must be seconds (a number).")
        scene = b.get("scene")
        if scene:
            if not re.match(r"^[A-Za-z][A-Za-z0-9_]*$", str(scene)):
                err.append(f"{bid}: scene {scene!r} must be a file name without .tsx: letters, digits and _ only.")
            elif not (r / "src" / "scenes" / f"{scene}.tsx").is_file():
                must = need == "all" or (need == "key" and b.get("key")) or scene == only_scene
                (err if must else note).append(f"{bid}: remotion/src/scenes/{scene}.tsx is not written yet.")
    if not bad_shape and expect != n:
        err.append(f"the beats stop at word {expect - 1}; the last word is {n - 1}. Every word belongs to a beat.")
    if bad_shape:
        return err, note
    by_id = {b["id"]: b for b in beats}

    # the preset's Inspiration Guide entries
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    guide = ws.PRESETS / fm.get("preset", "") / "Inspiration Guide" if fm.get("preset") else None
    for b in beats:
        if b.get("entry"):
            if guide is None or not guide.is_dir():
                note.append(f"{b['id']}: entry {b['entry']} not checked (the project's preset has no Inspiration Guide on disk).")
                break
            if not any(p.is_dir() and p.name.startswith(str(b["entry"])) for p in guide.glob("*/*")):
                err.append(f"{b['id']}: entry {b['entry']} is not in presets/{fm['preset']}/Inspiration Guide/.")

    # captions
    cids, last_w1 = set(), -1
    for i, c in enumerate(edit.get("captions") or []):
        cid = c.get("id", f"caption {i + 1}")
        if cid in cids:
            err.append(f"{cid}: the id is used twice.")
        cids.add(cid)
        b = by_id.get(c.get("beat"))
        w0, w1 = c.get("w0"), c.get("w1")
        if b is None:
            err.append(f"{cid}: beat {c.get('beat')!r} is not a beat.")
            continue
        if not isinstance(w0, int) or not isinstance(w1, int) or w0 > w1:
            err.append(f"{cid}: w0 and w1 must be word indices, w0 first.")
            continue
        if w0 < b["w0"] or w1 > b["w1"]:
            err.append(f"{cid}: words {w0}-{w1} leave its beat {b['id']} ({b['w0']}-{b['w1']}). A caption page stays inside one beat.")
        if w0 <= last_w1:
            err.append(f"{cid}: starts at word {w0}, at or before the end of the page before it ({last_w1}). Pages go in order, without overlap.")
        last_w1 = max(last_w1, w1)
        for s in c.get("special") or []:
            if not isinstance(s, int) or not (w0 <= s <= w1):
                err.append(f"{cid}: special word {s!r} is not one of its words ({w0}-{w1}).")
    if not edit.get("captions"):
        note.append("no caption pages yet (`vp captions split` makes a first pass).")

    # cues
    qids = set()
    for i, q in enumerate(edit.get("cues") or []):
        qid = q.get("id", f"cue {i + 1}")
        if qid in qids:
            err.append(f"{qid}: the id is used twice.")
        qids.add(qid)
        b = by_id.get(q.get("beat"))
        if b is None:
            err.append(f"{qid}: beat {q.get('beat')!r} is not a beat.")
        if not isinstance(q.get("word"), int) or not (0 <= q["word"] < n):
            err.append(f"{qid}: word {q.get('word')!r} is not a word index (0-{n - 1}).")
        elif b is not None and not (b["w0"] <= q["word"] <= b["w1"]):
            note.append(f"{qid}: word {q['word']} is outside its beat {b['id']} ({b['w0']}-{b['w1']}).")
        if not isinstance(q.get("offset", 0), (int, float)):
            err.append(f"{qid}: offset must be seconds (a number).")
        if not str(q.get("event") or "").strip():
            err.append(f"{qid}: needs an event: what happens on screen at that moment.")

    # scenes: the look is the only source of colour and type; assets exist or are asked for
    scenes_dir = r / "src" / "scenes"
    used = {b.get("scene") for b in beats if b.get("scene")}
    refs = set()
    for f in sorted(scenes_dir.glob("*.tsx")):
        name = f.stem
        code = strip_comments(f.read_text(encoding="utf-8"))
        if name not in used:
            note.append(f"scenes/{f.name} is not named by any beat.")
        if not re.search(r"export\s+default\b", code) and not re.search(r"export\s+const\s+camera\b", code):
            err.append(f"scenes/{f.name}: needs `export default` (the scene component) or `export const camera`.")
        for m in sorted(set(re.findall(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|\b(?:rgba?|hsla?)\(", code))):
            err.append(f"scenes/{f.name}: colour literal {m.rstrip('(')}: take colours from useLook() (look.palette, look.alpha).")
        if re.search(r"fontFamily\s*:\s*[\"'`]", code):
            err.append(f"scenes/{f.name}: a font family is typed in: spread look.regular or look.special instead.")
        refs |= {(m, f.name) for m in re.findall(r"[\"'`]((?:assets|fonts)/[^\"'`\s]+)[\"'`]", code)}
    for ref, where in sorted(refs):
        if not (public / ref).is_file() and not assets.get(ref, {}).get("needs"):
            err.append(f"scenes/{where}: {ref} is not in remotion/public/ and not listed as \"{NEEDS}\" in 08_captions/assets.md.")

    # rule 7: everything in public/ carries its source and licence
    for sub in ("assets", "fonts"):
        for f in sorted((public / sub).rglob("*")) if (public / sub).is_dir() else []:
            if not f.is_file() or f.name == ".gitkeep":
                continue
            key = f.relative_to(public).as_posix()
            row = assets.get(key)
            if row is None:
                err.append(f"{key} has no row in 08_captions/assets.md (kind, what, file, source, licence).")
            elif row["needs"]:
                note.append(f"{key} is in public/ but assets.md still lists it as \"{NEEDS}\": give its row the source and licence.")
            elif not row["source"].strip("- ") or not row["licence"].strip("- ") or row["licence"].strip().lower() in ("unknown", "?", "tbd"):
                err.append(f"{key}: its row in 08_captions/assets.md needs a source and a licence. Nothing with an unknown licence ships.")
    for key, row in assets.items():
        if row["needs"] and not key.startswith("(no file)") and not (public / key).is_file():
            (err if final and any(key == ref for ref, _ in refs) else note).append(
                f"waiting on the person: {key} ({row['what']}). It shows as a labelled placeholder.")
    return err, note


def typecheck(pdir):
    """TypeScript over the project's entry and scenes. Returns error lines."""
    tsc = ENGINE / "node_modules" / "typescript" / "bin" / "tsc"
    if not tsc.is_file():
        return []
    r = ws.run([ws.tool("node"), tsc, "--noEmit", "--pretty", "false", "-p", rdir(pdir) / "tsconfig.json"], check=False, capture=True)
    if r.returncode == 0:
        return []
    lines = [l for l in (r.stdout or "").splitlines() if l.strip()]
    root = str(rdir(pdir).resolve()).replace("\\", "/")
    return [l.replace("\\", "/").replace(root + "/", "remotion/") for l in lines][:12]


def checked(pdir, need="none", types=False, only_scene=None, quiet=True, final=False):
    """sync + load + validate; stop on any error. Returns (edit, words, fmt, clip probe, timeline)."""
    fmt = project_format(pdir)
    if not (rdir(pdir) / "src" / "index.ts").is_file():
        load(pdir)
    clip = sync(pdir, quiet=True)
    edit, words = load(pdir)
    err, note = validate(pdir, edit, words, fmt, clip, need, only_scene, final)
    if not err and types:
        err += [f"TypeScript: {l}" for l in typecheck(pdir)]
    if not quiet:
        for x in note:
            print(f"note: {x}")
    if err:
        ws.stop(f"edit.json for {pdir.name} has {len(err)} problem(s):\n  - " + "\n  - ".join(err) +
                "\nFix them (the rules: _shared/edit-json.md, _shared/remotion.md), then run the command again." +
                ("\nA master cannot carry a placeholder. To render one anyway, for timing only: add --with-placeholders." if final else ""))
    return edit, words, fmt, clip, Timeline(edit, words)


# ---------- running the engine ----------

def base_props(fmt, clip, **over):
    p = {"safe": fmt["safe"], "clipFrames": clip.get("frames"), "timecode": False, "guides": False, "scenes": True, "captions": True}
    p.update(over)
    return p


def key_of(pdir):
    return f"{ws.slug(pdir.parent.name)}__{pdir.name}"


def engine_ready():
    if not (ENGINE / "node_modules" / "@remotion" / "renderer").is_dir():
        ws.stop("the Remotion engine is not installed. Run once, in _runtime/remotion: npm ci")


def run_job(pdir, tasks):
    """Bundle the project's entry (or reuse the bundle) and run the tasks in one browser. Returns run.mjs's result."""
    engine_ready()
    r = rdir(pdir)
    key = key_of(pdir)
    work = CACHE / "jobs"
    work.mkdir(parents=True, exist_ok=True)
    stamp = f"{key}-{os.getpid()}"
    job_file, result_file = work / f"{stamp}.json", work / f"{stamp}.result.json"
    job = {"entry": str(r / "src" / "index.ts"), "publicDir": str(r / "public"), "bundleDir": str(CACHE / "bundle" / key),
           "tmpDir": str(CACHE / "tmp" / stamp), "result": str(result_file), "tasks": tasks}
    ws.write_json(job_file, job)
    t0 = time.time()
    try:
        ws.run([ws.tool("node"), ENGINE / "run.mjs", job_file], cwd=ENGINE)
        result = ws.read_json(result_file, {}) or {}
    finally:
        job_file.unlink(missing_ok=True)
        result_file.unlink(missing_ok=True)
        shutil.rmtree(CACHE / "tmp" / stamp, ignore_errors=True)
    result["seconds"] = round(time.time() - t0, 1)
    return result


def scratch(pdir, name):
    d = CACHE / "work" / key_of(pdir)
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def mux_voice(pdir, silent, dest, first_frame, frames, fps):
    """Lay the clip's own voice under a rendered preview. ffmpeg copies the picture and cuts the audio; it makes neither."""
    clip = pdir / "05_prep" / "clip.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not ws.probe(clip)["audio"]:
        shutil.move(str(silent), str(dest))
        print("note: 05_prep/clip.mp4 has no audio, so the preview is silent.")
        return
    ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", silent, "-ss", f"{first_frame / fps:.6f}", "-t", f"{frames / fps:.6f}",
            "-i", clip, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dest],
           capture=True)
    Path(silent).unlink(missing_ok=True)


def describe(path):
    p = ws.probe(path)
    return (f"{ws.rel(path)}: {p.get('width')}x{p.get('height')}, {p.get('fps')} fps, {p['duration']:.2f} s, "
            f"{p.get('frames')} frames, audio {'yes' if p['audio'] else 'no'}, {p['size_bytes'] / 1e6:.1f} MB")


# ---------- pictures made with PIL: the two sheets that only lay finished frames side by side ----------

def font(size, bold=False):
    from PIL import ImageFont
    for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def wrap(draw, text, fnt, width, max_lines):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + "…", font=fnt) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + "…"
    return lines


def storyboard_sheet(pdir, items, tl, dest):
    """items: [(number, beat, still path)] in script order. One sheet: each frame with its time and line under it."""
    from PIL import Image, ImageDraw
    n = len(items)
    cols = n if n <= 4 else (4 if n <= 8 else 5)
    rows = math.ceil(n / cols)
    first = Image.open(items[0][2])
    tw = 400
    th = round(tw * first.height / first.width)
    gap, head, label = 32, 110, 190
    W, H = cols * tw + (cols + 1) * gap, head + rows * (th + label + gap) + gap
    sheet = Image.new("RGB", (W, H), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    d.text((gap, 26), f"Storyboard: {pdir.name}", font=font(40, True), fill=(242, 242, 242))
    d.text((gap, 76), f"{pdir.parent.name} · {n} key moments, in script order · each frame is the real key frame at {first.width}x{first.height}",
           font=font(20), fill=(170, 170, 170))
    for i, (num, b, still) in enumerate(items):
        x, y = gap + (i % cols) * (tw + gap), head + (i // cols) * (th + label + gap)
        sheet.paste(Image.open(still).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        a, z = tl.beat_range(b)
        ty = y + th + 10
        d.text((x, ty), f"{num:02d} · {b['id']} · {sec(tl.key_frame(b), tl.fps)}", font=font(24, True), fill=(242, 242, 242))
        d.text((x, ty + 34), f"beat {sec(a, tl.fps)} to {sec(z, tl.fps)} · {b.get('kind', '')}" + (f" · follows {b['entry']}" if b.get("entry") else ""),
               font=font(18), fill=(170, 170, 170))
        for j, ln in enumerate(wrap(d, f"“{tl.line(b)}”", font(20), tw, 4)):
            d.text((x, ty + 64 + j * 27), ln, font=font(20), fill=(215, 215, 215))
    sheet.save(dest)


def pair_sheet(board, now, dest, title):
    """The approved storyboard frame (left) beside the scene as it renders now (right)."""
    from PIL import Image, ImageDraw
    import numpy as np
    a, b = Image.open(board).convert("RGB"), Image.open(now).convert("RGB")
    if a.size != b.size:
        a = a.resize(b.size, Image.LANCZOS)
    diff = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16))
    mean, moved = float(diff.mean()) / 255 * 100, float((diff.max(axis=2) > 24).mean()) * 100
    h = 1280
    w = round(h * b.width / b.height)
    gap, head = 24, 80
    sheet = Image.new("RGB", (2 * w + 3 * gap, h + head + gap), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    d.text((gap, 12), f"{title}: storyboard frame (approved)", font=font(26, True), fill=(242, 242, 242))
    d.text((2 * gap + w, 12), "the scene now, same frame", font=font(26, True), fill=(242, 242, 242))
    d.text((gap, 46), f"pixels that differ: {moved:.1f}%  ·  mean difference {mean:.2f}%", font=font(20), fill=(170, 170, 170))
    sheet.paste(a.resize((w, h), Image.LANCZOS), (gap, head))
    sheet.paste(b.resize((w, h), Image.LANCZOS), (2 * gap + w, head))
    sheet.save(dest, quality=90)
    return moved, mean


# ---------- commands ----------

def find_look(obj):
    """A look written out in full somewhere in a JSON file: a palette and two fonts."""
    if isinstance(obj, dict):
        pal, fonts = obj.get("palette"), obj.get("fonts")
        if isinstance(pal, dict) and isinstance(fonts, dict):
            return {"palette": pal, "fonts": fonts}
        for v in obj.values():
            hit = find_look(v)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = find_look(v)
            if hit:
                return hit
    return None


def from_plan(pdir):
    """What stage 07 left that edit.json starts from: the look the person picked and their plan per beat.

    07_plan/answers.json holds the person's choices by name ({"look": {"palette", "font"}, "beats": {id: {"plan",
    "used"}}}); 07_plan/page.json holds what was offered (palettes with a swatch per role, font pairings, the beats
    with their word ranges and options). Returns (look or None, beats). Nothing here is decided by the agent.
    """
    plan = pdir / "07_plan"
    ans, page = ws.read_json(plan / "answers.json", None), ws.read_json(plan / "page.json", None)
    if not isinstance(ans, dict):
        return None, []
    page = page if isinstance(page, dict) else {}
    chosen = ans.get("look") if isinstance(ans.get("look"), dict) else {}
    offered = page.get("look") if isinstance(page.get("look"), dict) else {}
    pal = next((p for p in offered.get("palettes") or [] if p.get("name") and p.get("name") == chosen.get("palette")), None)
    pair = next((f for f in offered.get("fonts") or [] if f.get("name") and f.get("name") == chosen.get("font")), None)
    look = None
    if pal or pair:
        look = {"palette": {s["role"]: s["hex"] for s in (pal or {}).get("swatches") or [] if s.get("role") and s.get("hex")},
                "fonts": {k: pair[k] for k in ("regular", "special") if pair and isinstance(pair.get(k), dict)}}
    else:
        look = find_look(ans)
    beats, said = [], ans.get("beats") if isinstance(ans.get("beats"), dict) else {}
    for b in page.get("beats") or []:
        if not isinstance(b, dict) or not isinstance(b.get("w0"), int) or not isinstance(b.get("w1"), int):
            return look, []
        mine = said.get(b.get("id")) if isinstance(said.get(b.get("id")), dict) else {}
        opt = next((o for o in b.get("options") or [] if o.get("id") and o.get("id") == mine.get("used")), None) or {}
        beat = {"id": b.get("id"), "w0": b["w0"], "w1": b["w1"], "kind": opt.get("kind") or b.get("kind") or "aroll"}
        if opt.get("entry"):
            beat["entry"] = opt["entry"]
        beat["plan"] = str(mine.get("plan") or "")
        beats.append(beat)
    return look, beats


def cmd_init(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "07_plan")
    fmt = project_format(pdir)
    clip_path = pdir / "05_prep" / "clip.mp4"
    if not clip_path.is_file():
        ws.stop(f"no {ws.rel(clip_path)}. Stage 05 makes it.")
    clip = ws.probe(clip_path)
    if (clip.get("width"), clip.get("height")) != (fmt["width"], fmt["height"]) or abs(clip.get("fps", 0) - fmt["fps"]) > 0.01:
        ws.stop(f"05_prep/clip.mp4 is {clip.get('width')}x{clip.get('height')} at {clip.get('fps')} fps; the format {fmt['name']} is "
                f"{fmt['width']}x{fmt['height']} at {fmt['fps']} fps. Stage 05 frames the clip to the format.")
    if fmt["max_seconds"] and clip["duration"] > fmt["max_seconds"] + 0.05:
        ws.stop(f"05_prep/clip.mp4 is {clip['duration']:.1f} s; the format allows {fmt['max_seconds']} s. Stage 05 cuts it down.")
    r = rdir(pdir)
    if (r / "src" / "index.ts").is_file():
        sync(pdir)
        print(f"{ws.rel(r)}/ is already there: the clip link and words.json were checked, nothing else was touched.")
        return
    ws.stamp("remotion", r, {"client": pdir.parent.name, "folder": pdir.name,
                             "caption_size": round(fmt["width"] * 0.063), "caption_y": round(fmt["height"] * 0.672)})
    sync(pdir)
    found, beats = from_plan(pdir)
    look = {"palette": {k: "" for k in PALETTE},
            "fonts": {k: {"family": "", "weight": 400, "file": ""} for k in ("regular", "special")}}
    copied = []
    if found:
        for k, v in (found.get("palette") or {}).items():
            if isinstance(v, str):
                look["palette"][k] = v
        for k in ("regular", "special"):
            f = (found.get("fonts") or {}).get(k)
            if isinstance(f, str):
                f = {"family": f}
            if not isinstance(f, dict):
                continue
            look["fonts"][k].update({x: f[x] for x in ("family", "weight", "style") if f.get(x)})
            # the font file the plan page showed: under 07_plan/ after `vp plan build`, or a path from the workspace root
            src = next((c for c in (pdir / "07_plan" / str(f.get("file") or ""), ws.ROOT / str(f.get("file") or "")) if f.get("file") and c.is_file()), None)
            if src:
                dest = r / "public" / "fonts" / src.name
                if not dest.exists():
                    shutil.copy2(src, dest)
                    copied.append(f"fonts/{src.name}")
                look["fonts"][k]["file"] = f"fonts/{src.name}"
    ws.write_json(r / "src" / "edit.json", {
        "fps": fmt["fps"], "width": fmt["width"], "height": fmt["height"], "durationInFrames": clip["frames"],
        "aroll": "aroll.mp4", "look": look, "beats": beats, "captions": [], "cues": []})
    print(f"made {ws.rel(r)}/ from _templates/remotion/")
    print(f"edit.json: {fmt['width']}x{fmt['height']}, {fmt['fps']} fps, {clip['frames']} frames ({clip['duration']:.1f} s)")
    print("  look: " + ("the person's palette and fonts, read from 07_plan/" if found else
                        "left empty: copy the person's palette and fonts from 07_plan/plan.md"))
    print("  beats: " + (f"{len(beats)} from the plan, each with the person's own words; key, keyWord and scene are still to add"
                         if beats else "none yet: write them from 07_plan/plan.md"))
    for c in copied:
        print(f"  font copied: remotion/public/{c}. Log it in 08_captions/assets.md with its source and licence.")
    print("next: captions and cues (_shared/edit-json.md), then: python _tools/vp.py build check ...")


def cmd_check(a):
    pdir = ws.project_dir(a.client, a.project)
    need = "all" if ws.passed(pdir / "09_storyboard") else ("key" if ws.passed(pdir / "08_captions") else "none")
    edit, words, fmt, clip, tl = checked(pdir, need=need, types=not a.no_types, quiet=False)
    keys = [b for b in edit["beats"] if b.get("key")]
    print(f"edit.json ok: {len(edit['beats'])} beats ({len(keys)} key), {len(edit.get('captions') or [])} caption pages, "
          f"{len(edit.get('cues') or [])} cues, {len(words)} words, {edit['durationInFrames']} frames ({edit['durationInFrames'] / edit['fps']:.1f} s)")
    for b in edit["beats"]:
        s, e = tl.beat_range(b)
        print(f"  {b['id']}  {sec(s, tl.fps)}-{sec(e, tl.fps)}  {b['kind']:8s}" + (f" key@{sec(tl.key_frame(b), tl.fps)}" if b.get("key") else "           ") +
              (f"  {b['scene']}" if b.get("scene") else "") + f"  “{tl.line(b, 48)}”")


def cmd_words(a):
    """The words with their indices, a line per phrase: what beats, captions and cues are written from."""
    pdir = ws.project_dir(a.client, a.project)
    words = (ws.read_json(pdir / "05_prep" / "words.json") or {}).get("words") or []
    if not words:
        ws.stop(f"no words in {ws.rel(pdir / '05_prep' / 'words.json')}. Stage 05 makes it.")
    line, start = [], 0
    for i, w in enumerate(words):
        line.append(f"{i} {w['w']}")
        end = i == len(words) - 1
        if end or len(line) >= 10 or re.search(r"[.?!]['\"”]?$", w["w"]) or words[i + 1]["t0"] - w["t1"] > 0.35:
            gap = "" if end else f"   (pause {words[i + 1]['t0'] - w['t1']:.2f} s)" if words[i + 1]["t0"] - w["t1"] > 0.35 else ""
            print(f"{ws.clock(words[start]['t0']):>7}  " + " · ".join(line) + gap)
            line, start = [], i + 1
    print(f"{len(words)} words, indices 0-{len(words) - 1}; the last ends at {ws.clock(words[-1]['t1'])}")


def cmd_split(a):
    pdir = ws.project_dir(a.client, a.project)
    sync(pdir, quiet=True)
    edit, words = load(pdir)
    beats = edit.get("beats") or []
    if not beats:
        ws.stop("edit.json has no beats yet. Write the beats first; caption pages are cut inside them.")
    caps = [] if a.redo else list(edit.get("captions") or [])
    have = {c.get("beat") for c in caps}
    made = 0
    unknown = set(a.beat or []) - {b["id"] for b in beats}
    if unknown:
        ws.stop(f"no beat {', '.join(sorted(unknown))} in edit.json.")
    for b in beats:
        if b["id"] in have or (a.beat and b["id"] not in a.beat):
            continue
        page = []
        for i in range(b["w0"], b["w1"] + 1):
            page.append(i)
            text = " ".join(words[j]["w"] for j in page)
            end = i == b["w1"]
            pause = not end and words[i + 1]["t0"] - words[i]["t1"] > 0.35
            stop_mark = bool(re.search(r"[.?!]['\"”]?$", words[i]["w"]))
            nxt = "" if end else words[i + 1]["w"]
            full = len(page) >= a.max_words or len(text) + 1 + len(nxt) > a.max_chars
            if end or pause or stop_mark or full:
                caps.append({"id": "", "beat": b["id"], "w0": page[0], "w1": page[-1], "special": []})
                made += 1
                page = []
    caps.sort(key=lambda c: c["w0"])
    for i, c in enumerate(caps, 1):
        c["id"] = f"C{i:02d}"
    edit["captions"] = caps
    ws.write_json(rdir(pdir) / "src" / "edit.json", edit)
    print(f"{made} caption page(s) made, {len(caps)} in all (ids renumbered in script order). Special words are still yours to mark, "
          "from the plan and the preset's caption rules.")


def pick_pages(edit, words, limit=8):
    """Representative pages for the design sheet: the longest, the shortest, with and without special words, spread out."""
    caps = edit["captions"]
    if len(caps) <= limit:
        return [c["id"] for c in caps]
    size = lambda c: sum(len(words[i]["w"]) for i in range(c["w0"], c["w1"] + 1)) + c["w1"] - c["w0"]
    chosen = []

    def add(c):
        if c is not None and c not in chosen and len(chosen) < limit:
            chosen.append(c)
    special = [c for c in caps if c.get("special")]
    plain = [c for c in caps if not c.get("special")]
    add(max(caps, key=size))
    add(min(caps, key=size))
    add(max(caps, key=lambda c: c["w1"] - c["w0"]))
    add(max(special, key=lambda c: len(c["special"])) if special else None)
    add(special[0] if special else None)
    add(plain[len(plain) // 2] if plain else None)
    step = len(caps) / limit
    for k in range(limit):
        add(caps[int(k * step)])
    for c in caps:
        add(c)
    return [c["id"] for c in sorted(chosen, key=lambda c: c["w0"])]


def cmd_sheet(a):
    pdir = ws.project_dir(a.client, a.project)
    edit, words, fmt, clip, tl = checked(pdir, need="none", quiet=False)
    caps = edit.get("captions") or []
    if not caps:
        ws.stop("edit.json has no caption pages yet. Write them (or run `vp captions split`), then build the sheet.")
    ids = {c["id"] for c in caps}
    if a.pages == ["all"]:
        pages = [c["id"] for c in caps]
    elif a.pages:
        bad = [p for p in a.pages if p not in ids]
        if bad:
            ws.stop(f"no caption page {', '.join(bad)} in edit.json.")
        pages = a.pages
    else:
        pages = pick_pages(edit, words)
    out = pdir / "08_captions"
    out.mkdir(exist_ok=True)
    first = max(0, tl.word_frame(caps[0]["w0"]) - 6)
    last = min(edit["durationInFrames"] - 1, first + round(a.seconds * tl.fps) - 1)
    silent = scratch(pdir, "captions-preview.silent.mp4")
    res = run_job(pdir, [
        {"type": "still", "composition": "CaptionSheet", "frame": 0, "output": str(out / "caption-sheet.png"),
         "props": {**base_props(fmt, clip, guides=True), "pages": pages, "cols": min(4, len(pages)), "cell": 0.5}},
        {"type": "media", "composition": "Edit", "frameRange": [first, last], "scale": 0.5, "crf": 23, "jpegQuality": 82,
         "output": str(silent), "props": base_props(fmt, clip, scenes=False)},
    ])
    mux_voice(pdir, silent, out / "captions-preview.mp4", first, last - first + 1, tl.fps)
    print(f"caption sheet: {ws.rel(out / 'caption-sheet.png')} ({len(pages)} of {len(caps)} pages: {', '.join(pages)})")
    print(describe(out / "captions-preview.mp4"))
    print(f"render time: {res['seconds']} s")


def cmd_storyboard(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "08_captions")
    edit, words, fmt, clip, tl = checked(pdir, need="key", types=True, quiet=False)
    keys = [b for b in edit["beats"] if b.get("key")]
    if not keys:
        ws.stop("no beat in edit.json has \"key\": true. The storyboard shows the key moments of the plan.")
    out = pdir / "09_storyboard"
    stills = out / "storyboard"
    stills.mkdir(parents=True, exist_ok=True)
    items = [(i, b, stills / f"{i:02d}-{b['id']}.png") for i, b in enumerate(keys, 1)]
    want = set(a.beat or [])
    unknown = want - {b["id"] for b in keys}
    if unknown:
        ws.stop(f"{', '.join(sorted(unknown))}: not a key beat in edit.json. Key beats: {', '.join(b['id'] for b in keys)}.")
    todo = [it for it in items if not want or it[1]["id"] in want]
    for f in stills.glob("*.png"):
        if f not in [it[2] for it in items]:
            f.unlink()  # a frame for a beat that is no longer a key moment, or whose place in the order changed
    tasks = [{"type": "still", "composition": "Edit", "frame": tl.key_frame(b), "output": str(p), "props": base_props(fmt, clip)}
             for _, b, p in todo]
    if a.guides:
        shutil.rmtree(out / "guides", ignore_errors=True)
        tasks += [{"type": "still", "composition": "Edit", "frame": tl.key_frame(b), "output": str(out / "guides" / f"{p.stem}.jpg"),
                   "imageFormat": "jpeg", "scale": 0.5, "props": base_props(fmt, clip, guides=True)} for _, b, p in todo]
    res = run_job(pdir, tasks)
    missing = [it[1]["id"] for it in items if not it[2].is_file()]
    if missing:
        ws.stop(f"no still yet for {', '.join(missing)}. Run `vp storyboard build` without --beat to draw every key moment.")
    storyboard_sheet(pdir, items, tl, out / "storyboard.png")
    assets = read_assets(pdir)
    public = rdir(pdir) / "public"
    lines = [f"# Storyboard: {pdir.name}", "",
             "Generated by `vp storyboard build` from `remotion/src/edit.json`; never edited by hand. Each frame is a real",
             f"Remotion still at {edit['width']}x{edit['height']}: the scene's own key frame, with the approved captions, over the clip.", "",
             "Sheet: `storyboard.png`", "",
             "| # | Beat | Time | Line | What it shows (the plan) | Follows | Still |", "|---|---|---|---|---|---|---|"]
    holes = []
    for i, b, p in items:
        cell = lambda s: str(s or "-").replace("|", "/").replace("\n", " ")
        lines.append(f"| {i:02d} | {b['id']} | {sec(tl.key_frame(b), tl.fps)} | “{cell(tl.line(b))}” | {cell(b.get('plan'))} | "
                     f"{cell(b.get('entry'))} | `storyboard/{p.name}` |")
        sf = rdir(pdir) / "src" / "scenes" / f"{b.get('scene')}.tsx"
        if sf.is_file():
            for ref in sorted(set(re.findall(r"[\"'`]((?:assets|fonts)/[^\"'`\s]+)[\"'`]", strip_comments(sf.read_text(encoding="utf-8"))))):
                if not (public / ref).is_file():
                    holes.append(f"- {b['id']}: `{ref}` is not here yet ({assets.get(ref, {}).get('what') or NEEDS}); the frame shows a labelled placeholder")
    if holes:
        lines += ["", "## Placeholders", ""] + holes
    (out / "storyboard.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    from PIL import Image
    sizes = {Image.open(p).size for _, _, p in items}
    print(f"storyboard: {len(todo)} still(s) drawn, {len(items)} on the sheet; stills are {', '.join(f'{w}x{h}' for w, h in sorted(sizes))}")
    print(f"  {ws.rel(out / 'storyboard.png')}\n  {ws.rel(out / 'storyboard.md')}\n  {ws.rel(stills)}/")
    if a.guides:
        print(f"  {ws.rel(out / 'guides')}/  (safe zones drawn: for your own check, not for the person)")
    if holes:
        print(f"  {len(holes)} placeholder(s): see storyboard.md")
    print(f"render time: {res['seconds']} s")


def cmd_scene(a):
    pdir = ws.project_dir(a.client, a.project)
    ws.require_pass(pdir, "09_storyboard")
    edit, words = load(pdir)
    beat = next((b for b in edit.get("beats") or [] if b.get("id") == a.beat), None)
    if beat is None:
        ws.stop(f"no beat {a.beat} in edit.json. Beats: {', '.join(b.get('id', '?') for b in edit.get('beats') or [])}.")
    if not beat.get("scene"):
        ws.stop(f"{a.beat} has no scene in edit.json. Give it one (\"scene\": \"{a.beat}_name\") and write remotion/src/scenes/{a.beat}_name.tsx.")
    edit, words, fmt, clip, tl = checked(pdir, need="key", only_scene=beat["scene"], quiet=False)
    beat = next(b for b in edit["beats"] if b["id"] == a.beat)
    s, e = tl.beat_range(beat)
    pad = min(a.pad, 60)
    first, last = max(0, s - pad), min(edit["durationInFrames"], e + pad) - 1
    out = pdir / "10_scenes" / "review"
    out.mkdir(parents=True, exist_ok=True)
    still, clip_out, silent = out / f"{a.beat}.png", out / f"{a.beat}.mp4", scratch(pdir, f"{a.beat}.silent.mp4")
    kf = tl.key_frame(beat)
    res = run_job(pdir, [
        {"type": "still", "composition": "Edit", "frame": kf, "output": str(still), "props": base_props(fmt, clip)},
        {"type": "media", "composition": "Beat", "scale": 0.5, "crf": 23, "jpegQuality": 82, "output": str(silent),
         "props": {**base_props(fmt, clip, timecode=True), "beat": a.beat, "pad": pad}},
    ])
    mux_voice(pdir, silent, clip_out, first, last - first + 1, tl.fps)
    print(f"{a.beat} ({beat['scene']}): frames {s}-{e - 1} ({sec(s, tl.fps)} to {sec(e, tl.fps)}), still at {sec(kf, tl.fps)}")
    print(f"  {ws.rel(still)}")
    board = next(iter(sorted((pdir / "09_storyboard" / "storyboard").glob(f"*-{a.beat}.png"))), None)
    if board:
        moved, mean = pair_sheet(board, still, out / f"{a.beat}_pair.jpg", a.beat)
        print(f"  {ws.rel(out / f'{a.beat}_pair.jpg')}  (storyboard left, now right; {moved:.1f}% of pixels differ)")
    else:
        print(f"  no pair sheet: {a.beat} is not a key moment, so the storyboard has no frame for it")
    print("  " + describe(clip_out))
    print(f"render time: {res['seconds']} s")


def beat_table(edit, tl):
    rows = ["| Beat | From | To | Kind | Line |", "|---|---|---|---|---|"]
    for b in edit["beats"]:
        s, e = tl.beat_range(b)
        rows.append(f"| {b['id']} | {sec(s, tl.fps)} | {sec(e, tl.fps)} | {b['kind']} | “{tl.line(b, 60).replace('|', '/')}” |")
    return rows


def cmd_render(a):
    pdir = ws.project_dir(a.client, a.project)
    if a.cmd == "draft":
        ws.require_pass(pdir, "09_storyboard")
        edit, words, fmt, clip, tl = checked(pdir, need="all", types=True, quiet=False)
        out = pdir / "10_scenes"
        out.mkdir(exist_ok=True)
        n = max([int(m.group(1)) for f in out.glob("draft_v*.mp4") if (m := re.match(r"draft_v(\d+)\.mp4$", f.name))] + [0]) + 1
        dest, silent = out / f"draft_v{n:02d}.mp4", scratch(pdir, f"draft_v{n:02d}.silent.mp4")
        res = run_job(pdir, [{"type": "media", "composition": "Edit", "scale": 0.5, "crf": 23, "jpegQuality": 82, "output": str(silent),
                              "props": base_props(fmt, clip, timecode=True)}])
        mux_voice(pdir, silent, dest, 0, edit["durationInFrames"], tl.fps)
        notes, before = out / f"revisions_v{n:02d}.md", out / f"revisions_v{n - 1:02d}.md"
        carried = []
        if before.is_file():  # rows the last draft left open come along, so nothing is lost between drafts
            for line in before.read_text(encoding="utf-8-sig").split("## Beats in this draft")[0].splitlines():
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if line.strip().startswith("|") and len(cells) >= 4 and cells[-1].strip("` ").lower() == "open":
                    carried.append(line.strip())
        if not notes.exists():
            notes.write_text("\n".join([
                f"# Revisions: draft v{n:02d} of {pdir.name}", "",
                f"The person's notes on `draft_v{n:02d}.mp4`, one row each. The time is the timecode burned into the draft.",
                "Status: `open`, then `done in vNN` once a later draft shows the fix. The draft is approved when no row is open.", "",
                "| Time | Beat | Note | Status |", "|---|---|---|---|", *carried, "", "## Beats in this draft", "", *beat_table(edit, tl), ""]),
                encoding="utf-8", newline="\n")
        print(describe(dest))
        print(f"notes go in: {ws.rel(notes)}" + (f" ({len(carried)} row(s) still open in v{n - 1:02d} were carried over)" if carried else ""))
        print(f"render time: {res['seconds']} s")
        return
    ws.require_pass(pdir, "10_scenes")
    edit, words, fmt, clip, tl = checked(pdir, need="all", types=True, quiet=False, final=not a.with_placeholders)
    dest, tmp = pdir / "11_sound" / "picture.mp4", scratch(pdir, "picture.mp4")
    dest.parent.mkdir(exist_ok=True)
    res = run_job(pdir, [{"type": "media", "composition": "Edit", "scale": 1, "crf": 16, "jpegQuality": 95, "x264Preset": "slow",
                          "output": str(tmp), "props": base_props(fmt, clip)}])
    p = ws.probe(tmp)
    r = ws.run([ws.tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt,color_space,codec_name",
                "-of", "default=nw=1", tmp], capture=True)
    tags = dict(l.split("=", 1) for l in (r.stdout or "").splitlines() if "=" in l)
    wrong = []
    if (p.get("width"), p.get("height")) != (edit["width"], edit["height"]):
        wrong.append(f"size {p.get('width')}x{p.get('height')}, not {edit['width']}x{edit['height']}")
    if abs(p.get("fps", 0) - edit["fps"]) > 0.01:
        wrong.append(f"{p.get('fps')} fps, not {edit['fps']}")
    if p.get("frames") != edit["durationInFrames"]:
        wrong.append(f"{p.get('frames')} frames, not {edit['durationInFrames']}")
    if p["audio"]:
        wrong.append("it has an audio stream")
    if tags.get("pix_fmt") != "yuv420p":
        wrong.append(f"pixel format {tags.get('pix_fmt')}")
    if wrong:
        ws.stop("the picture is not what edit.json asks for: " + "; ".join(wrong) + f". Left at {tmp} to look at.")
    shutil.move(str(tmp), str(dest))
    print(describe(dest))
    print(f"  {tags.get('codec_name')}, {tags.get('pix_fmt')}, colour space {tags.get('color_space')}, no audio: ready for stage 11")
    print(f"render time: {res['seconds']} s")


def cmd_studio(a):
    pdir = ws.project_dir(a.client, a.project)
    engine_ready()
    fmt = project_format(pdir)
    clip = sync(pdir, quiet=True)
    load(pdir)
    r = rdir(pdir)
    props = CACHE / "studio" / f"{key_of(pdir)}.json"
    ws.write_json(props, base_props(fmt, clip, timecode=True))
    tmp = CACHE / "tmp" / f"studio-{os.getpid()}"
    tmp.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "TEMP": str(tmp), "TMP": str(tmp)}
    cmd = [ws.tool("node"), str(ENGINE / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "studio", str(r / "src" / "index.ts"),
           f"--public-dir={r / 'public'}", f"--props={props}", f"--config={ENGINE / 'remotion.config.ts'}", f"--port={a.port}"]
    if a.no_open:
        cmd.append("--no-open")
    print(f"Remotion Studio for {pdir.name} on http://localhost:{a.port} (Ctrl+C stops it). Compositions: Edit, Beat, CaptionSheet.")
    try:
        return subprocess.call(cmd, cwd=ENGINE, env=env)
    except KeyboardInterrupt:
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(group, argv):
    ap = argparse.ArgumentParser(prog=f"vp {group}", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)

    def who(p):
        p.add_argument("client")
        p.add_argument("project")
        return p

    if group == "scene":
        who(ap).add_argument("beat")
        ap.add_argument("--pad", type=int, default=15, help="frames of the edit shown before and after the beat (default 15)")
        return cmd_scene(ap.parse_args(argv))
    if group == "studio":
        who(ap).add_argument("--port", type=int, default=3000)
        ap.add_argument("--no-open", action="store_true", help="do not open the browser")
        return cmd_studio(ap.parse_args(argv))
    sub = ap.add_subparsers(dest="cmd", required=True)
    if group == "build":
        who(sub.add_parser("init"))
        who(sub.add_parser("words"))
        who(sub.add_parser("check")).add_argument("--no-types", action="store_true", help="skip the TypeScript pass over the scenes")
        a = ap.parse_args(argv)
        return {"init": cmd_init, "words": cmd_words, "check": cmd_check}[a.cmd](a)
    if group == "captions":
        p = who(sub.add_parser("split"))
        p.add_argument("--max-words", type=int, default=4)
        p.add_argument("--max-chars", type=int, default=22)
        p.add_argument("--beat", nargs="+", help="only these beats (default: every beat that has no pages)")
        p.add_argument("--redo", action="store_true", help="throw away the pages there are and cut again")
        p = who(sub.add_parser("sheet"))
        p.add_argument("--pages", nargs="+", help="caption ids to show, or: all (default: eight representative pages)")
        p.add_argument("--seconds", type=float, default=8, help="length of the captions preview clip")
        a = ap.parse_args(argv)
        return cmd_split(a) if a.cmd == "split" else cmd_sheet(a)
    if group == "storyboard":
        p = who(sub.add_parser("build"))
        p.add_argument("--beat", nargs="+", help="redo only these key beats' frames")
        p.add_argument("--guides", action="store_true", help="also write the frames with the safe zones drawn (09_storyboard/guides/)")
        return cmd_storyboard(ap.parse_args(argv))
    if group == "render":
        who(sub.add_parser("draft"))
        who(sub.add_parser("picture")).add_argument("--with-placeholders", action="store_true",
                                                    help="render although an asset is still waiting on the person (not for the master)")
        return cmd_render(ap.parse_args(argv))
    ws.stop(f"build.py does not handle '{group}'.")
