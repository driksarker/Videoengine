"""Clients, projects, raw clips, the route, status and recorded checks (stages 01-03 and the gates).

    vp client list
    vp client add "<Client Name>" [--language en]
    vp project list "<client>"
    vp project new "<client>" "<project name>" [--date YYYY-MM-DD]
    vp clips add "<client>" "<project>" <file or folder> [...]      copies; originals are never touched
    vp clips scan "<client>" "<project>"                            re-index after files were dropped in by hand
    vp format list | show "<client>" "<project>"
    vp route detect "<client>" "<project>"                          the input aspect, read from the raw clips
    vp route set "<client>" "<project>" --input 9x16|16x9 --output 9x16|16x9 --silences manual|agent [--target SECONDS]
    vp route show "<client>" "<project>"
    vp status ["<client>" ["<project>"]]
    vp check pass|fail "<client>" "<project>" <stage> [--note "..."]   the person's verdict, recorded
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import ws

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".mxf"}
AUDIO = {".wav", ".mp3", ".m4a", ".aac", ".flac"}


def reindex(*folders):
    """Regenerate _index.md files. They are never edited by hand."""
    dirs = [str(f) for f in folders if Path(f).is_dir()]
    if dirs:
        subprocess.run([sys.executable, "-I", str(ws.ROOT / "_tools" / "index.py"), *dirs], capture_output=True)


def formats():
    return sorted((ws.SHARED / "formats").glob("*.md"))


def next_stage(pdir):
    """What this project needs next, from what exists on disk.

    vertical / horizontal: 05_prep, then 06_preset, then 07 to 11.
    repurpose (16:9 in, 9:16 shorts out): the parent runs 04_hooks and is done once its shorts exist; each short is
    a child project (`parent:` in its record) that starts at 05_prep on the parent's raw clips.
    """
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    clips_dir = ws.raw_clips_dir(pdir)
    if not any(f.suffix.lower() in VIDEO | AUDIO for f in clips_dir.glob("*")) if clips_dir.is_dir() else True:
        return "02_raw-clips"
    if not fm.get("route") or not fm.get("format"):
        return "03_route"
    if fm.get("route") == "repurpose" and not fm.get("parent"):
        return "done" if ws.passed(pdir / "04_hooks") else "04_hooks"
    if not ws.passed(pdir / "05_prep"):
        return "05_prep"
    if not fm.get("preset"):
        return "06_preset"
    for st in ws.PROJECT_STAGES[2:]:
        if not ws.passed(pdir / st):
            return st
    return "done"


def children(pdir):
    """The shorts spawned from a repurpose project by hook fishing."""
    out = []
    for p in ws.projects(pdir.parent):
        fm, _ = ws.read_fm(p / "CONTEXT.md")
        if fm.get("parent") == pdir.name:
            out.append(p)
    return out


def refresh(pdir):
    """Keep the record's one status line true, and the generated indexes with it."""
    st = next_stage(pdir)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    if fm.get("status") != st:
        ws.write_fm(pdir / "CONTEXT.md", {"status": st})
    reindex(pdir.parent, ws.CLIENTS)
    return st


def cmd_client(a):
    if a.cmd == "list":
        all_ = ws.clients()
        if not all_:
            print("No clients yet. Add one: python _tools/vp.py client add \"<Client Name>\"")
            return
        print("| # | Client | Projects | Latest project | Next |")
        print("|---|---|---|---|---|")
        for i, c in enumerate(all_, 1):
            ps = ws.projects(c)
            last = ps[-1] if ps else None
            print(f"| {i} | {c.name} | {len(ps)} | {last.name if last else '-'} | {next_stage(last) if last else '-'} |")
        return
    name = ws.safe_name(a.name)
    if any(c.name.lower() == name.lower() for c in ws.clients()):
        ws.stop(f"client '{name}' already exists.")
    dest = ws.CLIENTS / name
    ws.stamp("client", dest, {"client": name, "date": ws.today(), "language": a.language})
    (dest / "raw-clips").mkdir(exist_ok=True)
    reindex(ws.CLIENTS)
    print(f"added client: {ws.rel(dest)}/")
    if name != a.name.strip():
        print(f"note: the folder is '{name}' (characters Windows or the tools reject were removed from '{a.name.strip()}').")


