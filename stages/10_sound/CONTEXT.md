# 10_sound - sound effects, music, master

One job: give the approved picture its sound and deliver the finished 1080x1920 master.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/remotion/src/edit.json` (the `cues` and `beats`)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/10_sound/audit.md` (generated in step 1)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/10_sound/qa.md` (generated in step 7)
- Reference (every run): `_shared/sound.md` (rule 2 in full: what may make a sound)
- Reference (every run): `references/effects.md`, `references/levels.md`
- Reference (every run): `presets/<preset>/sound.md` (this style's sounds; says so when it is unfilled)
- Reference (step 5 only): `_shared/music/_index.md`, and `references/music.md` when the shelf lacks tracks that fit

Do NOT load: `provenance.json`, `takes.json`, the takes, `words.json`, Earshot's own docs, the rest of the preset.

## Process
1. Run `python _tools/vp.py sound audit "<client>" "<project>"`. It stops unless stage 09 passed.
2. Make the table complete: one row for every moment something happens on screen. A moment with no cue gets one
   in `edit.json`. Choose each row's sound and level as `references/effects.md` says:
   `python _tools/vp.py sound find "<words>"`, then `python _tools/vp.py sound set "<client>" "<project>" <cue> <id> <dB>`.
3. Run `python _tools/vp.py sound audit "<client>" "<project>" --check` until it passes. Show the person
   `audit.md`. Change what they change. Wait for their yes.
4. Run `python _tools/vp.py sound sfx "<client>" "<project>" --all`.
5. Music. Run `python _tools/vp.py sound music list`, name up to ten tracks that fit, each with a reason:
   `python _tools/vp.py sound music previews "<client>" "<project>" --track <id> "<why>" ...`. Send the previews and
   `music/options.md`. The person picks: `python _tools/vp.py sound music pick "<client>" "<project>" <n|none>`.
6. Run `python _tools/vp.py sound mix "<client>" "<project>"`. Read `mix.md`: every effect on its frame.
7. Run `python _tools/vp.py sound master "<client>" "<project>"`. Read `qa.md`. Fix any fail before the check.

## Outputs
In `clients/<Client>/<YYYY-MM-DD_project>/10_sound/`:
- `audit.md`, `cues.json`, `takes/`, `takes.json`, `provenance.json`
- `music/options/NN_<title>.mp4`, `music/options.md`, `music/pick.json`
- `mix.wav`, `mix.json`, `stems/`, `mix.md`, `master.mp4`, `qa.md`, `CREDITS.md`

## Check
The person watches `master.mp4` with the sound on and approves it. Then run
`python _tools/vp.py check pass "<client>" "<project>" 10_sound`. A note about an effect goes back to step 2,
about the music to step 5, about loudness to `references/levels.md`; then mix and master again.
