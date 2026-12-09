# clients - one folder per client

A shelf of records. Each client is a copy of `_templates/client/`; each project inside it is a copy of
`_templates/project/`. Records are made by `python _tools/vp.py client add` and `project new`, never by hand.

```
clients/
  _index.md                         generated: one line per client
  <Client Name>/
    CONTEXT.md                      the client's record (status, language)
    vocab.txt                       names and terms the transcript must spell right
    _index.md                       generated: one line per project, with its status
    raw-clips/<YYYY-MM-DD_project>/ the raw clips of each project + clips.md
    <YYYY-MM-DD_project>/           one video: CONTEXT.md (record) + one folder per stage 05 to 10
```

A project's lifecycle is its `status:` line, which names the next stage: `02_raw-clips` → `03_format` →
`04_preset` → `05_prep` → `06_plan` → `07_captions` → `08_storyboard` → `09_scenes` → `10_sound` → `done`.

Work on one project at a time. Never read another client's folder while working on this one.
