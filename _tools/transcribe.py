"""Time every spoken word of a video or audio file, to the millisecond, and flag what needs a listen.

Used by the prep stage (a client's clip) and by the preset pipeline (each reference). As a command:

    python _tools/transcribe.py <media> <out folder> [--language en] [--model large-v3] [--cpu] [--vocab FILE]

Writes into the folder:
    words.json     {"language", "model", "device", "words": [{"w", "t0", "t1", "p"[, "heard"]}]}  (seconds)
    transcript.md  one line per sentence with its time, then the open listen notes
    listen.json    the open notes: [{"id", "t", "note"}]
    resolved.json  notes the person chose to keep as said

A listen note is a word Whisper was unsure of (p < 0.5): words.json keeps what it heard in "heard".
Fix "w" when it is wrong, or accept the note when it is right. The agent never decides one itself.

faster-whisper runs on the GPU when it can. The chain is: large-v3 on cuda (int8_float16, fits 4 GB),
then large-v3-turbo on cuda, then the CPU. The whole decode is inside the chain, because the model
only starts working when its segments are read.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

UNSURE = 0.5


def cuda_dlls():
    """Put pip's CUDA libraries (nvidia-cublas-cu12, nvidia-cudnn-cu12) where Windows looks for DLLs."""
    spec = importlib.util.find_spec("nvidia")
    for base in (spec.submodule_search_locations if spec else []):
        for b in Path(base).glob("*/bin"):
            os.environ["PATH"] = str(b) + os.pathsep + os.environ["PATH"]
            if hasattr(os, "add_dll_directory"):
                os.add_dll_directory(str(b))


