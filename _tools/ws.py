"""Workspace helpers shared by every vp module: paths, records, checks, running tools.

Nothing here is specific to one stage. Paths are always passed to tools as arguments (never
through a shell string), so client names with spaces are safe.
"""
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENTS = ROOT / "clients"
PRESETS = ROOT / "presets"
RUNS = ROOT / "preset-making" / "runs"
SHARED = ROOT / "_shared"
TEMPLATES = ROOT / "_templates"
RUNTIME = ROOT / "_runtime"

# Output folders inside a project, in pipeline order. Stages 01-03 and 06 write the project record instead.
# 04_hooks runs only on the repurpose route (16:9 in, 9:16 shorts out); its shorts become child projects.
PROJECT_STAGES = ["04_hooks", "05_prep", "07_plan", "08_captions", "09_storyboard", "10_scenes", "11_sound"]
ROUTES = {"vertical": ("9x16", "9x16"), "horizontal": ("16x9", "16x9"), "repurpose": ("16x9", "9x16")}

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def stop(msg):
    """End the command with a plain reason. Every refusal in vp goes through here."""
    sys.exit(f"stop: {msg}")


def today():
    return datetime.date.today().isoformat()


def slug(text):
    """Lowercase, hyphenated, ASCII: for project and preset folder names."""
    s = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    if not s:
        stop(f"'{text}' has no letters or digits to make a folder name from.")
    return s


def safe_name(text):
    """A client's name as a folder: kept as typed, minus what Windows and the tools reject."""
    s = re.sub(r'[<>:"/\\|?*%&\'`^$!;=,\[\]{}()#@+~]', " ", text)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if not s:
        stop(f"'{text}' has nothing left once unsafe characters are removed.")
    return s


# ---------- records (flat YAML frontmatter) ----------

def read_fm(path):
    """Frontmatter of a markdown file as a dict of strings, plus the body."""
    text = Path(path).read_text(encoding="utf-8-sig")
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).splitlines():
        k = re.match(r"^([\w-]+):\s*(.*?)\s*$", line)
        if k:
            fm[k.group(1)] = k.group(2).strip("\"'")
    return fm, text[m.end():]


def write_fm(path, updates):
    """Set frontmatter keys in place, keeping the order, the other keys and the body."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        stop(f"{rel(path)} has no frontmatter to update.")
    lines, seen = [], set()
    for line in m.group(1).splitlines():
        k = re.match(r"^([\w-]+):", line)
        if k and k.group(1) in updates:
            lines.append(f"{k.group(1)}: {updates[k.group(1)]}")
            seen.add(k.group(1))
        else:
            lines.append(line)
    lines += [f"{k}: {v}" for k, v in updates.items() if k not in seen]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + text[m.end():], encoding="utf-8", newline="\n")


def stamp(template, dest, values):
    """Copy a template folder to dest, filling {{placeholders}} in text files. A new unit of work is a copy."""
    src = TEMPLATES / template
    if not src.is_dir():
        stop(f"no template _templates/{template}/.")
    if dest.exists() and any(dest.iterdir()):
        stop(f"{rel(dest)} already exists.")
    for f in sorted(src.rglob("*")):
        target = dest / f.relative_to(src)
        if f.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if f.name == ".gitkeep":
            continue
        if f.suffix.lower() in {".md", ".json", ".ts", ".tsx", ".txt", ".html"}:
            text = f.read_text(encoding="utf-8")
            for k, v in values.items():
                text = text.replace("{{" + k + "}}", str(v))
            target.write_text(text, encoding="utf-8", newline="\n")
        else:
            shutil.copy2(f, target)


def rel(path):
    """A path as the person reads it: from the workspace root, forward slashes."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


# ---------- clients and projects ----------

def clients():
    return sorted(d for d in CLIENTS.iterdir() if d.is_dir() and (d / "CONTEXT.md").is_file()) if CLIENTS.is_dir() else []


def client_dir(name):
    """Find a client by folder name, case-insensitively; a unique partial match also works."""
    all_ = clients()
    exact = [d for d in all_ if d.name.lower() == name.strip().lower()]
    if exact:
        return exact[0]
    part = [d for d in all_ if name.strip().lower() in d.name.lower()]
    if len(part) == 1:
        return part[0]
    names = ", ".join(d.name for d in all_) or "none yet"
    stop(f"no client '{name}'" + (" (several match)" if part else "") + f". Clients: {names}. Add one: vp client add \"<name>\".")


