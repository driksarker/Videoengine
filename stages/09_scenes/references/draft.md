# The draft and its revisions

## The draft

`python _tools/vp.py render draft "<client>" "<project>"` writes `09_scenes/draft_vNN.mp4`: the whole video at
half size, with the clip's own voice. The number goes up by itself; older drafts are kept. Burned into the top
left corner are the time (`m:ss.ff`, the last two digits are frames), the beat on screen and the frame number,
so a note can name its moment exactly. The draft has no sound effects and no music: those are stage 10.

The command refuses to render while `edit.json` or a scene has a problem, and lists them.

Before sending, watch it once and check:

1. every key moment reaches its storyboard frame;
2. captions run through the whole video where the plan has them, in time with the voice;
3. no jump where a designed scene meets the speaker;
4. placeholders are still labelled, and the person is reminded which assets are waiting on them.

Send it with: **"Here is draft vNN. Tell me what to change, with the time shown in the corner."**

## Revision notes

Beside each draft the command writes `09_scenes/revisions_vNN.md`, with an empty table and the list of beats
with their times. Every note the person gives becomes one row, in their words:

```markdown
| Time | Beat | Note | Status |
|---|---|---|---|
| 0:07.26 | B03 | the photo pops in too late, should land on "earlier" | open |
| 0:12.10 | B05 | end card: hold the logo longer | done in v02 |
```

- **Time** is the timecode they saw. **Beat** is read from the burn-in, or from the beat list in the file.
- **Status** is `open` until a later draft shows the fix, then `done in vNN`. A note the person withdraws is
  `dropped`, with why.
- A note is never rewritten into something easier, and never closed without a render that shows it.
- A note that is unclear gets one question back, not a guess.

## The loop

1. Fix each open row: in its scene, in `captionStyle.ts`, or in `edit.json` (a beat boundary, a key word, a
   caption page).
2. Check the beats you touched with `python _tools/vp.py scene "<client>" "<project>" <beat>`.
3. Mark each fixed row `done in vNN` (the number of the draft about to be made), then render the next draft.
   Rows still `open` are copied into its new `revisions_vNN.md` by the command.
4. Send it, naming what changed and at which times. New notes go into the new file.

A note that changes what a key moment shows (not how it moves) changes the storyboard: rebuild that frame with
`python _tools/vp.py storyboard build "<client>" "<project>" --beat <beat>` and tell the person the storyboard
was updated to match.

A note about a word being wrong, or the cut itself, belongs to stage 05. Say so; after that stage is redone,
`vp build check` shows what moved (word indices change when words are added or removed).

## When the draft is approved

The draft is approved when the person says so and no row is `open`. Record it, then render the picture:

- `python _tools/vp.py check pass "<client>" "<project>" 09_scenes`
- `python _tools/vp.py render picture "<client>" "<project>"` writes `10_sound/picture.mp4`: full size, H.264
  crf 16, yuv420p bt709, no audio, no burn-in. It prints the file's size, frame rate, frame count and that it
  has no audio stream, and stops if any of those is not what `edit.json` says.
- It refuses while a placeholder is still on screen. `--with-placeholders` renders anyway, for timing the
  sound while an asset is awaited; that file is not a master, and the picture is rendered again when the
  asset arrives.

Any change to the picture after this point is a new draft, a new approval and a new `picture.mp4`.
