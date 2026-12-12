# The planning page - how it works and what it saves

Used by [07_plan](../CONTEXT.md). The page is `_runtime/plan/plan.html`, served from this PC only. It loads
nothing from the internet.

## Opening and closing it

| Command | Does |
|---|---|
| `python _tools/vp.py plan open "<client>" "<project>"` | Starts the page in the background on `127.0.0.1`, prints its address, opens it in the browser, and returns at once. `--no-browser` only prints the address. A project keeps the same address from one open to the next, unless another program has taken its port. |
| `python _tools/vp.py plan stop "<client>" "<project>"` | Ends it. Run it once the plan is recorded. |
| `python _tools/vp.py plan check "<client>" "<project>"` | Prints which beats are empty and whether a palette and fonts are picked. Exit 1 while anything is missing. It records nothing. |

The page stays up between sessions until it is stopped or the PC restarts. `07_plan/server.json` holds its
address while it runs. If the page shows "Not saved", the server has stopped: run `plan open` again. The
person keeps their tab open; it saves by itself within a few seconds of the page coming back. If `plan open`
prints a different address, give them the new one: what they typed since the last save is still in the old tab
to copy across.

## Tell the person

Give them the address, then these lines:

1. At the top, **The look**: click one colour palette and one font family for the whole clip.
2. Then **The cut**, beat by beat. On the right is the script with a small player. On the left, under
   "What goes on screen?", type what you want in that beat.
3. Under each box are three design options from the preset. **Use this** puts an option into your box so
   you can edit it. "Agent's pick" marks the one the agent would choose; the choice is yours.
4. To add a reference image, hold the pointer over a beat and press Ctrl+V, or drop a file on its dashed
   box, or click "choose files". The notes box at the top takes images for the whole edit.
5. Where a beat has sound options, under the design options: **What do you hear?** Play each Earshot sound and
   the reference moment beside it; **Use this** puts it in your sound box. Sound is optional: a beat you leave
   empty is decided at the sound stage. At the top, **Music** says what the references use; write the feel you want.
6. Everything saves as you type. **Copy plan** copies the whole plan as text. Say when it is planned.

## What the page shows

- A header: title, client, project, clip length, the preset; the save status; **Copy plan**; how much is done.
- **The beat timeline:** one block per beat, as wide as the beat is long, coloured by the suggested kind. A
  green dot marks a beat the person has planned. Clicking a block jumps to the beat.
- **The look:** the palettes, each with four swatches and their roles (special, shapes, text, ground) and
  a one-line reason; the font pairings, each with a sample of this clip's words.
- **Notes for the whole edit:** a box and an image drop.
- **The cut:** for each beat, left: the empty box, the image drop, options A, B and C (still, name, section
  and kind, the one-line design, the entry id). Right: the script lines with times, the beat's player, and
  "Seen in the references".

## What is saved, and by whom

Everything is in `clients/<Client>/<YYYY-MM-DD_project>/07_plan/`.

| File | Holds | Written by |
|---|---|---|
| `plan.json` | what the agent offers | the agent |
| `page.json`, `beats/`, `stills/`, `fonts/` | what the page shows | `vp plan build` |
| `answers.json` | the person's choices: per beat the plan, the option used, the images, the sound and the sound option used; the music feel | the page, as they type |
| `sounds/` | copies of the sound previews and reference excerpts the page plays | `vp plan build` |
| `images/` | pasted and dropped images: `beat-03-1.png` is the first image on beat 3, `general-1.png` the first for the whole edit | the page |
| `plan.md` | the whole plan as text, rewritten on every save | the page |
| `server.json`, `server.log` | the running page's address; its error log | `vp plan open` |

The agent reads `plan.md` and the images. It never writes them, and never edits `answers.json`.

### answers.json

```json
{
  "look": {"palette": "Gold on dark", "font": "Sans with a serif accent"},
  "notes": "the person's notes for the whole edit",
  "general_images": ["images/general-1.png"],
  "beats": {
    "B01": {"plan": "the person's plan, as typed", "used": "A", "images": ["images/beat-01-1.png"]}
  },
  "saved": "2026-12-09T20:01:43"
}
```

`look.palette` and `look.font` are the `name` of a palette and a pairing in `plan.json`, or `""` when not
picked. `beats` has one entry per beat id. `used` is the option the person started from with **Use this**
(`""` when they wrote from scratch). Image paths are relative to `07_plan/`.

### plan.md

```markdown
# <title>: edit plan

Client <client>, project <folder>, preset <preset>. 42.3 s, 12 beats, 12 planned by the person. ...

## The look

- Palette: **Gold on dark** (special `#F2E186`, shapes `#8E4A2B`, text `#F6EBE2`, ground `#15110E`)
- Fonts: **Sans with a serif accent** (regular Urbanist 400, special Instrument Serif 400 italic)

## Notes for the whole edit

<the person's notes, or (none)>

- image: `07_plan/images/general-1.png`

## The cut

### Beat 1 (B01), 0:00.0-0:03.2, words 0-7, suggested: A-roll + captions

> [0:00.0] There's four career patterns, psychologically

**Plan:**

<the person's plan, or (empty)>

**Started from:** option A, <name>, entry P14-A01, A-roll + captions

- image: `07_plan/images/beat-01-1.png`
```

One `###` section per beat, in order. Image paths are relative to the project folder. The "Started from"
line is there only when the person used an option.

## After the person says it is planned

1. `vp plan check` exits 0.
2. Record the check, stop the page.
3. Read `plan.md` from top to bottom and open every image in `07_plan/images/`. A person's plan can differ
   from every option; the plan is what gets built.
4. Ask about a beat that is unclear before the next stage starts. Do not guess.

A change of mind later: run `plan open` again. The page opens with everything they wrote.
