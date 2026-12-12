# edit.json - the one timeline picture and sound both read

Written in stage 08 at `clients/<Client>/<project>/remotion/src/edit.json`. Stage 09 (storyboard), stage 10
(scenes) and stage 11 (sound) all read this one file, so a timing is never typed twice.

Every time is anchored to a **word index** into `05_prep/words.json` (the words of the final `clip.mp4`).
Seconds and frames are derived: `frame = round(seconds * fps)`. When a word's timing is corrected, everything
hanging on it moves with it.

```json
{
  "fps": 30, "width": 1080, "height": 1920, "durationInFrames": 1740,
  "aroll": "aroll.mp4",
  "look": {
    "palette": {"special": "#F2E186", "shapes": "#8E4A2B", "text": "#F6EBE2", "ground": "#15110E"},
    "fonts": {"regular": {"family": "Urbanist", "weight": 400, "file": "fonts/Urbanist-Regular.ttf"},
              "special": {"family": "Urbanist", "weight": 700, "file": "fonts/Urbanist-Bold.ttf"}}
  },
  "beats": [
    {"id": "B01", "w0": 0, "w1": 7, "kind": "aroll", "key": true, "keyWord": 5,
     "scene": "B01_hook", "entry": "P03-A06", "plan": "the person's plan for this beat, as they wrote it"}
  ],
  "captions": [
    {"id": "C01", "beat": "B01", "w0": 0, "w1": 4, "special": [2, 3]}
  ],
  "cues": [
    {"id": "Q01", "beat": "B02", "word": 12, "offset": -0.10, "event": "selector box pops in",
     "sound": "ui_pop", "gain_db": -14}
  ]
}
```

| Field | Meaning |
|---|---|
| `aroll` | the prepped clip, relative to the project's `remotion/public/` |
| `look` | the palette and fonts the person chose in the plan; scene code takes colours and fonts only from here |
| `beats[].w0`, `w1` | first and last word index of the beat (inclusive); beats cover every word, in order, with no gaps |
| `beats[].kind` | `aroll` (speaker + captions), `overlay` (design over the speaker), `cutaway` (speaker not shown) |
| `beats[].key` | `true` when the beat is a key moment that gets a storyboard still in stage 09 |
| `beats[].keyWord` | the word index at which the beat's design is settled: the storyboard frame |
| `beats[].keyOffset` | optional, seconds after the end of `keyWord`; use it when the design settles after the word (an ending card) |
| `beats[].scene` | the scene component's file name in `remotion/src/scenes/` (without `.tsx`) |
| `beats[].entry` | the Inspiration Guide entry the design follows, when the person started from one |
| `beats[].plan` | the person's own words from the plan, copied, never rewritten |
| `captions[]` | one caption page: its word range and which word indices are set in the special font |
| `cues[]` | one sound moment: the word it hangs on, an offset in seconds, what happens on screen, and from stage 11 the Earshot sound id and level |

Stage 08 writes `beats`, `captions`, `look` and the `event` of each cue. Stage 11 fills `sound` and `gain_db`
with `vp sound set`, which may also add `dur`, `apex`, `pitch`, `align` and `seed` to a cue to aim its take.