def cmd_project(a):
    cdir = ws.client_dir(a.client)
    if a.cmd == "list":
        ps = ws.projects(cdir)
        if not ps:
            print(f"{cdir.name} has no projects yet.")
            return
        print(f"| # | Project ({cdir.name}) | Route | Format | Preset | Next |")
        print("|---|---|---|---|---|---|")
        for i, p in enumerate(ps, 1):
            fm, _ = ws.read_fm(p / "CONTEXT.md")
            route = (fm.get("route") or "-") + (f" (short of {fm['parent']})" if fm.get("parent") else "")
            print(f"| {i} | {p.name} | {route} | {fm.get('format') or '-'} | {fm.get('preset') or '-'} | {refresh(p)} |")
        return
    date = a.date or ws.today()
    s = ws.slug(a.name)
    dest = cdir / f"{date}_{s}"
    if any(p.name[11:] == s for p in ws.projects(cdir)):
        ws.stop(f"{cdir.name} already has a project named '{s}'. Continue it, or pick another name.")
    ws.stamp("project", dest, {"client": cdir.name, "project": a.name.strip(), "slug": s, "date": date, "folder": dest.name})
    (cdir / "raw-clips" / dest.name).mkdir(parents=True, exist_ok=True)
    refresh(dest)
    print(f"new project: {ws.rel(dest)}/")
    print(f"raw clips go in: {ws.rel(cdir / 'raw-clips' / dest.name)}/")


def index_clips(clips_dir):
    files = sorted(f for f in clips_dir.iterdir() if f.is_file() and f.suffix.lower() in VIDEO | AUDIO)
    lines = [f"# Raw clips: {clips_dir.name}", "",
             "Generated by `vp clips add` / `vp clips scan`. These are copies; the originals stay where they were.", "",
             "| # | File | Length | Size | fps | MB | Notes |", "|---|---|---|---|---|---|---|"]
    for i, f in enumerate(files, 1):
        p = ws.probe(f)
        size = f"{p['width']}x{p['height']}" if "width" in p else "audio"
        notes = []
        if p.get("variable_fps"):
            notes.append("variable frame rate")
        if "width" in p and p["width"] > p["height"]:
            notes.append("horizontal")
        if not p["audio"]:
            notes.append("no audio")
        lines.append(f"| {i} | `{f.name}` | {ws.clock(p['duration'])} | {size} | {p.get('fps', '-')} | "
                     f"{p['size_bytes'] / 1e6:.1f} | {', '.join(notes)} |")
    (clips_dir / "clips.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return files


def cmd_clips(a):
    pdir = ws.project_dir(a.client, a.project)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    if fm.get("raw_from"):
        ws.stop(f"{pdir.name} is a short cut from {fm['raw_from']}: it uses that project's raw clips. Add clips there.")
    clips_dir = ws.raw_clips_dir(pdir)
    clips_dir.mkdir(parents=True, exist_ok=True)
    if a.cmd == "add":
        sources = []
        for raw in a.paths:
            p = Path(raw.strip('"')).expanduser()
            if p.is_dir():
                sources += sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in VIDEO | AUDIO)
            elif p.is_file():
                sources.append(p)
            else:
                ws.stop(f"nothing at {raw}. Give a file or a folder that exists.")
        if not sources:
            ws.stop("no video or audio files found in what was given.")
        free = shutil.disk_usage(clips_dir).free
        need = sum(f.stat().st_size for f in sources)
        if need > free - 2e9:
            ws.stop(f"not enough disk space: the clips need {need / 1e9:.1f} GB and {free / 1e9:.1f} GB is free.")
        for f in sources:
            target = clips_dir / f.name
            if target.exists() and target.stat().st_size == f.stat().st_size:
                print(f"already here: {f.name}")
                continue
            if target.exists():
                target = clips_dir / f"{f.stem}-{len(list(clips_dir.glob(f.stem + '*')))}{f.suffix}"
            shutil.copy2(f, target)
            print(f"copied: {f.name} ({f.stat().st_size / 1e6:.1f} MB)")
    files = index_clips(clips_dir)
    refresh(pdir)
    print(f"{len(files)} clip(s) in {ws.rel(clips_dir)}/ ; index: {ws.rel(clips_dir / 'clips.md')}")


