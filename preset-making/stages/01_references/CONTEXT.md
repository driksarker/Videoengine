# 01_references - gather the references, split them into frames, study their sound

One job: get the preset's 10 to 20 reference videos onto this PC, numbered, with every scene of each saved as
an image file the person can drag into Figma, and every sound moment in them found, described and matched to
the nearest Earshot sound.

## Inputs
- Working (this run): `preset-making/runs/<preset>/refs.md` (generated table; empty until step 3)
- Reference (every run): `_shared/rules.md` (rules 6 and 8)
- Reference (every run): `references/downloads-and-frames.md` (open it when a link fails, when the person asks
  what a "scene" is, or when the frames look wrong)

- Reference (step 6): `_shared/sound.md` (rule 2: the references' own audio is studied, never mixed)

Do NOT load: the videos, the frames, anything inside `references/Pxx/` except `sound/sound.md` in step 6, any
preset pack.

## Process
1. Ask: **"What is this preset called?"** Then run `python _tools/vp.py preset new "<name>" --format 9x16`. It
   makes the working folder and an empty draft pack, and prints the folder name it used. (`--format 16x9` stops:
   16:9 presets are unfinished, U1 in `_shared/open-items.md`.)
2. Ask: **"Which 10 to 20 videos is this style made from?"** Links are the first choice (YouTube, Instagram,
   TikTok), one per line. Video files or a folder of them work too, and can be mixed with links.
3. Run `python _tools/vp.py refs add <preset> "<link or path>" ["<link or path>" ...]`, in the person's order.
   Each one becomes `P01`, `P02`... and gets every word timed. A link that fails keeps its number and never
   stops the others.
4. For each failed link, give the person the line the command printed: save the video as
   `preset-making/runs/<preset>/inbox/P07.mp4`, then run `python _tools/vp.py refs add <preset> --inbox`.
   Add `--cookies-from-browser <browser>` only after the person has said yes to it.
5. Run `python _tools/vp.py frames dump <preset> --all`. Every scene of every reference becomes an image in
   `preset-making/runs/<preset>/frames/Pxx/`.
6. Run `python _tools/vp.py refs sound <preset> --all`. Earshot listens to every reference and writes
   `references/Pxx/sound/`: the sound moments with their times and a description each, the music's tempo and
   energy, a 2-second listen-only excerpt per moment, and the nearest Earshot sounds. It needs Earshot's
   `listen` and `measure` extras (`_shared/sound.md`, The Earshot install); without them it says so, and the
   preset is made without a Sound Guide. Open one `sound/sound.md` to check the moments line up with the picture.
7. Run `python _tools/vp.py refs status <preset>` and show the person its table. With fewer than 10 or more
   than 20 references, say so and let them decide. More videos later: step 3 again; numbering continues.

## Outputs
- `preset-making/runs/<preset>/references/Pxx/`: `video.mp4`, `source.json`, `words.json`, `transcript.md`,
  `scenes.json`, `sheets/`
- `preset-making/runs/<preset>/frames/Pxx/` (one image per scene) and `frames-more/Pxx/` (earlier states)
- `preset-making/runs/<preset>/references/Pxx/sound/`: `sound.md` (the moments, readable), `sound.json`,
  `excerpts/`, Earshot's own answers
- `refs.json`, `refs.md`, `progress.md` in the run folder (generated)
- `presets/<preset>/` (the draft pack, still empty)

## Check
The person: `refs status` says every reference is ok with frames, and they confirm the table is the right set
of videos. Then run `python _tools/vp.py preset pass <preset> 01` and go to
[02_visual-dna](../02_visual-dna/CONTEXT.md).
