"""Stage 04: hook fishing. One long 16:9 video in, a sheet of verbatim hooks and scripts out, and one child project
per short the person picks.

    vp hooks words  "<client>" "<project>" [--clip "<file name>"] [--cpu] [--redo]
    vp hooks accept "<client>" "<project>" <id> [<id> ...]
    vp hooks build  "<client>" "<project>"
    vp hooks spawn  "<client>" "<project>" H03 [H07 ...]
    vp hooks spawn  "<client>" "<project>" H05 --bridge "<the person's instruction for the jump>"   (a rearranged short)

words   times every word of the long video exactly as stage 05 does (same working copy, same voice detector),
        into 04_hooks/. Then numbers every sentence with its word range, spoken seconds, speaking rate and
        loudness -> sentences.md (what the agent reads) and sentences.json.
accept  keeps listen notes as said (the person's call), as `prep accept` does.
build   reads 04_hooks/hooks.json, which the agent writes after reading the structures and the sentences. A hook is
        word ranges only, never text: the sheet's words are taken from the transcript, so nothing can be
        paraphrased. Checks every candidate and writes hooks.md (the sheet the person picks from). Exit 1 on errors.
spawn   one child project per picked hook: `<date>_<project>-hook-03`, with parent, raw_from, keep ranges, route,
        format and target in its record, and the long video's timed words copied into its 05_prep/. Each short
        then starts at 05_prep. Records 04_hooks as passed. A rearranged short (its hook from later, played
        first) is spawned on its own, with --bridge: what the person said to do at the jump back (on-screen
        text, a rewind, a plain cut...). It is recorded as `bridge:` and planned in stage 07.

hooks.json (written by the agent; see stages/04_hooks/references/hook-fishing.md):
    {"hooks": [{"id": "H01", "title": "...", "structure": "<id from _shared/hooks/structures.md>" | "model-pick",
                "why": "one line", "hook": ["S12"], "body": ["S13-S16", "w530-w561"],
                "order": "source" | "hook-first", "score": {"structure": 0-5, "payoff": 0-5}}]}
A span is a sentence (S12), a run of sentences (S12-S16) or a run of words (w530-w561), numbered as in sentences.md.
"""
import argparse
import os
import re
import shutil

import numpy as np

import intake
import prep
import transcribe
import ws

STAGE = "04_hooks"
STRUCTURES = ws.SHARED / "hooks" / "structures.md"
DANGLING_FIRST = {"and", "but", "so", "or", "because", "which", "that", "this", "these", "those", "it", "they", "he",
                  "she", "also", "then", "plus", "anyway"}
DANGLING_PHRASES = ("as i said", "like i said", "as i mentioned", "i mentioned", "earlier", "going back to",
                    "the second one", "the next one", "number two", "number three")
SHARED_FILES = ["source.mp4", "source.json", "words.source.json", "speech.json", "shots.json", "shots.jpg",
                "listen.json", "resolved.json", "transcript.md", "source.md"]


# ---------- the project ----------

def project(client, project_name):
    pdir = ws.project_dir(client, project_name)
    fm, _ = ws.read_fm(pdir / "CONTEXT.md")
    if fm.get("parent"):
        ws.stop(f"{pdir.name} is already a short of {fm['parent']}. Hook fishing runs on the long video's project.")
    if fm.get("route") != "repurpose":
        ws.stop(f"{pdir.name}'s route is '{fm.get('route') or 'not set'}'. Hook fishing is only for the repurpose route "
                "(16:9 in, 9:16 shorts out); stage 03 sets the route.")
    return pdir, fm, pdir / STAGE