def cmd_format(a):
    fs = formats()
    if a.cmd == "list":
        for f in fs:
            fm, _ = ws.read_fm(f)
            print(f"{f.stem}: {fm.get('label', '')} ({fm.get('width')}x{fm.get('height')}, {fm.get('fps')} fps)")
        print(f"{len(fs)} format(s). " + ("One only: use it and tell the person; do not ask."
                                         if len(fs) == 1 else "More than one: ask the person which."))
        return
    pdir = ws.project_dir(a.client, a.project)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    print(f"format: {fm.get('format') or 'not set'}" + (f" (input {fm['input_format']})" if fm.get("input_format") else ""))


def clip_aspects(clips_dir):
    """{'16x9': n, '9x16': n} over the video clips in a raw-clips folder."""
    n = {"16x9": 0, "9x16": 0}
    for f in sorted(clips_dir.glob("*")) if clips_dir.is_dir() else []:
        if f.suffix.lower() in VIDEO:
            p = ws.probe(f)
            if "width" in p:
                n["16x9" if p["width"] > p["height"] else "9x16"] += 1
    return n


def cmd_route(a):
    pdir = ws.project_dir(a.client, a.project)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    if a.cmd == "detect":
        n = clip_aspects(ws.raw_clips_dir(pdir))
        if not sum(n.values()):
            ws.stop(f"no video clips for {pdir.name} yet (stage 02).")
        guess = max(n, key=n.get)
        print(f"clips: {n['9x16']} vertical, {n['16x9']} horizontal -> input looks like {guess.replace('x', ':')}")
        if n["9x16"] and n["16x9"]:
            print("note: the clips are mixed. Ask the person which the video is made from.")
        return
    if a.cmd == "set":
        if fm.get("parent"):
            ws.stop(f"{pdir.name} is a short spawned by hook fishing; its route was set by its parent {fm['parent']}.")
        names = [f.stem for f in formats()]
        for v in (a.input, a.output):
            if v not in names:
                ws.stop(f"no format '{v}'. Formats: {', '.join(names)}.")
        route = next((r for r, io in ws.ROUTES.items() if io == (a.input, a.output)), None)
        if not route:
            ws.stop(f"{a.input} in, {a.output} out is not a route. A 9:16 clip cannot become 16:9. "
                    f"Routes: " + ", ".join(f"{r} ({i} -> {o})" for r, (i, o) in ws.ROUTES.items()) + ".")
        own = route == "vertical" and a.silences == "manual"   # a hand-cut clip: stage 05 measures it, then asks
        if route != "horizontal" and not own and not a.target:
            ws.stop("--target SECONDS is needed: how long the 9:16 video (or each short) should be.")
        if own and not a.target:
            print("note: the person cut this clip themselves, so no length is asked now: stage 05 measures it and asks then.")
        if route == "horizontal" and a.target:
            print("note: a 16:9 video keeps its length; --target is recorded but stage 05 does not cut to it.")
        ws.write_fm(pdir / "CONTEXT.md", {"input_format": a.input, "format": a.output, "route": route,
                                          "silences": a.silences, "target_seconds": f"{a.target:g}" if a.target else ""})
        fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    print(f"route: {fm.get('route') or 'not set'}; input {fm.get('input_format') or '-'}; output {fm.get('format') or '-'}; "
          f"silences cut by {fm.get('silences') or '-'}; target {fm.get('target_seconds') or '-'} s; next = {refresh(pdir)}")


