# Sound - where every sound comes from, and the one door it comes through

Rule 2 of [rules.md](rules.md) in full. The person set it as a strict rule: sound comes from the Earshot
repository, and the agent never makes a sound of its own. So the agent never writes code that makes a sound.

## Three origins, no others

| Origin | What it is | How it enters a project |
|---|---|---|
| `clip` | the voice in the client's own clip | it is `05_prep/clip.mp4`; `vp sound mix` records it |
| `earshot` | a sound effect rendered by Earshot | `vp sound sfx` runs `earshot sfx render` (the film bank) or `earshot make --sound` (the catalogue) |
| `licensed` | music: a real recording with a licence that covers client work | `vp sound music add` files it on [the shelf](music/CONTEXT.md); the person picks it |

**Allowed on those sounds:** trim, gain, fade, EQ, compression, limiting, resampling, mixing.

**Never:** oscillators, noise generators, ffmpeg's generated audio sources, text-to-speech, AI music, writing
samples from Python or the browser, or Earshot's `forge` and `fit` commands (they author new synthesis).
Never a sound file from anywhere else: not a download dropped into a folder, not a file made by another tool.

## The one door

Every sound-related action is a `python _tools/vp.py sound ...` command (`_tools/sound.py`). Earshot is its own
program, `earshot`, started with a list of arguments. It is never imported into the workspace's Python.

| Command | What it does | Calls |
|---|---|---|
| `sound find "<words>"` | finds sound ids, so none is guessed | `earshot sounds --search`, `earshot sfx list` |
| `sound kit [preset]` | shows Earshot's own palettes | `earshot kit init --preset` |
| `sound audit` / `sound set` | the cue table; fills one cue | reads and writes `edit.json` |
| `sound sfx` | renders one take per cue | `earshot sfx render` / `earshot make --sound`, with `--json` |
| `sound music add` / `loop` / `list` | files a licensed track; files one of Earshot's three loops; lists the shelf | ffprobe; `earshot make --sound bed/...` |
| `sound music previews` / `pick` | 10-second previews; records the person's pick | ffmpeg |
| `sound mix` | places, levels, ducks, limits and sums | one ffmpeg filter graph over existing files |
| `sound master` | puts the mix on the picture; QA; credits | ffmpeg, ffprobe |
| `sound lint` | finds code that would make a sound | reads code |
| `sound verify` | renders a take again and compares hashes | the take's recorded command |

The mix builds no samples in code. It reads files and tells ffmpeg where each goes (`adelay`), how loud
(`volume`), what is summed (`amix`), how the music dips under the voice (`sidechaincompress`) and where the
ceiling is (`alimiter`). The graph it used is kept in `10_sound/stems/graph.txt`.

## Provenance

`10_sound/provenance.json` has one entry per sound file the project may use. A re-render replaces its entry.

| Origin | The entry holds |
|---|---|
| `earshot` | `file`, `sha256`, Earshot's version and bank version, the exact `argv`, the sound id, `seed`, `dur`, `apex`, `pitch`, the measured `onset_s`, `peak_s`, `end_s`, Earshot's own audit result, the cue |
| `licensed` | `file`, `sha256`, track id, title, author, provider, `url`, `licence`, `licence_url`, the credit line, the trim used (start, length, loop, gain), who picked it |
| `clip` | `file`, `sha256` |

**The mix refuses unknown audio.** Before mixing, every input file's hash must match an entry. A file with no
entry, or a take edited after it was rendered, stops the mix, which names the file. `vp sound master` checks
again that nothing changed since the mix. `vp sound verify` renders a take again from its recorded command and
confirms the same hash (bit-identical on this PC; Earshot promises that only for one machine and one set of
numeric libraries, and the command says so when it differs).

## The lint

`python _tools/vp.py sound lint ["<client>" "<project>"]` reads the code in `_tools/`, `_runtime/remotion/src/`,
`_runtime/remotion/*.mjs`, `_templates/` and the project's `remotion/src/`. It exits 1 and prints `file:line`
for anything that looks like it makes, speaks or writes a sound: numpy waveform maths, scipy signal
generators, ffmpeg generated sources, browser audio synthesis, text-to-speech, music generators, synthesis
libraries, sample writers, and Earshot imported or its `forge` / `fit` called. `vp sound mix` and
`vp sound master` run it first and stop on a hit. Docs are not scanned.

A line that is not sound code can carry the comment `sound-lint: ok <reason>`; the lint then lists it as
waived. One waiver is built in: `_tools/prep.py` writes the cut of the clip's own voice in stage 05 (a trim
with short fades of existing audio).

## The Earshot install

Earshot is installed as a uv tool, with the `mcp` extra the coding tool's plugin needs:

```
uv tool install --python 3.10 "earshot[mcp] @ git+https://github.com/Leonxlnx/earshot"
```

Installed: version 1.0.0, commit `7a7f7c5c70d4a763a1eca4b3666af7c77e313f97`, bank
`forge_v2r6+forge04r1+fit1+pluck1` (252 sounds). `earshot doctor` shows the state.

**Making sounds works. Earshot's listening tools are not installed** (`measure`, `timeline`, `critique`,
`describe`, `rank`, `realness` need the `listen` and `measure` extras). So loudness and peaks come from ffmpeg,
effect timing is measured from the rendered stem, and nobody but the person has listened to a mix.

Adding the extras was tried on 2026-12-09 and failed: uv could not replace the tool's files while Earshot was
running as the plugin's server, and it removed the half-updated environment. The install was restored from a
copy and is as before. To add them, **close every session that uses the Earshot plugin first**, then run:

```
uv tool install --python 3.10 "earshot[mcp,listen,measure,images] @ git+https://github.com/Leonxlnx/earshot@7a7f7c5c70d4a763a1eca4b3666af7c77e313f97"
```

On the failed attempt this took about 3 minutes and added 52 packages (torch is the large one) without
changing any of the present ones. The first listening command then downloads two models: about 1.1 GB, 2.2 GB
on disk (Earshot's README). Afterwards `earshot doctor` must show `listen` and
`measure` on and `earshot mcp --help` must still answer. `vp sound master` picks the tools up by itself and adds
their results to `qa.md`; that part of the code has not been run yet. To go back, close the sessions again
and run the first command above with `--force`.
