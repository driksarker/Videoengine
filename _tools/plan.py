"""Stage 07: the planning document. The clip's script beat by beat, three design options per beat from the
preset's Inspiration Guide, and empty boxes where the person plans each scene and pastes reference images.

    vp plan build "<client>" "<project>"                 check plan.json, cut a preview per beat, copy the stills
    vp plan open  "<client>" "<project>" [--no-browser]  start the page in the background and print its address
    vp plan stop  "<client>" "<project>"                 end the page server
    vp plan check "<client>" "<project>"                 which beats are empty, is the look picked; exit 1 if not done

The agent writes <project>/07_plan/plan.json: what it offers (stages/07_plan/references/plan-json.md has the
shape). `build` turns it into page.json, beats/ and stills/. `open` serves _runtime/plan/plan.html on
127.0.0.1 and returns at once; the server keeps running until `stop`. Everything the person does is saved as
they go, by the server and by nothing else:

    07_plan/answers.json   the person's plan per beat, the option they started from, their sound plan per beat and
                           the sound option they started from, the music feel, their look, their images
    07_plan/images/        pasted or dropped images: beat-03-1.png for beat 3, general-1.png for the whole edit
    07_plan/plan.md        the whole plan as text, rewritten on every save: what the agent reads back

No command here writes the person's plan, and `check` never records the stage's check: the agent records it
(`vp check pass ... 07_plan`) only after the person says the plan is done.
"""
import argparse
import datetime
import hashlib
import http.server
import json
import mimetypes
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from types import SimpleNamespace

import ws