def cmd_status(a):
    cs = [ws.client_dir(a.client)] if a.client else ws.clients()
    if not cs:
        print("No clients yet.")
        return
    for c in cs:
        ps = [ws.project_dir(c.name, a.project)] if a.project else ws.projects(c)
        print(f"## {c.name}" + ("" if ps else "  (no projects)"))
        for p in ps:
            fm, _ = ws.read_fm(p / "CONTEXT.md")
            nxt = refresh(p)
            clips_dir = ws.raw_clips_dir(p)
            n = len([f for f in clips_dir.glob("*") if f.suffix.lower() in VIDEO | AUDIO]) if clips_dir.is_dir() else 0
            print(f"- {p.name}: next = {nxt}; clips {n}; route {fm.get('route') or '-'}; format {fm.get('format') or '-'}; "
                  f"target {fm.get('target_seconds') or '-'} s; preset {fm.get('preset') or '-'}"
                  + (f"; short of {fm['parent']}" if fm.get("parent") else ""))
            kids = children(p)
            if kids:
                print(f"    shorts: {', '.join(k.name for k in kids)}")
            for st in ws.PROJECT_STAGES:
                v = ws.verdict(p / st)
                made = any(f.name != ".gitkeep" for f in (p / st).iterdir()) if (p / st).is_dir() else False
                if v or made:
                    print(f"    {st}: {v or 'output exists, not checked yet'}")


def cmd_check(a):
    pdir = ws.project_dir(a.client, a.project)
    hit = [s for s in ws.PROJECT_STAGES if s == a.stage or s.startswith(a.stage + "_") or s[3:] == a.stage]
    if len(hit) != 1:
        ws.stop(f"no stage '{a.stage}'. Stages with a recorded check: {', '.join(ws.PROJECT_STAGES)}.")
    if a.cmd == "fail" and not a.note:
        ws.stop("a fail needs --note saying why.")
    (pdir / hit[0]).mkdir(exist_ok=True)
    ws.write_check(pdir / hit[0], a.cmd == "pass", a.note or "")
    print(f"{hit[0]}: {ws.verdict(pdir / hit[0])}  (next = {refresh(pdir)})")


def main(group, argv):
    ap = argparse.ArgumentParser(prog=f"vp {group}", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if group == "status":
        ap.add_argument("client", nargs="?")
        ap.add_argument("project", nargs="?")
        return cmd_status(ap.parse_args(argv))
    sub = ap.add_subparsers(dest="cmd", required=True)
    if group == "client":
        sub.add_parser("list")
        p = sub.add_parser("add")
        p.add_argument("name")
        p.add_argument("--language", default="auto")
        return cmd_client(ap.parse_args(argv))
    if group == "project":
        p = sub.add_parser("list")
        p.add_argument("client")
        p = sub.add_parser("new")
        p.add_argument("client")
        p.add_argument("name")
        p.add_argument("--date")
        return cmd_project(ap.parse_args(argv))
    if group == "clips":
        p = sub.add_parser("add")
        p.add_argument("client")
        p.add_argument("project")
        p.add_argument("paths", nargs="+")
        p = sub.add_parser("scan")
        p.add_argument("client")
        p.add_argument("project")
        return cmd_clips(ap.parse_args(argv))
    if group == "format":
        sub.add_parser("list")
        p = sub.add_parser("show")
        p.add_argument("client")
        p.add_argument("project")
        return cmd_format(ap.parse_args(argv))
    if group == "route":
        for name in ("detect", "set", "show"):
            p = sub.add_parser(name)
            p.add_argument("client")
            p.add_argument("project")
            if name == "set":
                p.add_argument("--input", required=True)
                p.add_argument("--output", required=True)
                p.add_argument("--silences", choices=["manual", "agent"], required=True)
                p.add_argument("--target", type=float, help="seconds: the video's length, or each short's. Not needed "
                                                            "for 16:9 kept 16:9, or for a 9:16 clip the person cut themselves")
        return cmd_route(ap.parse_args(argv))
    if group == "check":
        for name in ("pass", "fail"):
            p = sub.add_parser(name)
            p.add_argument("client")
            p.add_argument("project")
            p.add_argument("stage")
            p.add_argument("--note", default="")
        return cmd_check(ap.parse_args(argv))
