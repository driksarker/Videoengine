# preset-making - references and a Figma board in, a preset out

Makes one preset: a reusable editing style, studied from 10 to 20 reference videos and the person's own Figma
board. A preset is for one format. Only 9:16 presets can be made today; 16:9 is unfinished (U1 in
[_shared/open-items.md](../_shared/open-items.md)). Stage 02 is the person's own work and takes days, so every stage can be picked up again from disk.

| Stage | Job | Done by | Checked by |
|---|---|---|---|
| [01_references](stages/01_references/CONTEXT.md) | name the preset, gather the references, split each into scene-by-scene frames, study their sound with Earshot | the agent | the person confirms the reference table |
| [02_visual-dna](stages/02_visual-dna/CONTEXT.md) | the board: the person chooses the frames; the person or the agent sorts them into sections and writes each section's breakdown | the person (and the agent, if chosen) | the person confirms the sections and breakdowns |
| [03_breakdowns](stages/03_breakdowns/CONTEXT.md) | one word-by-word breakdown per reference | the agent | a script: `vp preset check <preset> --breakdowns` |
| [04_studies](stages/04_studies/CONTEXT.md) | three studies: design, animation logic, animation against the script | the agent | a script: `vp preset check <preset> --studies` |
| [05_preset](stages/05_preset/CONTEXT.md) | read the board, write the pack, register it | the agent | the person approves the pack; registration refuses a pack that fails its lint |

## Where things go

- Working files, new each run and out of git: `preset-making/runs/<preset>/` (a copy of `_templates/preset-run/`).
- The product: `presets/<preset>/` (a copy of `_templates/preset/`), `status: draft` until it is registered.
  Its shape and how it is loaded: [presets/CONTEXT.md](../presets/CONTEXT.md).
- The brief that stages 03 to 05 carry out, in the person's own wording:
  [references/study-prompt.md](references/study-prompt.md).

## Start or continue

- A new preset: go to [01_references](stages/01_references/CONTEXT.md).
- Continuing one: run `python _tools/vp.py preset status <preset>`. It names the next stage and, for every
  reference, which steps are done. Stages 03 to 05 work one reference at a time: finish a reference, run the
  status command, take the next. Never load several references at once.
- Not sure of the name: `preset-making/runs/` holds one folder per preset being made.

## When the preset is registered

Go back to [06_preset](../stages/06_preset/CONTEXT.md), step 1: the new preset is now in the menu.
