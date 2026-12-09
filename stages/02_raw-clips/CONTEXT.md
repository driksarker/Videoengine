# 02_raw-clips - gather and index the raw clips

One job: get this project's raw clips into its raw-clips folder, indexed.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project record)
- Reference (every run): `_shared/rules.md` (rule 5: originals are never changed)

Do NOT load: the clips themselves, other projects' clips, presets.

## Process
1. Ask: **"Where are the raw clips for this project?"** Two ways, the person picks:
   - they drop the files into `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/` themselves and say when done; or
   - they give file paths or a folder, and the agent pulls them in.
2. Dropped by hand: run `python _tools/vp.py clips scan "<client>" "<project>"`.
   Given as paths: run `python _tools/vp.py clips add "<client>" "<project>" "<path>" ["<path>" ...]`.
   Clips are copied; the originals stay where they are. The command stops if the disk is too full.
3. Show the person the table from `clips.md` (file, length, size, fps, notes such as "horizontal" or
   "variable frame rate"). Say which clips are longer than 60 seconds: stage 05 will cut those down.
4. More clips later: run the same command again; the index is rebuilt.

## Outputs
- the clips, in `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/`
- `clips.md` in that folder (generated; never edited by hand)

## Check
The person: they confirm the list in `clips.md` is complete and these are the right files. Then go to
[03_format](../03_format/CONTEXT.md).
