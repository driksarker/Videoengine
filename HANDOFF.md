# Handoff: the three-route rebuild of the video workspace (2026-12-12)

You are picking up development of this workspace in a new chat. Read this whole file before doing anything. It
tells you what the person asked for, what was built and why, exact file and function locations, how everything
was tested, what is still unfinished, and how to work here without breaking what exists.

This message is about **maintaining the workspace itself**, so do NOT start with the client question from
`AGENTS.md` ("What is the name of the client?"). That question is for editing a client's video.

---

## 0. Ground rules for you (read first)

1. **Nothing is committed.** All work below is uncommitted in the working tree on branch `main` (the only commit is
   `e0147cd Add the video production workspace`). `AGENTS.md` also had uncommitted edits from before this work
   (a Trail section); they are kept. Do not run `git checkout`, `git stash`, `git reset` or anything that discards
   working-tree changes. Ask the person before committing; if they say yes, branch first.
2. **Only one chat edits this workspace at a time.** Nothing coordinates concurrent edits. If another chat is
   working here, stop and tell the person.
3. **Use Trail before reading code** (the person's global rule): `trail ask "<question>" --source`,
   `trail grep "<literal>"` for every occurrence, `trail callers <symbol>` before changing a symbol,
   `trail skeleton <file>` for a file's API. Run `trail build` after big changes. Save a learning with
   `trail note` only when the person asks.
4. **Ask one question at a time**, as a question card when your tool has one (workspace rule 4 in `AGENTS.md`).
5. **The hard rules in `_shared/rules.md` never bend:** Remotion is the only renderer; Earshot is the only source
   of sound (no oscillators, TTS, generated audio, no `lavfi` audio in workspace code; `vp sound lint` enforces
   it); only the person plans the edit; checks are gates; originals are never changed; describe only what was
   looked at; assets carry their source; client material stays on this PC.
6. **Run every command from the workspace root.** Give paths to tools as quoted arguments. The command is
   `python _tools/vp.py <group> <command>`; `python _tools/vp.py help` lists everything.
7. The workspace follows ICM (Interpretable Context Methodology): the folder structure is the workflow; each
   stage's `CONTEXT.md` is a contract (Inputs, Do NOT load, Process, Outputs, Check). Keep that shape when you
   change a contract. `.claude/skills/icm-architect/SKILL.md` is the skill for structural changes.

---

## 1. What the workspace is

An agency workspace where one coding agent edits short-form videos for clients. Raw clips come in, a finished
master goes out. Two pipelines:

- **Edit pipeline** `stages/01..11`: one run per video project, under `clients/<Client>/<YYYY-MM-DD_project>/`.
- **Preset pipeline** `preset-making/stages/01..05`: makes a reusable editing style ("preset") from 10 to 20
  reference videos plus the person's Figma board; output goes to `presets/<preset>/`.

Python tools live in `_tools/` (entry: `_tools/vp.py`, which dispatches groups to modules). The Remotion render
engine is `_runtime/remotion/`; the planning web page is `_runtime/plan/plan.html` served by `_tools/plan.py`.
Shared rules and formats: `_shared/`. Blank starters: `_templates/` (a new client/project/preset is a copy).

Read these for orientation, in this order: `AGENTS.md` (routing), `CONTEXT.md` (the pipelines and the three
routes), `flowchart.md` (the whole flow as a Mermaid picture), `_shared/open-items.md` (what is unfinished).

---

## 2. What the person asked for (their brief, condensed faithfully)

Session start stays the same: ask the client (existing from a list, or a new folder), then old or new project.
New project folder name `YYYY-MM-DD_project-name`. Then, after the clips come in, new questions:

- **"Are the input clips 9:16 or 16:9?"**
- **16:9 in** → "Keep 16:9, or make 9:16?"
  - **Keep 16:9** → "Did you cut the silences yourself, or should the agent?" → if the agent: it cuts them →
    show the person the raw cut clip → **16:9 preset menu** (16:9 presets are different from 9:16 presets) →
    custom 16:9 preset creation. The person said to **keep the 16:9 preset side open-ended**; they will come back
    to it.
  - **Make 9:16** (repurposing long-form into shorts) → silences question → "How many seconds should each short
    be?" → **hook fishing** → a sheet of hooks + scripts → pick one or more → raw edited clips (silences cut,
    put together, no animation) → the person reviews the raw flow → **9:16 preset menu**.
