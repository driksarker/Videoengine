# Effects - how to fill the sound audit

The audit is one table: every moment something happens on screen, the sound effect for it, and its level.
The video this stage is modelled on had 85 rows for 60 seconds. The person approves the table before anything
is rendered.

## What gets a row

Walk the video beat by beat (`edit.json`: each beat's `plan`, its scene, its cues). Give a row to:

- anything that appears, pops, lands, snaps, locks or settles: a card, a chip, an icon, a caption word in the special font;
- a camera move the eye feels: a whip, a punch-in, a slide to an overlay;
- the one or two moments the video turns on: the reveal, the keyword that slams in;
- the end card or logo.

Give no row to: cursor moves, scrolling, slow drifts, text that just fades, and most plain cuts. Sound that
follows everything stops meaning anything. Once one kind of action has a sound, every instance of it has one.

A moment with no cue: add it to `cues` in `edit.json` with the next free id, its `beat`, the `word` it hangs on,
an `offset` in seconds and the `event` in a few words ([edit-json.md](../../../_shared/edit-json.md)).

## Choosing the sound

1. Start from the preset's `sound.md`. If it says `status: unfilled`, tell the person the style gives no
   guidance and use the table below.
2. Search, never guess an id: `python _tools/vp.py sound find "soft round pluck"`. A plain id comes from
   Earshot's film bank. An id shown as `make:<id>` comes from its wider catalogue.
   `python _tools/vp.py sound kit launch` shows the palette Earshot itself suggests (also `calm`, `crisp`, `minimal`).
3. Set it: `python _tools/vp.py sound set "<client>" "<project>" Q07 ui_pop/soft -16`.

| On screen | Kind of sound | Earshot ids to start from | Lands on the frame | dB |
|---|---|---|---|---|
| a card, chip, icon or row pops in | soft pop | `ui_pop/soft`, `ui_pop/step`, `pro_pop_in/round`, `fit/pop/mouth_plop` | first sound | -16 |
| a name card or a word settles | soft pluck, mallet note | `mallet/pluck`, `mallet/glock`, `pluck/kalimba_soft` | first sound | -16 |
| a tap, press or click | click | `fit/click/floss_lid`, `tap/finger`, `pro_click/tink` | first sound | -18 |
| a toggle, lock-in or snap zoom | snap | `fit/snap/switch_flip`, `shutter/dslr` | first sound | -16 |
| a counter ticking, rows passing | tick | `fit/tick/domino`, `pro_hover_tick/soft` | first sound | -20 |
| a whip, a zoom, a slide between scenes | whoosh | `whoosh_fast/crisp`, `swish/bright`, `whoosh_big/thump` | loudest moment | -18 |
| a keyword slams in, a hard punch-in | hit | `cut_hit/punch`, `cut_hit/kick`, `knock/wood` | first sound | -12 |
| a build into the reveal | riser, reverse swell | `riser/dark`, `reverse_swell/dark` | loudest moment | -20 |
| the end card or logo | one soft note | `notify/mid_tine`, `mallet/celesta`, `pluck/kalimba` | first sound | -14 |
| typing on screen | keys | `typing_key/clicky`, `fit/key/medium` | first sound | -22 |

The ids were checked against Earshot's bank on 2026-12-09. The dB column is a working default
([levels.md](levels.md)); the pairing of event and kind follows Earshot's own film grammar (its
`skills/real-sound/references/sound-design.md`, section 2, and the launch kit in `docs/SFX.md`).

## Rules that keep it from sounding cheap

- **One family.** Pick one pop, one click, one whoosh for the whole video and reuse them. `vp sound sfx`
  gives each repeat its own take, so repeats are not identical.
- **Few big gestures.** About two whooshes a video, at most one riser or swell, one hit for the turn.
- **Never a hit on a key word.** Move the cue a few frames with `offset`, or pick a softer sound.
- **A whoosh fits its move.** Give it the move's length and where the move is fastest:
  `... sound set "<client>" "<project>" Q03 whoosh_fast/crisp -18 --dur 0.6 --apex 0.25`. Only the whoosh
  family takes `--apex`. `--pitch C5` tunes a note or a pop; `find` shows which sounds take which knob.
- **A run climbs.** Three chips in a row: the same pop, pitched up a step each time (`--pitch`).
- **The level column is the peak** of the effect in dBFS. Nothing above -8: the voice stays on top.

## After the person approves

`python _tools/vp.py sound sfx "<client>" "<project>" --all` renders every take with Earshot and lists its
measured onset, peak and end. One row sounds wrong to the person: change it with `sound set`, or keep the sound
and roll a new take: `... sound sfx "<client>" "<project>" --cue Q07 --seed 5`. Earshot's audit warning on a
take (a click, a cut tail) is printed beside it: choose another sound when there is one.