def decode(media, sr=16000):
    """Mono audio as float samples, decoded by ffmpeg itself (PyAV breaks on some files)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"stop: ffmpeg could not read audio from {media}: {r.stderr.decode(errors='replace').strip()[-300:]}")
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def _attempt(audio, model_name, device, compute, language, hints, vad):
    from faster_whisper import WhisperModel
    model = WhisperModel(model_name, device=device, compute_type=compute)
    segments, info = model.transcribe(
        audio, language=None if language in (None, "", "auto") else language, word_timestamps=True,
        vad_filter=vad, beam_size=5, initial_prompt=(", ".join(hints) + ".") if hints else None,
        hotwords=" ".join(hints) if hints else None)
    words = []
    for seg in segments:  # the model runs here
        for w in seg.words or []:
            text = w.word.strip()
            if not text:
                continue
            item = {"w": text, "t0": round(float(w.start), 3), "t1": round(float(w.end), 3), "p": round(float(w.probability), 2)}
            if w.probability < UNSURE:
                item["heard"] = text
            words.append(item)
    return {"language": info.language, "model": model_name, "device": f"{device}/{compute}", "vad": vad, "words": words}


def words(media, language="auto", hints=None, model="large-v3", cpu=False, vad=False):
    """Word timings for a media file. Tries the GPU first and says so when it falls back."""
    cuda_dlls()
    audio = decode(media)
    chain = [(model, "cpu", "int8")] if cpu else [
        (model, "cuda", "int8_float16"), ("large-v3-turbo", "cuda", "int8_float16"), (model, "cpu", "int8")]
    last = None
    for name, device, compute in chain:
        try:
            data = _attempt(audio, name, device, compute, language, hints or [], vad)
            if last is not None:
                print(f"note: transcribed with {name} on {device} after the first choice failed ({last})")
            return data
        except Exception as e:  # out of memory, missing CUDA library, missing model
            last = f"{type(e).__name__}: {str(e)[:160]}"
            print(f"{name} on {device} failed: {last}")
    sys.exit(f"stop: Whisper could not run at all ({last}). Run: python _tools/vp.py doctor")


def sentences(ws):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if re.search(r"[.?!]['\"”]?$", w["w"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def stamp(t):
    return f"{int(t // 60)}:{t % 60:06.3f}"


def open_notes(folder, data):
    """Listen notes still waiting for the person: unsure words not yet fixed or accepted."""
    folder = Path(folder)
    resolved = json.loads((folder / "resolved.json").read_text(encoding="utf-8")) if (folder / "resolved.json").exists() else {}
    notes = []
    for w in data["words"]:
        if "heard" in w and w["w"] == w["heard"]:
            note = f'unsure: heard "{w["heard"]}" ({w["p"]:.2f})'
            nid = hashlib.sha1(f"{w['t0']:.3f} {note}".encode("utf-8")).hexdigest()[:6]
            if nid not in resolved:
                notes.append({"id": nid, "t": w["t0"], "note": note})
    return notes, resolved


def write_transcript(folder, data, title, media_name="", accept_cmd=""):
    """Write transcript.md and listen.json from words.json's data. Returns how many notes are open."""
    folder = Path(folder)
    notes, resolved = open_notes(folder, data)
    (folder / "listen.json").write_text(json.dumps(notes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    ws = data["words"]
    dur = ws[-1]["t1"] if ws else 0.0
    lines = [f"# Transcript: {title}", "",
             f"Whisper {data.get('model', '?')} ({data.get('device', '?')}), language `{data.get('language', '?')}`, "
             f"{len(ws)} words, {dur:.1f} s spoken" + (f", from `{media_name}`" if media_name else "") + ". "
             "Word timings are in `words.json`; this file is generated from it.", ""]
    for s in sentences(ws):
        lines.append(f"[{stamp(s[0]['t0'])}] " + " ".join(w["w"] for w in s))
    if notes:
        lines += ["", "## Listen", ""]
        lines += [f"- listen [{stamp(n['t'])}] ({n['id']}): {n['note']}" for n in notes]
        lines += ["", "Each one is the person's call: fix the word in `words.json`, or keep it as said"
                  + (f" with `{accept_cmd}`" if accept_cmd else "") + ". Nothing moves on while this list has entries."]
    if resolved:
        lines += ["", f"{len(resolved)} note(s) kept as said, by the person's decision (`resolved.json`)."]
    (folder / "transcript.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(notes)


def accept(folder, ids):
    """Keep listen notes as said. Only on the person's decision."""
    folder = Path(folder)
    current = {n["id"]: n for n in json.loads((folder / "listen.json").read_text(encoding="utf-8"))} if (folder / "listen.json").exists() else {}
    rpath = folder / "resolved.json"
    resolved = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else {}
    for i in ids:
        if i not in current:
            sys.exit(f"stop: no open listen note '{i}' (see the Listen section of transcript.md).")
        resolved[i] = {"note": current[i]["note"], "t": current[i]["t"], "kept": "as said"}
        print(f"kept as said: [{stamp(current[i]['t'])}] {current[i]['note']}")
    rpath.write_text(json.dumps(resolved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def read_vocab(path):
    p = Path(path)
    if not p.is_file():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def transcribe_to(media, folder, title, language="auto", hints=None, model="large-v3", cpu=False, vad=False, accept_cmd=""):
    """The whole job for one file: words.json, transcript.md, listen.json. Returns (data, open notes)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wj = folder / "words.json"
    if wj.exists():
        wj.replace(folder / "words.prev.json")
    if (folder / "resolved.json").exists():
        (folder / "resolved.json").unlink()  # decisions were about the earlier transcription
    data = words(media, language, hints, model, cpu, vad)
    wj.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    n = write_transcript(folder, data, title, Path(media).name, accept_cmd)
    return data, n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("media")
    ap.add_argument("out")
    ap.add_argument("--language", default="auto")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--vad", action="store_true")
    ap.add_argument("--vocab")
    a = ap.parse_args()
    data, n = transcribe_to(a.media, a.out, Path(a.media).stem, a.language, read_vocab(a.vocab) if a.vocab else [],
                            a.model, a.cpu, a.vad)
    print(f"{len(data['words'])} words ({data['device']}) -> {a.out}/words.json, transcript.md; {n} listen note(s)")


if __name__ == "__main__":
    main()
