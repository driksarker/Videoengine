"""vp: the one command every stage contract names.

    python _tools/vp.py <group> <command> [arguments]

Run it from the workspace root. It restarts itself inside .venv when started with another Python,
so `python`, `py` or the venv's own interpreter all work. Each group lives in its own module and
only that module is loaded.

    doctor                         check the tools this workspace needs
    status [client] [project]      where every project stands, read from disk
    client   list | add            the clients shelf
    project  list | new            a client's dated project folders
    clips    add | scan            raw clips for a project
    format   list | show          the formats, and a project's output format
    route    detect | set | show   the input aspect, the output, who cuts silences, the target length
    hooks    words | build | spawn hook fishing: a long 16:9 video into 9:16 shorts (child projects)
    preset   list | set | new | status | pass | check | register
    refs     add | status | title | drop | sound   a preset's reference videos, and their sound study
    frames   dump | grab | strip | pick | palette | crop   frames for Figma and for the study
    board    tiles | match         cut a board export into tiles; link each tile to its source frame
    breakdown init                 a reference's word-by-word table
    guide    add | index | done    Inspiration Guide entries
    prep     words | accept | cut | frame
    plan     build | open | stop | check
    build    init | words | check  the project's Remotion entry, word indices, timeline check
    captions split | sheet         first-pass caption pages, the caption design sheet
    storyboard build               key-moment stills and the sheet
    scene    <beat>                one scene: still, pair sheet, clip
    render   draft | picture       the draft, and the full-quality picture
    studio                         Remotion Studio for a project
    sound    audit | find | set | kit | sfx | music | mix | master | lint | verify
    check    pass | fail           record a person's verdict for a stage
"""
import importlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

GROUPS = {
    "doctor": "doctor",
    "status": "intake", "client": "intake", "project": "intake", "clips": "intake", "format": "intake", "route": "intake",
    "check": "intake",
    "hooks": "hooks",
    "preset": "presets", "board": "presets", "breakdown": "presets", "guide": "presets",
    "refs": "refs",
    "frames": "frames",
    "prep": "prep",
    "plan": "plan",
    "build": "build", "captions": "build", "storyboard": "build", "scene": "build", "render": "build", "studio": "build",
    "sound": "sound",
}


def in_venv():
    venv = ROOT / ".venv"
    try:
        return Path(sys.prefix).resolve() == venv.resolve()
    except OSError:
        return False


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    group = argv[0]
    if group not in GROUPS:
        sys.exit(f"stop: no command group '{group}'. Run: python _tools/vp.py help")
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    if not in_venv() and py.is_file() and os.environ.get("VP_NO_REEXEC") != "1":
        return subprocess.call([str(py), str(Path(__file__).resolve()), *argv], env={**os.environ, "VP_NO_REEXEC": "1"})
    sys.path.insert(0, str(HERE))
    os.chdir(ROOT)
    mod = importlib.import_module(GROUPS[group])
    return mod.main(group, argv[1:]) or 0


if __name__ == "__main__":
    sys.exit(main())
