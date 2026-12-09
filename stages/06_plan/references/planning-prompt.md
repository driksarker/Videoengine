# The planning prompt - what the person asked the planning document to be

Used by [06_plan](../CONTEXT.md). The stage runs once the clip is prepped and approved
(`05_prep/words.json`, no listen notes open) and the project has a preset.

## The prompt

The person's prompt, as given:

> The transcript you just created use that to create a planning document for me on the right side I want to see each line of script and on the left side I want empty boxes or I can plan out what each scene needs to look like on the left we will also have recommended designs pulled from reference folder containing all the videos that we had uploaded earlier for that particular style so that I can plan out and decide what needs to be built for each scene I also want you to give me a feature inside the document where I can paste in images because I'm going to be pasting in some references for you inside the document if needed

## The fuller version

Run it as this fuller version. It keeps everything in the prompt and adds what makes the plan easier to
decide on and easier for the build to follow. Only the paths have been changed to this workspace's, and
"style" to "preset".

> Use the transcript you just made (`05_prep/words.json`) and this preset's pack (`presets/<preset>/`) to make my planning document.
>
> 1. **Beats.** Split the script into beats, one per visual change, paced the way this preset's references are (its breakdowns). Keep every line of the script with its start time; a beat holds one or more lines.
> 2. **Right side of each beat:** the script lines, a player for that beat of the clip, and **"Seen in the references"**: one or two sentences naming the references (Pxx) that did something at a similar line, and what they did. Add the camera framing if it matters.
> 3. **Left side of each beat:** an empty box for my plan, a place to paste or drop reference images, and **three design options (A, B, C) pulled from the inspiration guide**. Each option shows its still (or its clip), its name, its section and kind (A-roll + captions / overlay on A-roll / cut-away scene), a one-line design written for *this* line citing rulebook numbers, and its entry id. Mark your own pick. Make the three real alternatives, not three versions of one idea: where the preset allows it, one stays on the speaker and one cuts away.
> 4. **The beat timeline** at the top: every beat coloured by the kind you'd suggest, following the preset's editing logic in SKILL.md.
> 5. **The look** above the beats: three or four palettes in the lookbook's roles, chosen to sit with this clip's own colours (read them from its frames), each with a one-line reason; and the lookbook's font pairings with a sample of this clip's words. I pick one of each.
> 6. A box for notes on the whole edit, which takes pasted images too.
>
> Don't fill in my boxes. Only I plan the edit. When I say it's planned, read my plan and every image I pasted before building anything.

## Where each part comes from

| Part of the prompt | Read | It becomes |
|---|---|---|
| the beats and their pacing | `05_prep/transcript.md`, the preset's `SKILL.md`, a breakdown where a line needs one | `beats[].w0`, `w1`, `kind` in [plan.json](plan-json.md) |
| "Seen in the references" | the preset's breakdowns | `beats[].seen`, `beats[].camera` |
| three options and your pick | the Inspiration Guide's `_index.md`, then the `notes.md` and `still.png` of the entries you weigh; rule numbers from `rulebook.md` | `beats[].options`, `beats[].pick` |
| the palettes | the lookbook's roles, and frames of `05_prep/clip.mp4` | `look.palettes` |
| the font pairings | the lookbook | `look.fonts` |
| the empty boxes, pasted images, notes | nothing: they are the person's | written by [the page](page.md), never by the agent |

Load the preset in the layers its own `CONTEXT.md` gives. Never read the whole pack.
