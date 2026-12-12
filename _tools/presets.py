"""Presets: the shelf, the pack of one preset, its checks, and the helpers that build the pack.

    vp preset list [--format 9x16|16x9]               ready presets, one line each (stage 06: the project's format)
    vp preset set "<client>" "<project>" <name>       record the preset a project is edited with
    vp preset new "<name>" [--format 9x16|16x9]       start a preset: a run folder and a draft pack (16x9: unfinished, U1)
    vp preset status <name>                           which stage is next; rewrites progress.md
    vp preset pass <name> <01|02> [--note "..."]      record the person's confirmation of stage 01 or 02
    vp preset check <name> [--breakdowns|--studies]   lint the pack (or one part); writes check.md
    vp preset register <name>                         only when the check passes: status ready, in the menu
    vp board tiles <name>                             cut the board exports into readable tiles
    vp board match <name>                             find each screenshot on the board and its source frame
    vp breakdown init <name> Pxx [--force]            a reference's word-by-word table, last column empty
    vp guide add <name> --ref P03 --from 14.2 --to 15.6 --key 15.1 --section "02 Body Text Design" --name "..."
    vp guide index <name>                             regenerate Inspiration Guide/_index.md
    vp guide done <name> Pxx                          mark a reference's guide entries as complete

Working files live in preset-making/runs/<name>/; the pack is written straight into presets/<name>/.
"""
import argparse
import math
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

import refs
import ws

COLS = ["#", "WORD", "START", "FRAME", "SCENE", "WHAT IS ON SCREEN"]
STUDIES = ["design", "animation-logic", "animation-vs-script"]
STAGES = ["01_references", "02_visual-dna", "03_breakdowns", "04_studies", "05_preset"]
ACROSS = "Across the references"
FORMATS = ("9x16", "16x9")
U1 = ("16:9 presets are unfinished (U1 in _shared/open-items.md): there are none yet and making one is not planned yet. "
      "Tell the person, read them U1's suggestion, and stop here; the 16:9 route goes no further until U1 is planned.")
MIN_RULES = 5
TILE, OVERLAP = 1400, 140
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
LINK = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^)\s]+)\)")
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
ENTRY = re.compile(r"^(P\d\d)-A(\d\d) (\S.*)$")
SECTION = re.compile(r"^(\d\d) (\S.*)$")
TITLE = re.compile(r'^# (P\d\d) — "(.+)"$')
STATS = re.compile(r"^[\d.,]+ s · [\d,]+ frames · [\d,]+ scenes? · word-by-word timeline$")


# ---------- where things are ----------

def pack_dir(preset, must=True):
    d = ws.PRESETS / refs.preset_name(preset)
    if must and not (d / "CONTEXT.md").is_file():
        ws.stop(f"no preset '{refs.preset_name(preset)}' in presets/. Start one: python _tools/vp.py preset new \"{preset}\"")
    return d


def has_run(preset):
    return (refs.run_dir(preset, must=False) / "refs.json").is_file()


def ref_ids(preset):
    """References the pack must cover: the run's ok ones, or what the pack itself holds once the run is gone."""
    if has_run(preset):
        return refs.ok_ids(preset)
    return sorted(f.stem for f in (pack_dir(preset) / "Breakdowns").glob("P[0-9][0-9].md"))


def all_presets():
    return sorted(d for d in ws.PRESETS.iterdir() if d.is_dir() and (d / "CONTEXT.md").is_file()) if ws.PRESETS.is_dir() else []


def reindex():
    subprocess.run([sys.executable, "-I", str(ws.ROOT / "_tools" / "index.py"), str(ws.PRESETS)], capture_output=True)


def body_lines(text):
    """Lines of a markdown file outside its frontmatter."""
    m = re.match(r"^---\n.*?\n---\n?", text, re.S)
    return (text[m.end():] if m else text).splitlines()


def filled(text):
    """Does a block hold real writing, not just blanks, comments and TODO lines?"""
    return any(l.strip() and not l.strip().startswith(("TODO", "<!--")) for l in text.splitlines())


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def secs(t):
    return f"{round(t, 2):g}"


# ---------- preset: new, list, set ----------

def pack_format(fm):
    """A pack's format; packs made before formats were split are 9:16."""
    return fm.get("format") or "9x16"


def cmd_new(a):
    if a.format not in FORMATS:
        ws.stop(f"no format '{a.format}'. Formats: {', '.join(FORMATS)}.")
    if a.format == "16x9":
        ws.stop(U1)
    name = refs.preset_name(a.name)
    run, pack = ws.RUNS / name, ws.PRESETS / name
    if (run / "refs.json").is_file() and (pack / "CONTEXT.md").is_file():
        ws.stop(f"preset '{name}' is already started. See where it stands: python _tools/vp.py preset status {name}")
    values = {"preset": name, "title": a.name.strip(), "date": ws.today(), "format": a.format}
    if not (run / "refs.json").is_file():
        ws.stamp("preset-run", run, values)
    if not (pack / "CONTEXT.md").is_file():
        ws.stamp("preset", pack, values)
    write_guide_index(name)
    reindex()
    write_progress(name)
    print(f"new preset: {name} (draft, {a.format})")
    print(f"working folder: {ws.rel(run)}/")
    print(f"pack: {ws.rel(pack)}/")
    if name != a.name.strip():
        print(f"note: the folder is '{name}' (lowercase with hyphens, from '{a.name.strip()}').")


def cmd_list(a):
    ready, drafts = [], []
    for d in all_presets():
        fm, _ = ws.read_fm(d / "CONTEXT.md")
        if a.format and pack_format(fm) != a.format:
            continue
        (ready if fm.get("status") == "ready" else drafts).append((d.name, fm))
    for name, fm in ready:
        print(f"{name} · {pack_format(fm)} · {fm.get('description') or 'no description'} · {fm.get('references') or '?'} references")
    if not ready and a.format == "16x9":
        print(U1)
    elif not ready:
        print(f"No ready {a.format or ''} preset yet. The only way on is to create one: preset-making/CONTEXT.md")
    if drafts:
        print(f"({len(drafts)} not ready, so not offered: {', '.join(n for n, _ in drafts)})")


