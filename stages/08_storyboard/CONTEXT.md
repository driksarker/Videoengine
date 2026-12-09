# 08_storyboard - stills of the key moments

One job: show the person the settled frame of every key moment, before anything is animated.

A key moment is a beat the person planned as a designed scene: the hook, each B-roll or image scene, each
full-screen animation, and the ending. Each frame is a real Remotion still at final size, so an approved
frame is the scene's actual key frame, not a sketch.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the record: its preset)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/remotion/src/edit.json` (beats with `"key": true`)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/06_plan/plan.md`
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/07_captions/assets.md`
- Reference (every run): `_shared/remotion.md`
- Reference (every run): `references/key-frames.md`
- Reference (every run): `presets/<preset>/CONTEXT.md`, then for each key beat only the guide entry its `entry` field names: that entry's notes and still

Do NOT load: guide entries no beat names, any entry's strip (motion is stage 09), Breakdowns, the engine's code.

## Process
1. For each key beat, write `remotion/src/scenes/<scene>.tsx` as the beat stands at its key word, settled and
   without motion, as `references/key-frames.md` says. A missing asset is an `<Asset>`: a labelled
   placeholder, never a guess.
2. Run `python _tools/vp.py build check "<client>" "<project>"`. Fix what it lists.
3. Run `python _tools/vp.py storyboard build "<client>" "<project>" --guides`.
4. Open `storyboard.png` and every frame in `08_storyboard/guides/` yourself, against the list in `references/key-frames.md`.
5. Send `08_storyboard/storyboard.png`: **"Here is the storyboard: the key moments in script order. Approve
   it, or tell me which frames to change."**
6. For each frame to change: edit its scene, run
   `python _tools/vp.py storyboard build "<client>" "<project>" --beat <beat>`, and send the sheet again.

## Outputs
- `08_storyboard/storyboard/NN-<beat>.png` (full size), `08_storyboard/storyboard.png`,
  `08_storyboard/storyboard.md` (time, line, what it shows, the guide entry it follows)
- `remotion/src/scenes/<scene>.tsx` for every key beat

## Check
The person approves the sheet; frames they note are redone until none is left. Then run
`python _tools/vp.py check pass "<client>" "<project>" 08_storyboard` and go to
[09_scenes](../09_scenes/CONTEXT.md).
