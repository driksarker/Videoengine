# 01_references - gather the references and split them into frames

One job: get the preset's 10 to 20 reference videos onto this PC, numbered, with every scene of each saved as
an image file the person can drag into Figma.

## Inputs
- Working (this run): `preset-making/runs/<preset>/refs.md` (generated table; empty until step 3)
- Reference (every run): `_shared/rules.md` (rules 6 and 8)
- Reference (every run): `references/downloads-and-frames.md` (open it when a link fails, when the person asks
  what a "scene" is, or when the frames look wrong)

Do NOT load: the videos, the frames, anything inside `references/Pxx/`, any preset pack.

## Process
1. Ask: **"What is this preset called?"** Then run `python _tools/vp.py preset new "<name>"`. It makes the
   working folder and an empty draft pack, and prints the folder name it used.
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
6. Run `python _tools/vp.py refs status <preset>` and show the person its table. With fewer than 10 or more
   than 20 references, say so and let them decide. More videos later: step 3 again; numbering continues.

## Outputs
- `preset-making/runs/<preset>/references/Pxx/`: `video.mp4`, `source.json`, `words.json`, `transcript.md`,
  `scenes.json`, `sheets/`
- `preset-making/runs/<preset>/frames/Pxx/` (one image per scene) and `frames-more/Pxx/` (earlier states)
- `refs.json`, `refs.md`, `progress.md` in the run folder (generated)
- `presets/<preset>/` (the draft pack, still empty)

## Check
The person: `refs status` says every reference is ok with frames, and they confirm the table is the right set
of videos. Then run `python _tools/vp.py preset pass <preset> 01` and go to
[02_visual-dna](../02_visual-dna/CONTEXT.md).
