# Video Production Workspace

An agency workspace where one coding agent edits 9:16 short-form videos for clients: raw clips come in, a
finished 1080x1920 master goes out. The folder structure is the workflow (ICM): this file only routes; each
stage's `CONTEXT.md` says what to read, what to do, what to write and how it is checked.

## Start of every session

Before anything else, open [01_intake](stages/01_intake/CONTEXT.md) and ask: **"What is the name of the client?"**
Skip this only when the person's message is about maintaining the workspace itself (its tools, contracts, templates).

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the edit pipeline, 01 to 10, one contract per stage |
| `preset-making/` | the preset pipeline: references and a Figma board in, a preset out |
| `presets/` | finished presets, one folder each; `_index.md` is the menu |
| `clients/` | one folder per client; inside, raw clips and one dated folder per project |
| `_shared/` | factory, the same every run: hard rules, formats, the edit timeline, Remotion and sound rules |
| `_templates/` | blank starters: a new client, project or preset is a copy |
| `_tools/` | `python _tools/vp.py help` lists every command a contract names |
| `_runtime/` | the shared Remotion engine and the planning page |
| [flowchart.md](flowchart.md) | the whole workflow as one picture, for people |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| a session starts, or a new video is wanted | [01_intake](stages/01_intake/CONTEXT.md) | its check |
| a stage's check just passed | the next numbered stage in [CONTEXT.md](CONTEXT.md) | that stage's check |
| the person picks "Create a custom preset" in 04_preset | [preset-making](preset-making/CONTEXT.md) | each of its checks |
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
