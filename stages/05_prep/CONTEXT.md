# 05_prep - prep the raw clip

One job: turn the project's raw clip into `clip.mp4`: every word timed, silences out, within the format's
length limit, cropped to the format's shape with the speaker's nose on the vertical centre line.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the record: its format)
- Working (this run): `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/clips.md` (which clips there are)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/05_prep/` as the steps make it: `transcript.md`,
  `source.md`, `shots.jpg`, `cut.md`
- Reference (every run): `_shared/rules.md` (rules 4 and 5)
- Reference (clip over the limit): `references/clipping-prompts.md`, and for an interview `references/interview-clips.md`
- Reference (step 6): `references/framing.md`
- Reference (a command stops, or a word is wrong): `references/files.md`

Do NOT load: the `.json` files in `05_prep/` (each `.md` says what they hold), presets, other projects.

## Process
1. More than one clip in `clips.md`: ask **"Which clip is this video made from?"** Then run
   `python _tools/vp.py prep words "<client>" "<project>" [--clip "<file name>"]`.
2. It prints how many listen notes are open. Show the person the Listen list in `transcript.md`. Each note is
   their call: they give the right word (fix `w` in `words.source.json`), or keep it as said with
   `python _tools/vp.py prep accept "<client>" "<project>" <id> ...`. The cut refuses while one is open.
3. It also prints whether the clip is over the format's limit.
   - **Under the limit:** ask nothing. Go to step 5 and leave `--keep` out.
   - **Over:** ask **"Cut this down for short-form?"** No: step 5 without `--keep`; the clip stays long and
     `cut.md` says so. Yes: ask **"Talking head or interview?"** and follow the matching prompt in
     `references/clipping-prompts.md`, as written.
4. Choosing what stays is your reading, not a command. Read `source.md` (sentences in source seconds, pauses,
   camera angles, seconds of voice) and look at `shots.jpg`. Show the person the ranges you would keep and
   why, before cutting.
5. Run `python _tools/vp.py prep cut "<client>" "<project>" [--keep 12.4-40.1,55-71.2]`. Read `cut.md`. Still
   over the limit: tighter ranges, cut again.
6. Run `python _tools/vp.py prep frame "<client>" "<project>" [--layout thirds|centre]`: `thirds` for a
   talking head, `centre` for an interview. Left out, the tool chooses from the shot list and says why.
7. Open three or four frames of `clip.mp4` (one just after a join) and look: is the nose on the centre line?
   If not, fix it before the person sees it.

## Outputs
In `clients/<Client>/<YYYY-MM-DD_project>/05_prep/`:
- `clip.mp4`: the prepped clip, at the format's size and frame rate
- `words.json`: its words on its own timeline, `{"language","model","words":[{"w","t0","t1","p"}]}`. Every
  later stage reads this file.
- `transcript.md`: the clip's words as lines, then what was left out
- working files, listed in `references/files.md`

## Check
The person: they watch `clip.mp4` and read `transcript.md`, whose last section lists what was left out to
reach the limit, and say it is right. Then record it:
`python _tools/vp.py check pass "<client>" "<project>" 05_prep`, and go to [06_plan](../06_plan/CONTEXT.md).
Not right: change the ranges or the layout, run that step again, show it again.