PAGE = ws.RUNTIME / "plan" / "plan.html"
KINDS = {"aroll": "A-roll + captions", "overlay": "Overlay on A-roll", "cutaway": "Cut-away scene"}
ROLES = ("special", "shapes", "text", "ground")
IMG_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}
STILL_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
CLIP_EXT = {".mp4", ".webm", ".mov", ".m4v"}
FONT_EXT = {".ttf", ".otf", ".woff", ".woff2"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
SOUND_IDS = ("S1", "S2", "S3")
MAX_IMAGE = 40 * 1024 * 1024
MAX_SAVE = 4 * 1024 * 1024
SENT_END = re.compile(r"[.?!…。！？।؟][\"'”’»)\]]*$")


def stamp(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def context(client, project):
    pdir = ws.project_dir(client, project)
    rec, _ = ws.read_fm(pdir / "CONTEXT.md")
    fmt = {}
    ffile = ws.SHARED / "formats" / f"{rec.get('format') or ''}.md"
    if ffile.is_file():
        f, _ = ws.read_fm(ffile)
        fmt = {"width": int(f.get("width") or 0), "height": int(f.get("height") or 0)}
    preset = rec.get("preset") or ""
    return SimpleNamespace(pdir=pdir, cdir=pdir.parent, out=pdir / "07_plan", prep=pdir / "05_prep", rec=rec, fmt=fmt,
                           preset=preset, preset_dir=(ws.PRESETS / preset) if preset else None,
                           args=f'"{pdir.parent.name}" "{pdir.name}"')


def write_text(path, text):
    """Replace a file in one step, so a reader never sees half of it."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def resolve(p):
    q = Path(str(p))
    return q if q.is_absolute() else ws.ROOT / q


# ---------- build ----------

def validate(plan, words, c):
    """Everything wrong with plan.json, as a list of plain sentences."""
    errs = []
    if not isinstance(plan, dict):
        return ["the file must hold one JSON object"]
    for key in ("answers", "notes", "plan"):
        if key in plan:
            errs.append(f"'{key}' does not belong here: plan.json holds what the agent offers; the person's plan is theirs alone")
    if not str(plan.get("title") or "").strip():
        errs.append("title is missing")
    if c.preset and plan.get("preset") and plan["preset"] != c.preset:
        errs.append(f"preset is '{plan['preset']}' but the project's record says '{c.preset}'")

    look = plan.get("look") or {}
    pals = look.get("palettes") or []
    if not 3 <= len(pals) <= 4:
        errs.append(f"look.palettes needs three or four options, has {len(pals)}")
    if len({p.get("name") for p in pals}) != len(pals):
        errs.append("look.palettes: every palette needs its own name")
    for i, p in enumerate(pals, 1):
        who = f"palette {i} ({p.get('name') or 'no name'})"
        if not str(p.get("name") or "").strip() or not str(p.get("why") or "").strip():
            errs.append(f"{who}: needs a name and a one-line why")
        sw = p.get("swatches") or []
        if sorted(s.get("role", "") for s in sw) != sorted(ROLES):
            errs.append(f"{who}: needs four swatches, one for each role: {', '.join(ROLES)}")
        for s in sw:
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(s.get("hex") or "")):
                errs.append(f"{who}: swatch {s.get('role')} needs a hex colour like #F2E186, has '{s.get('hex')}'")
    fonts = look.get("fonts") or []
    if not fonts:
        errs.append("look.fonts needs at least one of the lookbook's pairings")
    if len({f.get("name") for f in fonts}) != len(fonts):
        errs.append("look.fonts: every pairing needs its own name")
    for i, f in enumerate(fonts, 1):
        who = f"font pairing {i} ({f.get('name') or 'no name'})"
        if not str(f.get("name") or "").strip() or not str(f.get("sample") or "").strip():
            errs.append(f"{who}: needs a name and a sample taken from this clip's words")
        for part in ("regular", "special"):
            v = f.get(part)
            if not isinstance(v, dict) or not str(v.get("family") or "").strip():
                errs.append(f"{who}: {part} needs a family, e.g. {{\"family\": \"Urbanist\", \"weight\": 700}}")
            elif v.get("file") and not (resolve(v["file"]).is_file() and resolve(v["file"]).suffix.lower() in FONT_EXT):
                errs.append(f"{who}: {part}.file is not a font file that exists: {v['file']}")

    beats = plan.get("beats") or []
    if not beats:
        return errs + ["no beats"]
    ids = [b.get("id") for b in beats]
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", str(i or "")) for i in ids) or len(set(ids)) != len(ids):
        errs.append("every beat needs its own id made of letters, digits, - or _ (B01, B02, ...)")
    expect = 0
    for n, b in enumerate(beats, 1):
        who = f"beat {n} ({b.get('id')})"
        if "plan" in b or "images" in b or "used" in b:
            errs.append(f"{who}: plan, images and used are the person's; they never go in plan.json")
        w0, w1 = b.get("w0"), b.get("w1")
        if not (isinstance(w0, int) and isinstance(w1, int) and 0 <= w0 <= w1 < len(words)):
            errs.append(f"{who}: w0 and w1 must be word numbers from 0 to {len(words) - 1} in 05_prep/words.json, with w0 <= w1")
            continue
        if w0 != expect:
            errs.append(f"{who}: starts at word {w0} but the beat before ends at word {expect - 1}; beats cover every word, in order, with no gaps")
        expect = w1 + 1
        for key, real in (("t0", words[w0]["t0"]), ("t1", words[w1]["t1"])):
            if key in b and (not isinstance(b[key], (int, float)) or abs(b[key] - real) > 0.35):
                errs.append(f"{who}: {key} is {b[key]} but its word says {real}; leave t0 and t1 out and build fills them in")
        if b.get("kind") not in KINDS:
            errs.append(f"{who}: kind must be one of {', '.join(KINDS)}")
        said = " ".join(w["w"] for w in words[w0:w1 + 1])
        if b.get("lines"):
            given = " ".join(str(line.get("text") or "") for line in b["lines"])
            if " ".join(given.split()) != " ".join(said.split()):
                errs.append(f"{who}: its lines do not match the words it covers (\"{said}\"); leave lines out and build writes them")
        opts = b.get("options") or []
        if [o.get("id") for o in opts] != ["A", "B", "C"]:
            errs.append(f"{who}: needs exactly three options with ids A, B, C")
        if b.get("pick") not in ("A", "B", "C"):
            errs.append(f"{who}: pick must be A, B or C (the agent's own pick)")
        entries = [o.get("entry") for o in opts]
        if len(set(entries)) != len(entries):
            errs.append(f"{who}: two options use the same entry; give three real alternatives")
        for o in opts:
            ow = f"{who} option {o.get('id')}"
            for key in ("name", "section", "design", "entry"):
                if not str(o.get(key) or "").strip():
                    errs.append(f"{ow}: {key} is missing")
            if o.get("kind") not in KINDS:
                errs.append(f"{ow}: kind must be one of {', '.join(KINDS)}")
            still = resolve(o.get("still") or "")
            if not o.get("still") or not still.is_file() or still.suffix.lower() not in STILL_EXT:
                errs.append(f"{ow}: still is not an image that exists: {o.get('still')}")
            if o.get("clip") and not (resolve(o["clip"]).is_file() and resolve(o["clip"]).suffix.lower() in CLIP_EXT):
                errs.append(f"{ow}: clip is not a video that exists: {o['clip']}")
        snd = b.get("sound_options")
        if snd is not None:   # optional: a preset with a Sound Guide offers up to three Earshot sounds per beat
            if not isinstance(snd, list) or not 1 <= len(snd) <= 3 or [s.get("id") for s in snd] != list(SOUND_IDS[:len(snd)]):
                errs.append(f"{who}: sound_options needs one to three options with ids S1, S2, S3 in that order")
            else:
                for s in snd:
                    sw = f"{who} sound {s.get('id')}"
                    for key in ("name", "earshot", "why"):
                        if not str(s.get(key) or "").strip():
                            errs.append(f"{sw}: {key} is missing")
                    prev = resolve(s.get("preview") or "")
                    if not s.get("preview") or not prev.is_file() or prev.suffix.lower() not in AUDIO_EXT:
                        errs.append(f"{sw}: preview is not a sound file that exists (render it: vp sound preview): {s.get('preview')}")
                    ref = s.get("reference") or {}
                    if ref and (not ref.get("excerpt") or not resolve(ref["excerpt"]).is_file()):
                        errs.append(f"{sw}: reference.excerpt is not a file that exists: {ref.get('excerpt')}")
        if "sound" in b or "sound_used" in b:
            errs.append(f"{who}: sound and sound_used are the person's; they never go in plan.json")
    music = plan.get("music")
    if music is not None and (not isinstance(music, dict) or not str(music.get("feel") or "").strip()):
        errs.append("music needs a feel: one line on the music the references use, e.g. {\"feel\": \"warm lo-fi, 85-95 BPM\"}")
    if expect != len(words) and not any("w0 and w1" in e for e in errs):
        errs.append(f"the beats stop at word {expect - 1} but the clip has words up to {len(words) - 1}")
    return errs


def auto_lines(words, w0, w1):
    """A beat's script lines when plan.json leaves them out: one per sentence."""
    lines, start = [], w0
    for i in range(w0, w1 + 1):
        if i == w1 or SENT_END.search(words[i]["w"]):
            lines.append({"t": words[start]["t0"], "text": " ".join(w["w"] for w in words[start:i + 1])})
            start = i + 1
    return lines


def copy_in(src, folder, label):
    """Copy a file into a 07_plan subfolder under a stable name; the same source is copied once."""
    src = resolve(src)
    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", label).strip("-") or "file"
    name = f"{safe}-{hashlib.sha1(str(src.resolve()).encode('utf-8')).hexdigest()[:6]}{src.suffix.lower()}"
    folder.mkdir(exist_ok=True)
    dest = folder / name
    if not dest.exists():
        shutil.copy2(src, dest)
    return f"{folder.name}/{name}"


def cmd_build(a):
    c = context(a.client, a.project)
    ws.require_pass(c.pdir, "05_prep")
    src = c.out / "plan.json"
    if not src.is_file():
        ws.stop(f"no {ws.rel(src)}. Write it first; its shape is in stages/07_plan/references/plan-json.md.")
    clip = c.prep / "clip.mp4"
    wdata = ws.read_json(c.prep / "words.json")
    if not clip.is_file() or not wdata or not wdata.get("words"):
        ws.stop(f"{c.pdir.name}/05_prep has no clip.mp4 or words.json. Stage 05 makes them.")
    words = wdata["words"]
    try:
        plan = ws.read_json(src)
    except json.JSONDecodeError as e:
        ws.stop(f"{ws.rel(src)} is not valid JSON: {e}")
    errs = validate(plan, words, c)
    if errs:
        ws.stop("plan.json needs fixing:\n  " + "\n  ".join(errs))

    for sub in ("beats", "stills", "fonts", "sounds"):
        if (c.out / sub).exists():
            shutil.rmtree(c.out / sub)
    (c.out / "beats").mkdir(parents=True)
    (c.out / "stills").mkdir()
    (c.out / "images").mkdir(exist_ok=True)
    length = ws.probe(clip)["duration"]
    beats = plan["beats"]
    print(f"cutting {len(beats)} beat previews...")
    for n, b in enumerate(beats, 1):
        b["n"] = n
        b["t0"], b["t1"] = words[b["w0"]]["t0"], words[b["w1"]]["t1"]
        if b.get("lines"):   # the agent's line breaks, each timed by the word it starts on
            lines, at = [], b["w0"]
            for line in b["lines"]:
                lines.append({"t": words[min(at, b["w1"])]["t0"], "text": " ".join(str(line["text"]).split())})
                at += len(str(line["text"]).split())
            b["lines"] = lines
        else:
            b["lines"] = auto_lines(words, b["w0"], b["w1"])
        # the preview runs from this beat's first word to the next beat's first word, so nothing is skipped
        p0 = 0.0 if n == 1 else b["t0"]
        p1 = words[beats[n]["w0"]]["t0"] if n < len(beats) else length
        b["media"] = f"beats/beat-{n:02d}.mp4"
        ws.run([ws.tool("ffmpeg"), "-v", "error", "-y", "-ss", f"{p0:.3f}", "-t", f"{max(p1 - p0, 0.2):.3f}", "-i", clip,
                "-vf", "scale=-2:640", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", c.out / b["media"]], capture=True)
        for o in b["options"]:
            o["still"] = copy_in(o["still"], c.out / "stills", o["entry"])
            if o.get("clip"):
                o["clip"] = copy_in(o["clip"], c.out / "stills", o["entry"])
        for s in b.get("sound_options") or []:   # previews (Earshot takes) and listen-only reference excerpts
            s["preview"] = copy_in(s["preview"], c.out / "sounds", s["earshot"])
            if (s.get("reference") or {}).get("excerpt"):
                s["reference"]["excerpt"] = copy_in(s["reference"]["excerpt"], c.out / "sounds", "ref-" + s["id"])
    for f in plan["look"]["fonts"]:
        for part in ("regular", "special"):
            if f[part].get("file"):
                f[part]["file"] = copy_in(f[part]["file"], c.out / "fonts", f[part]["family"])
    page = {"title": plan["title"].strip(), "source": plan.get("source") or "", "preset": plan.get("preset") or c.preset,
            "client": c.cdir.name, "project": c.pdir.name, "clip": "05_prep/clip.mp4", "length": round(length, 1),
            "format": c.fmt, "kinds": KINDS, "built": datetime.datetime.now().isoformat(timespec="seconds"),
            "look": plan["look"], "music": plan.get("music") or None, "beats": beats}
    write_text(c.out / "page.json", json.dumps(page, indent=1, ensure_ascii=False) + "\n")
    write_md(c.out)
    print(f"{len(beats)} beats, {page['length']} s -> {ws.rel(c.out)}/page.json, beats/, stills/")
    if running(c):
        print("the planning page is open: reload it in the browser to see this build")
    else:
        print(f"next: python _tools/vp.py plan open {c.args}")


# ---------- the plan as text ----------

def state(out):
    """What the person has done so far, measured against what was offered."""
    page = ws.read_json(out / "page.json")
    ans = ws.read_json(out / "answers.json", {}) or {}
    beats_ans = ans.get("beats") or {}
    empty = [b for b in page["beats"] if not ((beats_ans.get(b["id"]) or {}).get("plan") or "").strip()]
    look = ans.get("look") or {}
    palette = next((p for p in page["look"]["palettes"] if p["name"] == look.get("palette")), None)
    font = next((f for f in page["look"]["fonts"] if f["name"] == look.get("font")), None)
    return page, ans, empty, palette, font


def font_words(v):
    return " ".join(str(x) for x in (v.get("family"), v.get("weight"), v.get("style")) if x)


def write_md(out):
    """plan.md: every beat with its script, the person's plan, the option they started from and their images,
    after the palette and fonts they chose. Rewritten on every save; the agent reads this, never writes it."""
    page, ans, empty, palette, font = state(out)
    beats_ans = ans.get("beats") or {}
    done = len(page["beats"]) - len(empty)
    md = [f"# {page['title']}: edit plan", "",
          f"Client {page['client']}, project {page['project']}, preset {page['preset'] or 'none'}. {page['length']} s, "
          f"{len(page['beats'])} beats, {done} planned by the person. Generated from `07_plan/answers.json` on every save; "
          "the person changes the plan in the planning page, not here.", "",
          "## The look", ""]
    md.append("- Palette: " + (f"**{palette['name']}** (" + ", ".join(
        f"{r} `{next(s['hex'] for s in palette['swatches'] if s['role'] == r)}`" for r in ROLES) + ")"
        if palette else "not picked"))
    md.append("- Fonts: " + (f"**{font['name']}** (regular {font_words(font['regular'])}, special {font_words(font['special'])})"
                             if font else "not picked"))
    if page.get("music"):
        md += ["", "## Music", "", f"Offered: {page['music'].get('feel')}"
               + (f" ({page['music']['seen']})" if page["music"].get("seen") else ""), "",
               "**The person's music feel:** " + ((ans.get("music") or "").strip() or "(empty)")]
    md += ["", "## Notes for the whole edit", "", (ans.get("notes") or "").strip() or "(none)", ""]
    md += [f"- image: `07_plan/{p}`" for p in ans.get("general_images") or []]
    md += ["", "## The cut", ""]
    for b in page["beats"]:
        a = beats_ans.get(b["id"]) or {}
        used = next((o for o in b["options"] if o["id"] == a.get("used")), None)
        md += [f"### Beat {b['n']} ({b['id']}), {stamp(b['t0'])}-{stamp(b['t1'])}, words {b['w0']}-{b['w1']}, "
               f"suggested: {KINDS[b['kind']]}", ""]
        md += [f"> [{stamp(line['t'])}] {line['text']}" for line in b["lines"]]
        md += ["", "**Plan:**", "", (a.get("plan") or "").strip() or "(empty)", ""]
        if used:
            md += [f"**Started from:** option {used['id']}, {used['name']}, entry {used['entry']}, {KINDS[used['kind']]}", ""]
        if b.get("sound_options") or (a.get("sound") or "").strip():
            md += ["**Sound:**", "", (a.get("sound") or "").strip() or "(empty)", ""]
            su = next((s for s in b.get("sound_options") or [] if s["id"] == a.get("sound_used")), None)
            if su:
                md += [f"**Sound started from:** {su['id']}, {su['name']}, Earshot `{su['earshot']}`", ""]
        imgs = [f"- image: `07_plan/{p}`" for p in a.get("images") or []]
        md += imgs + ([""] if imgs else [])
    write_text(out / "plan.md", re.sub(r"\n{3,}", "\n\n", "\n".join(md)).rstrip("\n") + "\n")


def clean_answers(raw, page, out):
    """Keep only what the page can send: text, one of the offered choices, and images that are on disk."""
    def images(items, prefix):
        keep = []
        for p in items if isinstance(items, list) else []:
            if isinstance(p, str) and re.fullmatch(rf"images/{prefix}-\d+\.(png|jpg|webp|gif)", p) and (out / p).is_file() and p not in keep:
                keep.append(p)
        return keep
    raw = raw if isinstance(raw, dict) else {}
    look = raw.get("look") if isinstance(raw.get("look"), dict) else {}
    pal = look.get("palette") if look.get("palette") in [p["name"] for p in page["look"]["palettes"]] else ""
    font = look.get("font") if look.get("font") in [f["name"] for f in page["look"]["fonts"]] else ""
    beats, given = {}, raw.get("beats") if isinstance(raw.get("beats"), dict) else {}
    for b in page["beats"]:
        a = given.get(b["id"]) if isinstance(given.get(b["id"]), dict) else {}
        offered = [s["id"] for s in b.get("sound_options") or []]
        beats[b["id"]] = {"plan": str(a.get("plan") or "")[:20000], "used": a.get("used") if a.get("used") in ("A", "B", "C") else "",
                          "images": images(a.get("images"), f"beat-{b['n']:02d}"), "sound": str(a.get("sound") or "")[:5000],
                          "sound_used": a.get("sound_used") if a.get("sound_used") in offered else ""}
    return {"look": {"palette": pal, "font": font}, "notes": str(raw.get("notes") or "")[:20000],
            "music": str(raw.get("music") or "")[:5000],
            "general_images": images(raw.get("general_images"), "general"), "beats": beats,
            "saved": datetime.datetime.now().isoformat(timespec="seconds")}


# ---------- the page server ----------

def image_kind(data):
    """The file extension an image's first bytes say it is, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def make_handler(c, token, httpd_ref):
    out = c.out.resolve()
    roots = {"": out, "project": c.pdir.resolve()}
    if c.preset_dir and c.preset_dir.is_dir():
        roots["preset"] = c.preset_dir.resolve()
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "vp-plan"

        def log_message(self, *args):
            pass

        def reply(self, code, obj):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def local(self):
            """Only this PC's own browser talks to this server: the Host must be this server's address, and a
            request that says where it comes from must come from this page."""
            port = self.server.server_port
            ok = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in ok and (origin is None or origin in {f"http://{h}" for h in ok})

        def find(self, url_path):
            """The file a URL path names, or an HTTP error code. Nothing outside the project folder and the
            preset folder is ever served, and a path that tries to climb out is refused."""
            path = urllib.parse.unquote(url_path)
            if "\\" in path or "\x00" in path or ":" in path:
                return 400
            parts = [p for p in path.split("/") if p != ""]
            if any(p in (".", "..") for p in parts):
                return 400
            base = roots.get(parts[0]) if parts and parts[0] in ("project", "preset") else None
            if base is not None:
                parts = parts[1:]
            elif parts and parts[0] == "preset":
                return 404
            else:
                base = roots[""]
            if not parts or parts[-1] in ("server.json", "server.log"):
                return 404
            f = base.joinpath(*parts).resolve()
            if base != f and base not in f.parents:
                return 403
            return f if f.is_file() else 404

        def send_file(self, f):
            size = f.stat().st_size
            ctype = {".md": "text/markdown; charset=utf-8", ".json": "application/json", ".mp4": "video/mp4",
                     ".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".flac": "audio/flac",
                     ".woff2": "font/woff2", ".ttf": "font/ttf", ".otf": "font/otf"}.get(
                f.suffix.lower()) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            start, end, code = 0, size - 1, 200
            rng = self.headers.get("Range")
            if rng:
                m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
                if not m or (m.group(1) == "" and m.group(2) == ""):
                    return self.send_error(400, "bad Range")
                if m.group(1) == "":                      # the last N bytes
                    start = max(size - int(m.group(2)), 0)
                else:
                    start = int(m.group(1))
                    end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                if start >= size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                code = 206
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if code == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                with f.open("rb") as fh:
                    fh.seek(start)
                    left = end - start + 1
                    while left > 0:
                        chunk = fh.read(min(256 * 1024, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (ConnectionError, OSError):
                pass   # the browser stopped a video download: normal while seeking

        def do_GET(self):
            if not self.local():
                return self.reply(403, {"error": "this page only answers its own address"})
            path = urllib.parse.urlsplit(self.path).path
            if path in ("/", "/index.html"):
                body = PAGE.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
            if path == "/ping":
                return self.reply(200, {"ok": True, "project": str(c.pdir), "pid": os.getpid()})
            if path == "/answers.json" and not (out / "answers.json").is_file():
                return self.reply(200, {})
            f = self.find(path)
            if isinstance(f, int):
                return self.reply(f, {"error": {400: "bad path", 403: "outside the project", 404: "not found"}[f]})
            self.send_file(f)

        do_HEAD = do_GET

        def do_POST(self):
            if not self.local():
                return self.reply(403, {"error": "this page only answers its own address"})
            url = urllib.parse.urlsplit(self.path)
            try:
                n = int(self.headers.get("Content-Length") or "")
            except ValueError:
                return self.reply(411, {"error": "Content-Length needed"})
            if n < 0 or n > (MAX_IMAGE if url.path == "/image" else MAX_SAVE):
                return self.reply(413, {"error": "too big"})
            data = self.rfile.read(n)
            try:
                with lock:
                    page = ws.read_json(out / "page.json")
                    ans = clean_answers(ws.read_json(out / "answers.json", {}), page, out)
                    if url.path == "/save":
                        ans = clean_answers(json.loads(data.decode("utf-8")), page, out)
                        self.store(ans)
                        return self.reply(200, {"ok": True, "saved": ans["saved"]})
                    if url.path == "/image":
                        who = urllib.parse.parse_qs(url.query).get("beat", [""])[0]
                        beat = next((b for b in page["beats"] if b["id"] == who), None)
                        ext = image_kind(data)
                        if who != "general" and not beat:
                            return self.reply(404, {"error": "no such beat"})
                        if not ext or (self.headers.get("Content-Type") or "").split(";")[0].strip() not in IMG_TYPES:
                            return self.reply(415, {"error": "not a PNG, JPEG, WebP or GIF image"})
                        stem = "general" if who == "general" else f"beat-{beat['n']:02d}"
                        (out / "images").mkdir(exist_ok=True)
                        k = 1
                        while any((out / "images").glob(f"{stem}-{k}.*")):
                            k += 1
                        name = f"images/{stem}-{k}{ext}"
                        (out / name).write_bytes(data)
                        (ans["general_images"] if who == "general" else ans["beats"][who]["images"]).append(name)
                        self.store(ans)
                        return self.reply(200, {"path": name})
                    if url.path == "/image-delete":
                        p = str(json.loads(data.decode("utf-8")).get("path") or "")
                        if not re.fullmatch(r"images/[A-Za-z0-9_-]+\.(png|jpg|webp|gif)", p):
                            return self.reply(400, {"error": "bad path"})
                        (out / p).unlink(missing_ok=True)
                        self.store(clean_answers(ans, page, out))
                        return self.reply(200, {"ok": True})
                    if url.path == "/shutdown":
                        if not secrets.compare_digest(str(json.loads(data.decode("utf-8")).get("token") or ""), token):
                            return self.reply(403, {"error": "wrong token"})
                        self.reply(200, {"ok": True})
                        threading.Thread(target=httpd_ref[0].shutdown, daemon=True).start()
                        return
            except (ValueError, UnicodeDecodeError):
                return self.reply(400, {"error": "not valid JSON"})
            self.reply(404, {"error": "unknown"})

        def store(self, ans):
            write_text(out / "answers.json", json.dumps(ans, indent=1, ensure_ascii=False) + "\n")
            write_md(out)

    return Handler


def cmd_serve(a):
    """The server itself. `open` starts this in the background; it is not run by hand."""
    c = context(a.client, a.project)
    if not (c.out / "page.json").is_file():
        ws.stop("no 07_plan/page.json. Run the build first.")
    ref = [None]
    port = a.port
    if not port and not port_open(home_port(c)):
        port = home_port(c)
    try:
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(c, a.token, ref))
    except OSError:   # the project's usual port cannot be had: any free one
        if a.port:
            raise
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), make_handler(c, a.token, ref))
    httpd.daemon_threads = True
    ref[0] = httpd
    info = {"pid": os.getpid(), "port": httpd.server_port, "url": f"http://127.0.0.1:{httpd.server_port}/",
            "token": a.token, "started": datetime.datetime.now().isoformat(timespec="seconds")}
    ws.write_json(c.out / "server.json", info)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        now = ws.read_json(c.out / "server.json", {}) or {}
        if now.get("token") == a.token:
            (c.out / "server.json").unlink(missing_ok=True)


def ping(port, timeout=1.5):
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/ping", headers={"Host": f"127.0.0.1:{port}"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return None


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def home_port(c):
    """A project's usual port, from its folder: the page comes back at the same address after a stop or a
    restart, so a tab the person left open finds it again. Used only when nothing else is listening there."""
    return 49152 + int(hashlib.sha1(str(c.pdir.resolve()).lower().encode("utf-8")).hexdigest(), 16) % 16000


def running(c):
    """This project's server record, when its server really answers."""
    info = ws.read_json(c.out / "server.json")
    if not info:
        return None
    p = ping(info.get("port", 0))
    return info if p and p.get("project") == str(c.pdir) else None


def cmd_open(a):
    c = context(a.client, a.project)
    if not (c.out / "page.json").is_file():
        ws.stop(f"no 07_plan/page.json for {c.pdir.name}. Run `python _tools/vp.py plan build {c.args}` first.")
    if not PAGE.is_file():
        ws.stop(f"the planning page is missing: {ws.rel(PAGE)}.")
    info = running(c)
    if info:
        print("the planning page is already open")
    else:
        (c.out / "server.json").unlink(missing_ok=True)
        token = secrets.token_hex(16)
        cmd = [sys.executable, str(Path(__file__).with_name("vp.py")), "plan", "serve", c.cdir.name, c.pdir.name, "--token", token]
        env = {**os.environ, "VP_NO_REEXEC": "1"}
        with open(c.out / "server.log", "ab") as log:
            kw = dict(stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=str(ws.ROOT), env=env, close_fds=True)
            if os.name == "nt":   # detached: no console, its own group, and outside the caller's job so it outlives this command
                flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                try:
                    subprocess.Popen(cmd, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
                except OSError:
                    subprocess.Popen(cmd, creationflags=flags, **kw)
            else:
                subprocess.Popen(cmd, start_new_session=True, **kw)
        for _ in range(100):
            time.sleep(0.15)
            info = ws.read_json(c.out / "server.json")
            if info and info.get("token") == token and ping(info["port"]):
                break
        else:
            ws.stop(f"the planning page did not start. See {ws.rel(c.out / 'server.log')}.")
    print(f"planning page: {info['url']}")
    print(f"it runs in the background and saves to {ws.rel(c.out)}/ as the person types; stop it with: python _tools/vp.py plan stop {c.args}")
    if not a.no_browser:
        webbrowser.open(info["url"])


def cmd_stop(a):
    c = context(a.client, a.project)
    info = ws.read_json(c.out / "server.json")
    if not info:
        print("no planning page is open for this project.")
        return
    port, mine = info.get("port", 0), running(c)
    if mine:
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/shutdown", data=json.dumps({"token": info.get("token")}).encode("utf-8"),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3).read()
        except (OSError, urllib.error.URLError):
            pass
        for _ in range(40):
            if not port_open(port):
                break
            time.sleep(0.15)
        if port_open(port) and ping(port):   # it would not stop when asked: end the process this server said it is
            pid = str((ping(port) or {}).get("pid") or "")
            if pid.isdigit():
                subprocess.run(["taskkill", "/PID", pid, "/T", "/F"] if os.name == "nt" else ["kill", pid], capture_output=True)
                time.sleep(0.5)
    (c.out / "server.json").unlink(missing_ok=True)
    if mine and port_open(port):
        ws.stop(f"the planning page on port {port} would not stop.")
    print(f"planning page stopped (port {port} is closed)." if mine else "the planning page was not running; its record was removed.")


def cmd_check(a):
    c = context(a.client, a.project)
    if not (c.out / "page.json").is_file():
        ws.stop(f"no 07_plan/page.json for {c.pdir.name}. Run `python _tools/vp.py plan build {c.args}` first.")
    page, ans, empty, palette, font = state(c.out)
    stale = (c.out / "plan.json").is_file() and (c.out / "plan.json").stat().st_mtime > (c.out / "page.json").stat().st_mtime + 1
    n = len(page["beats"])
    images = len(ans.get("general_images") or []) + sum(len((v or {}).get("images") or []) for v in (ans.get("beats") or {}).values())
    print(f"beats planned: {n - len(empty)} of {n}")
    for b in empty:
        first = b["lines"][0]["text"] if b["lines"] else ""
        print(f"  empty: beat {b['n']} ({b['id']}) {stamp(b['t0'])}  \"{first[:60]}\"")
    print(f"palette: {palette['name'] if palette else 'NOT PICKED'}")
    print(f"fonts: {font['name'] if font else 'NOT PICKED'}")
    print(f"images pasted: {images}; notes for the whole edit: {'yes' if (ans.get('notes') or '').strip() else 'none'}")
    offered = [b for b in page["beats"] if b.get("sound_options")]
    if offered or page.get("music"):
        heard = sum(1 for b in page["beats"] if ((ans.get("beats") or {}).get(b["id"]) or {}).get("sound", "").strip())
        print(f"sound planned on {heard} beat(s) ({len(offered)} offered sound options); music feel: "
              f"{'yes' if (ans.get('music') or '').strip() else 'none'} (the sound plan is optional: stage 11 fills the rest)")
    if stale:
        print(f"plan.json changed after the last build: run `python _tools/vp.py plan build {c.args}` again")
    if empty or not palette or not font or stale:
        print("not done: the person still has the above to fill in. Nothing is recorded.")
        return 1
    print("complete. When the person says the plan is done, record it: "
          f"python _tools/vp.py check pass {c.args} 07_plan")
    return 0


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp plan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "open", "stop", "check", "serve"):
        p = sub.add_parser(name)
        p.add_argument("client")
        p.add_argument("project")
        if name == "open":
            p.add_argument("--no-browser", action="store_true", help="print the address without opening the browser")
        if name == "serve":
            p.add_argument("--port", type=int, default=0)
            p.add_argument("--token", default=secrets.token_hex(16))
    a = ap.parse_args(argv)
    return {"build": cmd_build, "open": cmd_open, "stop": cmd_stop, "check": cmd_check, "serve": cmd_serve}[a.cmd](a)
