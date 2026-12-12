# 03_route - which way this video goes

One job: record the route: what shape the clips come in, what shape the video goes out, who cuts the silences,
and how long it should be. Every later stage reads these from the project record.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project record)
- Working (this run): `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/clips.md` (sizes; "horizontal" notes)
- Reference (every run): `_shared/formats/9x16.md`, `_shared/formats/16x9.md` (labels and limits)
- Reference (when a route reaches one): `_shared/open-items.md` (the unfinished parts and their suggestions)

Do NOT load: the clips themselves, presets, later stages.

## Process
Ask one question at a time, as a question card.

1. Run `python _tools/vp.py route detect "<client>" "<project>"`. Ask **"Are the input clips 9:16 or 16:9?"**
   with the detected shape first and marked as detected. Mixed clips: say so, and let the person choose.
2. 16:9 only: ask **"Keep it 16:9, or make 9:16 clips from it?"**
   - **Keep 16:9**: route `horizontal`. Tell the person in one line that 16:9 presets are unfinished (U1): the clip
     can be prepped and reviewed, then the route stops at the preset menu until U1 is planned.
   - **Make 9:16**: route `repurpose`. Stage 04 fishes the long video for hooks; each short the person picks becomes
     its own project.
   9:16 in: route `vertical`, no question (a 9:16 clip cannot become 16:9).
3. Ask **"Did you cut the silences yourself, or should the agent cut them?"** (`manual` or `agent`).
4. Length:
   - `vertical` with `agent`: ask **"How many seconds should the video be?"**
   - `vertical` with `manual`: ask nothing. The person cut it themselves; stage 05 measures the clip, tells them
     its length, and asks then whether to keep it, shorten it, or tidy it.
   - `repurpose`: ask **"How many seconds should each short be?"**
   - `horizontal`: ask nothing. A 16:9 video keeps its length.
5. Run `python _tools/vp.py route set "<client>" "<project>" --input <9x16|16x9> --output <9x16|16x9>
   --silences <manual|agent> [--target <seconds>]`.

| Route | In | Out | Next |
|---|---|---|---|
| `vertical` | 9:16 | 9:16 | 05_prep (cut to the target), then 06_preset (9:16 menu) |
| `horizontal` | 16:9 | 16:9 | 05_prep (silences only, no crop), then 06_preset: **unfinished, U1** |
| `repurpose` | 16:9 | 9:16 shorts | 04_hooks; each short is a child project that starts at 05_prep |

## Outputs
In the project record's frontmatter: `input_format`, `format` (the output), `route`, `silences`, `target_seconds`.

## Check
A script: `python _tools/vp.py route show "<client>" "<project>"` prints the route and names the next stage. Read
that line back to the person; they confirm it. Then go to the stage it names:
[04_hooks](../04_hooks/CONTEXT.md) or [05_prep](../05_prep/CONTEXT.md).
