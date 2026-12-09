# Hard rules - what never changes from run to run

Every stage follows these. A stage contract may add to them; it never loosens them.

## 1. Remotion is the only renderer

Every picture the workspace produces (caption sheet, storyboard stills, scene previews, drafts, the master)
is rendered by the Remotion engine in `_runtime/remotion/` through `python _tools/vp.py`. No other renderer,
no canvas player, no screen recording. ffmpeg is used only to cut, crop, mux and measure existing footage.
Details: [remotion.md](remotion.md).

## 2. Earshot is the only source of sound

The agent never writes code that generates a sound. A sound in a mix has exactly one of three origins:

1. the voice in the client's own clip;
2. a sound effect rendered by Earshot (through `vp sound`, which runs `earshot sfx render` and `earshot make`);
3. music found through Earshot's real-sound procedure: a licensed recording, with its licence and credit kept.

Allowed on those sounds: trim, gain, fade, EQ, compression, limiting, resampling, mixing.
Never: oscillators, noise generators, ffmpeg `lavfi` audio sources, text-to-speech, AI music, hand-written
synthesis of any kind, or Earshot's `forge` / `fit` (they write new synthesis). Every sound file has a
provenance entry; the mix refuses a file without one. Details: [sound.md](sound.md).

## 3. Only the person plans the edit

The agent offers options and the person decides what goes on screen. The agent never fills a plan box, never
picks the palette or fonts for the person, never chooses the music.

## 4. Checks are gates

Nothing moves on until the stage's check passes. A person's approval is written to `check.md` only after
they have given it. A listen note in a transcript is always the person's call.

## 5. Originals are never changed

Raw clips are copied in and never edited. Every cut, crop and render is a new file in the project folder.

## 6. Describe only what was looked at

A breakdown, a rule or a note describes frames the agent opened. Anything unread is marked as unread.
Numbers (px, hex, frames, ms) are measured, never guessed.

## 7. Assets carry their source

Every image, clip, icon, font and music track that goes into a video is listed with where it came from and
its licence. Nothing with an unknown licence ships. What only the client can supply is listed as "needs
from you" and shown as a labelled placeholder until it arrives.

## 8. Client material stays on this PC

Client footage and plans are not uploaded to outside services (cloud transcription, hosted video analysers,
hosted pages) unless the person says so for that item. Deliverables are local files.
