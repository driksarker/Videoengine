# Captions - pages, special words, the style, the sheet

The captions are built first, before any scene, because every later frame carries them.

## Pages

A caption page is one screenful of words: `{"id": "C07", "beat": "B03", "w0": 28, "w1": 31, "special": [28, 31]}`.

- A page stays inside one beat. Pages go in order and never share a word.
- `python _tools/vp.py captions split "<client>" "<project>" [--beat B02 B03] [--max-words 4] [--max-chars 22]`
  cuts first-pass pages for beats that have none: at sentence ends, at pauses, and at the limits. Take the
  limits from the preset's caption rules. `--redo` throws the pages away and cuts again.
- Then edit the pages in `edit.json` by hand where a break falls badly (a page ending on "the", a name split
  in two).
- A beat whose design already shows its words (a hook title, a full-screen text scene) gets no pages: delete
  them, and name the beats you want with `--beat` next time.
- `special` lists the word indices set in the special font. They are the words the plan marked, or, where the
  plan left it open, the ones the preset's caption rules call for (ask the person when neither says).
- A word that is wrong on screen is wrong in `05_prep/words.json`: it is fixed there, in stage 05, never here.

## The style: `remotion/src/captionStyle.ts`

One object. Set each value from the preset's caption rules (cite the rule number in a comment) and the plan.

| Field | Meaning |
|---|---|
| `size`, `lineHeight`, `tracking` | regular words: px at the format's size, line height, letter spacing in em |
| `maxLines` | lines a page may take |
| `y` | centre of the block, px from the top |
| `centerOn` | `"frame"`: centred on the picture. `"safe"`: centred between the left and right safe zones |
| `case`, `punctuation` | `as-said` / `upper` / `lower` / `title`; `keep` / `strip` |
| `color`, `specialColor` | names from `look.palette` (`"text"`, `"special"` ...), never hex values |
| `specialScale` | size of a special word against the others |
| `band`, `shadow`, `stroke` | a band behind the block, a shadow, an outline; each `null` when the style has none |
| `build` | `"word"`: each word arrives as it is said. `"page"`: the page arrives whole |
| `wordIn` | how a word arrives: `frames`, px it rises, the scale it starts from |
| `unspoken` | opacity of words not said yet: `0` hides them, `0.35` shows them dim |
| `lead`, `hold` | frames a page shows before its first word and after its last |

The regular and special fonts are `look.fonts` in `edit.json`; the style does not name fonts.

**Fitting.** A page is laid out once, as it stands when complete, so words never shift as others arrive. If a
page would leave the safe zones at `size`, that one page is set smaller. A page that had to shrink reads as a
mistake next to its neighbours: shorten the page instead. With `centerOn: "frame"` and the default `margin` the widest
line is 680 px in 9:16, because the right safe zone is wider than the left.

A caption design the fields cannot express is built as its own component in `remotion/src/`, using the same
hooks as a scene ([_shared/remotion.md](../../../_shared/remotion.md)). Say so to the person first.

## The sheet

`python _tools/vp.py captions sheet "<client>" "<project>" [--pages C03 C11 | --pages all] [--seconds 8]`

- `08_captions/caption-sheet.png`: up to eight pages, each complete, over its own frame of the clip, with the
  safe zones hatched, and above them the fonts, the palette and the style's numbers. The pages are picked to
  show the longest, the shortest, with and without special words; `--pages` picks others.
- `08_captions/captions-preview.mp4`: the first seconds with the captions building, half size, with the voice.

Before sending, open the sheet and check:

1. every word is readable over its frame, the lightest frame and the darkest;
2. no caption touches a hatched area;
3. special words are plainly different from the others, in font and in colour;
4. no page was shrunk, and no page is a lone short word that could join its neighbour;
5. the fonts and colours named at the top are the ones in the plan.

Then send both files with the line in the contract. Each note is fixed in `captionStyle.ts` or in the pages,
and the sheet is built again.
