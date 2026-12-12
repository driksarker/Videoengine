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
    <YYYY-MM-DD_project>/           one video: CONTEXT.md (record) + one folder per stage 04 to 11
    <YYYY-MM-DD_project>-hook-NN/   a short cut from a long video by hook fishing: its own project
```

A project's lifecycle is its `status:` line, which names the next stage: `02_raw-clips` → `03_route` →
`05_prep` → `06_preset` → `07_plan` → `08_captions` → `09_storyboard` → `10_scenes` → `11_sound` → `done`.

On the repurpose route (16:9 in, 9:16 shorts out) the long video's project goes `03_route` → `04_hooks` → `done`,
and each short it spawned is its own project (`parent:` in its record) that starts at `05_prep`, using the long
video's raw clips (`raw_from:`).

Work on one project at a time. Never read another client's folder while working on this one.
