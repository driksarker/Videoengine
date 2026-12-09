# Framing - where the speaker sits in the vertical frame

Used by [05_prep](../CONTEXT.md) at `vp prep frame`. In both layouts the speaker's nose is kept on the
vertical centre line of the frame. The crop follows the nose, smoothed over half a second. It holds still
when the speaker barely moves, and starts fresh at every join and every camera change.

## thirds - one speaker (talking head)

`python _tools/vp.py prep frame "<client>" "<project>" --layout thirds`

Split the frame into three horizontal bands. The speaker stays in the bottom two:

- the eyes sit on the upper third line (the nose about 36% of the way down);
- the face is in the middle band;
- the shoulders and body fill the bottom band;
- the nose stays on the vertical centre line.

The crop zooms in only as far as that needs, and never tighter than 60% of the full height.

![a talking head framed in thirds: eyes on the upper line, body in the bottom band](thirds-reference.png)

## centre - interview, or more than one person

`python _tools/vp.py prep frame "<client>" "<project>" --layout centre`

Full height, no zoom. The crop only moves side to side to keep the nose on the centre line. With two people
in a shot it follows whoever is talking (it watches the mouths) and changes sides at most once a second.

## Left out

Without `--layout` the tool chooses and prints why:

| The clip | Layout |
|---|---|
| already has the format's shape (a phone clip filmed upright) | `centre`: the whole picture is kept, only resized |
| one face, one camera angle in the shot list | `thirds` |
| a shot with two or more faces, or more than one camera angle | `centre` |

## What to look at before the person does

`vp prep frame` prints how far the nose sits from the centre line (average, and in 95% of frames) and in how
many frames a face was found. Then open three or four frames of `clip.mp4` and look:

- Is the nose on the centre line? A few tens of pixels off while the speaker moves is the smoothing at work.
- After a join or a camera change, is it the right person?
- Face found in under 60% of frames: the framing holds its last position where no face is found. Watch
  those parts closely.

A speaker standing at the very edge of a wide shot cannot be centred: the crop stops at the edge of the
picture. Say so to the person rather than hiding it.
