# plan.json - what the agent offers in the planning document

Used by [07_plan](../CONTEXT.md). The agent writes `clients/<Client>/<YYYY-MM-DD_project>/07_plan/plan.json`.
`python _tools/vp.py plan build "<client>" "<project>"` checks it and turns it into the page. It holds only
what the agent offers. The person's plan is never in it.

## Shape

```json
{
  "title": "Four career patterns",
  "source": "what the clip is cut from, in a few words",
  "preset": "<preset name, as in the project's record>",
  "look": {
    "palettes": [
      {"name": "Gold on dark", "why": "Picks up the lamp behind the speaker.",
       "swatches": [{"role": "special", "hex": "#F2E186"}, {"role": "shapes", "hex": "#8E4A2B"},
                    {"role": "text", "hex": "#F6EBE2"}, {"role": "ground", "hex": "#15110E"}]}
    ],
    "fonts": [
      {"name": "Sans with a serif accent",
       "regular": {"family": "Urbanist", "weight": 400, "file": "presets/<preset>/Lookbook/fonts/Urbanist-Regular.ttf"},
       "special": {"family": "Instrument Serif", "weight": 400, "style": "italic"},
       "sample": "four *career* patterns"}
    ]
  },
  "beats": [
    {"id": "B01", "w0": 0, "w1": 7, "kind": "aroll",
     "lines": [{"text": "There's four career patterns, psychologically"}],
     "options": [
       {"id": "A", "name": "Opening zoom-out with a justified number", "section": "On-Screen Text",
        "kind": "aroll", "design": "Justified block, 'four' in the special colour (rule 13).",
        "entry": "P14-A01", "still": "presets/<preset>/Inspiration Guide/01 On-Screen Text/P14-A01 Opening zoom-out/still.png"},
       {"id": "B", "...": "..."},
       {"id": "C", "...": "..."}
     ],
     "pick": "A",
     "seen": "P04 and P08 open on the speaker with the number set large (0-2 s).",
     "camera": "Medium shot",
     "sound_options": [
       {"id": "S1", "name": "Soft whoosh into the number", "earshot": "whoosh/soft_air",
        "why": "The references land a whoosh on the cut to a number card (Sound Guide 01).",
        "preview": "clients/<Client>/<project>/07_plan/sound-previews/whoosh-soft_air.wav",
        "reference": {"excerpt": "presets/<preset>/Sound Guide/01 Whoosh on a cut-away/excerpt.wav",
                      "what": "P04 at 12.3 s: whoosh as the card slides in"}},
       {"id": "S2", "...": "..."}
     ]}
  ],
  "music": {"feel": "warm lo-fi, 85-95 BPM, drops out under the hook", "seen": "P02, P04, P09"}
}
```

## Fields

| Field | Meaning | Build checks |
|---|---|---|
| `title` | the edit's title on the page | present |
| `source` | where the clip comes from | optional |
| `preset` | the preset the options come from | matches the project's record, when the record has one |
| `look.palettes` | the palettes offered: one is chosen for the whole clip | three or four; each has its own `name`, a one-line `why`, and four swatches, one per role |
| `swatches[].role` | `special` (the accent), `shapes`, `text`, `ground` (the background) | each role once; `hex` like `#F2E186` |
| `look.fonts` | the lookbook's font pairings | at least one; each has its own `name`, a `regular` and a `special` with a `family`, and a `sample` |
| `fonts[].sample` | a few of this clip's own words. Words between `*stars*` are shown in the special font. | present |
| `fonts[].regular.file` | a font file, when the preset ships one. Without it the page uses the family if the PC has it, and says so when it has to use a stand-in. | exists, when given |
| `beats[].id` | `B01`, `B02`... | each its own |
| `beats[].w0`, `w1` | first and last word number of the beat, counted from 0 in `05_prep/words.json` | beats cover every word, in order, with no gaps |
| `beats[].t0`, `t1` | leave out: build fills them from the words | when written, within 0.35 s of the words |
| `beats[].kind` | the kind you suggest: `aroll` (speaker and captions), `overlay` (design over the speaker), `cutaway` (speaker not shown) | one of the three |
| `beats[].lines` | the beat's script, broken into lines where you want them. Leave out for one line per sentence. | the lines, joined, are exactly the beat's words |
| `beats[].options` | three design options from the Inspiration Guide | exactly three, ids `A`, `B`, `C`, three different entries |
| `options[].name`, `section`, `entry` | the entry's name, its section of the guide, its id (`P03-A06`) | present |
| `options[].kind` | the option's kind | one of the three |
| `options[].design` | one line written for *this* line of script, citing rulebook numbers | present |
| `options[].still` | the entry's `still.png`. A path from the workspace root, or an absolute path. | an image that exists |
| `options[].clip` | the entry's `clip.mp4`, when it has one. The page plays it on hover. | exists, when given |
| `beats[].pick` | the option you would choose. The page marks it "Agent's pick". | `A`, `B` or `C` |
| `beats[].seen` | one or two sentences: which references (Pxx) did what at a similar line | optional |
| `beats[].camera` | the framing, when it matters | optional |

| `beats[].sound_options` | optional: up to three sounds for this beat, ids `S1`, `S2`, `S3` | one to three, in order |
| `sound_options[].name`, `earshot`, `why` | a short name, the Earshot id (as `vp sound find` gives it), one line on why, citing the Sound Guide | present |
| `sound_options[].preview` | the take `vp sound preview` rendered for this id | a sound file that exists |
| `sound_options[].reference` | optional: `excerpt` (a Sound Guide `excerpt.wav`) and `what` (where it is from, what happens on screen). Listen-only | the excerpt exists |
| `music` | optional: `feel` (one line from the preset's `sound.md`) and `seen` (which references) | `feel` present |

Build refuses a `plan`, `images`, `used`, `sound` or `sound_used` key on a beat, and `answers` or `notes` at the
top: those are the person's.

## Writing it well

- **Beats.** One per visual change, paced the way the preset's breakdowns are. A beat can hold several lines.
- **Options.** Three real alternatives, not three versions of one idea. Where the preset allows it, one
  stays on the speaker and one cuts away. Write `design` for this line, not the entry's general description.
- **Pick.** Follow the preset's editing logic in its `SKILL.md`. It is a suggestion; the person decides.
- **Palettes.** Use the lookbook's roles. Choose colours that sit with the clip's own (read them from the
  frames you pulled), and say why in one line each.
- **Fonts.** Only pairings the lookbook gives. The sample is this clip's words.
- **Sounds.** Offer sound only where the references put one at a similar moment: a quiet beat is a real
  choice. Each option is a real Earshot sound beside the reference moment it imitates, so the person hears both.
- **Describe only what you opened** (rule 6): an option's `design` and a beat's `seen` come from entries and
  breakdowns you read, not from their names.

## What build makes

`page.json` (plan.json plus each beat's times, lines and preview), `beats/beat-NN.mp4` (a small preview of
each beat, cut from `05_prep/clip.mp4`), `stills/` (a copy of each option's still), `fonts/` (font files, when
given), and a first `plan.md`. Building again keeps everything the person has already written.
