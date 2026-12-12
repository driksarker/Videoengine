"""Check that this PC has what the workspace needs.

    vp doctor [--whisper <media file>]

Prints one line per requirement: ok, or what is missing and how to get it. Exit 1 when something the
pipeline cannot run without is missing. --whisper also times every word of the first 10 seconds of a
media file, to prove transcription runs and to show whether it ran on the GPU.
"""
import argparse
import importlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import ws


def version(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        out = (r.stdout or r.stderr or "").strip().splitlines()
        return out[0] if r.returncode == 0 and out else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp doctor", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--whisper", metavar="MEDIA")
    a = ap.parse_args(argv)
    bad = []

    def line(name, ok, detail, fix="", needed=True):
        print(f"{'ok  ' if ok else ('MISS' if needed else 'note')}  {name}: {detail}" + (f"  -> {fix}" if fix and not ok else ""))
        if not ok and needed:
            bad.append(name)

    import sys
    line("python", sys.version_info[:2] >= (3, 10), sys.version.split()[0] + (" (.venv)" if ".venv" in sys.prefix else " (not the workspace .venv)"),
         "py -3.12 -m venv .venv; .venv/Scripts/python -m pip install -r requirements.txt")
    for mod, pip in (("numpy", "numpy"), ("PIL", "pillow"), ("cv2", "opencv-python-headless"), ("faster_whisper", "faster-whisper")):
        try:
            m = importlib.import_module(mod)
            line(mod, True, getattr(m, "__version__", "installed"))
        except Exception as e:
            line(mod, False, f"not importable ({type(e).__name__})", f".venv/Scripts/python -m pip install {pip}")
    cuda = importlib.util.find_spec("nvidia")
    libs = sorted({b.parent.name for base in (cuda.submodule_search_locations if cuda else []) for b in Path(base).glob("*/bin")})
    line("CUDA libraries for Whisper", {"cublas", "cudnn"} <= set(libs), ", ".join(libs) or "none",
         ".venv/Scripts/python -m pip install nvidia-cublas-cu12 \"nvidia-cudnn-cu12==9.*\" (without them Whisper runs on the CPU, slowly)", needed=False)
    gpu = version(["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader"])
    line("GPU", bool(gpu), gpu or "no NVIDIA GPU seen", "transcription will use the CPU", needed=False)

    for exe, arg, fix in (("ffmpeg", "-version", "winget install Gyan.FFmpeg"), ("ffprobe", "-version", "winget install Gyan.FFmpeg"),
                          ("yt-dlp", "--version", "winget install yt-dlp.yt-dlp"), ("node", "--version", "install Node.js 20 or newer"),
                          ("npm", "--version", "comes with Node.js")):
        path = shutil.which(exe)
        v = version([path, arg]) if path else None
        line(exe, bool(v), (v or "not on PATH")[:70], fix)

    engine = ws.RUNTIME / "remotion"
    pkg = ws.read_json(engine / "node_modules" / "remotion" / "package.json")
    line("Remotion engine", bool(pkg), f"remotion {pkg['version']}" if pkg else "not installed",
         "cd _runtime/remotion; npm install")

    ear = shutil.which("earshot") or next((str(f) for f in [Path.home() / ".local" / "bin" / "earshot.exe"] if f.is_file()), None)
    if not ear:
        line("Earshot", False, "not installed (not on PATH, not in ~/.local/bin)", "uv tool install \"earshot[mcp] @ git+https://github.com/Leonxlnx/earshot\"")
    else:
        r = subprocess.run([ear, "doctor", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        info = None
        try:
            info = json.loads(r.stdout)
        except ValueError:
            pass
        if info:
            ex = info.get("extras", {})
            line("Earshot", True, f"{info.get('earshot', '?')}, bank of {info.get('bank', {}).get('sounds', '?')} sounds")
            line("Earshot listening tools", bool(ex.get("listen")), "on" if ex.get("listen") else "off",
                 "see stages/11_sound/CONTEXT.md; without them loudness is measured with ffmpeg and judged by ear", needed=False)
        else:
            line("Earshot", True, (version([ear, "--version"]) or "installed") + " (doctor --json not readable)")

    free = shutil.disk_usage(ws.ROOT).free / 1e9
    line("disk", free > 10, f"{free:.0f} GB free on {ws.ROOT.drive}", "free some space: footage, frame dumps and renders are large")
    longest = max((len(str(p)) for p in ws.ROOT.rglob("*") if "node_modules" not in p.parts and ".venv" not in p.parts), default=0)
    line("path length", longest < 240, f"longest path {longest} characters", "shorten a client or project name: Windows stops at 260", needed=False)

    if a.whisper:
        import time
        import transcribe
        with tempfile.TemporaryDirectory() as tmp:
            cut = Path(tmp) / "ten.wav"
            ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-i", a.whisper, "-t", "10", "-vn", "-ac", "1", "-ar", "16000", cut])
            t = time.time()
            data = transcribe.words(cut)
            said = " ".join(w["w"] for w in data["words"][:14])
            line("Whisper", bool(data["words"]), f"{len(data['words'])} words in {time.time() - t:.0f} s on {data['device']} ({data['model']}): \"{said}...\"")

    print()
    print("All required tools are present." if not bad else f"Missing: {', '.join(bad)}.")
    return 1 if bad else 0
