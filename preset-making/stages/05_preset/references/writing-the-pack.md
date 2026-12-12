# Writing the pack - how each part is made, and from what

The shapes are in [pack-shape.md](pack-shape.md). This file is the method. Work in this order; each part
feeds the next.

## 1. Read the board

The board is the person's own analysis of the style's design. Read it one section at a time:

1. `preset-making/runs/<preset>/board/tiles.md` lists each export's overview and tiles. Open the overview to
   see the layout, then the tiles row by row. Tiles overlap, so text cut at one edge is whole in the next.
2. Read the person's written breakdown of that section (their file in `board/`).
3. Note, per section: which parts they named with arrows and labels, the build order they wrote, and any
   number they gave. Their words for things are the words the pack uses.

A Figma link in `board/board.md` can be read only when a Figma connector is authorised for the agent in
use. Without one, the PNG exports are the board. Say so; do not guess at what a link holds.

What could not be read (too small, cut off, handwriting) is listed back to the person. Ask them; do not
fill the gap.

## 2. Inspiration Guide entries

Source: the table of moves at the end of each `## Pxx` section in `studies/animation-logic.md`. One row, one
entry.

- **Section**: the board section the move belongs to, by the person's own definitions. A kind of motion the
  board has no section for (a camera push on the speaker, a transition, a match cut) gets a new section at
  the end: add `--new-section` to the command, and add the row to `sections.md` with "from the study" in its
  From column.
- **Name**: a few words that tell this entry from its neighbours: the move and the thing that makes it
  recognisable (`Mask-rise serif + khaki FUTURE box`, `'feeling tired' + rust underline`).
- **Window**: `--from` and `--to` wrap the whole move, from the frame before anything arrives to the frame it
  has settled or left. `--key` is the moment the design is complete.
- **Notes**: open `still.png` and `strip.jpg`, then write under the Keyframe line what happens, in build
  order: each element, its size in px, its colour as hex, the frames it moves over, how far in px, and the
  curve. Follow the person's breakdown of that section for what to look at. Measure with
  `vp frames grab <preset> Pxx <seconds> --grid` and `vp frames pick <preset> Pxx <seconds> <x,y>`.

After the last row of a reference: `python _tools/vp.py guide done <preset> Pxx`. The index is regenerated
by every `guide add`; after editing notes, run `python _tools/vp.py guide index <preset>` so its one-liners
are current.

## 3. Lookbook

- **Palette per reference**: `vp frames palette <preset> Pxx` prints the main colours of its scenes. Those
  are mostly footage. The style's own colours (text, the special word, boxes, grounds) are small on screen,
  so read each with `vp frames pick` at a point inside it. Keep about five, each with its role.
- **Fonts**: cut a sample with
  `python _tools/vp.py frames crop <preset> Pxx <seconds> --box x,y,w,h --out fonts/Pxx-<font-name>`. Name a
  font only as surely as it was identified. "closest match" is an honest answer.
- **Textures**: the same command with `--out textures/Pxx-<name>`. Say where each sits (over the footage,
  over the ground, at the edges) and how strong it is.

## 4. Rule book

Source: the three `## Across the references` summaries, then the board. The studies give the numbers; the
board gives the person's design rules in their words. Where the two disagree, write what the references
measurably do and tell the person about the difference.

- Group the rules under the style's own fundamentals. Take the group names from the board's sections and
  from what repeats in the studies.
- Every rule has a number that was measured and the references it was measured on. A rule with no number is
  an opinion: leave it out or go and measure.
- Number the rules in one run across the groups.

## 5. SKILL.md, the record, sound

- `## Editing logic` comes from the third study (`animation-vs-script.md`): when the style stays on the
  speaker, when it shows something else, when it goes full-screen, and which words cause it.
- `description:` in `SKILL.md` and in the pack's `CONTEXT.md`: one line on the look, written from the
  lookbook and the rule book. The preset menu shows the second one.
- `sound.md`: fill the table only from the sound study (`preset-making/runs/<preset>/references/Pxx/sound/`,
  made by `vp refs sound` with Earshot's listening tools), and then set `status: filled`. Otherwise leave it
  `unfilled`; the check allows that and prints a note.
- `Sound Guide/`: read each reference's `sound/sound.md` one at a time. Group the moments that recur across
  references (the same kind of sound at the same kind of on-screen event). For each group make one entry: copy
  the clearest excerpt from `sound/excerpts/` as `excerpt.wav`, and write `notes.md` in the shape
  `pack-shape.md` gives. A moment heard in only one reference goes in only if the person's board points at it.

## 6. Check, show, register

`python _tools/vp.py preset check <preset>` lists every problem with the file it is in. When it passes, tell
the person where to look, in this order: `SKILL.md`, `rulebook.md`, the `Inspiration Guide` folders (each
entry's `still.png` and `strip.jpg` open in Explorer), `Lookbook/lookbook.md`. Their corrections come first;
run the check again after each. `python _tools/vp.py preset register <preset>` only after they approve.
