# 02_visual-dna - the board, sorted by the person or by the agent

One job: get the person's board of chosen frames, sorted into sections, with a step-by-step breakdown of each
section. The person always chooses the frames. Who sorts them and writes the breakdowns is their choice.

## Inputs
- Reference (every run): `references/visual-dna-steps.md` (the person sorts: the block to print)
- Reference (the agent sorts): `references/agent-sort.md` (the block to print, and the agent's steps) and
  `references/section-types.md` (the types frames sort into, and what to measure)
- Working (this run): `preset-making/runs/<preset>/refs.md` (which references there are)
- Working (this run): `preset-making/runs/<preset>/board/` (what the person hands back; `match.md` once made)

Do NOT load: the 25 example images (the person opens them, the agent does not need to), the videos, the board
tiles beyond their overviews, more than about 12 frames at a time.

## Process
1. Ask: **"Sort and describe the board yourself, or let the agent do it?"**
   - **Yourself:** the way the style is learnt most precisely, and slower. Steps 2 to 6.
   - **The agent:** you only drop the frames you like onto the board and export one PNG; the agent sorts them and
     drafts every breakdown for you to correct. Follow `references/agent-sort.md` instead of steps 2 to 6.
   Write the choice into `board/board.md` (`- Sorted by: the person` or `- Sorted by: the agent`).
2. Print the block in `references/visual-dna-steps.md` as plain text, word for word: nothing shortened, added
   or reordered, all 25 example links kept. Change two things only:
   - write the preset's folder name wherever the block says `<preset>`;
   - write each link target from the workspace root, so it opens from the chat: `examples/01-hook-text.png`
     becomes `preset-making/stages/02_visual-dna/references/examples/01-hook-text.png`.
3. Under the block, give the frames folder as a full Windows path the person can paste into Explorer
   (the workspace folder, then `\preset-making\runs\<preset>\frames`). Then stop and wait. This step is the
   person's own work and takes days.
4. When they say Step 1 is done, ask for the hand-over, one question at a time:
   - **the board**: one PNG per section, exported from Figma at 2x into `preset-making/runs/<preset>/board/`.
     One PNG of the whole board cannot be read once it is shrunk. A Figma link can be read only when a Figma
     connector is authorised for the agent in use: say so, and write the link into `board/board.md`.
   - **their written analysis** of each section: a `.md`, `.txt` or `.pdf` file in `board/`, or pasted into the
     chat. Save pasted text unchanged as `board/analysis.md`.
5. Run `python _tools/vp.py board tiles <preset>`. Open each export's overview image (listed in
   `board/tiles.md`), only far enough to name its sections.
6. Write the sections into `preset-making/runs/<preset>/sections.md`, in the board's order: number, name,
   which export, one line on what goes in it. Fill in `board/board.md`. Read the list back and ask:
   **"Are these the sections of your board?"** Change it until they say yes.

## Outputs
- `preset-making/runs/<preset>/board/`: the exports, the analysis (the person's, or the agent's draft as the
  person corrected it), `board.md`, `tiles/`, `tiles.md`; when the agent sorted, also `match.md`, `match.json`, `crops/`
- `preset-making/runs/<preset>/sections.md`

## Check
The person: their board files are in `board/`, and they confirm the section list and, when the agent sorted, the
breakdowns. Then run `python _tools/vp.py preset pass <preset> 02` and go to
[03_breakdowns](../03_breakdowns/CONTEXT.md).
