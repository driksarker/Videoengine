"""A preset's reference videos: download or copy each into its own numbered folder and time every word.

    vp refs add <preset> <link|file|folder> [...] [--cookies-from-browser NAME] [--no-words] [--cpu]
    vp refs add <preset> --inbox                  take in files dropped as inbox/P07.mp4 for failed links
    vp refs add <preset>                          time the words of any reference still missing them
    vp refs status <preset>                       the reference table; rewrites refs.md and progress.md
    vp refs title <preset> Pxx "<title>"          name a reference that came in without a title
    vp refs drop <preset> Pxx --why "<reason>"    leave a reference out of the study (its number is kept)

Each reference lands in preset-making/runs/<preset>/references/Pxx/ as video.mp4, source.json,
words.json and transcript.md. Numbers follow the order given and never change: a link that fails
keeps its number and is filled later from inbox/. The same input given twice is skipped; a link
that failed before is tried again in its own slot. refs.json is the state; refs.md is generated.
"""
import argparse
import re
import shutil
from pathlib import Path

import fetch
import ws

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
LOW, HIGH = 10, 20  # how many references the method asks for


def flags_first(argv, with_value=()):
    """Move --options in front of the plain arguments (after the command word), so they may be typed anywhere.
    argparse alone rejects a plain argument that follows an option when the list before it could be empty."""
    if not argv:
        return argv
    flags, plain, i = [], [], 1
    while i < len(argv):
        x = argv[i]
        if x.startswith("--"):
            flags.append(x)
            if x in with_value and i + 1 < len(argv):
                i += 1
                flags.append(argv[i])
        else:
            plain.append(x)
        i += 1
    return [argv[0]] + flags + plain


def preset_name(text):
    """Folder name of a preset: lowercase with hyphens. A leading underscore (a throwaway) is kept."""
    t = text.strip()
    return ("_" if t.startswith("_") else "") + ws.slug(t)


def run_dir(preset, must=True):
    d = ws.RUNS / preset_name(preset)
    if must and not (d / "refs.json").is_file():
        ws.stop(f"no preset run '{preset_name(preset)}'. Start one: python _tools/vp.py preset new \"{preset}\"")
    return d


def load(preset):
    return ws.read_json(run_dir(preset) / "refs.json", {"preset": preset_name(preset), "refs": []})


def save(preset, data):
    ws.write_json(run_dir(preset) / "refs.json", data)


def ref_dir(preset, pid):
    return run_dir(preset) / "references" / pid


def pid_of(text):
    m = re.match(r"^[Pp](\d{1,2})$", text.strip())
    if not m:
        ws.stop(f"'{text}' is not a reference id. They look like P03.")
    return f"P{int(m.group(1)):02d}"


def get(preset, pid, ok=True):
    """One reference's entry from refs.json, or a clear stop."""
    pid = pid_of(pid)
    hit = [r for r in load(preset)["refs"] if r["id"] == pid]
    if not hit:
        ws.stop(f"{preset_name(preset)} has no reference {pid}. See: python _tools/vp.py refs status {preset_name(preset)}")
    if ok and hit[0]["status"] != "ok":
        ws.stop(f"{pid} is '{hit[0]['status']}', so there is no video to work on.")
    return hit[0]


def ok_ids(preset):
    return [r["id"] for r in load(preset)["refs"] if r["status"] == "ok"]


def source(preset, pid):
    return ws.read_json(ref_dir(preset, pid) / "source.json", {})


def video(preset, pid):
    v = ref_dir(preset, pid) / "video.mp4"
    if not v.is_file():
        ws.stop(f"{ws.rel(v)} is missing.")
    return v


# ---------- taking references in ----------

def expand(inputs):
    """Links stay links; a folder becomes its video files in name order; a file stays a file.
    Anything that is none of these stops the command before a number is given out."""
    out = []
    for raw in inputs:
        x = raw.strip().strip('"')
        p = Path(x).expanduser()
        if fetch.is_link(x):
            out.append(("link", x))
        elif p.is_dir():
            vids = sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in VIDEO)
            if not vids:
                ws.stop(f"no video files in {p}.")
            out += [("file", str(f.resolve())) for f in vids]
        elif p.is_file() and p.suffix.lower() in VIDEO:
            out.append(("file", str(p.resolve())))
        elif re.match(r"^(www\.)?[\w-]+(\.[\w-]+)+/\S+$", x) and not p.exists():
            out.append(("link", "https://" + x))
        else:
            ws.stop(f"'{raw}' is not a link, a video file or a folder of videos. Nothing was added.")
    return out


