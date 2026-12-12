# The agent sorts the board - the person's block and the agent's steps

Used by [02_visual-dna](../CONTEXT.md) when the person answers "the agent" to **"Sort and describe the board
yourself, or let the agent do it?"** The person still chooses every frame by hand: picking what they like is
their taste and no tool does it. The agent sorts those frames into sections and drafts each section's breakdown;
the person corrects the drafts and confirms them. Nothing needs a Figma subscription or API.

## The block the person is given

Print the text between the two lines as plain text, word for word. Change only `<preset>` (the preset's folder
name) and give the frames folder as a full Windows path.

---

**How it goes (the agent sorts)**

> 1. **Already done: your references are split into frames**, in `preset-making/runs/<preset>/frames/`, one folder per reference.
> 2. **You, by hand: build the moodboard.** Drag the moments you like onto one Figma board. **At least 70 screenshots.** No need to sort them or write anything. Keep the screenshots whole (no cropping), and leave a little space between them.
> 3. **You hand it over:** export the whole board as a PNG at 2x and drop it into `preset-making/runs/<preset>/board/`. A very big board can be exported in a few parts.
> 4. **I sort it:** I find every screenshot on the board, match it to its original frame, sort them into sections (A-roll, hook text, B-roll, full-screen animations and so on) and write a measured breakdown of each section.
> 5. **You correct it:** you read the sections and the breakdowns, move a frame or change a line, and confirm.
> 6. Then the same as always: I study the references, write the pack, and it joins the preset menu.

Tell me when the board PNG is in the folder.

---

## The agent's steps

1. Run `python _tools/vp.py board match <preset>`. It finds each picture on the board, saves its crop as
   `board/crops/Bnnn.png`, and names the reference frame it is (`board/match.md`). Read `match.md`:
   - a row with a **source frame**: open the source frame, never the crop (it is full resolution);
   - a row with **as close**: several frames look alike (the same scene a moment apart); any of them will do for
     sorting, but say which you used;
   - **no match**: the person put something on the board that is not a reference frame (a note, an arrow, a
     picture from elsewhere): open the crop, and say what it is.
2. Run `python _tools/vp.py board tiles <preset>` too, and look at the overview once: the person may have grouped or
   labelled things on the board, which says something about how they see them.
3. Sort every matched frame into a type from [section-types.md](section-types.md). Open frames in small batches
   (a contact sheet of 12 is fine), never all at once. A frame that fits two types goes in the one its main
   element belongs to; note the second.
4. Write `preset-making/runs/<preset>/sections.md` in its usual table shape, one row per section in use, and
   list each section's frame ids under the table.
5. For each section, pick its representative frame and write the measured draft into `board/analysis.md`, in
   the shape [section-types.md](section-types.md) shows. Title it **agent draft**. Measure every number
   (rule 6); write "not measured" rather than guess.
6. Give the person `sections.md` and `analysis.md` and ask: **"Are these the sections of your board, and are the
   breakdowns right?"** Change what they change. When they confirm, write "confirmed by the person" under the
   draft's title. Their corrections are the instruction stage 05 reads, exactly like a breakdown they wrote.