def projects(cdir):
    return sorted(d for d in cdir.iterdir() if d.is_dir() and re.match(r"^\d{4}-\d{2}-\d{2}_", d.name) and (d / "CONTEXT.md").is_file())


def project_dir(client, project):
    """Find a project by its dated folder name, or by the name after the date (unique)."""
    cdir = client_dir(client)
    all_ = projects(cdir)
    want = project.strip().lower()
    hit = [d for d in all_ if d.name.lower() == want] or [d for d in all_ if d.name[11:].lower() == slug(want)]
    if len(hit) == 1:
        return hit[0]
    names = ", ".join(d.name for d in all_) or "none yet"
    stop(f"no project '{project}' for {cdir.name}" + (" (several match; use the dated name)" if hit else "") + f". Projects: {names}.")


def raw_clips_dir(pdir):
    """A project's raw clips. A short spawned by hook fishing uses its parent's clips (`raw_from:` in its record)."""
    pdir = Path(pdir)
    fm, _ = read_fm(pdir / "CONTEXT.md")
    return pdir.parent / "raw-clips" / (fm.get("raw_from") or pdir.name)


# ---------- checks (the gates) ----------

def verdict(folder):
    """First line of a folder's check.md: 'pass', 'fail: why', or None when there is no check yet."""
    p = Path(folder) / "check.md"
    if not p.is_file():
        return None
    lines = p.read_text(encoding="utf-8-sig").strip().splitlines()
    return lines[0].strip() if lines else None


def passed(folder):
    return (verdict(folder) or "").lower() == "pass"


def require_pass(pdir, stage):
    """Refuse to go on until an earlier stage's check says pass."""
    v = verdict(pdir / stage)
    if (v or "").lower() != "pass":
        why = "has no check.md yet" if v is None else f"says '{v}'"
        stop(f"{stage} {why} for {pdir.name}. Its check must pass first (stages/{stage}/CONTEXT.md).")


def write_check(folder, ok, note=""):
    """Record a check. A person's approval is written by the agent only after the person gives it."""
    first = "pass" if ok else f"fail: {note or 'see below'}"
    body = first + "\n" + (f"\n{note}\n" if ok and note else "") + f"\n{today()}\n"
    (Path(folder) / "check.md").write_text(body, encoding="utf-8", newline="\n")


# ---------- tools ----------

def tool(name):
    """An executable from PATH, or a clear stop."""
    exe = shutil.which(name)
    if not exe:
        stop(f"'{name}' is not on PATH. Run: python _tools/vp.py doctor")
    return exe


def run(cmd, check=True, capture=False, cwd=None):
    """Run a tool with an argument list (no shell). Returns the CompletedProcess."""
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=capture, encoding="utf-8" if capture else None,
                       errors="replace" if capture else None)
    if check and r.returncode:
        tail = (r.stderr or "").strip().splitlines()[-6:] if capture else []
        stop(f"{Path(cmd[0]).stem} failed (exit {r.returncode})" + (":\n  " + "\n  ".join(tail) if tail else "."))
    return r


def probe(path):
    """Width, height, fps, duration, frame count and whether there is audio, from ffprobe."""
    r = run([tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path], capture=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(d.get("format", {}).get("duration") or 0)
    out = {"duration": round(dur, 3), "audio": bool(a), "size_bytes": int(d.get("format", {}).get("size") or 0)}
    if v:
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = float(num) / float(den) if float(den) else 0.0
        rnum, rden = (v.get("r_frame_rate") or "0/1").split("/")
        rfps = float(rnum) / float(rden) if float(rden) else 0.0
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            rot = int(sd.get("rotation", rot) or rot)
        w, h = int(v["width"]), int(v["height"])
        if abs(rot) in (90, 270):
            w, h = h, w
        out.update({"width": w, "height": h, "fps": round(fps, 3), "r_fps": round(rfps, 3),
                    "frames": int(v.get("nb_frames") or round(dur * fps)), "codec": v.get("codec_name", ""),
                    "variable_fps": abs(fps - rfps) > 0.01})
    return out


def read_json(path, default=None):
    p = Path(path)
    if not p.is_file():
        return default
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def clock(t):
    """Seconds as m:ss.s for people."""
    return f"{int(t // 60)}:{t % 60:04.1f}"
