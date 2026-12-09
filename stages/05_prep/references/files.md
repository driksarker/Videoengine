# 05_prep files - what each command writes, and what to do when one stops

Used by [05_prep](../CONTEXT.md). Everything is in `clients/<Client>/<YYYY-MM-DD_project>/05_prep/`. The raw
clip is only ever read.

## The three steps

| Command | Does | Writes |
|---|---|---|
| `vp prep words` | Picks the raw clip. Makes a working copy at a constant frame rate. Times every word, using the client's `language` and `vocab.txt`. Finds where the voice is. Finds the shots. | `source.mp4`, `source.json`, `words.source.json`, `speech.json`, `transcript.md`, `listen.json`, `source.md`, `shots.json`, `shots/`, `shots.jpg` |
| `vp prep cut` | Keeps the `--keep` ranges (source seconds; all of it by default). Takes out every silence longer than `--gap` (0.2 s), leaving `--pad` (0.03 s) each side of speech. Joins land on whole frames with a 5 ms audio fade. | `cut.mp4`, `cut.json`, `cut.md` |
| `vp prep frame` | Follows the nose and crops to the format. Puts the words on the clip's timeline. | `clip.mp4`, `track.json`, `words.json`, `transcript.md` (rewritten for the final clip) |

`vp prep accept <id> ...` keeps listen notes as said (`resolved.json`). Only on the person's decision.

Running a step again removes the later steps' output, so the folder never holds a clip made from older
choices. Once the person has approved the clip, a step needs `--redo`; that clears the approval.

## What to read

| File | Read it for |
|---|---|
| `transcript.md` | After `words`: the source's words and the Listen list. After `frame`: the final clip's words, then what was left out. |
| `source.md` | The cutting sheet. Every sentence with its source seconds (the numbers `--keep` takes), pauses, seconds of voice and camera angle; then the shot list. |
| `shots.jpg` | One frame per shot, labelled with its number, time, angle letter and face count. |
| `cut.md` | The cut's length, how far over the limit it is, the words in it, and what was left out. |

## words.json - the file every later stage reads

```json
{"language": "en", "model": "<the transcriber's model name>",
 "words": [{"w": "so", "t0": 0.03, "t1": 0.107, "p": 0.83}]}
```

`w` the word as spelled, `t0` and `t1` its start and end in seconds on `clip.mp4`'s own timeline, `p` how
sure the transcriber was (0 to 1). Words are in spoken order, and a word's place in the list is its **word
number**, starting at 0: later stages point at words by that number.

`words.source.json` is the same shape on the source's timeline (plus `heard` on a word the transcriber was
unsure of). `cut.json` records the ranges kept and maps each kept word to its source word.

## Fixing a word

- **Before the cut:** change `w` in `words.source.json`. A listen note closes when its word is changed.
- **After the clip is made:** change `w` in `words.source.json`, then run
  `python _tools/vp.py prep frame "<client>" "<project>" --words-only`. It rewrites `words.json` and
  `transcript.md` in seconds and leaves `clip.mp4` alone.
- A name the transcriber keeps getting wrong: add it to the client's `vocab.txt`, one per line. It is used
  the next time words are timed.
- Never change the number of words by hand: word numbers would shift under every later stage.

## Why there is a working copy

Phone footage is often variable frame rate, HDR or 60 fps, and its reported frame rate cannot be trusted.
The cut works in whole frames, so `source.mp4` is made first: constant frame rate at the format's fps, 8-bit
standard range (HDR is tone-mapped), a keyframe every second, 48 kHz audio. Every later step reads
`source.mp4`.

## Why silences are found in the sound

The transcriber stretches a word over the pause that follows it, so the gaps between its words are not the
pauses. `vp prep words` also runs a voice detector over the sound and stores where speech is (`speech.json`).
The cut removes what lies between, but only under words that are kept. In the final `words.json` each word
sits where it is heard.

## When a command stops

| It says | Do |
|---|---|
| this project has N raw clips | Ask the person which clip, run again with `--clip "<file name>"`. |
| listen note(s) are open | Step 2 of the contract: the person decides each one. |
| no speech inside the --keep ranges | The ranges are source seconds from `source.md`. Check them. |
| 05_prep is already approved | The person asked for a change after approving: add `--redo`, then they check the new clip. |
| not enough disk space | Tell the person. The working copy of a long clip is large. |
| the working copy is not at a constant frame rate / cut.mp4 has N frames where... | Stop and report the line. Do not work around it. |
| a line starting `note:` about the GPU or a fallback | Not a failure. Timing ran on a slower path. |
