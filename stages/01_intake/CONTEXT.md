# 01_intake - pick the client and the project

One job: know which client and which dated project this session works on.

## Inputs
- Working (this run): `clients/_index.md` (generated list of clients)
- Reference (every run): `_shared/rules.md`

Do NOT load: any client's folder contents, presets, later stages.

## Process
1. Run `python _tools/vp.py client list`.
2. Ask, in these words: **"What is the name of the client?"** Offer every existing client, and a last option
   **"Add a client"**. With more than three clients, show the table as a numbered list instead of a card.
3. An existing client: use it. "Add a client": ask for the name, then run
   `python _tools/vp.py client add "<Client Name>"`.
4. Run `python _tools/vp.py project list "<client>"`. Ask: **"What exact project are you working on for
   <client>?"** Offer every project whose Next is not `done` (to continue it), and **"A new project"**.
5. A new project: ask its name in a few words, then run `python _tools/vp.py project new "<client>" "<project name>"`.
   It creates `clients/<Client>/<YYYY-MM-DD_project>/` and the matching raw-clips folder.
6. Continuing a project: run `python _tools/vp.py status "<client>" "<project>"` and go to the stage it names.
   Every approved stage left a `check.md` saying `pass`, so the status names the first stage not approved yet:
   nothing approved is done twice. A short made by hook fishing is listed as its own project.

## Outputs
- `clients/<Client>/CONTEXT.md` (a new client's record)
- `clients/<Client>/<YYYY-MM-DD_project>/CONTEXT.md` (the project's record)
- `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/` (empty, ready for stage 02)

## Check
The person: read back one line, "Client: <name> · Project: <YYYY-MM-DD_project>", and they confirm it. The
record on disk is the proof; no `check.md` here. Then go to [02_raw-clips](../02_raw-clips/CONTEXT.md).
