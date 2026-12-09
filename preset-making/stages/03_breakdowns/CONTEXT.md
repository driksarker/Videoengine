# 03_breakdowns - one word-by-word breakdown per reference

One job: for each reference, write what is on screen at every spoken word.

## Inputs
- Reference (every run): `../../references/study-prompt.md` (the brief; this stage is its "First ..." sentence)
- Reference (every run): `references/breakdown-shape.md` (the fixed shape, and how to write the last column)
- Reference (every run): `../05_preset/references/examples/out-1-breakdown.png` (a finished one)
- Working (this run): `preset-making/runs/<preset>/progress.md` (which breakdowns are done)
- Working (this run, one Pxx at a time): `preset-making/runs/<preset>/references/Pxx/sheets/` and
  `presets/<preset>/Breakdowns/Pxx.md`

Do NOT load: more than one Pxx at a time, the board, the frames folders made for Figma, other presets.

## Process
1. The first time: read the brief with its slots filled and say it back to the person in one message.
2. Run `python _tools/vp.py preset status <preset>`. Take the first Pxx whose breakdown is not `done`.
3. Run `python _tools/vp.py breakdown init <preset> Pxx`. It writes the header and every column except the
   last, from the word timings and the scenes.
4. Read `sheets/scenes_NN.jpg` (every scene and state). Then read `sheets/words_NN.jpg` one sheet at a time
   (the frame at each word's start) and fill WHAT IS ON SCREEN for that sheet's rows before opening the next.
5. Where a sheet cannot show a move, look closer:
   `python _tools/vp.py frames strip <preset> Pxx <from> <to>` (every frame of a move),
   `python _tools/vp.py frames grab <preset> Pxx <seconds> --grid` (one frame with a px grid),
   `python _tools/vp.py frames pick <preset> Pxx <seconds> <x,y>` (the hex colour at a point).
6. Describe only frames that were opened. A row where nothing changes gets `—`. A row that could not be
   read says so in its cell.
7. Run the status command again and take the next Pxx. Any Pxx boundary is a safe place to stop.

## Outputs
- `presets/<preset>/Breakdowns/Pxx.md`, one per reference

## Check
A script: `python _tools/vp.py preset check <preset> --breakdowns` writes
`presets/<preset>/Breakdowns/check.md` with `pass` on the first line. A fail lists the files and rows to fix.
Then go to [04_studies](../04_studies/CONTEXT.md).