def cmd_set(a):
    import intake
    pdir = ws.project_dir(a.client, a.project)
    name = refs.preset_name(a.name)
    fm, _ = ws.read_fm(pack_dir(name) / "CONTEXT.md")
    if fm.get("status") != "ready":
        ws.stop(f"preset '{name}' is '{fm.get('status') or 'unknown'}', not ready. Finish it first: "
                f"python _tools/vp.py preset status {name}")
    rec, _ = ws.read_fm(pdir / "CONTEXT.md")
    if pack_format(fm) != rec.get("format"):
        ws.stop(f"preset '{name}' is a {pack_format(fm)} preset and {pdir.name} is edited in {rec.get('format') or 'no format yet'}. "
                f"Offer only: python _tools/vp.py preset list --format {rec.get('format')}")
    ws.require_pass(pdir, "05_prep")   # the person has seen the raw clip before the look is chosen
    ws.write_fm(pdir / "CONTEXT.md", {"preset": name})
    nxt = intake.refresh(pdir)
    print(f"preset: {name}  ({pdir.parent.name} / {pdir.name}; next = {nxt})")


# ---------- progress: status lives on disk ----------

def checks(preset):
    return ws.read_json(refs.run_dir(preset) / "checks.json", {})


def breakdown_state(pack, pid):
    f = pack / "Breakdowns" / f"{pid}.md"
    if not f.is_file():
        return "not started", False
    rows = [c for c in (cells(l) for l in f.read_text(encoding="utf-8-sig").split("\n## ")[0].splitlines() if l.startswith("|"))
            if len(c) == len(COLS) and c[0] != "#" and not set(c[0]) <= set("-: ")]
    empty = sum(1 for c in rows if not c[-1])
    return ("done" if rows and not empty else f"{empty} of {len(rows)} rows unfilled"), bool(rows) and not empty


def study_has(run, study, pid):
    f = run / "studies" / f"{study}.md"
    return f.is_file() and filled(section_text(f.read_text(encoding="utf-8-sig"), pid))


def section_text(text, heading):
    """The text under a '## heading' (matched on its first word or whole title), up to the next '## '."""
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            on = title == heading or title.split(" ")[0].rstrip(":—-") == heading
            continue
        if on:
            out.append(line)
    return "\n".join(out)


def stage_of(preset):
    """The stage this preset needs next, from what exists on disk."""
    pack, run, ck = pack_dir(preset), refs.run_dir(preset), checks(preset)
    fm, _ = ws.read_fm(pack / "CONTEXT.md")
    if fm.get("status") == "ready":
        return "done"
    if ck.get("01_references", {}).get("verdict") != "pass":
        return STAGES[0]
    if ck.get("02_visual-dna", {}).get("verdict") != "pass":
        return STAGES[1]
    if not ws.passed(pack / "Breakdowns"):
        return STAGES[2]
    if not ws.passed(run / "studies"):
        return STAGES[3]
    return STAGES[4]


