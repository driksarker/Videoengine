# 03_format - set the video's format

One job: record which format this video is edited in.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project record)
- Reference (every run): `_shared/formats/9x16.md`

Do NOT load: anything else.

## Process
1. Run `python _tools/vp.py format list`.
2. **One format** (today: `9x16`): it is the default. `project new` has already set it. Tell the person in one
   line, "Format: 9:16 (1080x1920)", and do not ask a question.
3. **More than one format** (once `16x9.md`, `3x4.md` or others are added to `_shared/formats/`): ask
   **"Which format is this video?"** with one option per file, labelled with its `label:`. Then run
   `python _tools/vp.py format set "<client>" "<project>" <name>`.

## Outputs
- `format:` in the project record's frontmatter

## Check
A script: `python _tools/vp.py format show "<client>" "<project>"` prints a format, not "not set". Then go to
[04_preset](../04_preset/CONTEXT.md).
