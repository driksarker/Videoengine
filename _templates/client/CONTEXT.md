---
type: client
title: {{client}}
status: active
created: {{date}}
language: {{language}}
description:
---
# {{client}}

Client record. One folder per client; one dated folder per project inside it.

| Here | Holds |
|---|---|
| `raw-clips/<YYYY-MM-DD_project>/` | the raw clips for each project, with a `clips.md` index |
| `<YYYY-MM-DD_project>/` | one video: its record (`CONTEXT.md`) and each stage's output |
| `vocab.txt` | names and terms the transcript must spell right, one per line |
| `_index.md` | generated list of this client's projects; never edited by hand |

`language:` is the spoken language of this client's clips (`auto` lets Whisper detect it).

## Notes