def write_progress(preset):
    """progress.md: one line per stage and one per reference per step, so any session can pick up."""
    preset = refs.preset_name(preset)
    if not has_run(preset) or not (ws.PRESETS / preset / "CONTEXT.md").is_file():
        return None
    run, pack, data, ck = refs.run_dir(preset), pack_dir(preset), refs.load(preset), checks(preset)
    nxt = stage_of(preset)
    entries = guide_entries(pack)
    look = (pack / "Lookbook" / "lookbook.md").read_text(encoding="utf-8-sig") if (pack / "Lookbook" / "lookbook.md").is_file() else ""
    palettes = section_text_h3(look)
    L = [f"# Progress: {preset}", "",
         "Generated by `vp preset status` (and by every refs, frames, breakdown and guide command). Never edited by hand.", "",
         f"Next: {nxt}" + ("" if nxt == "done" else f" (`preset-making/stages/{nxt}/CONTEXT.md`)"), "", "## Stages", ""]
    for st in STAGES[:2]:
        c = ck.get(st, {})
        L.append(f"- {st}: " + (f"pass, confirmed by the person {c.get('date', '')}".strip() if c.get("verdict") == "pass" else "not confirmed yet"))
    L.append(f"- 03_breakdowns: {ws.verdict(pack / 'Breakdowns') or 'not checked yet'}")
    L.append(f"- 04_studies: {ws.verdict(run / 'studies') or 'not checked yet'}")
    fm, _ = ws.read_fm(pack / "CONTEXT.md")
    L.append(f"- 05_preset: {ws.verdict(pack) or 'not checked yet'}; status {fm.get('status') or '?'}")
    L += ["", "## References", ""]
    for r in data["refs"]:
        pid = r["id"]
        if r["status"] != "ok":
            L.append(f"- {pid} video: {r['status']} ({r.get('error', '')})")
            continue
        c = refs.counts(preset, pid)
        L.append(f"- {pid} video: ok")
        L.append(f"- {pid} words: " + ("not timed yet" if c["words"] is None else str(c["words"])))
        L.append(f"- {pid} frames: " + ("not made yet" if c["scenes"] is None else f"{c['scenes']} scenes, {c['heroes']} for Figma, {c['more']} more"))
        L.append(f"- {pid} breakdown: {breakdown_state(pack, pid)[0]}")
        L.append(f"- {pid} studies: " + ", ".join(f"{s} {'yes' if study_has(run, s, pid) else 'no'}" for s in STUDIES))
        n = sum(1 for _, e in entries if e.name.startswith(pid + "-"))
        L.append(f"- {pid} guide: {n} entries" + (", marked done" if r.get("guide") == "done" else ", not marked done"))
        L.append(f"- {pid} lookbook palette: {'yes' if pid in palettes else 'no'}")
    (run / "progress.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    return L


def cmd_status(a):
    name = refs.preset_name(a.name)
    pack_dir(name)
    lines = write_progress(name)
    if lines is None:
        fm, _ = ws.read_fm(pack_dir(name) / "CONTEXT.md")
        print(f"{name}: status {fm.get('status')}. Its working folder is gone, so only the pack can be checked: "
              f"python _tools/vp.py preset check {name}")
        return
    print("\n".join(lines[4:]))


def cmd_pass(a):
    name = refs.preset_name(a.name)
    hit = [s for s in STAGES[:2] if s == a.stage or s.startswith(a.stage + "_") or s[3:] == a.stage]
    if len(hit) != 1:
        ws.stop("only stages 01 and 02 are confirmed by the person this way. 03 to 05 are checked by "
                "`vp preset check` and `vp preset register`.")
    if hit[0] == STAGES[0]:
        bad = refs.problems(name)
        if bad or not refs.ok_ids(name):
            ws.stop("stage 01 cannot pass yet:\n  " + "\n  ".join(bad or ["there are no references"]))
    if hit[0] == STAGES[1]:
        if checks(name).get(STAGES[0], {}).get("verdict") != "pass":
            ws.stop("stage 01 is not confirmed yet.")
        run = refs.run_dir(name)
        if not board_files(run) and not board_link(run):
            ws.stop(f"nothing in {ws.rel(run / 'board')}/ yet: it needs the board exports (or a Figma link in board.md).")
        if not sections(name):
            ws.stop(f"{ws.rel(run / 'sections.md')} lists no sections yet. Write the list and confirm it with the person first.")
    ck = checks(name)
    ck[hit[0]] = {"verdict": "pass", "date": ws.today(), "note": a.note}
    ws.write_json(refs.run_dir(name) / "checks.json", ck)
    write_progress(name)
    print(f"{hit[0]}: pass (next = {stage_of(name)})")


# ---------- board ----------

def board_files(run):
    b = run / "board"
    return sorted(f for f in b.iterdir() if f.is_file() and f.suffix.lower() in IMAGES) if b.is_dir() else []


def board_link(run):
    f = run / "board" / "board.md"
    m = re.search(r"https?://\S*figma\.com/\S+", f.read_text(encoding="utf-8-sig")) if f.is_file() else None
    return m.group(0).rstrip(").,>") if m else ""


def sections(preset):
    """Section names from sections.md, in order: the rows of its table whose first cell is a two-digit number."""
    f = refs.run_dir(preset) / "sections.md"
    out = []
    for line in (f.read_text(encoding="utf-8-sig").splitlines() if f.is_file() else []):
        c = cells(line) if line.startswith("|") else []
        if len(c) >= 2 and re.match(r"^\d\d$", c[0]) and c[1]:
            out.append(f"{c[0]} {c[1]}")
    return out


def starts(length):
    """(from, to) of each tile along one side: TILE long and overlapping, or one tile when the side is
    only a little longer than TILE (a second tile would show almost the same picture)."""
    if length <= TILE + OVERLAP:
        return [(0, length)]
    n = math.ceil((length - OVERLAP) / (TILE - OVERLAP))
    return [(x, x + TILE) for x in (round(i * (length - TILE) / (n - 1)) for i in range(n))]


def cmd_tiles(a):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None  # board exports are huge and come from the person, not from the web
    name = refs.preset_name(a.name)
    run = refs.run_dir(name)
    files = board_files(run)
    if not files:
        ws.stop(f"no board export in {ws.rel(run / 'board')}/. It needs one PNG per section, exported from Figma at 1x or 2x.")
    out = run / "board" / "tiles"
    out.mkdir(exist_ok=True)
    for old in out.iterdir():
        if old.is_file() and old.name != ".gitkeep":
            old.unlink()
    L = [f"# Board tiles: {name}", "", "Generated by `vp board tiles`. Never edited by hand. Read each export's overview first, "
         f"then its tiles row by row. Tiles are about {TILE} px a side (never more than {TILE + OVERLAP}) and overlap by at least {OVERLAP} px, so text cut by one edge is whole in the next.", ""]
    for f in files:
        im = Image.open(f).convert("RGB")
        w, h = im.size
        stem = ws.slug(f.stem)
        xs, ys = starts(w), starts(h)
        k = min(1.0, (TILE + OVERLAP) / max(w, h))
        im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS).save(out / f"{stem}_overview.jpg", quality=90)
        L += [f"## {f.name}", "", f"{w}x{h} px, {len(xs) * len(ys)} tile(s) in {len(ys)} row(s) of {len(xs)}. "
              f"Overview: `tiles/{stem}_overview.jpg` (the whole export at {k * 100:.0f}%).", ""]
        if len(xs) * len(ys) > 40:
            L += ["This export is very large. One PNG per section reads better than one PNG of the whole board.", ""]
        for r, (y, y1) in enumerate(ys, 1):
            for c, (x, x1) in enumerate(xs, 1):
                tile = out / f"{stem}_r{r:02d}c{c:02d}.png"
                im.crop((x, y, x1, y1)).save(tile)
                L.append(f"- `tiles/{tile.name}`: from x {x}, y {y}")
        L.append("")
        print(f"{f.name}: {w}x{h} -> {len(xs) * len(ys)} tile(s) + overview")
    (run / "board" / "tiles.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(f"list: {ws.rel(run / 'board' / 'tiles.md')}")


# ---------- board match: the agent sorts the board ----------

def dhash(gray, size=16):
    """A difference hash: size*size bits, stable under scaling and small crops."""
    import cv2
    small = cv2.resize(gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    return (small[:, 1:] > small[:, :-1]).flatten()


def board_regions(img):
    """Rectangles on a board export that hold a picture: everything that differs from the board's background,
    closed into blocks. Returns [(x, y, w, h)] in reading order (rows, then left to right)."""
    import cv2
    import numpy as np
    h, w = img.shape[:2]
    edge = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]]).reshape(-1, 3) // 8
    vals, counts = np.unique(edge, axis=0, return_counts=True)
    bg = vals[counts.argmax()].astype(int) * 8 + 4
    mask = (np.abs(img.astype(int) - bg).max(axis=2) > 18).astype(np.uint8) * 255
    k = max(5, round(min(w, h) / 300))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    found, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    rects = [cv2.boundingRect(c) for c in found]
    big = max(80, round(min(w, h) / 40))
    rects = [r for r in rects if r[2] >= big and r[3] >= big]
    rows = sorted(rects, key=lambda r: r[1])
    out, line = [], []
    for r in rows:   # group into rows by vertical overlap, then left to right
        if line and r[1] > max(q[1] + q[3] * 0.5 for q in line):
            out += sorted(line, key=lambda q: q[0])
            line = []
        line.append(r)
    return out + sorted(line, key=lambda q: q[0])