def place_file(src, folder):
    """Put a local video at folder/video.mp4: a copy when it is an mp4, otherwise a re-encode. Returns an error or ''."""
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / "video.mp4"
    if src.suffix.lower() == ".mp4":
        shutil.copy2(src, dest)
        return ""
    r = ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", src, "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", dest], check=False, capture=True)
    if r.returncode or not dest.exists():
        dest.unlink(missing_ok=True)
        return "ffmpeg could not read the file: " + ((r.stderr or "").strip().splitlines() or ["no reason given"])[-1][:200]
    return ""


def describe(preset, ref):
    """Measure the video that just landed and write source.json. Returns an error or ''."""
    folder = ref_dir(preset, ref["id"])
    try:
        p = ws.probe(folder / "video.mp4")
    except SystemExit as e:
        return f"ffprobe could not read the video ({e})"
    if "width" not in p or p["duration"] <= 0:
        return "the file has no video picture in it"
    ws.write_json(folder / "source.json", {
        "id": ref["id"], "input": ref["input"], "kind": ref["kind"], "title": ref["title"], "uploader": ref.get("uploader", ""),
        "link": ref.get("link", ""), "width": p["width"], "height": p["height"], "fps": p["fps"], "duration": p["duration"],
        "frames": p["frames"], "audio": p["audio"], "variable_fps": p["variable_fps"], "codec": p["codec"]})
    return ""


def acquire(preset, ref, cookies=None):
    """Download or copy one reference. Sets ref['status'] to ok or failed; never stops the batch."""
    folder = ref_dir(preset, ref["id"])
    if ref["kind"] == "link":
        r = fetch.fetch(ref["input"], folder, "video", cookies)
        ref["title"] = r["title"] or ref.get("title", "")
        ref["uploader"], ref["link"] = r["uploader"], r["link"]
        err = "" if r["ok"] else r["error"]
    else:
        src = Path(ref["input"])
        ref["title"] = ref.get("title") or src.stem
        err = place_file(src, folder) if src.is_file() else "the file is no longer there"
    err = err or describe(preset, ref)
    ref["status"], ref["error"] = ("failed", err) if err else ("ok", "")
    if err:
        (folder / "video.mp4").unlink(missing_ok=True)
    return not err


def time_words(preset, ref, cpu=False):
    """words.json and transcript.md for one reference. References have music under the voice, so VAD is on."""
    folder = ref_dir(preset, ref["id"])
    if (folder / "words.json").is_file():
        return
    if not source(preset, ref["id"]).get("audio"):
        ws.write_json(folder / "words.json", {"language": None, "model": None, "device": None, "words": [],
                                              "note": "the video has no audio track"})
        print(f"{ref['id']}: no audio track, so no words")
        return
    import transcribe
    print(f"{ref['id']}: timing every word ...")
    try:
        data, notes = transcribe.transcribe_to(folder / "video.mp4", folder, f"{ref['id']} {ref['title']}".strip(),
                                               language="auto", vad=True, cpu=cpu)
        ref.pop("words_error", None)
        print(f"{ref['id']}: {len(data['words'])} words ({data['device']})"
              + (f", {notes} unsure word(s) listed in transcript.md" if notes else ""))
    except SystemExit as e:  # transcribe ends the program when Whisper cannot run at all
        ref["words_error"] = str(e)[:200]
        print(f"{ref['id']}: words not timed ({e}). Run the same command again later.")


def inbox_files(preset):
    box = run_dir(preset) / "inbox"
    return {pid_of(f.stem): f for f in sorted(box.glob("*")) if f.is_file() and f.suffix.lower() in VIDEO
            and re.match(r"^[Pp]\d{1,2}$", f.stem)} if box.is_dir() else {}


