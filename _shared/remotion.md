# Remotion - the engine every picture goes through

Stages 07, 08 and 09 draw with one shared engine and one small entry per project. This file is what every
scene and every render follows. How a scene is animated is in
[stages/09_scenes/references/scenes.md](../stages/09_scenes/references/scenes.md).

## Where things are

| Path | What it is |
|---|---|
| `_runtime/remotion/` | the engine: one `node_modules`, `run.mjs` (the one entry for every render), `src/lib/` (shared components) |
| `clients/<Client>/<project>/remotion/` | this video's own entry, made by `vp build init` from `_templates/remotion/` |
| `remotion/src/edit.json` | the timeline ([edit-json.md](edit-json.md)) |
| `remotion/src/words.json` | a copy of `05_prep/words.json`; every `vp` command refreshes it |
| `remotion/src/captionStyle.ts` | how the captions look and build |
| `remotion/src/scenes/<scene>.tsx` | one component per beat that has a design; `edit.json` names it in `beats[].scene` |
| `remotion/public/` | `aroll.mp4` (a hard link to `05_prep/clip.mp4`), `assets/`, `fonts/`. Keep it small: it is copied on every bundle |
| `_runtime/.cache/` | bundles (one fixed folder per project), temporary files. Safe to delete |

A project never imports another project's files, so an old video cannot break a new one. Set-up, once per PC:
`npm ci` in `_runtime/remotion/`. The browser Remotion draws with is downloaded by the first render.

## Commands

All are `python _tools/vp.py <command> "<client>" "<project>"`, from the workspace root. Nothing else renders:
no `npx remotion render`, no other tool.

| Command | Makes | Needs |
|---|---|---|
| `build init` | `remotion/`, with a starter `edit.json` (format values; the look and the plan per beat from stage 06) | 06 passed |
| `build words` | prints every word with its index and time | |
| `build check` | checks `edit.json`, the scenes and `07_captions/assets.md`; prints the beats with their times | |
| `captions split` | first-pass caption pages for beats that have none | beats |
| `captions sheet` | `07_captions/caption-sheet.png`, `captions-preview.mp4` | |
| `storyboard build [--beat B03] [--guides]` | `08_storyboard/storyboard/NN-<beat>.png`, `storyboard.png`, `storyboard.md` | 07 passed |
| `scene ... <beat>` | `09_scenes/review/<beat>.png`, `<beat>_pair.jpg`, `<beat>.mp4` | 08 passed |
| `render draft` | `09_scenes/draft_vNN.mp4`, `revisions_vNN.md` | 08 passed |
| `render picture` | `10_sound/picture.mp4`: full size, no audio | 09 passed |
| `studio` | Remotion Studio on this project (compositions `Edit`, `Beat`, `CaptionSheet`) | |

## Time comes from words

No scene holds a time. Everything is a word index, turned into frames one way: `frame = round(seconds * fps)`.

- A beat runs from the first frame of its first word to the first frame of the next beat's first word. The
  first beat starts at frame 0; the last ends with the video.
- A beat's **key frame** (its storyboard frame) is the last frame of its `keyWord`. Nothing may be moving on it:
  entrances are over, exits have not begun. An ending that settles after the last word adds `"keyOffset": 0.8`
  (seconds after the key word) to its beat.
- A caption page shows from its first word to its last, held a few frames, and never past its beat.

## What a scene may do

A scene is one `.tsx` file in `remotion/src/scenes/`. Its default export is drawn over the speaker for its beat.

```tsx
import { AbsoluteFill, interpolate } from "remotion";
import { Asset, useBeat, useLook } from "@engine";

export default function B03Photo() {
  const { f, at } = useBeat();          // f: frames since the beat began; at(i): the frame word i is said, same clock
  const look = useLook();               // look.palette.text, look.alpha("ground", 0.8), {...look.regular}, {...look.special}
  const show = interpolate(f, [at(18), at(18) + 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ opacity: show }}>
      <div style={{ ...look.special, position: "absolute", left: 80, top: 300, fontSize: 90, color: look.palette.special }}>2019</div>
      <div style={{ position: "absolute", left: 80, top: 460, width: 600, height: 400 }}>
        <Asset src="assets/office.jpg" label="Photo of the office" />
      </div>
    </AbsoluteFill>
  );
}
```

1. **Colours and fonts only from `useLook()`.** No hex value, no `rgb()`, no font name in a scene. `build check`
   refuses them. A colour the plan did not choose is asked for, not invented.
2. **Frames only from `useBeat()`**: `f`, `len`, `at(i)`, `after(i)` (the word's end), `key` (the key frame).
3. **Text stays inside the safe zones** of the format file. `storyboard build --guides` draws them.
4. **A missing file is an `<Asset>`**: it draws a labelled placeholder the same size until the file is in
   `public/` and logged in `07_captions/assets.md`. Never a stand-in picture.
5. **Motion is Remotion's**: `interpolate`, `spring`, `Easing`, driven by the frame. No CSS transitions or
   animations, no timers: they do not render.
6. **No sound.** Every `OffthreadVideo` is muted. Sound belongs to stage 10.
7. A scene may also export `camera` (where the speaker's camera is on each frame: a punch-in, a slow push),
   and `lead` / `tail` (frames it stays on screen before and after its beat, for an entrance or exit that
   overlaps its neighbour).

Layers, bottom to top: the speaker, the beats' scenes in order, the captions, then review overlays (safe
zones, timecode). A beat with no caption pages shows no captions.

## The shared library (`@engine`)

| Name | Use |
|---|---|
| `useBeat()`, `useLook()`, `useEdit()` | the beat's clock; the look; the whole timeline (`time.wordFrame(i)`, `time.beatRange(id)`, `safe`) |
| `Asset`, `Placeholder` | a file from `public/`, or its labelled stand-in |
| `Captions`, `ARoll`, `SafeZones`, `Timecode` | the layers the engine already draws; a scene rarely needs them |
| `makeRoot` | registers the compositions in a project's `Root.tsx` |

Packages a scene may import: `remotion`, `@remotion/animation-utils`, `@remotion/layout-utils`,
`@remotion/motion-blur`, `@remotion/noise`, `@remotion/paths`, `@remotion/shapes`, `@remotion/transitions`.
A new package is added to `_runtime/remotion/package.json` with an exact version, and every `@remotion/*`
package keeps the same version as `remotion`.

## Renders

- Previews (caption clip, scene clips, drafts) are half size with the clip's own voice laid under by ffmpeg.
  The picture for stage 10 is full size, H.264 crf 16, yuv420p bt709, with no audio.
- `render picture` refuses while a placeholder is still on screen. A master cannot carry one.
- On this PC (16 threads) a 15-second video took about a minute as a draft and a minute as the picture. When
  memory is short the engine uses fewer browser tabs by itself and takes longer.
- A render that stops prints the reason. A scene that does not compile stops every render of that project
  until it is fixed, and only that project.

## Licence

Remotion is free for individuals and for companies of up to three people. A larger company needs a Remotion
company licence (remotion.dev/license) before it renders. With a licence, set `REMOTION_LICENSE_KEY` in the
environment and the engine passes it on.
