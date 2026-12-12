# 04_hooks - fish a long video for shorts

One job: turn one long 16:9 video into a sheet of verbatim hooks and scripts, let the person pick, and make one
child project per pick. Only the `repurpose` route comes here; the others skip it.

## Inputs
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the record: `target_seconds`, `silences`)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/04_hooks/sentences.md` (numbered sentences, made in step 1)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/04_hooks/transcript.md` (its Listen list only)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/04_hooks/hooks.md` (the sheet, made in step 4)
- Reference (every run): `_shared/hooks/structures.md` (the person's hook structures; read whole)
- Reference (every run): `references/hook-fishing.md` (how to fish, how to write `hooks.json`, how scores work)
- Reference (every run): `_shared/rules.md` (rules 3, 4 and 5)

Do NOT load: `words.source.json` and the other `.json` files (sentences.md holds what is needed), the video,
presets, another project.

## Process
1. Run `python _tools/vp.py hooks words "<client>" "<project>" [--clip "<file name>"]`. It times every word of the
   long video (the same way stage 05 does) and writes `sentences.md`.
2. Show the person the Listen list in `transcript.md`. Each note is their call: the right word (fix `w` in
   `04_hooks/words.source.json`), or keep it as said: `python _tools/vp.py hooks accept "<client>" "<project>" <id> ...`.
   The words on the hook sheet are the words in the shorts, so this happens before fishing.
3. Fish, as `references/hook-fishing.md` says: read `structures.md`, then `sentences.md`; write
   `04_hooks/hooks.json`. Word ranges and sentence numbers only, never text.
4. Run `python _tools/vp.py hooks build "<client>" "<project>"`. Fix every error it lists; run it until it exits 0.
5. Show the person `hooks.md`: the best per structure, then every candidate with its hook and script, length and
   flags. They pick one or more. They may ask for other candidates: fish again from step 3.
6. Run `python _tools/vp.py hooks spawn "<client>" "<project>" <H..> [<H..> ...]`, the ids they picked.
   **A rearranged pick** (flagged "rearranged": its hook comes from later and plays first) is spawned on its own.
   Ask the person first: **"This short opens with a line from later, then jumps back. What should happen at the
   jump?"** Do not offer options unless they ask for some; record what they say, as said:
   `python _tools/vp.py hooks spawn "<client>" "<project>" <H..> --bridge "<their instruction>"`. Their words are
   never added to the speech; stage 07 plans the jump with their instruction.

## Outputs
In `clients/<Client>/<YYYY-MM-DD_project>/04_hooks/`:
- `source.mp4`, `words.source.json`, `speech.json`, `transcript.md`, `source.md` (as in stage 05), `sentences.md`, `sentences.json`
- `hooks.json` (the agent's candidates), `hooks.md` (the sheet the person picks from)
- one child project per pick: `clients/<Client>/<date>_<project>-hook-NN/`, its record carrying `parent`,
  `raw_from`, `hook` and the `keep` ranges (in play order), and for a rearranged short `order: hook-first` and
  `bridge` (the person's instruction for the jump); its `05_prep/` holding the long video's timed words and `hook.md`

## Check
The person picks; `hooks spawn` records `04_hooks/check.md` as `pass` with the shorts it made, and the long
video's project is `done`. Then take the shorts one at a time: each starts at [05_prep](../05_prep/CONTEXT.md)
(`python _tools/vp.py status "<client>"` lists them).
