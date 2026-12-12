# Hook fishing - how to find shorts in a long video

Used by [04_hooks](../CONTEXT.md), step 3. The engine has two halves: **your reading** (the judgement of what
would stop a scroll) and **the tool** (which keeps the words verbatim, measures the length, and checks the cut
points). You never write the words of a short. You point at them.

## What you read

1. `_shared/hooks/structures.md`, whole: the person's hook structures, each with a pattern, examples, a payoff and
   what disqualifies it.
2. `04_hooks/sentences.md`: every sentence numbered (`S12`), with its word range (`w340-w371`), seconds of voice,
   words per second and energy (dB above or below the video's typical sentence).

## How to fish

1. **Find openings.** Go through the sentences in order. Mark every sentence (or two) that could open a short:
   - it **matches a structure** in the sheet: name the structure's id;
   - or it matches none but would still stop a scroll (a sharp claim, a surprising number, a strong line said with
     energy): mark it `model-pick`. Do not force a weak match onto a structure.
   An opening must make sense with no context: not "And that's why...", not "the second thing is...". The build
   flags those openings anyway.
2. **Build the body.** From the opening, take the sentences that pay it off, in source order, until the short
   reaches about `target_seconds` once silences are out (the seconds column in `sentences.md` adds up to it). End
   on a sentence that lands: a conclusion, a punchline, an answer. Leave out asides and repeats by leaving their
   sentences out: a body may skip sentences (`S13-S14`, then `S17-S19`).
3. **Keep variety.** Up to three candidates per structure, the strongest first. Two candidates should not be
   mostly the same words; the build flags it.
4. **Score honestly.** For each candidate give `structure` (0 to 5: how cleanly it fits the structure; a
   `model-pick` scores how strong the opening is) and `payoff` (0 to 5: how completely the body delivers what the
   hook promises). The tool adds standalone sense, a clean end, the fit to the length and the hook's energy, and
   prints the total out of 10.
5. **Say why** in one line per candidate: what the hook does, in plain words.

Aim for 6 to 15 candidates for a 10-minute video; fewer for a short one. Quality over count.

## hooks.json

```json
{"hooks": [
  {"id": "H01", "title": "Fewer meetings", "structure": "contrarian",
   "why": "reverses a belief everyone holds, then proves it in one routine",
   "hook": ["S12-S13"], "body": ["S14-S16", "S19"], "order": "source",
   "score": {"structure": 5, "payoff": 4}}
]}
```

| Key | Holds |
|---|---|
| `id` | `H01`, `H02`... unique |
| `title` | a few words: what the short is about (it becomes the short's project name) |
| `structure` | an id from `structures.md`, or `model-pick` |
| `why` | one line |
| `hook` | the opening: sentence numbers (`S12`, `S12-S13`) or a word range (`w340-w352`) |
| `body` | the rest, in source order, the same way. Empty when the hook is the whole short |
| `order` | `source` (the default). `hook-first` takes the hook from later in the video and plays it first (a rearranged short). Only the hook moves: the hook's spans and the body's spans each stay in source order, and the hook must be whole sentences |
| `score` | `structure` and `payoff`, 0 to 5 each |

A word range lets a hook start or end inside a sentence (`w352-w360`: from "most" to "time."). Use it only
when the sentence has a clear cut point there; the build flags a short that does not end on a sentence end.

## What the tool checks (`vp hooks build`)

- every span exists; spans do not overlap; spans are in source order (unless `hook-first`);
- a `hook-first` short moves only its hook, and that hook starts on a sentence start and ends on a sentence end
  (it is heard without what came before it); the sheet marks it "rearranged" and says where it jumps back;
- the structure id is in the sheet;
- the length once silences are out, by the same maths `prep cut` uses, against the target (within 1 s);
- whether it opens on a word that leans on earlier context, and whether it ends on a sentence end;
- candidates that share most of their words.

Errors stop the build (exit 1). Flags do not; they are shown on the sheet for the person.

## Ideas this is built to grow into

- **A win count per structure** (U5, deferred to a later phase): record which shorts did well, so structures that work for this
  client rank first.
