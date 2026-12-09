# Interview clips - choosing one good clip from a long interview

Used by [05_prep](../CONTEXT.md) when the person answers "interview" (the second prompt in
[clipping-prompts.md](clipping-prompts.md) calls this "the podcast clipper skill"). It decides *what* to cut
out of a long interview or podcast where an interviewer asks and a guest answers, filmed from several camera
angles. How the clip looks afterwards is the preset's job, in later stages.

## What a good clip is

Starting rules, from the study of nine viral podcast clips in the tutorial this workflow follows:

1. **It opens on the interviewer's question.** The question is the hook. Choose the best one in the whole
   video: a question a stranger scrolling past would want answered.
2. **Then it moves to the guest's answer.** The answer either delivers the value concisely or tells a story.
3. **It ends on the guest's conclusion:** a line that lands and closes the thought, not one that trails off
   into the next topic.
4. **It moves between camera angles.** Every few cuts, a new angle, so it is not one plain angle all the way.
5. **It plays in order and makes sense.** Parts of the answer can come out (detours, repeats, false starts),
   and a transitional statement can bridge two kept parts. It still has to read as one line of thought.
6. **It fits the format's limit** once silences are out.

## How to clip

1. **Read.** `vp prep words` has written `05_prep/source.md`: every sentence with its source seconds, its
   pauses, the seconds of voice in it, and its camera angle (`[B]`, or `[AB]` when the angle changes inside
   the sentence), then the shot list. Read it in full.
2. **The frame-by-frame breakdown.** Look at `05_prep/shots.jpg` and work out what each angle letter is
   (wide two-shot, interviewer close-up, guest close-up) and who is speaking. The transcript does not say
   who talks: attribute the lines yourself, from the questions and from which face the angle shows. Pull a
   frame where it is unclear:
   `ffmpeg -y -ss <seconds> -i "<project folder>/05_prep/source.mp4" -frames:v 1 "<project folder>/05_prep/look.jpg"`.
   Write down what you could not settle.
3. **Mark every candidate.** List each good opening question with its time, the answer that follows, where
   the answer peaks, and where the guest concludes.
4. **Choose and assemble.** Rank the candidates by the rules above. Lay the best one out in order: question,
   answer (trimmed), conclusion. Add up the "s spoken" figures to estimate its length. Count the angles it
   crosses; if it sits on one angle, choose other trims or another candidate. Write it as source-second
   ranges.
5. **Show the person before cutting:** the question, the answer in a few lines, the conclusion, the ranges,
   the estimated length, the angles used, and the runners-up in one line each. They pick or adjust. Never
   cut a clip they have not agreed to.
6. **Cut:** `python _tools/vp.py prep cut "<client>" "<project>" --keep <ranges>`. Read `cut.md`. Over the
   limit: trim and cut again.
7. **Frame:** `python _tools/vp.py prep frame "<client>" "<project>" --layout centre`.

## Measured from references

Not yet. These are starting rules, not rules measured on this agency's own reference clips. To sharpen them,
the person supplies viral interview clips and each is studied for: what the hook is and how it was chosen;
how the answer plays out; what was cut and what was left; where transitional statements were added; how
often the angle changes; how much the interviewer speaks. Findings go here with numbers, and replace a
starting rule only when the person agrees.
