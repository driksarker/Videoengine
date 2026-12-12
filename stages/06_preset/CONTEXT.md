# 06_preset - choose the preset

One job: record which preset this video is edited with, or route to making a new one. It comes after the raw
clip review, so the person chooses a look for a clip they have already seen.

A preset is a reusable editing style: a pack of breakdowns, an inspiration guide, a lookbook, a rule book and a
sound guide, made from 10 to 20 reference videos and the person's Figma board. Each preset is for one format:
9:16 presets and 16:9 presets are separate menus.

## Inputs
- Working (this run): `presets/_index.md` (generated list of presets with their status and format)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project record: its `format`)
- Reference (16:9 only): `_shared/open-items.md`, U1

Do NOT load: any preset's contents. Only its line in the index is needed here.

## Process
1. Run `python _tools/vp.py preset list --format <the record's format>`. It prints every ready preset of that
   format, one line each.
2. **16:9 (`horizontal` route):** there are no 16:9 presets and making one is unfinished (U1). Tell the person,
   read them U1's suggestion from `_shared/open-items.md`, and stop. The prepped clip stays approved in `05_prep/`.
3. **9:16:** ask **"Which preset is this video edited with?"** One option per ready 9:16 preset, labelled with its
   description, and a last option **"Create a custom 9:16 preset"**. With no ready preset, say so: the only way on
   is to create one.
4. A preset is picked: run `python _tools/vp.py preset set "<client>" "<project>" <preset-name>`. It refuses a
   preset of another format, and refuses until the raw clip review (05_prep) has passed.
5. "Create a custom 9:16 preset": go to [preset-making](../../preset-making/CONTEXT.md). It is mostly the person's
   own work and takes days. When the new preset is registered, come back to step 1 here.

## Outputs
- `preset:` in the project record's frontmatter

## Check
The person's pick, recorded: `python _tools/vp.py status "<client>" "<project>"` shows the preset and names
`07_plan` as next. Then go to [07_plan](../07_plan/CONTEXT.md).
