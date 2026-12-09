---
type: project
title: {{project}}
client: {{client}}
created: {{date}}
format:
preset:
status: 02_raw-clips
description:
---
# {{folder}} - {{project}}

One video for {{client}}. This file is the project's record: `format`, `preset` and `status` above are the only
state kept here. `status` names the next stage to run and is rewritten by `python _tools/vp.py status`.

Raw clips: `../raw-clips/{{folder}}/` (index: `clips.md`).

| Folder | Stage contract | Holds |
|---|---|---|
| `05_prep/` | `stages/05_prep/CONTEXT.md` | word timings, the cut, the 9:16 clip |
| `06_plan/` | `stages/06_plan/CONTEXT.md` | the planning document and the person's plan |
| `07_captions/` | `stages/07_captions/CONTEXT.md` | assets, captions, the caption design sheet |
| `08_storyboard/` | `stages/08_storyboard/CONTEXT.md` | key-moment stills and the storyboard sheet |
| `09_scenes/` | `stages/09_scenes/CONTEXT.md` | scene reviews, drafts, revision notes |
| `10_sound/` | `stages/10_sound/CONTEXT.md` | sound audit, takes, music options, the master |

A stage is finished when its folder holds `check.md` with `pass` on the first line.

## Notes

