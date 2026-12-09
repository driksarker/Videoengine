# 04_preset - choose the preset

One job: record which preset this video is edited with, or route to making a new one.

A preset is a reusable editing style: a pack of breakdowns, an inspiration guide, a lookbook and a rule book
made from 10 to 20 reference videos and the person's Figma board.

## Inputs
- Working (this run): `presets/_index.md` (generated list of presets with their status)
- Working (this run): `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project record)

Do NOT load: any preset's contents. Only its line in the index is needed here.

## Process
1. Run `python _tools/vp.py preset list`. It prints every preset with `status: ready`, one line each.
2. Ask: **"Which preset is this video edited with?"** One option per ready preset, labelled with its
   description, and a last option **"Create a custom preset"**. With no ready preset, say so: the only way on
   is to create one.
3. A preset is picked: run `python _tools/vp.py preset set "<client>" "<project>" <preset-name>`.
4. "Create a custom preset": go to [preset-making](../../preset-making/CONTEXT.md). It is mostly the person's
   own work and takes days. When the new preset is registered, come back to step 1 here.

## Outputs
- `preset:` in the project record's frontmatter

## Check
The person's pick, recorded: `python _tools/vp.py status "<client>" "<project>"` shows the preset and names
`05_prep` as next. Then go to [05_prep](../05_prep/CONTEXT.md).