def cmd_board_match(a):
    import cv2
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    name = refs.preset_name(a.name)
    run = refs.run_dir(name)
    files = board_files(run)
    if not files:
        ws.stop(f"no board export in {ws.rel(run / 'board')}/. Ask the person for a PNG of the board (2x), dropped there.")
    pool = [f for d in ("frames", "frames-more") for f in sorted((run / d).rglob("*"))
            if f.is_file() and f.suffix.lower() in IMAGES]
    if not pool:
        ws.stop(f"no frames in {ws.rel(run / 'frames')}/ to match against. Stage 01 dumps them (`vp frames dump {name} --all`).")
    print(f"hashing {len(pool)} reference frame(s)...")
    hashes = []
    for f in pool:
        g = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_GRAYSCALE)
        if g is not None:
            hashes.append((f, dhash(g)))
    H = np.array([h for _, h in hashes])
    crops = run / "board" / "crops"
    crops.mkdir(exist_ok=True)
    for old in crops.iterdir():
        if old.is_file():
            old.unlink()
    rows, k, unmatched = [], 0, 0
    for f in files:
        img = np.array(Image.open(f).convert("RGB"))[:, :, ::-1].copy()
        regions = board_regions(img)
        print(f"{f.name}: {len(regions)} picture(s) found on the board")
        for x, y, w, h in regions:
            k += 1
            bid = f"B{k:03d}"
            crop = img[y:y + h, x:x + w]
            cv2.imencode(".png", crop)[1].tofile(str(crops / f"{bid}.png"))
            d = (H != dhash(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY))).sum(axis=1)
            order = np.argsort(d)
            j = int(order[0])
            close = [hashes[int(i)][0].relative_to(run).as_posix() for i in order[1:4] if d[int(i)] - d[j] < 4]
            src = hashes[j][0] if d[j] <= 40 else None
            unmatched += src is None
            rows.append({"id": bid, "board": f.name, "box": [x, y, w, h], "crop": f"board/crops/{bid}.png",
                         "source": src.relative_to(run).as_posix() if src else None,
                         "ref": src.relative_to(run).parts[1] if src else None, "distance": int(d[j]),
                         "guess": None if src or d[j] > 64 else hashes[j][0].relative_to(run).as_posix(),
                         "also_close": close if src else []})
    ws.write_json(run / "board" / "match.json", rows)
    L = [f"# Board match: {name}", "",
         "Generated by `vp board match`. Each picture found on the board, its crop, and the reference frame it most "
         "likely is (a difference hash over 256 points: 0 is the same picture; up to 40 is a match, up to 64 a "
         "guess). Read the **source** frame, not the crop: it is the full-resolution original.", "",
         "| Id | Board | Box (x, y, w, h) | Source frame | Ref | Distance | Check |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        src = (f"`{r['source']}`" if r["source"] else
               f"no match (nearest `{r['guess']}`): read the crop" if r["guess"] else "no match: read the crop")
        chk = ("as close: " + ", ".join(f"`{c}`" for c in r["also_close"])) if r["also_close"] else ""
        L.append(f"| {r['id']} | {r['board']} | {', '.join(map(str, r['box']))} | {src} | {r['ref'] or '-'} | "
                 f"{r['distance']} | {chk} |")
    (run / "board" / "match.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} picture(s): {len(rows) - unmatched} matched to a reference frame, {unmatched} not "
          f"-> {ws.rel(run / 'board' / 'match.md')}")


# ---------- breakdown ----------

