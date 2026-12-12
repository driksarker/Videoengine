# Hook structures - what hook fishing looks for

**Unfinished (U3 in [open-items](../open-items.md)):** the structures below are **samples** so the engine can run.
Replace them with your own sheet. Keep the shape: the engine reads every `## id · Name` heading, and `hooks.json`
names a structure by its `id`.

Stage [04_hooks](../../stages/04_hooks/CONTEXT.md) reads this file whole, then the long video's sentences, and
lists every opening that matches one of these. An opening that matches none but would still stop a scroll is
listed as `model-pick`, so the agent's own judgement is never hidden behind a structure.

Each structure has:

- **pattern**: the shape of the words, with X and Y for the parts that change;
- **examples**: real lines that fit it (yours, ideally from shorts that did well);
- **payoff**: what has to come within the short for the hook to be honest;
- **not when**: what disqualifies a match.

## contrarian · Contrarian truth
- pattern: "Most people think X. Actually Y." / "Everyone tells you X. That's wrong."
- examples:
  - "Most people think you need more time. You need fewer meetings."
  - "Everyone says post every day. That's how you burn out."
- payoff: Y is explained or shown before the short ends.
- not when: X is a straw man nobody believes; Y is never backed up.

## mistake · The costly mistake
- pattern: "The biggest mistake I see is X." / "Stop doing X."
- examples:
  - "The biggest mistake I see founders make is hiring too early."
- payoff: why it costs, and what to do instead.
- not when: the mistake is only named, never explained.

## result · Result first
- pattern: a number or outcome, then how. "We went from X to Y in Z."
- examples:
  - "We went from zero to ten thousand customers in eight months."
- payoff: the how, at least its first step.
- not when: the number is never explained.

## question · Direct question
- pattern: a question the viewer has asked themselves. "Why does X happen?" / "Ever wondered X?"
- examples:
  - "Why do your best employees always leave in year two?"
- payoff: the answer, within the short.
- not when: the answer comes after the short would end.

## story · Story cold open
- pattern: drops into a moment. "I was standing in X when Y."
- examples:
  - "I was sitting in my car outside the bank when I realised we had nine days of cash left."
- payoff: what happened, and the lesson, within the short.
- not when: the story needs more set-up than the short allows.
