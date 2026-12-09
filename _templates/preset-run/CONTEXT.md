---
type: preset-run
title: {{title}}
created: {{date}}
---
# {{preset}} - the working folder of a preset being made

Everything the preset pipeline ([preset-making](../../CONTEXT.md)) downloads, cuts and writes on the way to the
pack in [presets/{{preset}}](../../../presets/{{preset}}/CONTEXT.md). Out of git. Where it stands:
`python _tools/vp.py preset status {{preset}}` (it rewrites `progress.md`).

| Here | Holds | Made by |
|---|---|---|
| `refs.json`, `refs.md` | the references: state, and the table people read | `vp refs add`, `vp refs status` |
| `progress.md` | one line per stage and per reference per step | generated |
| `checks.json` | the person's confirmations of stages 01 and 02 | `vp preset pass` |
| `inbox/` | videos dropped by hand for links that failed, named `P07.mp4` | the person |
| `references/Pxx/` | `video.mp4`, `source.json`, `words.json`, `transcript.md`, `scenes.json`, `sheets/`, `grabs/`, `strips/` | `vp refs add`, `vp frames ...` |
| `frames/Pxx/` | one image per scene, images only: select all and drag into Figma | `vp frames dump` |
| `frames-more/Pxx/` | the earlier states of those scenes | `vp frames dump` |
| `board/` | the person's board exports, their written analysis, `board.md`, `tiles/` | the person, `vp board tiles` |
| `sections.md` | the board's sections, confirmed with the person | stage 02 |
| `studies/` | the three studies, one section per reference | stage 04 |
