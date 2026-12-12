# 10_scenes - animate, fill in between, draft

One job: turn the approved storyboard into the moving edit, and get a draft approved.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/remotion/src/edit.json`
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/09_storyboard/storyboard.md` (and the still of the beat in hand)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/10_scenes/revisions_vNN.md` (the latest, from step 4 on)
- Reference (every run): `_shared/remotion.md`
- Reference (every run): `references/scenes.md`
- Reference (every run): `references/draft.md`
- Reference (every run): `presets/<preset>/CONTEXT.md`, then its rule book, and for the beat in hand its guide entry's notes and strip

Do NOT load: more than one scene's guide entry at a time, Breakdowns, older drafts' notes once closed, the engine's code.

## Process
1. **Key moments first.** For each key beat, add the motion that leads to its approved frame
   (`references/scenes.md`), then run `python _tools/vp.py scene "<client>" "<project>" <beat>`.
   Open `<beat>_pair.jpg`: the right side must still be the approved frame. Send the pair and `<beat>.mp4`.
2. **Then the beats between.** Speaker with captions, camera moves and transitions, as the preset's rule book
   says. Give each such beat a `scene` in `edit.json` and run the same command for it.
3. Run `python _tools/vp.py render draft "<client>" "<project>"`. Watch it yourself, then send it.
4. Write each note the person gives into the draft's `revisions_vNN.md` (time, beat, note, status), fix it,
   and render the next draft, as `references/draft.md` says. Repeat until no row is open.

## Outputs
- `10_scenes/review/<beat>.png`, `<beat>_pair.jpg`, `<beat>.mp4`
- `10_scenes/draft_vNN.mp4` (half size, timecode and beat burned in, with the voice), `10_scenes/revisions_vNN.md`
- after the check: `11_sound/picture.mp4` (full size, no audio)

## Check
The person approves the latest draft. Then run `python _tools/vp.py check pass "<client>" "<project>" 10_scenes`
and `python _tools/vp.py render picture "<client>" "<project>"`, and go to [11_sound](../11_sound/CONTEXT.md).
