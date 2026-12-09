# 07_captions - assets, the timeline, the caption design

One job: collect what the plan needs, write the timeline, and get the caption design approved.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/06_plan/plan.md` (the person's plan per beat, palette, fonts)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/remotion/src/edit.json` (made in step 1)
- Reference (every run): `_shared/edit-json.md`
- Reference (every run): `references/assets.md`
- Reference (every run): `references/captions.md`
- Reference (every run): `presets/<preset>/CONTEXT.md`, then only the caption rules in its rule book and the fonts in its lookbook

Do NOT load: `words.json` (step 3 prints it), the engine's code, the preset's Breakdowns or guide entries.

## Process
1. Run `python _tools/vp.py build init "<client>" "<project>"`. It copies the look and each beat's plan from
   stage 06 into `edit.json` when it can.
2. List what the plan needs by kind (images, illustrations, B-roll, icons, fonts) in `07_captions/assets.md`
   and collect it, as `references/assets.md` says. Tell the person what is "needs from you".
3. Run `python _tools/vp.py build words "<client>" "<project>"`. Finish `edit.json`: the look and one beat per
   beat of the plan (its `plan` word for word) where step 1 left them empty, then `key`, `keyWord` and `scene`
   on the designed moments, and the cues' `event`.
4. Run `python _tools/vp.py captions split "<client>" "<project>"`. Adjust the pages, mark the special words,
   and set `remotion/src/captionStyle.ts`, as `references/captions.md` says.
5. Run `python _tools/vp.py build check "<client>" "<project>"`. Fix what it lists.
6. Run `python _tools/vp.py captions sheet "<client>" "<project>"`. Open the sheet yourself first.
7. Send the sheet and the clip: **"Here's the text design sheet for the captions. Tell me anything to fix."**
   Redo steps 4 to 6 for every note.

## Outputs
- `07_captions/assets.md`, `07_captions/caption-sheet.png`, `07_captions/captions-preview.mp4`
- `remotion/`: `src/edit.json`, `src/captionStyle.ts`, `public/assets/`, `public/fonts/`

## Check
The person approves the caption design sheet. Then run
`python _tools/vp.py check pass "<client>" "<project>" 07_captions` and go to
[08_storyboard](../08_storyboard/CONTEXT.md).
