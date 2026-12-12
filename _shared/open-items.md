# Open items - the parts of the workflow that are not planned yet

These are marked **UNFINISHED** in [flowchart.md](../flowchart.md) (orange, dashed). When a session reaches one,
the agent says so in plain words, reads the person the suggestion below, and stops there instead of guessing.
When one is planned, build it, remove it here and in the flowchart, and take its mark out of the contracts.

| Id | What | Where the route stops |
|---|---|---|
| U1 | 16:9 presets, and making a custom 16:9 preset | 06_preset, on the `horizontal` route; `vp preset new --format 16x9` |
| U3 | The person's real hook-structure sheet | 04_hooks (runs on sample structures until then) |
| U5 | Learning from which shorts performed | not built; deferred to a later phase by the person |

## U1 · 16:9 presets

**Today:** a 16:9 video can be routed, its silences cut, and the raw clip reviewed (stages 03 and 05). The preset
menu for 16:9 is empty and `vp preset new --format 16x9` stops.

**Suggestions:**
- Most of the preset pipeline already works for 16:9: references are downloaded, split into frames and their
  sound studied the same way. Start by collecting 10 long-form references you like.
- What needs designing is the **section list** for 16:9 (cut-aways to B-roll, lower thirds, chapter cards,
  punch-in zooms on the speaker, screen recordings, side-by-side) and a **Visual DNA brief** for it: the 25 example
  images in stage 02 are all vertical.
- The **planning page** shows one row per beat; a 10-minute video has hundreds. Group beats by chapter, and plan
  repeating patterns once (e.g. "every chapter opens with a card").
- Decide the **safe areas** (`_shared/formats/16x9.md` has working values) and whether long-form gets music
  throughout or only in the intro and transitions.

## U3 · The hook-structure sheet

**Decided (2026-12-12):** two levels. The shared sheet always applies; a client may also have its own
sheet (`clients/<Client>/hooks.md`, same `## id · Name` headings) whose types are added on top. The person
will paste 20-40 hooks that performed (by hand; scraping is optional); the agent groups them into types
and the person approves the sheet.

**Today:** `_shared/hooks/structures.md` holds five sample structures so the engine runs.

**Suggestions:** replace them with your own. For each: a pattern, 2 or 3 real lines from shorts that did well, the
payoff that must follow, and what disqualifies a match. Add structures that are specific to the client's niche.
Keep the `## id · Name` headings: the engine reads them.

## U5 · Learning from results

**Deferred (2026-12-12):** the person wants analytics tracking in a later phase. Do not start it until
they bring it up. Agreed shape for then: about 7 days after posting, record views, average watch % and
3-second hold (the hook signal; private, so it comes from the platform's analytics export or typed in, not
from scraping); totals per structure and per client; trusted only after about 5 shorts per structure.

**Suggestions:** after a short is posted, record its views or retention in its project record (`result:`). A
command totals results per structure and adds a win count to `structures.md`, so the best structures for this
client rank first in the next fishing.
