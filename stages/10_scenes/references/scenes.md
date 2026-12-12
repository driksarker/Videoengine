# Scenes - how a scene is written and animated

One component per beat, in `clients/<Client>/<project>/remotion/src/scenes/<scene>.tsx`, named by that beat's
`scene` in `edit.json`. The rules every scene follows are in [_shared/remotion.md](../../../_shared/remotion.md);
this file is how the motion is written.

## The beat's clock

```tsx
const { f, len, at, after, key, words, beat } = useBeat();
```

| Name | What it is |
|---|---|
| `f` | frames since the beat began |
| `len` | frames the beat lasts |
| `at(i)` | the frame word `i` starts on, on the same clock. `i` is the index in `words.json`, as in `edit.json` |
| `after(i)` | the frame word `i` ends on |
| `key` | the key frame: the storyboard frame |
| `words` | the beat's words; `words[i - beat.w0].w` is word `i` |

Every moment in a scene hangs on a word: `at(18)`, `at(18) + 6`. Never a number of seconds, never a bare frame
count from the start of the video. When a word's time is corrected in stage 05, the scene follows by itself.

## Motion

Motion is a value computed from `f`. The two tools are Remotion's `interpolate` and `spring`.

```tsx
import { AbsoluteFill, Easing, interpolate, spring, useVideoConfig } from "remotion";
import { Asset, useBeat, useLook } from "@engine";

export const tail = 6; // stay 6 frames into the next beat, for the exit

export default function B03Trophy() {
  const { f, at, len } = useBeat();
  const look = useLook();
  const { fps } = useVideoConfig();
  // in: pops on "earlier" (word 18), at rest 16 frames later. Numbers from the entry's notes.md.
  const pop = spring({ frame: f - at(18), fps, config: { damping: 13, mass: 0.7 }, durationInFrames: 16 });
  // out: fades over the tail
  const out = interpolate(f, [len, len + tail], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ opacity: Math.min(1, pop * 3) * out }}>
      <div style={{ position: "absolute", left: 150, top: 290, width: 640, height: 520, background: look.palette.text,
        borderRadius: 30, transform: `rotate(${-3 + 3 * pop}deg) scale(${0.7 + 0.3 * pop})` }}>
        <Asset src="assets/trophy.jpg" label="Photo of the trophy" />
      </div>
    </AbsoluteFill>
  );
}
```

- **Take the numbers from the guide entry.** Its `notes.md` gives the timings (frames or ms), distances,
  scales and easing measured on the references; its `strip.jpg` shows the move frame by frame. Convert ms to
  frames with the video's fps (`ms / 1000 * fps`, rounded). Write the source beside the number
  (`// P03-A06 notes: 16 frames, overshoot 6%`). A number the notes do not give is yours: say so in a comment.
- **Always clamp** an `interpolate` (`extrapolateLeft` and `extrapolateRight: "clamp"`), or the value runs on
  past its range.
- **`spring`** for anything that pops, lands or overshoots; `interpolate` with an `Easing` for slides, fades
  and wipes. A spring settles at 1; give it `durationInFrames` so it is at rest when the notes say it is.
- **Stagger** by adding frames to the start: `f - at(4) - 3 * n`.
- **Rest by the key frame.** Every entrance must be finished at `key`, and no exit may begin before it. The
  storyboard frame was approved; the pair sheet shows whether it survived.
- **Exits and overlaps.** A scene lives for its beat. To leave over the start of the next beat, export `tail`
  (frames), and for an entrance that starts early, `lead`; `f` is then negative during the lead and past `len`
  during the tail. Later beats draw above earlier ones.
- No CSS transitions or animations, no `setTimeout`, no state that changes over time: each frame is drawn on
  its own, from `f` alone. A random value needs a fixed seed (`random("b03")` from `remotion`).

## The speaker's camera

A beat with the speaker on screen may move the camera: a punch-in on a word, a slow push through the line.
Export `camera` from the beat's scene file; a file may hold only that.

```tsx
import { interpolate } from "remotion";
import type { CameraInput } from "@engine";

export const camera = ({ f, len, at }: CameraInput) => ({
  scale: f < at(28) ? interpolate(f, [0, len], [1, 1.04]) : 1.18,   // slow push, then a cut-in on word 28
  x: 520, y: 640,                                                    // the point the zoom is about: the face, in px
});
```

Scale stays at 1 or above (below 1 shows the frame's edge). The clip is the format's size, so a zoom softens
the picture: keep to what the rule book allows, and measure the face's position on a storyboard still.

## The beats between

After the key moments, every remaining beat is checked against the rule book: its captions (already there),
its camera move, and how it hands over to its neighbours (a cut, or a `lead` / `tail` overlap of the designed
scene beside it). A beat that needs nothing but speaker and captions needs no scene file.

## Looking at it

- `python _tools/vp.py scene "<client>" "<project>" <beat>` renders, into `10_scenes/review/`:
  `<beat>.png` (the key frame, full size), `<beat>_pair.jpg` (the approved storyboard frame on the left, the
  scene now on the right, with the share of pixels that differ) and `<beat>.mp4` (the beat with half a second
  either side, half size, timecode burned in, with the voice).
- Above about 1% of pixels differing, something moved on the key frame: fix the scene, not the storyboard. If
  the person asked for a change to the design itself, the storyboard frame is rebuilt too
  (`vp storyboard build ... --beat <beat>`) so the two stay one.
- `python _tools/vp.py studio "<client>" "<project>"` opens Remotion Studio to scrub a scene while writing it
  (composition `Beat`, prop `beat`). Studio is for looking; every file that is sent comes from `vp scene` or
  `vp render`.
- `python _tools/vp.py build check "<client>" "<project>"` also type-checks the scenes: run it after each edit.

## Later, optional: a scene that proved itself joins the preset

When a scene worked in a finished video and follows a guide entry closely, it can be kept for reuse. This is
done by hand, after the video is delivered, and only when the person asks:

1. Copy the scene file to `presets/<preset>/build/components/<EntryId>.tsx` (for example `P03-A06.tsx`).
2. Replace what belonged to that video (its word indices, its text, its asset paths) with props, keeping the
   measured timings.
3. Add it to `presets/<preset>/build/components.json`, which maps entry ids to components:
   `{"P03-A06": {"component": "components/P03-A06.tsx", "from": "clients/<Client>/<project>", "props": ["words", "asset"]}}`.

The next video whose beat names that entry starts from the component instead of from the notes. There is no
tool for this step: a scene is promoted only after a person has seen it work.