- **9:16 in** → output is always 9:16 → "Did you cut the silences, or should the agent?"
  - Agent cuts → "How many seconds?" → the agent cuts silences so the clip lands on that length.
  - Person cut → "How many seconds?" → **open question from the person**: what happens if the typed length
    differs from the real length of their hand-cut clip. Leave open, remind them.
  - → 9:16 preset menu.

**Hook fishing**, in the person's words: turn a 4–6 minute video into short clips, a "content waterfall", each
clip fitting the time constraint they give. It must be **configurable**: the person inputs **hook structures**;
the engine compares them against the video transcript and returns matches. The model's own judgement of what is
a viral hook should also be used. Output: a **sheet of hook options with scripts**, containing **the exact
original words, no paraphrasing** ("we are not going to be able to paraphrase a reel"). One long video can give
several shorts. The person will give more context on hook fishing later. They welcomed ideas to make it better.

**Custom 9:16 preset creation**: name the preset, give 10–20 inspiration links; every video is split into
frames **and its sounds are reverse-engineered with Earshot** (in this same phase). Then style curation, as
today: one settled frame per scene; a moodboard of 70+ screenshots in Figma, sorted into sections (A-roll,
B-roll, full-screen animations, …); a step-by-step breakdown per section; the 25 example images. The person asked
whether they can **either** do the sorting/analysis by hand **or** upload an image of the board and let the AI
sort and describe it. Then the pack is made as today (Breakdowns, Inspiration Guide, Lookbook, rule book,
SKILL.md, sound) and it joins the preset menu. Then the planning web page as today, **with sound examples on it
too** (plan the sounds the way shots are planned). Then caption sheet, storyboard, Remotion render, as today.

They also asked: what does "continue a project, read its status from disk, jump to that stage" mean (answered:
each approved stage writes `check.md` = `pass`; `vp status` names the first stage not approved, and the session
opens there), and whether "30-second padding" around silences is real (answered: it is **30 milliseconds**,
`--pad 0.03`; silences longer than **0.2 s** (`--gap 0.2`) are cut; the 30 ms stops word edges being clipped).

---

## 3. Decisions the person made (do not reopen without asking them)

| Decision | Chosen | Ruled out, and why |
|---|---|---|
| How shorts from one long video are stored | **One child project per picked hook**: `<date>_<parent-slug>-hook-NN`, linked by `parent:` | One project holding clip-01, clip-02…: every later stage and tool would need per-clip folders; status gets unreadable |
| How reference sound is reverse-engineered | **Earshot's own listening tools** (`timeline`, `describe`, `rank`, `measure`) | Demucs stem separation: an extra ~2 GB install; the person said Earshot can do it, and Earshot already owns sound here |
| Who sorts the Figma board | **Asked each time**: the person by hand, or the agent **from an uploaded board image** plus the reference frames | Reading the board through the Figma API/connector: the person believes it needs paid API access; not used |

Further decisions taken while building (reasonable defaults; the person approved the plan containing them):
- Preset choice moved **after** prep: the person reviews the raw clip before choosing a look.
- Stages renumbered 01–11 (no projects existed, so no migration was needed).
- A hook is stored as **word/sentence index ranges, never text**: the sheet's text is generated from the
  transcript, so paraphrasing is impossible by construction.
- Speech is **never slowed or stretched** to reach a target length.
- Reference audio excerpts are **listen-only**; they can never reach a mix (the mix already refuses any file
  without a provenance entry).
- The board-sorting section list lives beside its stage (`preset-making/stages/02_visual-dna/references/`), not
  in `_shared/` as first planned, because only that stage reads it.

---

## 4. The new edit pipeline

