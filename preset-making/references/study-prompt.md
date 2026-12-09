# The study prompt - the brief for stages 03 to 05

This is the person's prompt, kept in its original wording. Only the specifics are slots:

- `{preset}`: the preset's title, as the person typed it (the `title:` of `presets/<preset>/CONTEXT.md`).
- `{N}`: the number of references whose status is ok (`python _tools/vp.py refs status <preset>`).

Read it with both slots filled at the start of stage 03, and say it back to the person in one message so
they see what is being run. Do not reword it, shorten it or add steps to it.

> I want you to learn this {preset} editing style. We've uploaded {N} references of what this editing style
> looks like and a full Figma board breaking down its design fundamentals. First, take the references and do
> a frame-by-frame breakdown with a word-by-word transcript on each of the {N} videos. Then, study three
> things. First, analyze the designs, colors, layouts, effects, proportions, and fonts. Then analyze the
> animation logic, types of animations, timing, speed, and motion curve. And finally, analyze the animation
> behavior in relation to the script. After you do all of that, I want you to scan the Figma board we
> uploaded and use the full breakdown we've given you of every scene to write a complete rule book of this
> editing style.

## Which sentence is which stage

| The prompt says | Stage | What it leaves on disk |
|---|---|---|
| "We've uploaded {N} references ... and a full Figma board" | already done in 01 and 02 | `preset-making/runs/<preset>/references/` and `board/` |
| "First ... a frame-by-frame breakdown with a word-by-word transcript on each of the {N} videos" | [03_breakdowns](../stages/03_breakdowns/CONTEXT.md) | `presets/<preset>/Breakdowns/Pxx.md` |
| "Then, study three things ..." | [04_studies](../stages/04_studies/CONTEXT.md) | `preset-making/runs/<preset>/studies/` (three files) |
| "After you do all of that ... scan the Figma board ... write a complete rule book" | [05_preset](../stages/05_preset/CONTEXT.md) | `presets/<preset>/`: inspiration guide, lookbook, rule book, skill file |

The order is part of the brief. The board is read only after the three studies: the references teach how
the style moves, the board teaches how it is designed.

With 10 to 20 references the work does not fit one sitting. Each stage goes one reference at a time and
`progress.md` records what is done, so the prompt is carried out across sessions without being run twice.
