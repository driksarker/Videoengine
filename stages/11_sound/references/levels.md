# Levels - how loud everything is, and how it is checked

The voice carries these videos. Effects and music sit under it. The agent cannot hear, so every level is a
number that a command measures, and the person's ears make the final call.

## Targets

| What | Target | Where it comes from |
|---|---|---|
| Master, integrated loudness | -14 LUFS | Earshot: `docs/launch-video-sound.md` section 2; `skills/real-sound/references/sound-design.md` section 4 |
| Master, true peak | at most -1 dBTP | the same two files. The limiter is set 1.3 dB lower, as Earshot's master does, because the AAC encode adds overshoot |
| Voice alone | -15 LUFS | working default |
| Music alone, before ducking | -29 LUFS (14 under the voice) | working default |
| Music while the voice speaks | pulled down about 6 dB more | working default. Earshot suggests 3 to 6 dB under a voice-over (`docs/launch-video-sound.md` section 9) |
| One effect | its peak, in dBFS: the cue's `gain_db` | per kind: the table in [effects.md](effects.md) |
| Loudest effect allowed | -8 dBFS peak | working default; `audit --check` fails above it |
| Effect timing | within one frame of its cue (34 ms) | measured by `vp sound mix` |

"Working default" means a sensible starting point chosen for voice-led short videos, not a measured norm.
The numbers Earshot measured are for music-led launch films; only the master targets are taken from them.

## What `gain_db` means

The peak of the effect in the mix, in dBFS, before the master gain. `-16` means the take's loudest sample sits
16 dB under full scale. Earshot renders every take at -1 dBFS; the mix turns it down to the cue's number. The
master then lifts everything together by a small measured amount (about 2 dB in the self-test).

## How the mix sets levels (`vp sound mix`)

1. Measures the clip's voice with ffmpeg `ebur128` and moves it to the voice target with one fixed gain.
2. Places each take so its measured point is on the cue's frame, at the cue's peak level.
3. Measures the picked track over the part used, moves it to the music target, fades the end, and lowers it
   further whenever the voice is speaking (a sidechain compressor keyed by the voice).
4. Sums voice, effects and music. Measures the sum. Applies one gain to reach the master target, then a limiter.
5. Measures again and writes `mix.md`: loudness, true peak, each stem's loudness, and where each effect landed.

Apart from the ducking and the limiter, every gain is one fixed number, written in `mix.json`.

## Changing a level

- One effect: its `gain_db` (`vp sound set`).
- Everything of one kind for a style: the preset. Add any of these keys to the frontmatter of
  `presets/<preset>/sound.md`; `mix.md` and `qa.md` say when a preset set them.

| Key | Default | Meaning |
|---|---|---|
| `master_lufs` | -14 | integrated loudness of the master |
| `true_peak_max` | -1 | true-peak ceiling, dBTP |
| `voice_lufs` | -15 | the voice alone |
| `music_lufs` | -29 | the music alone, before ducking |
| `duck_threshold_db` | -24 | voice level above which the music is lowered; lower it for more ducking |
| `duck_ratio` | 3 | how hard the music is lowered |
| `duck_attack_ms`, `duck_release_ms` | 15, 350 | how fast it dips and comes back |
| `music_fade_out_s` | 0.8 | fade at the end of the video |
| `sfx_max_db` | -8 | the loudest effect the audit accepts |

The person says "music louder": raise `music_lufs` by 3 and mix again. "Effects too loud": lower the rows.

## What `qa.md` checks (`vp sound master`)

One video and one audio stream; the format's size and frame rate; length within the format's `max_seconds`;
picture and sound the same length; AAC at 48 kHz; integrated loudness within 1 LU of the target; true peak
under the ceiling, measured on the encoded file; every effect within a frame of its cue; the voice at least
6 LU louder than the effects stem and the music stem; every mixed file in `provenance.json`.

Measured in the self-test (15 s, 8 effects, one licensed piano track): master -14.2 LUFS, -2.2 dBTP; voice
-15.0, effects -30.4, music -31.8 LUFS; music 6.8 dB lower under speech; worst effect 2.0 ms off its frame.

## Earshot's listening tools

`earshot measure`, `timeline` and `critique` would add a second opinion to `qa.md`. They need Earshot's
`listen` and `measure` extras, which are not installed on this PC ([sound.md](../../../_shared/sound.md), The
Earshot install). Until they are, `qa.md` says so, loudness comes from ffmpeg alone, and nothing has
"listened" to the mix: the person's ears are the only judge of how it sounds.
