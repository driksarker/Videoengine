# 07_plan - the planning document

One job: give the person a planning page for this clip, and get back their plan for every beat, in their
own words. The agent offers; only the person plans.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the record: its preset; for a rearranged
  short also `bridge`, the person's instruction for the jump back)
- Working (a rearranged short only): the **Rearranged** line of `clients/<Client>/<YYYY-MM-DD_project>/05_prep/cut.md`
  (where the jump is, in clip seconds)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/05_prep/transcript.md` and
  `clients/<Client>/<YYYY-MM-DD_project>/05_prep/words.json` (the clip's words; a word's place in the list is its number)
- Working (this run): three or four frames of `clients/<Client>/<YYYY-MM-DD_project>/05_prep/clip.mp4` (its
  colours, for the palettes)
- Working (this run): `presets/<preset>/CONTEXT.md` first. It says how to load the pack in layers. Then only
  `presets/<preset>/SKILL.md`, `presets/<preset>/rulebook.md`, `presets/<preset>/Lookbook/lookbook.md`, the
  Inspiration Guide's `_index.md`, and the `notes.md` and `still.png` of entries you are weighing for a beat.
  A breakdown (`Breakdowns/Pxx.md`) only when a line needs it. For sound: `sound.md`, `Sound Guide/`'s folder
  names, and the `notes.md` of entries you are weighing for a beat.
- Reference (every run): `references/planning-prompt.md` (the person's prompt; run its fuller version)
- Reference (every run): `references/plan-json.md` (the file you write)
- Reference (every run): `references/page.md` (how the page works, what it saves)
- Reference (every run): `_shared/rules.md` (rule 3)

Do NOT load: the whole preset, every Inspiration Guide entry, every breakdown, another project's plan.

## Process
1. Read the Inputs in that order. Pull the frames, e.g.
   `ffmpeg -y -ss 4 -i "<project folder>/05_prep/clip.mp4" -frames:v 1 "<project folder>/07_plan/look-1.png"`.
2. Write `07_plan/plan.json` as `references/plan-json.md` describes: the beats, three real options per
   beat from the Inspiration Guide, your own pick, three or four palettes, the lookbook's font pairings.
   When the preset has a Sound Guide: up to three sound options on the beats where something should be heard,
   each an Earshot sound rendered with `python _tools/vp.py sound preview "<client>" "<project>" <id> ...`, beside
   the Sound Guide excerpt it is modelled on; and the music feel from `sound.md`. Nothing of the person's goes in it.
   A rearranged short: start a beat at the jump, and make its options ways of doing what `bridge` says (their
   instruction is followed, not re-decided). Spoken words are never added: any words at the jump are on screen.
3. Run `python _tools/vp.py plan build "<client>" "<project>"`. Fix what it lists; run it until it passes.
4. Run `python _tools/vp.py plan open "<client>" "<project>"`. It prints the page's address and returns at
   once. Give the person the address and the lines under "Tell the person" in `references/page.md`.
5. Wait for the person. The page saves as they type. Never write `answers.json`, `plan.md` or `images/`,
   and never suggest a filled-in plan in their place.
6. When they say it is planned, run `python _tools/vp.py plan check "<client>" "<project>"`. Anything
   missing: tell them which beats or picks, and wait again.

## Outputs
In `clients/<Client>/<YYYY-MM-DD_project>/07_plan/`:
- `look-1.png` and so on (the frames pulled in step 1), `plan.json` (what the agent offers) and, generated from it, `page.json`, `beats/`, `stills/`
- `answers.json`, `images/` and `plan.md`: the person's plan, written only by the page

## Check
The person: they say the plan is done, and `python _tools/vp.py plan check "<client>" "<project>"` exits 0.
Then record it: `python _tools/vp.py check pass "<client>" "<project>" 07_plan`, and run
`python _tools/vp.py plan stop "<client>" "<project>"`. Before the next stage, read `07_plan/plan.md` and
open every image in `07_plan/images/`; ask about anything unclear. Then go to
[08_captions](../08_captions/CONTEXT.md).