def fill_from_inbox(preset, data):
    """A file dropped as inbox/P07.mp4 becomes reference P07. The dropped file is moved, never deleted."""
    found = inbox_files(preset)
    if not found:
        print(f"nothing to take in: {ws.rel(run_dir(preset) / 'inbox')}/ holds no file named like P07.mp4.")
    by_id = {r["id"]: r for r in data["refs"]}
    filled = []
    for pid, f in found.items():
        ref = by_id.get(pid)
        if not ref:
            print(f"{f.name}: there is no reference {pid} waiting. Add it as a file instead: vp refs add {data['preset']} \"<path>\"")
            continue
        if ref["status"] == "ok":
            print(f"{f.name}: {pid} already has its video; left in the inbox untouched.")
            continue
        folder = ref_dir(preset, pid)
        folder.mkdir(parents=True, exist_ok=True)
        if f.suffix.lower() == ".mp4":
            shutil.move(str(f), str(folder / "video.mp4"))
            err = ""
        else:
            err = place_file(f, folder)
            if not err:
                shutil.move(str(f), str(folder / f"dropped{f.suffix.lower()}"))
        ref["title"] = ref.get("title") or pid
        err = err or describe(preset, ref)
        if err:
            ref["error"] = f"inbox file: {err}"
            print(f"{pid}: the dropped file could not be used ({err}).")
            continue
        ref.update(status="ok", error="", filled_from="inbox")
        for stale in ("scenes.json", "words.json"):  # anything left from an earlier video in this slot
            (folder / stale).unlink(missing_ok=True)
        filled.append(ref)
        print(f"{pid}: filled from the inbox" + ("" if ref["title"] != pid else
              f". It has no title yet: python _tools/vp.py refs title {data['preset']} {pid} \"<title>\""))
        save(preset, data)
    return filled


def cmd_add(a):
    preset = preset_name(a.preset)
    data = load(preset)
    untimed = [r for r in data["refs"] if r["status"] == "ok" and not (ref_dir(preset, r["id"]) / "words.json").is_file()]
    if not a.inputs and not a.inbox and not untimed:
        ws.stop("give at least one link, file or folder, or --inbox.")
    todo = expand(a.inputs)
    by_input = {r["input"]: r for r in data["refs"]}
    for kind, value in todo:
        ref = by_input.get(value)
        if ref and ref["status"] == "ok":
            print(f"{ref['id']}: already here, skipped ({value})")
            continue
        if ref and ref["status"] == "dropped":
            print(f"{ref['id']}: was dropped ({ref.get('error', '')}), skipped ({value})")
            continue
        if ref:
            print(f"{ref['id']}: trying again ({value})")
        else:
            ref = {"id": f"P{len(data['refs']) + 1:02d}", "input": value, "kind": kind, "status": "failed", "title": "",
                   "error": "not fetched yet", "added": ws.today()}
            data["refs"].append(ref)
            by_input[value] = ref
            print(f"{ref['id']}: {value}")
        save(preset, data)  # the number is taken before the download, so a crash cannot shift it
        if acquire(preset, ref, a.cookies):
            s = source(preset, ref["id"])
            print(f"{ref['id']}: ok, {s['duration']} s, {s['width']}x{s['height']}, {s['fps']} fps  \"{ref['title']}\"")
        else:
            print(f"{ref['id']}: FAILED: {ref['error']}")
        save(preset, data)
    if a.inbox:
        fill_from_inbox(preset, data)
    if not a.no_words:
        for ref in data["refs"]:
            if ref["status"] == "ok":
                time_words(preset, ref, a.cpu)
                save(preset, data)
    report(preset)


# ---------- the table ----------

def counts(preset, pid):
    folder = ref_dir(preset, pid)
    words = ws.read_json(folder / "words.json")
    scenes = ws.read_json(folder / "scenes.json")
    states = [s for sc in (scenes or {}).get("scenes", []) for s in sc["states"]]
    return {"words": len(words["words"]) if words else None,
            "scenes": len(scenes["scenes"]) if scenes else None,
            "heroes": sum(1 for s in states if s["k"] == "a") if scenes else None,
            "more": sum(1 for s in states if s["k"] not in ("a", "-")) if scenes else None}


def problems(preset):
    """Why stage 01 is not finished yet, one line per reference that is not ok with frames."""
    data, out = load(preset), []
    run = ws.rel(run_dir(preset))
    for r in data["refs"]:
        if r["status"] == "failed":
            out.append(f"{r['id']} failed ({r['error']}): drop the file as `{run}/inbox/{r['id']}.mp4`, "
                       f"then run `python _tools/vp.py refs add {data['preset']} --inbox`")
        elif r["status"] == "ok":
            c = counts(preset, r["id"])
            if c["words"] is None:
                out.append(f"{r['id']} has no word timings yet: run `python _tools/vp.py refs add {data['preset']}` "
                           "(with nothing after the name it times whatever is missing)")
            if c["scenes"] is None:
                out.append(f"{r['id']} has no frames yet: run `python _tools/vp.py frames dump {data['preset']} {r['id']}`")
    return out


