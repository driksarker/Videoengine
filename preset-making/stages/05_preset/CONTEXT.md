# 05_preset - read the board, write the pack, register it

One job: turn the studies and the person's board into the finished pack in `presets/<preset>/`, and register
it as a preset.

## Inputs
- Reference (every run): `../../references/study-prompt.md` (the brief; this stage is "After you do all of that ...")
- Reference (every run): `references/pack-shape.md` (the fixed shape of every file in the pack; the lint enforces it)
- Reference (every run): `references/writing-the-pack.md` (how each part is written, and from what)
- Reference (every run): `references/examples/` (`out-2` to `out-5`: open the one for the part in hand)
- Working (this run): in `preset-making/runs/<preset>/`: `progress.md`, `sections.md`,
  `preset-making/runs/<preset>/board/tiles.md`, the person's written analysis beside it, and the three files
  in `preset-making/runs/<preset>/studies/` (one at a time)
- Working (this run): `presets/<preset>/` (the draft pack; its `Breakdowns/` are already written)

Do NOT load: the whole board at once (one section's tiles at a time), the three studies at once, more than
one Pxx at a time, another preset.

## Process
1. Scan the board, one section at a time: that section's tiles, then the person's written breakdown of it.
   Their breakdown is the instruction for how to take that section's frames apart.
2. Inspiration Guide, one Pxx at a time. Run `python _tools/vp.py preset status <preset>` and take the first
   Pxx whose guide is not marked done. For each row of its table of moves in `studies/animation-logic.md`, run
   `python _tools/vp.py guide add <preset> --ref Pxx --from <s> --to <s> --key <s> --section "<NN Name>" --name "<short name>"`,
   open the new entry's `still.png` and `strip.jpg`, and write what happens into its `notes.md`.
   Then `python _tools/vp.py guide done <preset> Pxx`.
3. Lookbook: a palette for every Pxx, each font with a sample crop, the textures
   (`vp frames pick`, `vp frames palette`, `vp frames crop`).
4. The rule book, then the editing logic in `SKILL.md`, the `description:` line of the pack's `CONTEXT.md`,
   `sound.md` and the `Sound Guide` (from the sound study, one reference's `sound/sound.md` at a time; shape in
   `references/pack-shape.md`).
5. Run `python _tools/vp.py preset check <preset>`. Fix what it lists and run it again until it passes.
6. Tell the person the pack is ready to look at: `presets/<preset>/`, starting with `SKILL.md`, then
   `rulebook.md`, the `Inspiration Guide` folders and `Lookbook/lookbook.md`. Change what they ask for; run
   the check again.
7. When they approve it: `python _tools/vp.py preset register <preset>`.

## Outputs
- `presets/<preset>/Inspiration Guide/NN <Section>/Pxx-Ayy <name>/` (`still.png`, `strip.jpg`, `notes.md`) and
  `Inspiration Guide/_index.md` (generated)
- `presets/<preset>/Lookbook/lookbook.md` and its sample crops
- `presets/<preset>/rulebook.md`, `SKILL.md`, `sound.md`, `CONTEXT.md` (`status: ready`, `format`), `check.md`
- `presets/<preset>/Sound Guide/NN <moment>/` (`excerpt.wav`, listen-only; `notes.md`)
- `presets/_index.md` (generated: the preset menu)

## Check
The person: they browse the pack and approve it. Their approval is acted on with `vp preset register`, which
refuses unless `vp preset check` passes (`presets/<preset>/check.md`, first line `pass`). Then go to the last
section of [preset-making](../../CONTEXT.md).
