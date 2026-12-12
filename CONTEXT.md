# Video Production Workspace - the pipelines

Two pipelines over two shelves. The edit pipeline runs once per project; the preset pipeline runs once per
new style and feeds stage 06.

## Edit pipeline (`stages/`): raw clips in, master out

| Stage | Job | Checked by |
|---|---|---|
| [01_intake](stages/01_intake/CONTEXT.md) | pick the client and the project | the person confirms the line read back |
| [02_raw-clips](stages/02_raw-clips/CONTEXT.md) | gather and index the raw clips | the person confirms the clip list |
| [03_route](stages/03_route/CONTEXT.md) | 9:16 or 16:9 in, the output, who cuts silences, the length | the person confirms the route read back |
| [04_hooks](stages/04_hooks/CONTEXT.md) | repurpose only: fish a long video for hooks; one short per pick | the person picks; spawn records it |
| [05_prep](stages/05_prep/CONTEXT.md) | transcript, silence cut to the target, clip in the output shape | the person watches the raw clip |
| [06_preset](stages/06_preset/CONTEXT.md) | choose a preset of the project's format, or make one | the person's pick |
| [07_plan](stages/07_plan/CONTEXT.md) | planning document; the person plans | the person says it is planned |
| [08_captions](stages/08_captions/CONTEXT.md) | assets, timeline, caption design | the person approves the caption sheet |
| [09_storyboard](stages/09_storyboard/CONTEXT.md) | stills of the key moments | the person approves the storyboard |
| [10_scenes](stages/10_scenes/CONTEXT.md) | animate, fill in between, draft | the person approves the draft |
| [11_sound](stages/11_sound/CONTEXT.md) | sound effects, music, master | the person watches the master |

## Preset pipeline (`preset-making/`): references and a board in, a preset out

See [preset-making/CONTEXT.md](preset-making/CONTEXT.md). Its product is a folder in `presets/`.

## Factory and product

- Factory (stable, every run): `_shared/`, each stage's `references/`, `_templates/`, `_tools/`, `_runtime/`,
  and every finished preset in `presets/`.
- Product (new each run): `clients/<Client>/<YYYY-MM-DD_project>/` and `preset-making/runs/<preset>/`.

Contracts live in `stages/`; their output goes to the project folder, in a folder with the stage's name.
Stages 01, 02, 03 and 06 write the project's record (`CONTEXT.md` frontmatter) and the raw-clips folder instead.

## Three routes

Stage 03 sets one; every later stage reads it from the record.

| Route | In → out | Path |
|---|---|---|
| `vertical` | 9:16 → 9:16 | 05 → 06 → 07 … 11 |
| `horizontal` | 16:9 → 16:9 | 05 → 06, where it stops: 16:9 presets are **unfinished (U1)** |
| `repurpose` | 16:9 → 9:16 shorts | 04 (hook fishing) → one child project per short, each 05 → 06 → 07 … 11 |

Unfinished parts and suggestions for them: [_shared/open-items.md](_shared/open-items.md).

## Naming

- Client folder: the client's name as typed, minus characters Windows or the tools reject (`Acme Co`).
- Project folder: `YYYY-MM-DD_project-name`, lowercase with hyphens (`2026-12-09_focus-tips`). The same name is
  used for its raw clips: `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/`.
- A short from hook fishing: `YYYY-MM-DD_<long video's project>-hook-NN`; it has no raw-clips folder of its own.
- Preset folder: lowercase with hyphens. References are `P01`, `P02`...; animations are `P03-A06 <name>`.

## Status

Status is what exists on disk. A project stage is finished when its folder holds `check.md` whose first line
is `pass`. `python _tools/vp.py status` reads this and rewrites the one `status:` line in each project record.
`_index.md` files are generated (`_tools/index.py`); never edit them.

## One invariant broken on purpose

ICM writes `check.md` only for checks a script or a model makes. Here a person's approval is recorded too
(`vp check pass ...`), because several people share this workspace and the next session must be able to tell
from disk that a stage was approved. The agent writes it only after the person has said so.
