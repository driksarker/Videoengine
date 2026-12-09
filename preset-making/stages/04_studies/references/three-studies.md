# The three studies - what each looks for, and the shape of a section

The brief names three things to study, in this order. Each is one file in
`preset-making/runs/<preset>/studies/`. Each file gets one `## Pxx` section per reference, then a last
section, `## Across the references`, written when all the others exist.

Two rules hold for all three:

- Every number is measured (`frames grab --grid`, `frames pick`, `frames strip`), and every statement names
  the scene or frames it was seen in (`S7`, `f141–217`). What was not looked at is not written.
- A section is short: facts and numbers, not prose. It is raw material for the rule book.

## 1. Design (`design.md`)

"Analyze the designs, colors, layouts, effects, proportions, and fonts": what the style looks like when
nothing moves.

A `## Pxx` section answers, for that reference:

- **Kinds of screen**: how many scenes are speaker with text, footage or images (B-roll), and full-screen
  designs; their share of the length (the `## Scenes` table in the breakdown gives the times).
- **Colours**: about five hexes with the job each does (ground, text, the special word, shapes, accents).
- **Fonts**: each font's kind (or its name when identified), its job, its weight, its size in px.
- **Layouts**: where things sit, as % of the frame's width and height: the speaker, the caption block, name
  cards, full-screen elements. How many words on a caption page, how many lines.
- **Effects**: blur, darkening, shadows, glow, grain, textures, strokes, rounded corners, with sizes in px.
- **Proportions**: the size of the special word against the running text, box padding against text height,
  line spacing, margins.

## 2. Animation logic (`animation-logic.md`)

"Analyze the animation logic, types of animations, timing, speed, and motion curve": how things arrive, stay
and leave.

A `## Pxx` section answers:

- **Types**: each kind of move seen (slide, fade, mask-rise, wipe, pop, scale, type-on, camera push, cut,
  dissolve) and how often.
- **Timing**: how many frames each kind takes; how long a page holds; the gap between one word arriving and
  the next.
- **Speed and curve**: read from a strip, frame by frame. A move that covers most of its distance in the
  first frames eases out; one that starts slow eases in; even steps are linear; passing the end and coming
  back is overshoot. Give the distance in px and the frames.
- **How things leave**: cut away, fade, or replaced in place.

It ends with the reference's **table of moves**. Stage 05 makes one Inspiration Guide entry from each row,
so every animation and every kind of scene in the reference gets a row:

```
| from | to | key | scene | words | what moves |
|---|---|---|---|---|---|
| 4.70 | 7.23 | 7.07 | S5 | "at my age now and in the future." | serif word rises out of a baseline mask; khaki box wipes in behind FUTURE |
```

`from` and `to` are the seconds the move runs over. `key` is the second where the design is complete.

## 3. Animation against the script (`animation-vs-script.md`)

"Analyze the animation behavior in relation to the script": which words make what happen, and when.

A `## Pxx` section answers, from the breakdown's rows:

- **What triggers a change**: which kind of word a page change, a special word, a cut to B-roll or a
  full-screen design falls on (a noun, a number, a contrast, a question, the start of a sentence).
- **Lead or lag**: does the picture arrive before the word is said, on it, or after? By how many frames?
- **Which words become special**: what is picked out in the second font or the accent colour on each page.
- **When it stays on the speaker, when it cuts away, when it goes full-screen**: with the line that was being
  said each time.
- **The first three seconds**: what is on screen at each word of the hook.
- **The last line**: how the video ends.

## Across the references

Written last, in each file, from the `## Pxx` sections above it (not from memory of the videos):

- what repeats in most references, with the count ("9 of 12") and the measured range ("pages hold 28–46 f");
- what varies, and with what (the speaker, the topic, the length);
- anything seen once only, marked as such.

These three summaries are what the rule book is written from.
