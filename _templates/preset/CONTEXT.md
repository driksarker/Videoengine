---
type: preset
title: {{title}}
status: draft
format: {{format}}
references: 0
created: {{date}}
description:
---
# {{preset}} - a preset: one editing style as a pack

Made by the preset pipeline from reference videos and the person's Figma board. `status` is `draft` until
`python _tools/vp.py preset register {{preset}}` passes; only `ready` presets are offered in the preset menu.
`format` is the shape it edits (9x16 or 16x9); stage 06 offers only presets of the project's format.
`description` is the one line that menu shows.

## Load it in layers

This folder is big. Never load it whole. Open what the step in hand needs:

| When | Open | It gives |
|---|---|---|
| any work in this style, first | [SKILL.md](SKILL.md) | what the pack holds and the style's editing logic |
| planning or building a scene | [rulebook.md](rulebook.md) | the numbered rules; cite them as "rule 13" |
| choosing a design for a line | [Inspiration Guide/_index.md](Inspiration%20Guide/_index.md) | one line per entry; then open only the chosen entries: `notes.md` and `still.png`, plus `strip.jpg` when animating |
| choosing colours, fonts, textures | [Lookbook/lookbook.md](Lookbook/lookbook.md) | a palette per reference, fonts and textures with sample crops |
| asking what a reference did at a similar line | `Breakdowns/Pxx.md`, one at a time | that reference's word-by-word timeline |
| the sound stage | [sound.md](sound.md) | which kind of sound goes with which kind of on-screen event |
| offering sounds on the planning page | `Sound Guide/NN <moment>/notes.md`, one at a time | a sound moment heard in the references: its listen-only `excerpt.wav` and the Earshot sound that matches it |

`check.md` holds the last lint result (`python _tools/vp.py preset check {{preset}}`).