| # | Folder | Job | Gate |
|---|---|---|---|
| 01 | `stages/01_intake` | client, project | person confirms the line read back |
| 02 | `stages/02_raw-clips` | gather and index raw clips (`clips.md` notes "horizontal") | person confirms the clip list |
| 03 | `stages/03_route` (**new**, replaced `03_format`) | input aspect, output, who cuts silences, target length | person confirms the route |
| 04 | `stages/04_hooks` (**new**) | repurpose route only: hook fishing, then spawn shorts | person picks; `hooks spawn` records pass |
| 05 | `stages/05_prep` | words timed, silence cut to target (or measure only), crop/scale; **raw clip review** | person watches `clip.mp4` |
| 06 | `stages/06_preset` (was 04) | preset menu **filtered by format**, or make one | person's pick |
| 07 | `stages/07_plan` (was 06) | planning page; now with **Sound** per beat and **Music** | person says it is planned |
| 08 | `stages/08_captions` (was 07) | assets, timeline, caption sheet | person approves |
| 09 | `stages/09_storyboard` (was 08) | key-moment stills | person approves |
| 10 | `stages/10_scenes` (was 09) | Remotion scenes, draft | person approves |
| 11 | `stages/11_sound` (was 10) | Earshot effects, music, master; audit starts from the person's sound plan | person approves master |

**The three routes** (`route:` in the project record, set by `vp route set`):

| Route | In → Out | Path |
|---|---|---|
| `vertical` | 9:16 → 9:16 | 05 → 06 → 07 … 11 |
| `horizontal` | 16:9 → 16:9 | 05 (silences only, scale, no crop) → 06, where it **stops: U1** |
| `repurpose` | 16:9 → 9:16 shorts | 04 → one child project per pick; each child 05 → 06 → 07 … 11 |

**Project record keys** (`clients/<Client>/<project>/CONTEXT.md` frontmatter; template
`_templates/project/CONTEXT.md`): `route`, `input_format`, `format` (the output), `silences` (`manual|agent`),
`target_seconds`, `preset`, `status`. A child (short) also has `parent`, `raw_from` (the parent's folder name,
whose raw clips it uses), `hook` (e.g. `H03`), `keep` (source-second ranges, e.g. `0.500-6.600,11.000-16.200`).

**Formats**: `_shared/formats/9x16.md` (1080×1920, 30 fps, `max_seconds: 60`) and the **new**
`_shared/formats/16x9.md` (1920×1080, 30 fps, `max_seconds: 0` = no limit). The length the person wants is
`target_seconds` in the record; `max_seconds` is the platform ceiling.

---

## 5. What was built, file by file (line numbers as of this handoff; re-check with `trail skeleton`)

### Routing and status
- `_tools/ws.py`: `PROJECT_STAGES` now `["04_hooks","05_prep","07_plan","08_captions","09_storyboard","10_scenes","11_sound"]`;
  new `ROUTES` dict; new `raw_clips_dir(pdir)` (L162) returns the parent's raw clips for a short.
- `_tools/intake.py`: `next_stage` (L39) — no clips → `02_raw-clips`; no route → `03_route`; repurpose parent →
  `04_hooks` then `done`; then `05_prep`; then `06_preset` (preset not set); then 07–11. `children(pdir)` (L64)
  lists a parent's shorts. `clip_aspects` (L207) and `cmd_route` (L218): `vp route detect | set | show`; refuses
  9:16→16:9; requires `--target` except for horizontal. `vp format set` was removed (route sets the format).
  `project list` and `status` show route, target, parent and shorts. `cmd_clips` refuses adding clips to a short.
- `_tools/vp.py`: new groups `route` (intake) and `hooks` (hooks).

### Prep (stage 05) — `_tools/prep.py`
- `context(client, project, stage="05_prep")` (L77): reads `route`, `silences`, `target_seconds`, `keep`,
  `parent`; computes `c.limit` = 0 for horizontal, else the target, else the format's max (capped by the format);
  `c.group` = `hooks` when the stage is `04_hooks` (so messages and the accept command name the right group).
- `against_limit(c, length)` (L115): one phrase for over/short/within; tolerance `TOLERANCE = 1.0` s.
- `cmd_words(a, stage)` (L441) is reused by 04_hooks; it now returns `(c, data, islands)` (the `main` dispatcher
  ignores the return). `cmd_accept(a, stage)` likewise.
- `cmd_cut` (L651): `--target` (alias `--max`); keep ranges default to the record's `keep` for a short;
  `--no-cut`, and also automatic when `silences: manual` and no `--gap` is given (keeps ranges whole, measures);
  when short of the target, relaxes the gap through `RELAX = (0.3, 0.4, 0.5)`, and only reports it if the length
  actually grew; verdicts for over / short. `--gap` default is now None (then 0.2). A hand-cut clip
  (`silences: manual`) gets its verdict from `hand_cut(c, length, target)` (U2, done 2026-12-12, see §8).
