"""Download a video link (YouTube, Instagram, TikTok: anything yt-dlp reads) to a local mp4.

    python _tools/fetch.py <link> <folder> [--stem video] [--cookies-from-browser NAME]

`fetch()` never ends the program: it returns what happened, so a caller working through a list of
links can record a failure and carry on. Cookies are read from a browser only when the caller passes
`cookies_from_browser`, which a contract allows only after the person has said yes to it.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

# best picture up to 1080 on the short side, H.264 when the site offers it, always one mp4
FORMAT_SORT = "res:1080,vcodec:h264"


def is_link(s):
    return bool(re.match(r"^https?://", str(s).strip(), re.I))


def reason(stderr):
    """The line of yt-dlp's output that says why it failed, short enough to put in a table."""
    lines = [l.strip() for l in (stderr or "").splitlines() if l.strip()]
    errors = [l for l in lines if l.startswith("ERROR")]
    text = (errors[-1] if errors else (lines[-1] if lines else "yt-dlp gave no reason"))
    return re.sub(r"\s+", " ", re.sub(r"^ERROR:\s*", "", text))[:300]


def fetch(link, folder, stem="video", cookies_from_browser=None):
    """Download link to folder/<stem>.mp4. Returns {"ok", "path", "title", "uploader", "link", "error"}."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {"ok": False, "path": None, "title": "", "uploader": "", "link": link, "error": ""}
    exe = shutil.which("yt-dlp")
    if not exe:
        out["error"] = "yt-dlp is not on PATH (run: python _tools/vp.py doctor)"
        return out
    cmd = [exe, "-S", FORMAT_SORT, "--no-playlist", "--merge-output-format", "mp4", "--write-info-json",
           "--no-progress", "-o", str(folder / f"{stem}.%(ext)s")]
    if cookies_from_browser:
        cmd += ["--cookies-from-browser", cookies_from_browser]
    cmd.append(link)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    except subprocess.TimeoutExpired:
        out["error"] = "the download took longer than 30 minutes and was stopped"
        return out
    info = folder / f"{stem}.info.json"
    if info.exists():
        try:
            j = json.loads(info.read_text(encoding="utf-8"))
            out.update(title=j.get("title") or "", uploader=j.get("uploader") or j.get("channel") or "",
                       link=j.get("webpage_url") or link)
        except ValueError:
            pass
        info.unlink()
    mp4 = folder / f"{stem}.mp4"
    if r.returncode != 0 or not mp4.exists():
        for leftover in folder.glob(f"{stem}.*"):  # part files of a download that did not finish
            if leftover.suffix.lower() in {".part", ".ytdl", ".webm", ".m4a", ".mkv", ".mp4"}:
                leftover.unlink(missing_ok=True)
        out["error"] = reason(r.stderr)
        return out
    out.update(ok=True, path=mp4)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("link")
    ap.add_argument("folder")
    ap.add_argument("--stem", default="video")
    ap.add_argument("--cookies-from-browser", dest="cookies")
    a = ap.parse_args()
    r = fetch(a.link, a.folder, a.stem, a.cookies)
    if not r["ok"]:
        sys.exit(f"stop: could not download {a.link}: {r['error']}")
    print(f"{r['title']} -> {r['path']}")


if __name__ == "__main__":
    main()
