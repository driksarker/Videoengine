# 02_visual-dna - the person builds the board

One job: give the person the Visual DNA steps, wait while they do them by hand in Figma, then take in their
board and their written analysis.

## Inputs
- Reference (every run): `references/visual-dna-steps.md` (the block to print)
- Working (this run): `preset-making/runs/<preset>/refs.md` (which references there are)
- Working (this run): `preset-making/runs/<preset>/board/` (what the person hands back)

Do NOT load: the 25 example images (the person opens them, the agent does not need to), the frames, the
videos, the board tiles beyond their overviews.

## Process
1. Print the block in `references/visual-dna-steps.md` as plain text, word for word: nothing shortened, added
   or reordered, all 25 example links kept. Change two things only:
   - write the preset's folder name wherever the block says `<preset>`;
   - write each link target from the workspace root, so it opens from the chat: `examples/01-hook-text.png`
     becomes `preset-making/stages/02_visual-dna/references/examples/01-hook-text.png`.
2. Under the block, give the frames folder as a full Windows path the person can paste into Explorer
   (the workspace folder, then `\preset-making\runs\<preset>\frames`). Then stop and wait. This step is the
   person's own work and takes days.
3. When they say Step 1 is done, ask for the hand-over, one question at a time:
   - **the board**: one PNG per section, exported from Figma at 2x into `preset-making/runs/<preset>/board/`.
     One PNG of the whole board cannot be read once it is shrunk. A Figma link can be read only when a Figma
     connector is authorised for the agent in use: say so, and write the link into `board/board.md`.
   - **their written analysis** of each section: a `.md`, `.txt` or `.pdf` file in `board/`, or pasted into the
     chat. Save pasted text unchanged as `board/analysis.md`.
4. Run `python _tools/vp.py board tiles <preset>`. Open each export's overview image (listed in
   `board/tiles.md`), only far enough to name its sections.
5. Write the sections into `preset-making/runs/<preset>/sections.md`, in the board's order: number, name,
   which export, one line on what goes in it. Fill in `board/board.md`. Read the list back and ask:
   **"Are these the sections of your board?"** Change it until they say yes.

## Outputs
- `preset-making/runs/<preset>/board/`: the exports, the analysis, `board.md`, `tiles/`, `tiles.md`
- `preset-making/runs/<preset>/sections.md`

## Check
The person: they say Step 1 is done, their board files are in `board/`, and they confirm the section list.
Then run `python _tools/vp.py preset pass <preset> 02` and go to [03_breakdowns](../03_breakdowns/CONTEXT.md).