def cmd_init(a):
    name = refs.preset_name(a.name)
    ref = refs.get(name, a.ref)
    pid, pack, folder = ref["id"], pack_dir(name), refs.ref_dir(name, ref["id"])
    s = refs.source(name, pid)
    words = ws.read_json(folder / "words.json")
    sc = ws.read_json(folder / "scenes.json")
    if words is None or sc is None:
        ws.stop(f"{pid} needs its word timings and its frames first (python _tools/vp.py refs status {name}).")
    out = pack / "Breakdowns" / f"{pid}.md"
    if out.is_file() and not a.force:
        state, _ = breakdown_state(pack, pid)
        ws.stop(f"{ws.rel(out)} already exists ({state}). --force writes it again and loses what was filled in.")
    scenes = sc["scenes"]

    def scene_at(t):
        hit = [x for x in scenes if x["t0"] <= t < x["t1"]]
        return (hit[0] if hit else scenes[-1])["n"]

    title = (ref.get("title") or pid).replace('"', "'")
    L = [f'# {pid} — "{title}"', "",
         f"{s['duration']:.2f} s · {s['frames']:,} frames · {len(scenes)} scene{'s' if len(scenes) != 1 else ''} · word-by-word timeline", "",
         "| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
    for i, w in enumerate(words["words"], 1):
        L.append(f"| {i} | {w['w'].replace('|', '/')} | {w['t0']:.2f} | f{int(round(w['t0'] * s['fps']))} | S{scene_at(w['t0'])} |  |")
    if not words["words"]:  # nobody speaks: one row per scene instead
        for x in scenes:
            L.append(f"| {x['n']} | — | {x['t0']:.2f} | f{x['f0']} | S{x['n']} |  |")
    L += ["", "## Scenes", "", "| SCENE | START | END | FRAMES | STARTS WITH |", "|---|---|---|---|---|"]
    for x in scenes:
        how = "start of the video" if x["n"] == 1 else "camera cut" if x["cut"] else "change inside the shot"
        L.append(f"| S{x['n']} | {x['t0']:.2f} | {x['t1']:.2f} | f{x['f0']}–f{x['f1']} | {how} |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    write_progress(name)
    n = len(words["words"]) or len(scenes)
    print(f"{ws.rel(out)}: {n} rows, last column empty. Sheets to read: {ws.rel(folder / 'sheets')}/")


def lint_breakdowns(preset, problems):
    pack = pack_dir(preset)
    ids = ref_ids(preset)
    if not ids:
        problems.append("there are no references to break down")
    for pid in ids:
        f = pack / "Breakdowns" / f"{pid}.md"
        where = f"Breakdowns/{pid}.md"
        if not f.is_file():
            problems.append(f"{where}: missing (python _tools/vp.py breakdown init {preset} {pid})")
            continue
        lines = [l for l in f.read_text(encoding="utf-8-sig").split("\n## ")[0].splitlines() if l.strip()]
        m = TITLE.match(lines[0]) if lines else None
        if not m or m.group(1) != pid:
            problems.append(f'{where}: line 1 must be  # {pid} — "<title>"')
        if len(lines) < 2 or not STATS.match(lines[1].strip()):
            problems.append(f"{where}: line 2 must be  <seconds> s · <n> frames · <n> scenes · word-by-word timeline")
        table = [cells(l) for l in lines if l.startswith("|")]
        if not table or table[0] != COLS:
            problems.append(f"{where}: the table's columns must be  {' | '.join(COLS)}")
            continue
        rows = [c for c in table[1:] if not set("".join(c)) <= set("-: ")]
        bad = [c for c in rows if len(c) != len(COLS) or not re.match(r"^f\d+$", c[3]) or not re.match(r"^S\d+$", c[4])]
        if bad:
            problems.append(f"{where}: {len(bad)} row(s) do not have the six columns with FRAME like f11 and SCENE like S1 "
                            f"(first: row {bad[0][0] if bad[0] else '?'})")
        empty = [c for c in rows if len(c) == len(COLS) and not c[-1]]
        if not rows:
            problems.append(f"{where}: the table has no rows")
        elif empty:
            problems.append(f"{where}: {len(empty)} of {len(rows)} rows have nothing under WHAT IS ON SCREEN "
                            f"(first: row {empty[0][0]}; write — when nothing changes)")
    return len(ids)


# ---------- inspiration guide ----------

def guide_entries(pack):
    """[(section folder, entry folder)] in reading order."""
    g = pack / "Inspiration Guide"
    out = []
    for sec in sorted(d for d in g.iterdir() if d.is_dir()) if g.is_dir() else []:
        out += [(sec, e) for e in sorted(d for d in sec.iterdir() if d.is_dir())]
    return out


def note_field(text, name):
    m = re.search(rf"^\**{name}:\**\s*(.*?)\s*$", text, re.M)
    return m.group(1) if m else None


def note_body(text):
    """What happens, written by the agent: everything after the Keyframe line."""
    m = re.search(r"^\**Keyframe:\**.*$", text, re.M)
    return text[m.end():].strip() if m else ""


def one_line(text):
    flat = re.sub(r"\s+", " ", "\n".join(l for l in text.splitlines() if not l.strip().startswith(("TODO", "<!--")))).strip()
    first = re.split(r"(?<=[.;])\s", flat, maxsplit=1)[0]
    return (first[:157] + "...") if len(first) > 160 else first


def write_guide_index(preset):
    pack = pack_dir(preset)
    g = pack / "Inspiration Guide"
    g.mkdir(exist_ok=True)
    entries = guide_entries(pack)
    L = ["<!-- generated by `vp guide index`; do not edit -->", f"# Inspiration Guide: {refs.preset_name(preset)}", ""]
    secs_ = sorted({s for s, _ in entries}, key=lambda p: p.name)
    L.append(f"{len(secs_)} section{'s' if len(secs_) != 1 else ''} · {len(entries)} entr{'ies' if len(entries) != 1 else 'y'}. "
             "Each entry is a folder with `still.png` (the design), `strip.jpg` (the move, frame by frame) and `notes.md`. "
             "Choose here, then open only the entries chosen.")
    for sec in secs_:
        mine = [e for s, e in entries if s == sec]
        L += ["", f"## {sec.name} · {len(mine)} entr{'ies' if len(mine) != 1 else 'y'}", ""]
        for e in mine:
            m = ENTRY.match(e.name)
            notes = (e / "notes.md").read_text(encoding="utf-8-sig") if (e / "notes.md").is_file() else ""
            link = urllib.parse.quote(f"{sec.name}/{e.name}/notes.md")
            eid, nm = (f"{m.group(1)}-A{m.group(2)}", m.group(3)) if m else (e.name, "")
            L.append(f"- [{eid}]({link}) · {sec.name} · {nm} · {one_line(note_body(notes)) or 'not described yet'}")
    text = "\n".join(L) + "\n"
    (g / "_index.md").write_text(text, encoding="utf-8", newline="\n")
    return text, len(entries)


def cmd_guide_add(a):
    import frames
    name = refs.preset_name(a.name)
    ref = refs.get(name, a.ref)
    pid, pack, folder = ref["id"], pack_dir(name), refs.ref_dir(name, ref["id"])
    s = refs.source(name, pid)
    if not (0 <= a.start < a.end <= s["duration"] + 0.05):
        ws.stop(f"--from and --to must lie inside the reference (0 to {s['duration']:.2f} s), with from before to.")
    key = a.key if a.key is not None else a.end
    if not (a.start <= key <= a.end):
        ws.stop("--key must lie between --from and --to: it is the frame where the design is complete.")
    sec = re.sub(r"\s+", " ", a.section).strip()
    m = SECTION.match(sec)
    if not m:
        ws.stop('--section is a number and a name, for example "02 Body Text Design".')
    g = pack / "Inspiration Guide"
    g.mkdir(exist_ok=True)
    have = {d.name for d in g.iterdir() if d.is_dir()}
    if sec not in have:
        clash = [h for h in have if h[:2] == sec[:2] or h[3:].lower() == sec[3:].lower()]
        if clash:
            ws.stop(f'there is already a section "{clash[0]}". Use that exact name, or pick another number.')
        if sec not in sections(name) and not a.new_section:
            ws.stop(f'"{sec}" is not in {ws.rel(refs.run_dir(name) / "sections.md")}. Sections there: '
                    f"{', '.join(sections(name)) or 'none'}. For a kind of motion the board does not have, add --new-section.")
    label = re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*]', " ", a.entry_name)).strip(" .")
    if not label:
        ws.stop("--name needs a few words that say what the move is.")
    taken = [int(ENTRY.match(e.name).group(2)) for _, e in guide_entries(pack) if ENTRY.match(e.name) and e.name.startswith(pid + "-")]
    eid = f"{pid}-A{max(taken, default=0) + 1:02d}"
    entry = g / sec / f"{eid} {label}"
    entry.mkdir(parents=True)
    fps = s["fps"]
    f0, f1 = int(round(a.start * fps)), min(int(round(a.end * fps)), max(0, s["frames"] - 1))
    video = refs.video(name, pid)
    kf = frames.save_sharpest(video, s, int(round(key * fps)), entry / "still.png", spread=1, png=True)
    nums, used = frames.make_strip(video, s, a.start, a.end, entry / "strip.jpg")
    words = (ws.read_json(folder / "words.json") or {}).get("words", [])
    said = " ".join(w["w"] for w in words if a.start <= w["t0"] < a.end)
    notes = [f"# {eid} — {label}", "",
             f"**Category:** {m.group(2)}",
             f"**Source:** {pid} · frames {f0}–{f1} ({secs(a.start)}–{secs(a.end)} s)",
             f"**Words:** " + (f'"{said}"' if said else "— (nothing is said)"),
             f"**Keyframe:** f{kf}", "",
             "TODO: what happens, read from still.png and strip.jpg: each element, its size in px, its colour as hex, "
             "the frames it moves over and the curve it moves on.", ""]
    (entry / "notes.md").write_text("\n".join(notes), encoding="utf-8", newline="\n")
    write_guide_index(name)
    write_progress(name)
    print(f"{ws.rel(entry)}/")
    print(f"  still.png  f{kf} (sharpest of the frames around {secs(key)} s)")
    print(f"  strip.jpg  {len(nums)} frames, f{nums[0]}-f{nums[-1]}, {used:.3g} a second")
    print(f"  notes.md   Category, Source, Words and Keyframe are filled in; write what happens under them.")


def cmd_guide_index(a):
    name = refs.preset_name(a.name)
    _, n = write_guide_index(name)
    write_progress(name)
    print(f"{ws.rel(pack_dir(name) / 'Inspiration Guide' / '_index.md')}: {n} entries")


def cmd_guide_done(a):
    name = refs.preset_name(a.name)
    data = refs.load(name)
    pid = refs.get(name, a.ref)["id"]
    n = sum(1 for _, e in guide_entries(pack_dir(name)) if e.name.startswith(pid + "-"))
    if not n:
        ws.stop(f"{pid} has no guide entry yet.")
    next(r for r in data["refs"] if r["id"] == pid)["guide"] = "done"
    refs.save(name, data)
    write_progress(name)
    print(f"{pid}: guide marked done ({n} entr{'y' if n == 1 else 'ies'})")


def lint_guide(preset, problems):
    pack = pack_dir(preset)
    g = pack / "Inspiration Guide"
    entries = guide_entries(pack)
    seen = {}
    for sec in sorted(d for d in g.iterdir() if d.is_dir()) if g.is_dir() else []:
        if not SECTION.match(sec.name):
            problems.append(f'Inspiration Guide/{sec.name}: a section folder is a number and a name, like "02 Body Text Design"')
    for sec, e in entries:
        where = f"Inspiration Guide/{sec.name}/{e.name}"
        m = ENTRY.match(e.name)
        if not m:
            problems.append(f'{where}: an entry folder is named like "P03-A06 Mask-rise serif + khaki box"')
            continue
        eid = f"{m.group(1)}-A{m.group(2)}"
        if eid in seen:
            problems.append(f"{where}: {eid} is used twice (also in {seen[eid]})")
        seen[eid] = sec.name
        for fn in ("still.png", "strip.jpg", "notes.md"):
            if not (e / fn).is_file() or (e / fn).stat().st_size == 0:
                problems.append(f"{where}: {fn} is missing")
        if not (e / "notes.md").is_file():
            continue
        text = (e / "notes.md").read_text(encoding="utf-8-sig")
        for field in ("Category", "Source", "Words", "Keyframe"):
            if not note_field(text, field):
                problems.append(f"{where}/notes.md: no {field}: line")
        cat, src, kf = note_field(text, "Category"), note_field(text, "Source"), note_field(text, "Keyframe")
        sm = SECTION.match(sec.name)
        if cat and sm and cat != sm.group(2):
            problems.append(f'{where}/notes.md: Category is "{cat}" but the entry sits in "{sec.name}"')
        if src and not re.match(rf"^{m.group(1)} · frames \d+–\d+ \([\d.]+–[\d.]+ s\)$", src):
            problems.append(f"{where}/notes.md: Source must read  {m.group(1)} · frames 141–217 (4.7–7.23 s)")
        if kf and not re.match(r"^f\d+$", kf):
            problems.append(f"{where}/notes.md: Keyframe must read like f212")
        if not filled(note_body(text)):
            problems.append(f"{where}/notes.md: nothing is written under the Keyframe line yet")
    for pid in ref_ids(preset):
        if not any(k.startswith(pid + "-") for k in seen):
            problems.append(f"Inspiration Guide: no entry from {pid}")
    idx = g / "_index.md"
    if not idx.is_file():
        problems.append(f"Inspiration Guide/_index.md: missing (python _tools/vp.py guide index {preset})")
    else:
        current = idx.read_text(encoding="utf-8-sig")
        fresh, _ = write_guide_index(preset)
        if current != fresh:
            idx.write_text(fresh, encoding="utf-8", newline="\n")  # generated, so bringing it up to date is not an edit
    return len(entries), len({s for s, _ in entries})


# ---------- lookbook, rule book, skill file, record ----------

def section_text_h3(text):
    """{first word of each '### ' heading under '## Colour palettes': its block}."""
    out, on, cur = {}, False, None
    for line in text.splitlines():
        if line.startswith("## "):
            on, cur = line[3:].strip().lower().startswith(("colour palette", "color palette")), None
        elif on and line.startswith("### "):
            cur = line[4:].strip().split(" ")[0]
            out[cur] = ""
        elif on and cur:
            out[cur] += line + "\n"
    return out


def lint_lookbook(preset, problems):
    pack = pack_dir(preset)
    f = pack / "Lookbook" / "lookbook.md"
    if not f.is_file():
        problems.append("Lookbook/lookbook.md: missing")
        return 0, 0
    text = f.read_text(encoding="utf-8-sig")
    heads = [l[3:].strip().lower() for l in text.splitlines() if l.startswith("## ")]
    for want in ("colour palettes", "font styles", "textures"):
        if want not in heads:
            problems.append(f'Lookbook/lookbook.md: no "## {want.capitalize()}" section')
    pal = section_text_h3(text)
    for pid in ref_ids(preset):
        if pid not in pal:
            problems.append(f"Lookbook/lookbook.md: no palette for {pid} (a  ### {pid} — <who or what>  block under Colour palettes)")
        elif len(set(h.upper() for h in HEX.findall(pal[pid]))) < 3:
            problems.append(f"Lookbook/lookbook.md: {pid}'s palette has fewer than three hex colours (about five, each with its role)")
    fonts, cur = {}, None
    on = False
    for line in text.splitlines():
        if line.startswith("## "):
            on, cur = line[3:].strip().lower() == "font styles", None
        elif on and line.startswith("### "):
            cur = line[4:].strip()
            fonts[cur] = ""
        elif on and cur:
            fonts[cur] += line + "\n"
    if "font styles" in heads and not fonts:
        problems.append("Lookbook/lookbook.md: Font styles lists no font (a  ### <font>  block with its sample crop and its reference)")
    for name, block in fonts.items():
        if not re.search(r"!\[[^\]]*\]\([^)]+\)", block):
            problems.append(f'Lookbook/lookbook.md: font "{name}" has no sample crop (python _tools/vp.py frames crop ...)')
        if not re.search(r"\bP\d\d\b", block):
            problems.append(f'Lookbook/lookbook.md: font "{name}" does not say which reference it came from')
    if "textures" in heads and not filled(section_text(text, "Textures")):
        problems.append('Lookbook/lookbook.md: Textures is empty (list them, or write that the references use none)')
    return len(pal), len(fonts)


def lint_rulebook(preset, problems):
    f = pack_dir(preset) / "rulebook.md"
    if not f.is_file():
        problems.append("rulebook.md: missing")
        return 0
    nums = [int(m.group(1)) for l in body_lines(f.read_text(encoding="utf-8-sig")) if (m := re.match(r"^(\d+)\.\s+\S", l))]
    if nums != list(range(1, len(nums) + 1)):
        problems.append("rulebook.md: rules must be numbered 1, 2, 3 ... in one run across all groups, so a plan can cite \"rule 13\"")
    if len(nums) < MIN_RULES:
        problems.append(f"rulebook.md: {len(nums)} numbered rule(s); a rule book has at least {MIN_RULES}")
    return len(nums)


def lint_skill(preset, problems):
    pack = pack_dir(preset)
    f = pack / "SKILL.md"
    if not f.is_file():
        problems.append("SKILL.md: missing")
        return
    fm, body = ws.read_fm(f)
    if fm.get("name") != pack.name:
        problems.append(f"SKILL.md: frontmatter name must be {pack.name}")
    if not fm.get("description") or fm["description"].startswith("TODO"):
        problems.append("SKILL.md: frontmatter description is not written")
    for head in ("What this pack holds", "Editing logic"):
        if not filled(section_text(body, head)):
            problems.append(f'SKILL.md: the "## {head}" section is missing or empty')


def lint_record(preset, problems):
    pack = pack_dir(preset)
    fm, _ = ws.read_fm(pack / "CONTEXT.md")
    if fm.get("type") != "preset":
        problems.append("CONTEXT.md: frontmatter type must be preset")
    for key in ("title", "created"):
        if not fm.get(key):
            problems.append(f"CONTEXT.md: frontmatter {key} is empty")
    if not fm.get("description") or fm["description"].startswith("TODO"):
        problems.append("CONTEXT.md: frontmatter description is empty (one line on the look: it is what the preset menu shows)")
    if fm.get("status") not in ("draft", "ready"):
        problems.append("CONTEXT.md: frontmatter status must be draft or ready")
    if fm.get("format") and fm["format"] not in FORMATS:
        problems.append(f"CONTEXT.md: frontmatter format must be one of {', '.join(FORMATS)}")
    return fm


def lint_sound_guide(preset, problems, notes):
    """Sound Guide/NN <moment>/: excerpt.wav (listen-only, from a reference) and notes.md naming the Earshot sound."""
    root = pack_dir(preset) / "Sound Guide"
    entries = sorted(d for d in root.iterdir() if d.is_dir()) if root.is_dir() else []
    if not entries:
        notes.append("Sound Guide is empty: the sound study (`vp refs sound`) has not been turned into entries, so the "
                     "planning page offers no sound options from this preset.")
        return 0
    for d in entries:
        where = f"Sound Guide/{d.name}"
        if not SECTION.match(d.name):
            problems.append(f"{where}: folder name must be 'NN <moment>'")
        if not (d / "excerpt.wav").is_file():
            problems.append(f"{where}: excerpt.wav is missing (the reference's own sound, listen-only)")
        n = d / "notes.md"
        if not n.is_file():
            problems.append(f"{where}: notes.md is missing")
            continue
        body = n.read_text(encoding="utf-8")
        for f in ("Reference", "Earshot"):
            if not re.search(rf"^\*\*{f}:\*\*\s*\S", body, re.M):
                problems.append(f"{where}/notes.md: the **{f}:** line is empty")
    return len(entries)


def lint_leftovers(preset, problems):
    pack = pack_dir(preset)
    for f in [pack / "SKILL.md", pack / "rulebook.md", pack / "Lookbook" / "lookbook.md"]:
        if f.is_file():
            n = sum(1 for l in body_lines(f.read_text(encoding="utf-8-sig")) if l.strip().startswith("TODO"))
            if n:
                problems.append(f"{f.relative_to(pack).as_posix()}: {n} TODO line(s) left from the template")


def lint_links(preset, problems):
    pack = pack_dir(preset)
    for f in sorted(pack.rglob("*.md")):
        fence = False
        for line in f.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if line.lstrip().startswith(("```", "~~~")):
                fence = not fence
            if fence:
                continue
            for m in LINK.finditer(line):
                t = m.group(1)[1:-1] if m.group(1).startswith("<") else m.group(1)
                if re.match(r"^[a-z]+:", t) or t.startswith("#") or "{" in t:
                    continue
                if not (f.parent / urllib.parse.unquote(t.split("#")[0])).exists():
                    problems.append(f"{f.relative_to(pack).as_posix()}: link does not resolve: {t}")


def lint_studies(preset, problems):
    run = refs.run_dir(preset)
    ids = refs.ok_ids(preset)
    for s in STUDIES:
        f = run / "studies" / f"{s}.md"
        if not f.is_file():
            problems.append(f"studies/{s}.md: missing")
            continue
        text = f.read_text(encoding="utf-8-sig")
        gone = [pid for pid in ids if not filled(section_text(text, pid))]
        if gone:
            problems.append(f"studies/{s}.md: no section for {', '.join(gone)} (a  ## {gone[0]}  heading with what was found)")
        if not filled(section_text(text, ACROSS)):
            problems.append(f'studies/{s}.md: "## {ACROSS}" is not written yet (it comes last, from the sections above)')
    return len(ids)


def write_verdict(folder, problems, summary, notes=()):
    first = "pass" if not problems else f"fail: {len(problems)} problem{'s' if len(problems) != 1 else ''}; first: {problems[0]}"
    L = [first, "", f"{summary} Checked {ws.today()} by `vp preset check`."]
    L += [""] + [f"- {p}" for p in problems] if problems else []
    L += [""] + [f"note: {n}" for n in notes] if notes else []
    (folder / "check.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    for p in problems:
        print(f"- {p}")
    for n in notes:
        print(f"note: {n}")
    print(first if not problems else f"fail: {len(problems)} problem{'s' if len(problems) != 1 else ''}")
    print(f"written: {ws.rel(folder / 'check.md')}")


def lint_pack(preset):
    """Every problem in a pack, plus the counts and notes for the verdict."""
    problems, notes = [], []
    lint_record(preset, problems)
    n_refs = lint_breakdowns(preset, problems)
    n_entries, n_secs = lint_guide(preset, problems)
    n_pal, n_fonts = lint_lookbook(preset, problems)
    n_rules = lint_rulebook(preset, problems)
    lint_skill(preset, problems)
    n_sounds = lint_sound_guide(preset, problems, notes)
    pack = pack_dir(preset)
    if not (pack / "sound.md").is_file():
        problems.append("sound.md: missing")
    elif ws.read_fm(pack / "sound.md")[0].get("status") != "filled":
        notes.append("sound.md is unfilled: the sound stage gets no guidance from this preset until it is written.")
    lint_leftovers(preset, problems)
    lint_links(preset, problems)
    summary = (f"{n_refs} references, {n_entries} guide entries in {n_secs} sections, {n_pal} palettes, {n_fonts} fonts, "
               f"{n_rules} rules, {n_sounds} sound guide entries.")
    return problems, notes, summary, n_refs


def cmd_check(a):
    name = refs.preset_name(a.name)
    pack = pack_dir(name)
    if a.breakdowns:
        problems = []
        n = lint_breakdowns(name, problems)
        (pack / "Breakdowns").mkdir(exist_ok=True)
        write_verdict(pack / "Breakdowns", problems, f"{n} breakdowns.")
    elif a.studies:
        problems = []
        n = lint_studies(name, problems)
        write_verdict(refs.run_dir(name) / "studies", problems, f"Three studies over {n} references.")
    else:
        problems, notes, summary, _ = lint_pack(name)
        write_verdict(pack, problems, summary, notes)
        fm, _ = ws.read_fm(pack / "CONTEXT.md")
        if problems and fm.get("status") == "ready":
            ws.write_fm(pack / "CONTEXT.md", {"status": "draft"})
            reindex()
            print(f"{name} was ready and no longer passes: it is back to draft and out of the preset menu until it is registered again.")
    write_progress(name)
    return 1 if problems else 0


def cmd_register(a):
    name = refs.preset_name(a.name)
    pack = pack_dir(name)
    problems, notes, summary, n_refs = lint_pack(name)
    write_verdict(pack, problems, summary, notes)
    if problems:
        ws.stop(f"{name} is not registered: its check fails. Fix the problems above, then run this again.")
    ws.write_fm(pack / "CONTEXT.md", {"status": "ready", "references": n_refs})
    reindex()
    write_progress(name)
    print(f"registered: {name} is ready and in the preset menu ({ws.rel(ws.PRESETS / '_index.md')}).")


def main(group, argv):
    ap = argparse.ArgumentParser(prog=f"vp {group}", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    argv = refs.flags_first(argv, {"--note", "--ref", "--from", "--to", "--key", "--section", "--name", "--format"})
    if group == "preset":
        p = sub.add_parser("list")
        p.add_argument("--format", choices=FORMATS)
        p = sub.add_parser("set")
        p.add_argument("client")
        p.add_argument("project")
        p.add_argument("name")
        for cmd in ("new", "status", "register"):
            p = sub.add_parser(cmd)
            p.add_argument("name")
            if cmd == "new":
                p.add_argument("--format", default="9x16")
        p = sub.add_parser("pass")
        p.add_argument("name")
        p.add_argument("stage")
        p.add_argument("--note", default="")
        p = sub.add_parser("check")
        p.add_argument("name")
        p.add_argument("--breakdowns", action="store_true")
        p.add_argument("--studies", action="store_true")
        a = ap.parse_args(argv)
        return {"list": cmd_list, "set": cmd_set, "new": cmd_new, "status": cmd_status, "pass": cmd_pass,
                "check": cmd_check, "register": cmd_register}[a.cmd](a)
    if group == "board":
        for cmd in ("tiles", "match"):
            p = sub.add_parser(cmd)
            p.add_argument("name")
        a = ap.parse_args(argv)
        return {"tiles": cmd_tiles, "match": cmd_board_match}[a.cmd](a)
    if group == "breakdown":
        p = sub.add_parser("init")
        p.add_argument("name")
        p.add_argument("ref")
        p.add_argument("--force", action="store_true")
        return cmd_init(ap.parse_args(argv))
    if group == "guide":
        p = sub.add_parser("add")
        p.add_argument("name")
        p.add_argument("--ref", required=True)
        p.add_argument("--from", dest="start", type=float, required=True)
        p.add_argument("--to", dest="end", type=float, required=True)
        p.add_argument("--key", type=float)
        p.add_argument("--section", required=True)
        p.add_argument("--name", dest="entry_name", required=True)
        p.add_argument("--new-section", action="store_true")
        for cmd in ("index", "done"):
            p = sub.add_parser(cmd)
            p.add_argument("name")
            if cmd == "done":
                p.add_argument("ref")
        a = ap.parse_args(argv)
        return {"add": cmd_guide_add, "index": cmd_guide_index, "done": cmd_guide_done}[a.cmd](a)
