# presets - finished editing styles, one folder each

A shelf of records. Each preset is a pack: a copy of `_templates/preset/`, filled by the
[preset pipeline](../preset-making/CONTEXT.md) from 10 to 20 reference videos and a person's Figma board.
`_index.md` is the preset menu. It is generated from each pack's record by `_tools/index.py` and never edited
by hand.

## The record

Each pack's `CONTEXT.md` frontmatter:

| Key | Holds |
|---|---|
| `type` | `preset` |
| `title` | the name as the person typed it |
| `status` | `draft` while it is being made; `ready` once `vp preset register` passed |
| `references` | how many reference videos it was made from (set at registration) |
| `created` | the day it was started |
| `description` | one line on the look; the menu shows it |

Only `ready` presets are offered when a video's preset is chosen
([04_preset](../stages/04_preset/CONTEXT.md)). A ready preset whose check later fails goes back to `draft`.

## The pack

```
presets/<preset>/
  CONTEXT.md   SKILL.md   rulebook.md   sound.md   check.md
  Breakdowns/Pxx.md                                  one per reference
  Inspiration Guide/_index.md                        generated
  Inspiration Guide/NN <Section>/Pxx-Ayy <name>/     still.png, strip.jpg, notes.md
  Lookbook/lookbook.md, fonts/, textures/
```

The exact shape of every file:
[pack-shape.md](../preset-making/stages/05_preset/references/pack-shape.md).

## Loading a preset

A pack is big: hundreds of entries, each with two images. Never load one whole. Open the pack's own
`CONTEXT.md` first; it lists the layers and when each is needed. In short: `SKILL.md` always, `rulebook.md`
when planning or building, `Inspiration Guide/_index.md` to choose entries and then only the chosen entries,
`Lookbook/lookbook.md` for colours and fonts, one `Breakdowns/Pxx.md` at a time, `sound.md` at the sound stage.

## Commands

- `python _tools/vp.py preset list`: the ready presets, one line each.
- `python _tools/vp.py preset set "<client>" "<project>" <preset>`: record a project's preset.
- `python _tools/vp.py preset check <preset>`: lint a pack; writes its `check.md`.
- `python _tools/vp.py preset status <preset>`: where a preset in the making stands.
