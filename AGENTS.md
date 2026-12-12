# Video Production Workspace

An agency workspace where one coding agent edits videos for clients: raw clips come in (9:16 or 16:9), and a
finished master goes out: a 9:16 short, a 16:9 video, or several 9:16 shorts fished from one long 16:9 video. The folder structure is the workflow (ICM): this file only routes; each
stage's `CONTEXT.md` says what to read, what to do, what to write and how it is checked.

## Start of every session

Before anything else, open [01_intake](stages/01_intake/CONTEXT.md) and ask: **"What is the name of the client?"**
Skip this only when the person's message is about maintaining the workspace itself (its tools, contracts, templates).

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the edit pipeline, 01 to 11, one contract per stage; stage 03 picks one of three routes |
| `preset-making/` | the preset pipeline: references and a Figma board in, a preset out |
| `presets/` | finished presets, one folder each; `_index.md` is the menu |
| `clients/` | one folder per client; inside, raw clips and one dated folder per project |
| `_shared/` | factory, the same every run: hard rules, formats, hook structures, the edit timeline, Remotion and sound rules, the open items |
| `_templates/` | blank starters: a new client, project or preset is a copy |
| `_tools/` | `python _tools/vp.py help` lists every command a contract names |
| `_runtime/` | the shared Remotion engine and the planning page |
| [flowchart.md](flowchart.md) | the whole workflow as one picture, for people |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| a session starts, or a new video is wanted | [01_intake](stages/01_intake/CONTEXT.md) | its check |
| a stage's check just passed | the stage `python _tools/vp.py status "<client>" "<project>"` names (routes skip stages: [CONTEXT.md](CONTEXT.md)) | that stage's check |
| the person picks "Create a custom 9:16 preset" in 06_preset | [preset-making](preset-making/CONTEXT.md) | each of its checks |
| a route reaches a part marked unfinished (U1 to U5) | [_shared/open-items.md](_shared/open-items.md): tell the person, read its suggestion | there |
| continuing a project | run `python _tools/vp.py status "<client>" "<project>"`, open the stage it names | that stage's check |
| asked where things stand | run `python _tools/vp.py status` | report what exists |
| asked to change this workspace's structure | [icm-architect](.claude/skills/icm-architect/SKILL.md) | its walk test |

## Rules that never bend

1. Nothing moves to the next stage until the last one's check passes. A person's approval is recorded only
   after they give it: `python _tools/vp.py check pass "<client>" "<project>" <stage>`.
2. Load only what the current stage's contract lists under Inputs. Never read the whole workspace, another
   client's folder, or a whole preset.
3. The hard rules are in [_shared/rules.md](_shared/rules.md): Remotion is the only renderer, Earshot is the
   only source of sound, and only the person plans the edit.
4. Ask one question at a time, as a question card when your tool has one, otherwise as a numbered list.
5. Run every command from this folder. Give paths to tools as arguments, in quotes.

<!-- trail:start -->
## Trail — repo context graph

This repo is indexed in `.trail/cache/`: small linked markdown nodes that explain each
system and carry exact file:line spans, kept in sync with the code through git.

For ANY task here — understanding how something works, finding where code lives,
or scoping a change — get context from the graph before grepping or opening
source files. Re-ask freely (it's cheap) and reuse literal identifiers you
already have (symbol, error string, file name) as the query. New to this repo?
Run `trail map` first — a token-budgeted orientation (dir clusters, hubs,
hotspots), no LLM, no key.

- Run `trail ask "<your question>" --source` → ranked nodes with the relevant
  code spans inlined (each hit's ≤8-line crux by default; `--full` for whole
  definitions when the crux isn't enough). Match the tool to the task shape:
  for understanding or editing, the top node IS the answer — cite its
  `covers:` file:line spans and edit straight from `--source`. For
  exhaustive tasks ("every occurrence / every caller of this pattern"), ranked
  results are top-N, not complete — run `trail grep "<literal>"` instead
  (exhaustive over indexed files, grouped by enclosing symbol), falling back
  to raw `grep -rn` only for unindexed files.
- `trail skeleton <file>` → every definition's signature + span, ~10× cheaper
  than reading the file; use it to skim an API surface.
- `trail callers <symbol>` gives precomputed, exact edges — who calls this.
  Add `--direction out` for what it calls, or `--depth N` to walk
  transitively for the full blast radius. For structural questions, skip
  ranking and use this directly.
- Or browse: `.trail/cache/INDEX.md` lists every node; follow the links.
- Monorepos and folders of multiple repos rank fairly across sub-projects —
  hits carry `[scope/]` labels naming which one they're from. Narrow with
  `trail ask "<task>" --in <scope>/` once you know where you're working.

If a returned span is truncated ("+N more lines"), open the file at that exact
range before finalizing. Only open source files when a node genuinely lacks a
needed detail, and then at the exact file:line the node points to — never
re-read whole files.

After big code changes, refresh the graph with `trail build` (deterministic,
no API key, $0).
<!-- trail:end -->
