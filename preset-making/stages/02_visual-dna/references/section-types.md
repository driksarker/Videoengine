# Section types - what a 9:16 short's frames sort into

Used by [02_visual-dna](../CONTEXT.md) when the agent sorts the board. The person may edit this list: add a type
their style needs, remove one it never uses. A board uses only the types it has frames for; two types with
three frames between them can share a section.

Each type says how to recognise a frame of it and what to measure in the frame chosen to stand for it. Measure
with `vp frames grab <preset> Pxx <seconds> --grid` (sizes and positions in px) and `vp frames pick` (hex), on the
**source** frame from `board/match.md`, never on a crop of the board.

| # | Type | How to recognise it | What to measure in its representative frame |
|---|---|---|---|
| 01 | Hook text design | the first seconds: big text over the speaker or a full-screen card that states the hook | text block top and bottom (px and % of 1920), width, font size (cap height), weight, colour per word, box or stroke, the speaker's position under it |
| 02 | A-roll | the speaker on screen, talking to camera, no full-screen graphic | headroom (top of head to top edge, px and %), eye line height, nose x (centre?), crop (chest up, waist up), background treatment |
| 03 | Body text design | captions or keywords over the A-roll after the hook | caption baseline height, words per page, size, highlight colour and how a word is highlighted, safe-area margins |
| 04 | B-roll | other footage covering the speaker: full-screen, or the speaker in an inset | full-screen or inset; inset size and position; text over it; texture, blur or grade |
| 05 | Image / graphic design | a still image, screenshot or graphic placed over or beside the speaker | its size and position, frame or shadow, rotation, the background left visible |
| 06 | Full-screen animation | a designed full-screen scene: no speaker, motion graphics | the grid it is built on, the number of objects, type sizes, palette, where the eye starts |
| 07 | Split / side-by-side | two things on screen at once: speaker plus a second picture, or two pictures | the split line (px), which side is which, gaps and borders |
| 08 | Overlay / lower third | a label, name card, emoji, sticker or arrow over the A-roll | anchor point, size, distance from the edge, how it points at something |
| 09 | Transition | a frame caught between two scenes: a wipe, a zoom blur, a flash | what moves where, direction, the colour or texture in between |
| 10 | Call to action / end card | the last seconds: follow, comment, link | layout, text size, whether the speaker stays on screen |

## The representative frame

Per section, choose the frame that shows the type most clearly and most typically, not the most unusual one.
Say which (`B014`, its source `frames/P03/...`) and why in one line.

## How a measured draft reads

Write each section's draft in the person's own breakdown shape (the examples in
[visual-dna-steps.md](visual-dna-steps.md)): build order, one step per line, with numbers.

```
## 02 A-roll  (agent draft: the person corrects it)
Representative: B014 = frames/P03/0012.jpg, because the speaker sits as in most of this section's frames.
1. Speaker framed chest up; nose on the vertical centre line (x 540).
2. Headroom 210 px (11% of 1920): top of the head at y 210.
3. Eye line at y 640 (one third down).
4. Background: real room, soft blur; no added texture.
Seen the same way in: B011, B015, B019 (3 of the 4 frames in this section).
Differs in: B022, where the speaker is lower (headroom 330 px).
```
