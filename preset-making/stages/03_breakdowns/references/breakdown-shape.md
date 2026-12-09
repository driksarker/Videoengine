# The shape of a breakdown, and how to fill its last column

A breakdown has the same shape every time. `vp breakdown init` writes all of it except the last column, and
`vp preset check --breakdowns` refuses anything else.

## The fixed shape

```
# P03 — "Vibrancy / aging with good skin"

40.77 s · 1,223 frames · 19 scenes · word-by-word timeline

| # | WORD | START | FRAME | SCENE | WHAT IS ON SCREEN |
|---|---|---|---|---|---|
| 4 | have | 0.38 | f11 | S1 | f12: 'to' slides in (f12–15) |
| 5 | the | 0.46 | f14 | S1 | f15: 'VIBRANCY' mask-rises with light motion blur (f15–19) |
| 6 | vibrancy. | 0.64 | f19 | S1 | f38: HARD CUT → second speaker, close-up |
| 7 | I'm | 1.42 | f43 | S2 | — |
```

- Line 1: the reference's number and its title in double quotes.
- Line 3: length, frame count and scene count.
- One row per spoken word. START is seconds; FRAME is `round(START × frame rate)`; SCENE is the scene that
  frame falls in. `S1` here is the files named `S001` in `frames/Pxx/` and on the sheets.
- A reference where nobody speaks gets one row per scene, with `—` as its word.
- Under the table, `## Scenes` lists every scene with its times, frames and how it starts (camera cut, or a
  change inside the shot). It is generated. Leave it as it is.

Never change the first five columns. If a word is wrong, fix it in the reference's `words.json` and run
`python _tools/vp.py breakdown init <preset> Pxx --force` before filling anything in.

## The last column

A row covers the time from its word's start to the next word's start. Write what **changes** on screen in
that time, in the order it happens.

- Start each change with its frame: `f12:`. Give the frames a move runs over: `(f12–15)`.
- Say what moves and how: slides in from the right, fades, mask-rises, wipes left to right, pops, scales
  from 117% to 100%, types on.
- A change that falls between two words goes in the row of the word before it.
- Nothing changes: `—`. Never leave a cell empty; the check counts empty cells as not done.
- A camera cut: `HARD CUT →` and what the new shot is. A caption page replaced: `page clear →` and the new
  line's first word.
- Quote on-screen text in single quotes, as it is spelled on screen: `'VIBRANCY'`.
- Add a number only when it was measured: a hex from `vp frames pick` (`khaki #A4A188 box`), a size read off
  a `--grid` frame (`45 px cap height`). No measurement, no number.
- Name a font only when it was identified. Otherwise name its kind: `condensed serif`, `thin sans`,
  `bold italic serif`.
- Could not read it: write `not read: <why>` in the cell. That is an honest row. A guess is not.
- Sound: write a sound only when it was measured by listening to the reference. The sheets cannot show it.

## Reading order that keeps it true

1. `sheets/scenes_NN.jpg` first: the whole reference in a few pictures, with scene numbers and frames.
2. `sheets/words_NN.jpg` next, one sheet at a time. Each tile is the frame at a word's start, labelled with
   the row number, the word, the time, the frame and the scene. Two neighbouring tiles that differ mean a
   change happened in the first one's row.
3. A strip for every move whose frames matter: `vp frames strip <preset> Pxx <from> <to>` shows every frame
   when the window is 1.5 s or shorter, with frame numbers under the tiles.

Fill the rows of one sheet, save the file, then open the next sheet. A breakdown filled from memory of
earlier sheets drifts.
