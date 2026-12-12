# Key frames - how a storyboard frame is made

A storyboard frame is not drawn for the storyboard. It is the beat's real scene, rendered on the one frame
where its design stands complete. Stage 10 adds the motion that leads to that frame and away from it; the
frame itself must not change after the person approves it.

## Which frame

- `"key": true` marks the beat. `keyWord` is the word on which everything the plan asked for is on screen and
  at rest. The frame rendered is the **last frame of that word**.
- Pick the word the design lands on, not the beat's first word. For a hook that builds over its line, it is
  the last word of the line. For a picture that pops in on "earlier", it is a word or two after "earlier".
- An ending that settles after the last word is spoken adds `"keyOffset": 0.8` (seconds after the key word) to
  its beat. The video must be long enough: `durationInFrames` may run past the clip, whose last frame is held.
- `python _tools/vp.py build check "<client>" "<project>"` prints every beat with its times and key frame.

## Writing the scene for its key frame

One file per key beat in `remotion/src/scenes/`, named in `edit.json` (`"scene": "B03_trophy"`). The rules
every scene follows, with a full example, are in [_shared/remotion.md](../../../_shared/remotion.md). For the storyboard:

1. Lay out every element where it ends up: absolute positions in px on the format's canvas (1080x1920 for
   9:16). Take positions, sizes, radii and spacing from the guide entry's `notes.md`; use its `still.png` as
   the picture to match. Where `notes.md` gives no number, measure the still. Never invent one silently:
   say which numbers are yours when you send the sheet.
2. Colours and fonts only from `useLook()`. If the entry uses a colour the plan's palette does not have,
   use the nearest palette colour and tell the person; do not add a colour.
3. Write each element's arrival as a value from 0 to 1 and set it to 1 for now:

   ```tsx
   const card = 1; // stage 10: spring from at(18)
   <div style={{ opacity: card, transform: `scale(${0.7 + 0.3 * card})` }}>
   ```

   Stage 10 then replaces the 1 with motion and the key frame cannot move, because motion ends at 1.
4. Words on screen come from the beat's own words (`useBeat().words`) or from the plan, typed exactly. The
   special font is for the words the plan marks.
5. A picture, clip or logo is an `<Asset src="assets/..." label="what it is" />` in a box of its final size.
   If the file is not in `public/` yet, the frame shows the labelled placeholder and `storyboard.md` lists it.
6. A cutaway covers the whole frame with its own ground (`look.palette.ground` or the asset). An overlay
   leaves the speaker visible: keep the face clear unless the entry covers it on purpose.
7. If the beat has caption pages, they are drawn above the scene. Leave their band of the frame free, or
   remove the beat's pages when the design carries the words itself.

## Before sending the sheet

`storyboard build --guides` also writes `09_storyboard/guides/NN-<beat>.jpg`: the same frames with the safe
zones hatched. They are for this check, not for the person. Open each and confirm:

1. no text or logo touches a hatched area;
2. captions and design do not overlap;
3. the frame matches its entry's `still.png` in layout, and the plan in content;
4. only palette colours and the two fonts appear;
5. every placeholder is labelled with what it stands for, and is listed under "Placeholders" in `storyboard.md`;
6. nothing is caught mid-move (an element at half opacity means `keyWord` is too early, or motion crept in).

## What the person gets

- `storyboard.png`: the frames in script order, each with its number, beat, time and the line spoken.
- `storyboard.md`: the same as a table, plus the plan's words for the beat, the guide entry followed, and the
  placeholders. Both are generated: change the scene or `edit.json`, then build again.

A changed frame is rebuilt alone with `--beat`. If the person moves a key moment to another word or beat,
change `edit.json` and run the full build, so the numbering follows the script order again.
