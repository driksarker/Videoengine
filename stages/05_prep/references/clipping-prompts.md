# Clipping prompts - a long clip down to one short clip

Used by [05_prep](../CONTEXT.md) when the raw clip is longer than the format's limit and the person wants
it cut for short-form. There are two prompts. Ask **"Talking head or interview?"** and follow the matching
one as written. Do not shorten it, add to it or reword it.

Where a prompt says 60 seconds or 9:16, use the project's format: `max_seconds`, `width` and `height` in
`_shared/formats/<format>.md`. The commands read those values themselves.

## Talking head

> Do a word-by-word, millisecond-level transcript of this clip. Then create a frame-by-frame breakdown of the video.
>
> Cut out all the silences and bring it down to 60 seconds. Then turn it into a vertical 9:16 video for Instagram, always keeping the speaker in the center of the screen: track the speaker's nose and keep it on the vertical center of the screen.
>
> Then deliver the full raw clip, ready to be edited

Frame it with `--layout thirds` ([framing](framing.md)).

## Interview

> Here's the full video. It has different camera angles. It's an interviewer asking questions with the guest answering them. I want you to use the podcast clipper skill, do a full word-by-word transcript and a frame-by-frame breakdown, analyze the transcript and compare it to what you know as a good clip, and extract a very high-quality clip out of it.
>
> Then, use the frame-by-frame breakdown to analyze where the camera angles are, and make sure the clip has multiple camera angles in it so that it's more entertaining to watch instead of just a plain simple angle
>
> The clip should start with one of the interviewer's questions and end with a conclusion from the guest

"The podcast clipper skill" is [interview-clips.md](interview-clips.md) in this folder. Frame it with
`--layout centre` ([framing](framing.md)).

## Which part of a prompt is which step

| The prompt says | Here it is |
|---|---|
| a word-by-word, millisecond-level transcript | `vp prep words`: `transcript.md`, and per-word times in `words.source.json` |
| a frame-by-frame breakdown | `vp prep words` finds the shots: `shots.jpg`, and the shot list in `source.md`. Reading them is the agent's work. Pull a frame from `05_prep/source.mp4` with ffmpeg wherever they do not settle a question. |
| cut out all the silences | `vp prep cut`: every silence longer than `--gap` (0.2 s) comes out |
| bring it down to 60 seconds / extract a clip | the agent chooses `--keep` ranges from `source.md`; `cut.md` says how far over the limit the result is. Cut again until it is within the limit. |
| vertical 9:16, the nose on the vertical centre | `vp prep frame` |
| deliver the full raw clip | `05_prep/clip.mp4`, which the person watches |

The choice of what to keep is shown to the person before the cut is made. They pick or adjust.