- `cmd_frame` (L902): when the source already has the output's shape and no `--layout` is given, it skips face
  tracking and only scales (fast path for 9:16→9:16 and 16:9→16:9).
- `_tools/build.py`: the two `max_seconds` checks accept 0 as "no limit".

### Hook fishing (stage 04) — `_tools/hooks.py` (new)
- `vp hooks words` (L114): runs prep's word timing into `04_hooks/`, then `sentence_table` (L80) /
  `write_sentences` (L99) → `sentences.md` + `sentences.json`: every sentence as `S12`, its word range
  `w340-w371`, source times, seconds of voice, words per second, energy (dB vs the video's median sentence).
- `vp hooks accept`: listen notes (unsure words), as `prep accept`.
- The **agent** writes `04_hooks/hooks.json` (shape in `stages/04_hooks/references/hook-fishing.md`):
  `{"hooks":[{"id","title","structure"(id or "model-pick"),"why","hook":["S12-S13"],"body":["S14-S16","w530-w561"],"order":"source"|"hook-first","score":{"structure":0-5,"payoff":0-5}}]}`.
- `vp hooks build` (L245) via `check_hooks` (L154): errors (exit 1) for bad spans, overlaps, out-of-order spans,
  unknown structure ids; flags for openings that lean on context (`DANGLING_FIRST`, `DANGLING_PHRASES`), not
  ending on a sentence end, length off the target, mostly-shared words with another hook. Length uses
  `cut_length` (L147) = the exact segmenting `prep cut` uses, so the sheet's length equals the real cut. Score /10
  from structure, payoff, standalone, clean end, length fit, energy. Writes `hooks.md` (best per structure, then
  each hook with verbatim **Hook** and **Script**).
- `vp hooks spawn <H..>` (L297): refuses while listen notes are open; a rearranged (`hook-first`) hook is
  spawned alone with `--bridge` (U4, done); stamps each child project, writes its record keys, hard-links (or copies) the long video's
  `source.mp4`, `words.source.json`, `speech.json`, `shots.json`, `transcript.md`, etc. into the child's
  `05_prep/` plus a `hook.md`; writes the parent's `04_hooks/check.md` = pass.
- `_shared/hooks/structures.md` (new): the person's hook-structure sheet; the engine reads `## id · Name`
  headings. It holds **five sample structures** (contrarian, mistake, result, question, story) until the person
  supplies theirs (U3).

### Presets by format — `_tools/presets.py`, `_tools/index.py`
- `pack_format` (L97) (a pack without `format` counts as 9x16); `cmd_new` (L102) takes `--format`, and **stops for
  16x9 with the U1 message**; `cmd_list` (L126) takes `--format`; `cmd_set` (L143) refuses a preset of the wrong
  format and refuses until `05_prep` passed; `lint_record` validates `format`; `--format` added to
  `flags_first` (that bug caused argument scrambling once — keep it).
- `_templates/preset/CONTEXT.md` has `format: {{format}}`; `_templates/preset/Sound Guide/` exists.
- `index.py` shows the format in generated `_index.md` lines.

### Agent board sorting (preset-making stage 02)
- `vp board match <preset>` → `cmd_board_match` (L393) with `board_regions` (L367) and `dhash` (L360): finds every
  picture on the exported board PNG (differs from the board's background colour), crops it to `board/crops/Bnnn.png`,
  and matches it to its source frame in `frames/` or `frames-more/` by a 256-bit difference hash (≤40 = match,
  41–64 = nearest guess, near-identical alternatives listed as "as close"). Writes `board/match.md` + `match.json`.
- `preset-making/stages/02_visual-dna/CONTEXT.md` now first asks "Sort and describe the board yourself, or let the
  agent do it?". Agent path: `references/agent-sort.md` (the block printed to the person + the agent's steps) and
  `references/section-types.md` (10 section types, what to recognise, what to measure, the draft shape). The
  original manual block `references/visual-dna-steps.md` is unchanged and still printed word for word.

### Sound study (preset-making stage 01) — `_tools/refs.py`, `_tools/sound.py`
- `vp refs sound <preset> [Pxx…|--all] [--detail low|normal|high] [--redo]` → `cmd_sound` (L423): runs
  `earshot timeline <video> --detail high --json --out sound/timeline.json`; `sound_moments` (L398) keeps exposed
  non-speech/non-music events, merges events < 0.15 s apart, marks "on a cut" (± 0.07 s) and the word it lands on;
  nearest Earshot ids via `sound.find_ids` (L426, factored out of `vp sound find`); cuts a listen-only excerpt
  per moment with ffmpeg (trim only); writes `references/Pxx/sound/sound.md`, `sound.json`, `excerpts/Exx.wav`.
  Earshot's `timeline` takes ~45–60 s per 20 s of video on this CPU.
- Pack: `presets/<p>/Sound Guide/NN <moment>/` with `excerpt.wav` (listen-only) and `notes.md` with bold field
  lines `**Reference:**`, `**On screen:**`, `**Earshot:**`, `**Seen in:**`. `lint_sound_guide` (presets.py L812)
  checks it; an empty Sound Guide is only a note. Shape documented in
  `preset-making/stages/05_preset/references/pack-shape.md` and `writing-the-pack.md`.

### Planning page sound (stage 07) — `_tools/plan.py`, `_runtime/plan/plan.html`, `_tools/sound.py`
- `vp sound preview "<client>" "<project>" <id>…` → `cmd_preview` (sound.py L496): renders Earshot takes into
  `07_plan/sound-previews/` with `provenance.json` (preview only, never mixed).
- `plan.json` (shape: `stages/07_plan/references/plan-json.md`): optional per beat `sound_options` (S1–S3: name,
  earshot, why, preview, optional `reference: {excerpt, what}`) and optional top-level `music: {feel, seen}`.
  `validate` (L92) checks them; `cmd_build` copies audio into `07_plan/sounds/`; `clean_answers` (L364) keeps the
  person's `sound`, `sound_used` per beat and `music`; `write_md` (L322) writes them into `plan.md`;
  `cmd_check` reports sound planned (sound is optional, never blocks).
- `plan.html`: a **Music** card and, per beat, **"What do you hear?"** with sound option cards (preview player,
  reference-excerpt player, "Use this"). Server serves `.wav/.mp3/.m4a/.ogg/.flac` with audio MIME types.
- `vp sound audit` adds "The person's sound plan (from the planning page)" via `sound_plan` (L481).

### Docs updated
`AGENTS.md`, `CONTEXT.md` (routes table), `flowchart.md` (rewritten: three routes, hook fishing, both board
paths, sound study, orange dashed UNFINISHED boxes U1–U5), `clients/CONTEXT.md`, `presets/CONTEXT.md`,
`preset-making/CONTEXT.md`, every renumbered stage contract and reference, `_shared/sound.md` (Earshot install
state), `_shared/open-items.md` (new), `stages/01_intake` (resume explained), `stages/02_raw-clips`.

---

## 6. How it was tested, and what was NOT

All tests used throwaway data (test client "ZZ Test", preset "zz-test-look"), since deleted. Verified:
- Routes: detect from clips; 9:16→16:9 refused; `status` names the right next stage for parent, child, 16:9.
- Hooks: build errors exit 1; dangling opening, length and duplicate flags; (U4 since built, see §8); spawn creates two children with correct records; child `prep cut` uses the record's keep ranges;
  `prep frame` crops 16:9 → 1080×1920; sheet length equals the real cut length (9.6 s).
- Prep: horizontal = no limit, scale only; `--no-cut`; gap relaxing; short-of-target and manual-mismatch messages.
- Presets: `--format 16x9` stops with U1; Sound Guide lint flags missing excerpt / empty Earshot line.
- Board match: 7 regions found on a synthetic board, 6 matched, non-frame box reported as no match.
- Sound study: a test reference built from real Earshot renders; found all three planted moments at the right
  times; nearest id for the whoosh was the exact sound planted.
- Planning page: build, serve, audio served as `audio/wav`, save with sound answers, `plan.md` and `plan check`
  correct; rendered in headless Edge and inspected visually; page JS passes `node --check`.
- `vp sound lint` passes; `vp doctor` passed except yt-dlp and Remotion at the time; both are now installed (see §7). Stages
  08–11 have still never rendered on this PC.

**Not verified:**
- Nothing has run on **real footage with real speech** (Whisper transcription was faked with synthetic word
  timings because the test clips had a sine tone). The first real project is the real test.
- The **Mermaid flowchart was not rendered** (the render was blocked); it was only reviewed by hand. Mermaid can
  move a node into a later subgraph that mentions it — cross-subgraph edges were moved outside subgraphs for that
  reason. Check it renders.
- `vp sound mix` refusing a reference excerpt was not exercised (relies on existing provenance logic).
- Stages 08–11 were only renumbered, not re-run.

---

## 7. State of this PC

- Python 3.12 (system, no `.venv`): **opencv-python-headless was installed** during this work (needed by
  `prep frame`).
- **Earshot 1.0.0** with `listen`, `measure`, `images`, `mcp` extras installed via uv (commit
  `7a7f7c5c70d4a763a1eca4b3666af7c77e313f97`); executable `~/.local/bin/earshot.exe`, **not on PATH**; `vp` and
  `doctor.py` find it there. Models cached in `~/.cache/earshot`. CPU torch.
- **yt-dlp 2026.12.06** installed via winget (on the user PATH; shells opened before the install don't see it).
- **Remotion engine** installed (`npm install` in `_runtime/remotion`, remotion 4.0.547) with its Chrome Headless
  Shell in `node_modules/.remotion/`. This PC cannot reach remotion.media over IPv6, so the browser download only
  worked with `NODE_OPTIONS="--no-network-family-autoselection --dns-result-order=ipv4first" npm run browser`.
  npm skipped esbuild's postinstall script; esbuild works anyway. `vp doctor` passes fully.
- Some example images referenced by docs do not exist on disk (pre-existing): `preset-making/stages/02_visual-dna/references/examples/*.png`,
  `preset-making/stages/05_preset/references/examples/*.png`, `stages/05_prep/references/thirds-reference.png`.

---

## 8. Unfinished items — how to pick each up

Full text and suggestions: `_shared/open-items.md`. When you finish one: build it, remove it from
`open-items.md`, remove its orange box from `flowchart.md`, remove its mention from the contracts and from
the tool messages listed here.

### U1 — 16:9 presets, and making a 16:9 custom preset
- Where it stops: `presets.py` `cmd_new` (`if a.format == "16x9": ws.stop(U1)`), `cmd_list` prints `U1` for 16x9;
  `stages/06_preset/CONTEXT.md` step 2; `stages/03_route/CONTEXT.md` warns on "keep 16:9";
  `_shared/formats/16x9.md` "Unfinished" paragraph.
- Already works for 16:9: route, prep (silence cut, scale), raw review; `refs add`, `frames dump`, `refs sound`
  are format-agnostic.
- Needs designing with the person: a 16:9 section list (cut-away B-roll, lower thirds, chapter cards, punch-in
  zooms, screen recordings, side-by-side) — likely a 16:9 variant of `section-types.md` and of the Visual DNA
  block (the 25 examples are vertical); the planning page for long videos (hundreds of beats → group by chapter;
  `plan.py` validate requires one beat list); safe areas; music policy for long-form; whether stages 08–10
  (captions, storyboard, scenes) need 16:9 variants in `_runtime/remotion/`.

### U2 — hand-cut clip vs typed length: **DONE (2026-12-12)**
- `vertical` + `silences: manual`: stage 03 asks no length (`intake.cmd_route` no longer needs `--target`).
- `prep words` / `prep cut` print "Your clip is N s" via `prep.hand_cut(c, length, target)` and the agent asks
  keep / shorter / light tidy; over the format's max it warns first.
- Shorter: the agent picks sentences to drop (step 4), shows them, then `prep cut --target N --keep ...`; with
  `silences: manual` the `--target` is written to `target_seconds` in the record. Longer is refused.
- Light tidy: `prep cut --tidy` = `TIDY_GAP 0.6` / `TIDY_PAD 0.15` (pauses over 0.6 s become about 0.3 s).
- Also fixed: `hooks.cut_length(..., manual)` now measures a hand-cut long video's shorts as `prep cut` will
  (ranges kept whole), so the hook sheet's length matches the real cut; the sheet says "once cut".
- Also fixed: `prep.cmd_words` printed its output list after `return` (never shown).

### U3 — the person's real hook-structure sheet
- **Decided (2026-12-12):** shared sheet always applies + optional per-client sheet `clients/<Client>/hooks.md` adding types on top. The person pastes hooks by hand.
- Where: `_shared/hooks/structures.md`. The person will supply it. Keep `## id · Name` headings (parsed by
  `hooks.structures()`); each structure: pattern, 2–3 real examples, payoff, "not when". Then delete the U3
  paragraph at the top of the file.

### U4 — rearranged shorts (hook taken from later, played first): **DONE (2026-12-12)**
- Decided by the person: allowed; per rearranged short the agent asks how to bridge the jump back and follows
  their instruction (no options offered unless they ask).
- `hooks.check_hooks`: a `hook-first` short whose spans run back in the source must move only its hook (hook
  spans and body spans each in source order) and the hook must be whole sentences; else an error. The sheet flags
  "rearranged" with where it jumps back, and a **Plays:** line. `hooks.rearranged(h)` is the test.
- `hooks spawn H.. --bridge "<their words>"`: a rearranged pick is spawned alone and only with `--bridge`; the
  child's record gets `keep` in **play order**, `order: hook-first`, `bridge`; `hook.md` repeats the instruction.
- `prep.parse_keep(text, dur, any_order)`: out-of-order ranges only when the record says `order: hook-first`;
  never overlapping. `speech_segments` / `on_grid` merge only going forward; `cut_audio` starts a new decode group
  at a jump back; `words_on_cut` finds a word's piece through a start-sorted index and never stretches a word
  across a jump back.
- `prep.cmd_cut`: frames are split into forward-running blocks; one block = the old single ffmpeg pass
  (`select_pass`), more = one `select_pass` per block, joined with the concat demuxer (`-c:v copy`) and muxed
  with the play-order `cut.wav`. `cut.json` gets `jumps` (clip seconds) and `bridge`; `cut.md` a **Rearranged**
  line. `prep frame` needed no change (its joins follow play order).
- Stage 07 contract: a beat starts at the jump; its options are ways of doing what `bridge` says.
- Tested on a throwaway 16:9 project with faked word timings: bad hooks refused; spawn refusals; the cut's first
  frame matched source 23.0 s and the frame after the jump matched source 0.5 s; 350 frames = 11.67 s of sound;
  `prep frame` cropped it to 1080x1920 with the frame count kept; an in-order short still cuts in one pass.

### U5 — learning from which shorts performed
- **Deferred by the person (2026-12-12)** to a later phase; see `_shared/open-items.md` U5.
- Suggestion: a `result:` key in a short's record; a command that totals results per structure and writes a win
  count into `structures.md`, so fishing ranks proven structures first. Nothing built.

### Also open from the brief (not numbered)
- The person said they will give **more context on hook fishing** and on **9:16 presets** later.

---

## 9. Quick command reference

```
python _tools/vp.py help
python _tools/vp.py doctor
python _tools/vp.py status ["<client>" ["<project>"]]
python _tools/vp.py route detect|set|show "<client>" "<project>" [--input 16x9 --output 9x16 --silences agent --target 45]
python _tools/vp.py hooks words|accept|build|spawn "<client>" "<project>" [...]
python _tools/vp.py prep words|accept|cut|frame "<client>" "<project>" [--target S] [--no-cut] [--keep a-b,c-d]
python _tools/vp.py preset list [--format 9x16] | new "<name>" [--format 9x16] | set | check | register
python _tools/vp.py board tiles|match <preset>
python _tools/vp.py refs sound <preset> --all
python _tools/vp.py sound preview "<client>" "<project>" <earshot-id> ...
python _tools/vp.py sound find "<words>"
python _tools/vp.py sound lint
python _tools/vp.py plan build|open|stop|check "<client>" "<project>"
```

---

## 10. First things to do in the new chat

1. Run `git status --short` and `python _tools/vp.py doctor` to confirm the state matches §5 and §7.
2. Ask the person which item they want to work on (U1–U5, or something new). One question.
3. Before changing a symbol, `trail callers <symbol> --depth all`. After changes, `trail build`, `vp sound lint`,
   and a smoke run of the affected commands on a throwaway client (delete it afterwards).
4. Keep `flowchart.md`, `_shared/open-items.md`, the stage contracts and this file in step with what you change.