def write_table(preset):
    data = load(preset)
    lines = [f"# References: {data['preset']}", "",
             "Generated by `vp refs add` and `vp refs status` from `refs.json` and each reference's folder. Never edited by hand.", "",
             "| # | Status | Title | Length | Size | fps | Frames | Words | Scenes | Frames for Figma | Source |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    bar = lambda v: str(v).replace("|", "\\|")  # a title with a bar in it must not split the table
    for r in data["refs"]:
        src = r["input"] if r["kind"] == "link" else Path(r["input"]).name
        if r["status"] != "ok":
            lines.append(f"| {r['id']} | **{r['status']}**: {bar(r.get('error', ''))} | {bar(r.get('title', ''))} | - | - | - | - | - | - | - | {src} |")
            continue
        s, c = source(preset, r["id"]), counts(preset, r["id"])
        dash = lambda v: "-" if v is None else str(v)
        heroes = "-" if c["heroes"] is None else f"{c['heroes']} (+{c['more']} more)"
        fps = f"{s['fps']:g}" + (" variable" if s.get("variable_fps") else "")
        lines.append(f"| {r['id']} | ok | {bar(r['title'])} | {s['duration']:.2f} s | {s['width']}x{s['height']} | {fps} | "
                     f"{s['frames']:,} | {dash(c['words'])} | {dash(c['scenes'])} | {heroes} | {src} |")
    (run_dir(preset) / "refs.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return lines[4:]


def report(preset):
    """Rewrite refs.md and progress.md, print the table and what is still missing."""
    import presets
    data = load(preset)
    print()
    print("\n".join(write_table(preset)))
    presets.write_progress(preset)
    live = [r for r in data["refs"] if r["status"] != "dropped"]
    bad = problems(preset)
    print()
    for b in bad:
        print("- " + b)
    if not live:
        print("No references yet.")
    elif not bad:
        print(f"all {len(live)} reference(s) are ok with frames.")
    if live and not LOW <= len(live) <= HIGH:
        print(f"note: {len(live)} reference(s); the method asks for {LOW} to {HIGH}.")
    print(f"table: {ws.rel(run_dir(preset) / 'refs.md')}")
    return not bad and bool(live)


def cmd_status(a):
    report(preset_name(a.preset))


def cmd_title(a):
    preset = preset_name(a.preset)
    data = load(preset)
    ref = next((r for r in data["refs"] if r["id"] == pid_of(a.ref)), None) or get(preset, a.ref, ok=False)
    ref["title"] = re.sub(r"\s+", " ", a.title).strip().replace("|", "/")
    save(preset, data)
    sj = ref_dir(preset, ref["id"]) / "source.json"
    if sj.is_file():
        ws.write_json(sj, {**ws.read_json(sj), "title": ref["title"]})
    write_table(preset)
    print(f"{ref['id']}: \"{ref['title']}\"")


def cmd_drop(a):
    preset = preset_name(a.preset)
    data = load(preset)
    ref = next((r for r in data["refs"] if r["id"] == pid_of(a.ref)), None) or get(preset, a.ref, ok=False)
    ref.update(status="dropped", error=a.why.strip())
    save(preset, data)
    print(f"{ref['id']}: dropped ({a.why.strip()}). Its number stays taken and its files stay where they are.")
    report(preset)


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp refs", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("preset")
    p.add_argument("inputs", nargs="*")
    p.add_argument("--inbox", action="store_true")
    p.add_argument("--cookies-from-browser", dest="cookies", metavar="NAME")
    p.add_argument("--no-words", action="store_true")
    p.add_argument("--cpu", action="store_true")
    p = sub.add_parser("status")
    p.add_argument("preset")
    p = sub.add_parser("title")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("title")
    p = sub.add_parser("drop")
    p.add_argument("preset")
    p.add_argument("ref")
    p.add_argument("--why", required=True)
    a = ap.parse_args(flags_first(argv, {"--cookies-from-browser", "--why"}))
    return {"add": cmd_add, "status": cmd_status, "title": cmd_title, "drop": cmd_drop}[a.cmd](a)
