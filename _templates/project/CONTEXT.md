---
type: project
title: {{project}}
client: {{client}}
created: {{date}}
route:
input_format:
format:
silences:
target_seconds:
preset:
status: 02_raw-clips
description:
---
# {{folder}} - {{project}}

One video for {{client}}. This file is the project's record: the route (`route`, `input_format`, `format`,
`silences`, `target_seconds`, set in stage 03), `preset` and `status` are the state kept here. A short made by hook
fishing also has `parent`, `raw_from`, `hook` and `keep` (source seconds, in play order); a rearranged one also
`order: hook-first` and `bridge` (what the person said to do at the jump back). `status` names the next stage to run and is rewritten by
`python _tools/vp.py status`.

Raw clips: `../raw-clips/{{folder}}/` (index: `clips.md`).

| Folder | Stage contract | Holds |
|---|---|---|
| `04_hooks/` | `stages/04_hooks/CONTEXT.md` | repurpose route only: the long video's sentences, the hook sheet |
| `05_prep/` | `stages/05_prep/CONTEXT.md` | word timings, the cut, the clip in the output format |
| `07_plan/` | `stages/07_plan/CONTEXT.md` | the planning document and the person's plan |
| `08_captions/` | `stages/08_captions/CONTEXT.md` | assets, captions, the caption design sheet |
| `09_storyboard/` | `stages/09_storyboard/CONTEXT.md` | key-moment stills and the storyboard sheet |
| `10_scenes/` | `stages/10_scenes/CONTEXT.md` | scene reviews, drafts, revision notes |
| `11_sound/` | `stages/11_sound/CONTEXT.md` | sound audit, takes, music options, the master |

A stage is finished when its folder holds `check.md` with `pass` on the first line.

## Notes

