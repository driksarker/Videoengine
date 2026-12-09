# Downloads and frames - the detail behind stage 01

Read the part that matches the problem in hand.

## When a link fails

`vp refs add` never stops for one bad link. The failed reference keeps its number, the table shows the reason
yt-dlp gave, and the rest carry on. Common reasons: the video is private or deleted, the site wants a login
(Instagram and TikTok often do), it is age-restricted, or it is blocked in this country.

What to do, in this order:

1. Run the same command again with the same link. A link that failed before is tried again in its own slot;
   one that worked is skipped.
2. Ask the person to save the video themselves and drop it as `preset-making/runs/<preset>/inbox/P07.mp4`
   (the number of the failed reference; `.mov`, `.mkv` and `.webm` work too). Then run
   `python _tools/vp.py refs add <preset> --inbox`. The dropped file is moved into the reference's folder, never
   deleted. It arrives without a title: `python _tools/vp.py refs title <preset> P07 "<title>"`.
3. Cookies, only if the person says yes: `--cookies-from-browser chrome` (or `edge`, `firefox`) lets yt-dlp
   use the logins of that browser on this PC. Say exactly that before asking. Never add the flag unasked.

A reference the person decides to leave out: `python _tools/vp.py refs drop <preset> P07 --why "<reason>"`. Its
number stays taken, so no other reference is renumbered.

## What the numbers mean

`P01`, `P02`... follow the order the person gave. They never change. Breakdowns, guide entries and palettes
are all named by them, so a renumbering would break the pack.

## What is in a reference's folder

| File | What it is |
|---|---|
| `video.mp4` | the reference, at most 1080 px on the short side |
| `source.json` | where it came from, its size, frame rate, length and frame count |
| `words.json`, `transcript.md` | every spoken word with its start and end time |
| `scenes.json` | every scene and state with its times and frame numbers |
| `sheets/scenes_NN.jpg` | labelled contact sheets of every scene and state, for the agent |
| `sheets/words_NN.jpg` | the frame at each word's start with the word, time, frame and scene under it, for the agent |

A reference's `transcript.md` may end with a "Listen" list of words the transcription was unsure of. For a
reference that list is only a warning: check those words against the frame when writing the breakdown. It
does not block anything.

`variable` beside a reference's frame rate in the table means its frames are not evenly spaced. Frame numbers
are then approximate; say so in that reference's breakdown.

## What `frames dump` calls a scene

- A new scene starts at every camera cut.
- A new scene also starts inside a shot when something designed leaves the screen: a caption page is
  replaced, an overlay goes away.
- While things are only added (a caption building word by word, a checklist ticking), it is the same scene.
  Each settled picture on the way is a state.

The last state of a scene is its hero: the finished design. Heroes go to `frames/Pxx/`, which holds images
and nothing else, so the person can select all and drag them into Figma. Earlier states go to
`frames-more/Pxx/`. An earlier state that is the same picture as the next one, a frame or two before it, is
not saved.

File names sort by time and keep their source when dropped into Figma: `P03_S012a_00m14.3s.jpg` is reference
P03, scene 12, hero (`a`; `b`, `c` are earlier states), at 14.3 seconds. Frames are JPEG at the video's own
size (at most 1080 px on the short side), with nothing drawn on them.

## How scenes are found, and its limits

Cuts come from ffmpeg's scene score. Inside a shot the tool tracks hard edges that stand perfectly still
(text, shapes, interface elements): a talking person never holds still, a caption does. A new state is a
change in that set of edges that then holds for about half a second.

Known limits, to tell the person when the frames look thin:

- A soft dissolve between two pieces of footage with no text or graphics on either is not seen as a cut.
- A caption that stays for less than about half a second gets no frame of its own.
- Small, low-contrast text can change without being noticed.
- A name card or logo that is still animating when the caption page changes is caught part-way.
- A caption that is replaced before its own highlight or wipe finishes is caught with the wipe part-way.

The fix for a missed moment is one command: `python _tools/vp.py frames grab <preset> Pxx <seconds>` writes
that frame to `references/Pxx/grabs/`, and the person can drag it into Figma like the others. To make a
reference's frames again: `python _tools/vp.py frames dump <preset> Pxx --redo`.