def structures():
    """{id: name} from the person's hook-structure sheet (`## id · Name` headings)."""
    if not STRUCTURES.is_file():
        return {}
    out = {}
    for line in STRUCTURES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+([\w-]+)\s*[·:-]\s*(.+?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


# ---------- words and sentences ----------

def loudness(audio, t0, t1, sr=16000):
    seg = audio[int(t0 * sr):int(t1 * sr)]
    return float(10 * np.log10((seg ** 2).mean() + 1e-12)) if len(seg) else -99.0


def sentence_table(out):
    """Every sentence of the long video: word range, times, spoken seconds, words per second, loudness."""
    words = ws.read_json(out / "words.source.json")["words"]
    islands = (ws.read_json(out / "speech.json", {}) or {}).get("islands")
    pauses = prep.word_pauses(words, islands)
    audio = transcribe.decode(out / "source.mp4")
    rows = []
    for k, (i0, i1) in enumerate(prep.sentences(words, pauses), 1):
        t0, t1 = words[i0]["t0"], words[i1]["t1"]
        spoken = sum(e - s for s, e in prep.islands_in(islands, t0, t1)) if islands is not None else t1 - t0
        rows.append({"s": k, "w0": i0, "w1": i1, "t0": round(t0, 2), "t1": round(t1, 2), "spoken": round(spoken, 2),
                     "wps": round((i1 - i0 + 1) / max(spoken, 0.1), 2), "db": round(loudness(audio, t0, t1), 1),
                     "pause_after": round(pauses[i1], 2), "text": " ".join(w["w"] for w in words[i0:i1 + 1])})
    med = float(np.median([r["db"] for r in rows])) if rows else 0.0
    for r in rows:
        r["energy"] = round(r["db"] - med, 1)   # dB above (+) or below (-) the video's typical sentence
    return rows


def write_sentences(c, rows):
    ws.write_json(c.out / "sentences.json", rows)
    total = sum(r["spoken"] for r in rows)
    lines = [f"# Sentences: {c.title}", "",
             f"Generated by `vp hooks words`. {len(rows)} sentences, about {total:.0f} s of voice. Each line: sentence "
             "number, its word range, source seconds, seconds of voice once silences are out, words per second, and "
             "energy (dB above or below the video's typical sentence). Hooks in `hooks.json` name these numbers "
             "(`S12`, `S12-S16`) or word ranges (`w530-w561`); never text.", "",
             f"Target length of each short: **{c.limit:g} s** of voice (`target_seconds` in the record).", ""]
    for r in rows:
        lines.append(f"- **S{r['s']}** `w{r['w0']}-w{r['w1']}` `{r['t0']:.2f}-{r['t1']:.2f}` {r['spoken']:.1f} s, "
                     f"{r['wps']:.1f} w/s, {r['energy']:+.0f} dB: {r['text']}")
    (c.out / "sentences.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def cmd_words(a):
    project(a.client, a.project)
    c, _, _ = prep.cmd_words(a, STAGE)
    rows = sentence_table(c.out)
    write_sentences(c, rows)
    print(f"{len(rows)} sentences -> {ws.rel(c.out)}/sentences.md. Next: read _shared/hooks/structures.md and "
          f"sentences.md, write {ws.rel(c.out)}/hooks.json, run `python _tools/vp.py hooks build {c.args}`.")


def cmd_accept(a):
    project(a.client, a.project)
    prep.cmd_accept(a, STAGE)


# ---------- the sheet ----------

def parse_span(text, rows, nwords):
    """'S12', 'S12-S16' or 'w530-w561' -> (first word, last word)."""
    m = re.fullmatch(r"\s*[Ss](\d+)(?:\s*-\s*[Ss]?(\d+))?\s*", text)
    if m:
        a0, a1 = int(m.group(1)), int(m.group(2) or m.group(1))
        if not (1 <= a0 <= a1 <= len(rows)):
            raise ValueError(f"sentence range '{text}' is outside S1-S{len(rows)}")
        return rows[a0 - 1]["w0"], rows[a1 - 1]["w1"]
    m = re.fullmatch(r"\s*[Ww](\d+)\s*-\s*[Ww]?(\d+)\s*", text)
    if m:
        w0, w1 = int(m.group(1)), int(m.group(2))
        if not (0 <= w0 <= w1 < nwords):
            raise ValueError(f"word range '{text}' is outside w0-w{nwords - 1}")
        return w0, w1
    raise ValueError(f"'{text}' is not a span: use S12, S12-S16 or w530-w561")


def cut_length(islands, words, spans, manual=False):
    """How long the short will be once `prep cut` has made it: the same segmenting it uses. When the person cut the
    long video's silences themselves, `prep cut` keeps each range whole, so the ranges' own lengths are the answer."""
    keep = [(words[w0]["t0"], words[w1]["t1"]) for w0, w1 in sorted(spans)]
    if manual:
        return sum(k1 - k0 for k0, k1 in keep)
    runs, _ = prep.speech_segments(words, islands, keep, 0.2, 0.03, words[-1]["t1"] + 1.0)
    return sum(e - s for s, e in runs)


def check_hooks(c):
    """Every candidate resolved and checked. Returns (hooks, errors)."""
    words = ws.read_json(c.out / "words.source.json")["words"]
    islands = (ws.read_json(c.out / "speech.json", {}) or {}).get("islands")
    rows = ws.read_json(c.out / "sentences.json")
    data = ws.read_json(c.out / "hooks.json")
    if not data or not data.get("hooks"):
        ws.stop(f"no hooks in {ws.rel(c.out / 'hooks.json')}. Write it as stages/04_hooks/references/hook-fishing.md says.")
    names = structures()
    ends = {r["w1"] for r in rows}
    starts = {r["w0"] for r in rows}
    energy = {}
    for r in rows:
        for i in range(r["w0"], r["w1"] + 1):
            energy[i] = r["energy"]
    target, errors, out, seen = c.limit, [], [], {}
    for h in data["hooks"]:
        hid = str(h.get("id") or f"H{len(out) + 1:02d}")
        if hid in seen:
            errors.append(f"{hid}: the id is used twice")
        seen[hid] = True
        flags, spans = [], {}
        try:
            for part in ("hook", "body"):
                spans[part] = [parse_span(s, rows, len(words)) for s in (h.get(part) or [])]
        except ValueError as e:
            errors.append(f"{hid}: {e}")
            continue
        if not spans["hook"]:
            errors.append(f"{hid}: has no hook span")
            continue
        allsp = spans["hook"] + spans["body"]
        ordered = sorted(allsp)
        if any(b[0] <= a[1] for a, b in zip(ordered, ordered[1:])):
            errors.append(f"{hid}: its spans overlap")
            continue
        order = h.get("order") or "source"
        if order not in ("source", "hook-first"):
            errors.append(f"{hid}: order is \"source\" or \"hook-first\", not \"{order}\"")
            continue
        if order == "source" and allsp != ordered:
            errors.append(f"{hid}: the spans are not in source order; put them in order, or set \"order\": \"hook-first\"")
            continue
        if order == "hook-first" and allsp != ordered:
            hk, bd = spans["hook"], spans["body"]       # one move only: the hook lifted from later, the rest as it was
            if hk != sorted(hk) or bd != sorted(bd):
                errors.append(f"{hid}: a rearranged short moves only its hook; the hook's spans and the body's spans "
                              "each stay in source order")
                continue
            if hk[0][0] not in starts or hk[-1][1] not in ends:
                errors.append(f"{hid}: a hook played out of order must be whole sentences (start on a sentence start, "
                              "end on a sentence end), so it makes sense on its own")
                continue
            flags.append(f"rearranged: the hook (from {ws.clock(words[hk[0][0]]['t0'])}) plays first, then the short "
                         f"jumps back to {ws.clock(words[bd[0][0]]['t0'])}" if bd else
                         "rearranged")
            flags[-1] += "; if picked, ask the person how to bridge the jump"
        st = h.get("structure") or "model-pick"
        if st != "model-pick" and st not in names:
            errors.append(f"{hid}: structure '{st}' is not in _shared/hooks/structures.md "
                          f"({', '.join(names) or 'the sheet has no structures'}); or use \"model-pick\"")
            continue
        length = cut_length(islands, words, allsp, c.manual)
        first = re.sub(r"[^\w']", "", words[allsp[0][0]]["w"].lower())
        opening = " ".join(w["w"].lower() for w in words[allsp[0][0]:allsp[0][0] + 6])
        if first in DANGLING_FIRST or any(p in opening for p in DANGLING_PHRASES):
            flags.append(f"may not stand alone: it opens \"{' '.join(w['w'] for w in words[allsp[0][0]:allsp[0][0] + 4])} ...\"")
        if allsp[-1][1] not in ends:
            flags.append("does not end on a sentence end")
        fit = abs(length - target) if target else 0.0
        if target and fit > prep.TOLERANCE:
            flags.append(f"about {length:.1f} s of voice for a {target:g} s target "
                         f"({'over' if length > target else 'short'} by {fit:.1f} s)")
        hook_energy = float(np.mean([energy.get(i, 0.0) for w0, w1 in spans["hook"] for i in range(w0, w1 + 1)]))
        sc = h.get("score") or {}
        parts = {"structure": min(max(float(sc.get("structure", 0)), 0), 5),
                 "payoff": min(max(float(sc.get("payoff", 0)), 0), 5),
                 "standalone": 0 if any(f.startswith("may not stand") for f in flags) else 2,
                 "clean end": 1 if allsp[-1][1] in ends else 0,
                 "length fit": 2 if fit <= prep.TOLERANCE else (1 if fit <= 3 * prep.TOLERANCE else 0),
                 "energy": 1 if hook_energy > 0 else 0}
        total = round(sum(parts.values()) / 16 * 10, 1)
        out.append({"id": hid, "title": h.get("title") or "", "structure": st,
                    "structure_name": names.get(st, "no structure: the agent's own pick"), "why": h.get("why") or "",
                    "order": order, "spans": spans, "length": round(length, 1), "flags": flags, "score": total,
                    "parts": parts, "hook_energy": round(hook_energy, 1),
                    "t0": words[ordered[0][0]]["t0"], "t1": words[ordered[-1][1]]["t1"]})
    word_sets = {h["id"]: {i for w0, w1 in h["spans"]["hook"] + h["spans"]["body"] for i in range(w0, w1 + 1)} for h in out}
    for h in out:
        for other in out:
            if other["id"] < h["id"]:
                a, b = word_sets[h["id"]], word_sets[other["id"]]
                if len(a & b) > 0.5 * min(len(a), len(b)):
                    h["flags"].append(f"mostly the same words as {other['id']}")
    return out, errors, words


def text(words, spans):
    return " … ".join(" ".join(w["w"] for w in words[w0:w1 + 1]) for w0, w1 in spans)


def rearranged(h):
    allsp = h["spans"]["hook"] + h["spans"]["body"]
    return h["order"] == "hook-first" and allsp != sorted(allsp)


def keep_ranges(words, h):
    """Source-second ranges in play order: a rearranged short lists its hook first."""
    allsp = h["spans"]["hook"] + h["spans"]["body"]
    spans = allsp if rearranged(h) else sorted(allsp)
    return ",".join(f"{words[w0]['t0']:.3f}-{words[w1]['t1']:.3f}" for w0, w1 in spans)


def cmd_build(a):
    pdir, fm, out = project(a.client, a.project)
    c = prep.context(a.client, a.project, STAGE)
    for n in ("words.source.json", "sentences.json"):
        prep.need(c, n, "words")
    hooks, errors, words = check_hooks(c)
    notes, _ = transcribe.open_notes(out, ws.read_json(out / "words.source.json"))
    hooks.sort(key=lambda h: -h["score"])
    best = {}
    for h in hooks:
        best.setdefault(h["structure"], []).append(h["id"])
    md = [f"# Hook sheet: {c.title}", "",
          f"Generated by `vp hooks build` from `hooks.json`. {len(hooks)} candidate(s) for shorts of about "
          f"**{c.limit:g} s**. Every word below is taken from the transcript as said: nothing is paraphrased. "
          "Pick one or more; each becomes its own short (a child project).", ""]
    if notes:
        md += [f"**{len(notes)} listen note(s) are open** in `transcript.md`. Words may still be wrong; spawning waits "
               "until the person has decided each one.", ""]
    if errors:
        md += ["## Errors (fix hooks.json and build again)", "", *[f"- {e}" for e in errors], ""]
    md += ["## Best per structure", "", "| Structure | Top candidates |", "|---|---|"]
    names = {h["structure"]: h["structure_name"] for h in hooks}
    md += [f"| {names[s]} | {', '.join(ids[:3])} |" for s, ids in best.items()]
    md += [""]
    for h in hooks:
        md += [f"## {h['id']} · {h['title'] or h['structure_name']} · score {h['score']}/10", "",
               f"- **Structure:** {h['structure_name']}" + (f" (`{h['structure']}`)" if h["structure"] != "model-pick" else ""),
               f"- **Why:** {h['why']}" if h["why"] else "- **Why:** (not given)",
               f"- **Length:** about {h['length']:.1f} s once cut; source `{ws.clock(h['t0'])}`"
               f" to `{ws.clock(h['t1'])}`",
               f"- **Score parts:** " + ", ".join(f"{k} {v:g}" for k, v in h["parts"].items())
               + f" (hook energy {h['hook_energy']:+.0f} dB)",
               *([f"- **Flags:** " + "; ".join(h["flags"])] if h["flags"] else []),
               *(["- **Plays:** the hook first, then the script from its own start (rearranged; the words are "
                  "unchanged, only their order)"] if rearranged(h) else []), "",
               f"> **Hook:** {text(words, h['spans']['hook'])}", ">",
               f"> **Script:** {text(words, h['spans']['body']) or '(the hook is the whole short)'}", ""]
    (out / "hooks.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(hooks)} hook(s), {len(errors)} error(s), {len(notes)} open listen note(s) -> {ws.rel(out)}/hooks.md")
    for e in errors:
        print(f"  error: {e}")
    if errors:
        return 1
    print(f"show the person hooks.md. They pick; then: python _tools/vp.py hooks spawn {c.args} <H..> [<H..> ...]")


def link_or_copy(src, dest):
    dest.unlink(missing_ok=True)
    try:
        os.link(src, dest)          # the working copy can be gigabytes: a hard link costs nothing
    except OSError:
        shutil.copy2(src, dest)


def cmd_spawn(a):
    pdir, fm, out = project(a.client, a.project)
    c = prep.context(a.client, a.project, STAGE)
    hooks, errors, words = check_hooks(c)
    if errors:
        ws.stop("hooks.json has errors; run `vp hooks build` and fix them first.")
    notes, _ = transcribe.open_notes(out, ws.read_json(out / "words.source.json"))
    if notes:
        ws.stop(f"{len(notes)} listen note(s) are open in {STAGE}/transcript.md. Each is the person's call "
                f"(`python _tools/vp.py hooks accept {c.args} <id>`, or fix the word in words.source.json); then spawn.")
    byid = {h["id"].lower(): h for h in hooks}
    picked = []
    for hid in a.ids:
        h = byid.get(hid.lower())
        if not h:
            ws.stop(f"no hook '{hid}'. Hooks: {', '.join(h['id'] for h in hooks)}.")
        picked.append(h)
    moved = [h for h in picked if rearranged(h)]
    bridge = " ".join((a.bridge or "").split())
    if moved and (len(picked) > 1 or not bridge):
        ws.stop(f"{', '.join(h['id'] for h in moved)} plays its hook before earlier words (rearranged). Ask the person "
                "how to bridge the jump back (on-screen text, a rewind, a plain cut, or anything they say), then "
                f"spawn it on its own: python _tools/vp.py hooks spawn {c.args} {moved[0]['id']} --bridge \"<what they said>\"")
    if bridge and not moved:
        ws.stop("--bridge is only for a rearranged short; none of these is one.")
    made = []
    for h in picked:
        num = re.sub(r"\D", "", h["id"]) or h["id"]
        slug = f"{pdir.name[11:]}-hook-{num.zfill(2)}"
        dest = pdir.parent / f"{ws.today()}_{slug}"
        if any(p.name[11:] == slug for p in ws.projects(pdir.parent)):
            print(f"already spawned: {slug} (kept)")
            continue
        title = f"{fm.get('title') or pdir.name} · {h['id']}" + (f" {h['title']}" if h["title"] else "")
        ws.stamp("project", dest, {"client": pdir.parent.name, "project": title, "slug": slug, "date": ws.today(),
                                   "folder": dest.name})
        ws.write_fm(dest / "CONTEXT.md", {
            "route": "repurpose", "input_format": fm.get("input_format") or "16x9", "format": fm.get("format") or "9x16",
            "silences": fm.get("silences") or "agent", "target_seconds": fm.get("target_seconds") or "",
            "parent": pdir.name, "raw_from": pdir.name, "hook": h["id"], "keep": keep_ranges(words, h),
            **({"order": "hook-first", "bridge": bridge} if rearranged(h) else {}),
            "description": h["title"] or h["structure_name"]})
        (dest / "05_prep").mkdir(exist_ok=True)
        for n in SHARED_FILES:
            if (out / n).is_file():
                link_or_copy(out / n, dest / "05_prep" / n)
        (dest / "05_prep" / "hook.md").write_text(
            f"# {h['id']} from {pdir.name}\n\n**Hook:** {text(words, h['spans']['hook'])}\n\n"
            f"**Script:** {text(words, h['spans']['body'])}\n\nKeep ranges (source seconds, in play order): "
            f"`{keep_ranges(words, h)}`\n"
            + (f"\n**Rearranged:** the hook plays first, then the short jumps back. The person's instruction for the "
               f"jump: \"{bridge}\". Stage 07 plans it.\n" if rearranged(h) else ""),
            encoding="utf-8", newline="\n")
        intake.refresh(dest)
        made.append(dest)
        print(f"short: {ws.rel(dest)}/  ({h['id']}, about {h['length']:.0f} s; next = 05_prep, `prep cut` then `prep frame`)")
    kids = intake.children(pdir)
    if kids:
        ws.write_check(out, True, "shorts: " + ", ".join(k.name for k in kids))
    print(f"{len(made)} new short(s); {pdir.name} has {len(kids)} in all. {STAGE}: {ws.verdict(out)} "
          f"(next for {pdir.name} = {intake.refresh(pdir)})")


def main(group, argv):
    ap = argparse.ArgumentParser(prog="vp hooks", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name):
        p = sub.add_parser(name)
        p.add_argument("client")
        p.add_argument("project")
        return p
    p = add("words")
    p.add_argument("--clip")
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--redo", action="store_true")
    p = add("accept")
    p.add_argument("ids", nargs="+")
    add("build")
    p = add("spawn")
    p.add_argument("ids", nargs="+", help="hook ids from hooks.md, e.g. H03 H07")
    p.add_argument("--bridge", help="a rearranged short only: what the person said to do at the jump back")
    a = ap.parse_args(argv)
    return {"words": cmd_words, "accept": cmd_accept, "build": cmd_build, "spawn": cmd_spawn}[a.cmd](a) or 0
