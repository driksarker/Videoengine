# 04_studies - study three things across the references

One job: write the three studies the brief asks for: the design, the animation logic, and the animation
against the script.

## Inputs
- Reference (every run): `../../references/study-prompt.md` (the brief; this stage is "Then, study three things")
- Reference (every run): `references/three-studies.md` (what each study looks for, and the shape of a section)
- Working (this run): `preset-making/runs/<preset>/progress.md` (which studies each Pxx still lacks)
- Working (this run, one Pxx at a time): `presets/<preset>/Breakdowns/Pxx.md` and
  `preset-making/runs/<preset>/references/Pxx/sheets/`
- Working (this run): `preset-making/runs/<preset>/studies/design.md`, `animation-logic.md`,
  `animation-vs-script.md`

Do NOT load: the board (the brief reads it after the studies, in stage 05), more than one Pxx at a time, a
whole study file when only adding a section to it.

## Process
1. Run `python _tools/vp.py preset status <preset>`. Take the first Pxx whose studies line has a `no`.
2. Read that Pxx's breakdown and its scene sheets. Measure what needs a number:
   `python _tools/vp.py frames grab <preset> Pxx <seconds> --grid` (sizes and positions in px),
   `python _tools/vp.py frames pick <preset> Pxx <seconds> <x,y>` (hex colours),
   `python _tools/vp.py frames strip <preset> Pxx <from> <to>` (how long a move takes, frame by frame),
   `python _tools/vp.py frames palette <preset> Pxx` (the main colours of its scenes).
3. Add a `## Pxx` section to each of the three study files, above "Across the references", in the shape
   `references/three-studies.md` gives. The animation-logic section ends with that Pxx's table of moves.
4. Run the status command again and take the next Pxx. Any Pxx boundary is a safe place to stop.
5. When every Pxx has its three sections, read the study files one at a time and write each one's
   `## Across the references`: what repeats, with counts and measured ranges, and which Pxx it was seen in.

## Outputs
- `preset-making/runs/<preset>/studies/design.md`
- `preset-making/runs/<preset>/studies/animation-logic.md`
- `preset-making/runs/<preset>/studies/animation-vs-script.md`

## Check
A script: `python _tools/vp.py preset check <preset> --studies` writes
`preset-making/runs/<preset>/studies/check.md` with `pass` on the first line: each study has a section for
every reference and its "Across the references". Then go to [05_preset](../05_preset/CONTEXT.md).
