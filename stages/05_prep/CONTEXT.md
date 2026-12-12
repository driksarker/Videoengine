# 05_prep - prep the raw clip, and the person reviews it

One job: turn the project's raw clip into `clip.mp4`: every word timed, silences out (unless the person cut them),
at the target length, in the output format's shape. Then the person watches it raw (no design, no sound) before
any preset is chosen.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the record: `route`, `format`,
  `silences`, `target_seconds`; for a short from hook fishing also `parent`, `keep`)
- Working (this run): the project's `clips.md` (in `raw-clips/<YYYY-MM-DD_project>/`, or the parent's for a short)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/05_prep/` as the steps make it: `transcript.md`,
  `source.md`, `shots.jpg`, `cut.md`; for a short also `hook.md`
- Reference (every run): `_shared/rules.md` (rules 4 and 5)
- Reference (clip over the target): `references/clipping-prompts.md`, and for an interview `references/interview-clips.md`
- Reference (step 6): `references/framing.md`
- Reference (a command stops, or a word is wrong): `references/files.md`

Do NOT load: the `.json` files in `05_prep/` (each `.md` says what they hold), presets, other projects.

## Process
**A short from hook fishing** (`parent:` in the record): its words are already timed and its ranges are already
picked. Skip to step 5 and run `prep cut` with no `--keep`; it uses the record's ranges. Then steps 6 to 8.
A rearranged short (`order: hook-first`) plays its hook first and then jumps back: `cut.md` says where, with the
person's instruction for the jump (`bridge` in the record). In step 8, point the person to the jump.

1. More than one clip in `clips.md`: ask **"Which clip is this video made from?"** Then run
   `python _tools/vp.py prep words "<client>" "<project>" [--clip "<file name>"]`.
2. It prints how many listen notes are open. Show the person the Listen list in `transcript.md`. Each note is
   their call: they give the right word (fix `w` in `words.source.json`), or keep it as said with
   `python _tools/vp.py prep accept "<client>" "<project>" <id> ...`. The cut refuses while one is open.
3. It also prints the length once silences are out, against `target_seconds`:
   - **Within a second of it, or `horizontal` (no limit):** ask nothing. Step 5 without `--keep`.
   - **Over (agent cut):** ask **"Talking head or interview?"** and follow the matching prompt in
     `references/clipping-prompts.md`, as written.
   - **Short of it:** `prep cut` keeps natural pauses (up to 0.5 s) to come closer. Speech is never slowed or
     stretched; if it is still short, tell the person how long the speech really is.
   - **`silences: manual`** (the person cut it; no length was asked in stage 03): it prints "Your clip is N s".
     Ask **"Keep it as it is, make it shorter, or a light tidy?"** Over the format's limit (60 s for 9:16), say so
     first: it has to be made shorter.
     - **Keep:** step 5 with nothing added.
     - **Shorter:** ask **"How many seconds?"**, then choose the sentences to drop as step 4 says, show them, and
       on their yes run step 5 with `--target <seconds> --keep ...` (the length is recorded). Longer than the clip
       is refused: speech is never slowed or stretched.
     - **Light tidy:** step 5 with `--tidy`: only pauses longer than 0.6 s come out, each left about 0.3 s, so
       their rhythm stays. It goes with `--keep` too.
     Their kept ranges are never cut further unless they chose the tidy.
4. Choosing what stays is your reading, not a command. Read `source.md` (sentences in source seconds, pauses,
   camera angles, seconds of voice) and look at `shots.jpg`. Show the person the ranges you would keep and
   why, before cutting.
5. Run `python _tools/vp.py prep cut "<client>" "<project>" [--keep 12.4-40.1,55-71.2]`. Read `cut.md`. Still
   over the target: tighter ranges, cut again. Silences longer than 0.2 s come out; 30 ms is kept on each side of
   speech so word edges are not clipped. A clip the person cut: kept whole, or `--tidy` (step 3).
6. Run `python _tools/vp.py prep frame "<client>" "<project>" [--layout thirds|centre]`: `thirds` for a
   talking head, `centre` for an interview. Left out, the tool chooses from the shot list and says why. When the
   clip already has the output's shape (9:16 in and out, 16:9 in and out) it is only scaled, never cropped.
7. A crop: open three or four frames of `clip.mp4` (one just after a join) and look: is the nose on the centre
   line? If not, fix it before the person sees it.
8. **The raw clip review.** Give the person `clip.mp4` and `transcript.md`. This is their check of the flow: no
   animation, no captions, no sound design, only whether the cut reads right.

## Outputs
In `clients/<Client>/<YYYY-MM-DD_project>/05_prep/`:
- `clip.mp4`: the prepped clip, at the format's size and frame rate
- `words.json`: its words on its own timeline, `{"language","model","words":[{"w","t0","t1","p"}]}`. Every
  later stage reads this file.
- `transcript.md`: the clip's words as lines, then what was left out
- working files, listed in `references/files.md`

## Check
The person: they watch `clip.mp4` and read `transcript.md`, whose last section lists what was left out, and say
the flow is right. Then record it:
`python _tools/vp.py check pass "<client>" "<project>" 05_prep`, and go to [06_preset](../06_preset/CONTEXT.md).
Not right: change the ranges or the layout, run that step again, show it again.
