# The workflow in one picture

How a session runs, from the first question to the finished video. Green boxes are where the agent stops and
waits for you. Orange dashed boxes are **unfinished**: the route stops there and the agent tells you so, with a
suggestion ([_shared/open-items.md](_shared/open-items.md)). The detail of each step is in the stage folder named on it.

```mermaid
flowchart TD
    START([Session starts]) --> Q1{"What is the name<br/>of the client?"}
    Q1 -->|existing client| PICK[Pick from the client list]
    Q1 -->|new client| ADD[Add a client<br/>folder named after them]
    PICK --> Q2
    ADD --> Q2
    Q2{"What exact project<br/>for this client?"}
    Q2 -->|continue one| RESUME[Read which stages are approved on disk<br/>and open the first one that is not]
    Q2 -->|new project| NEWP[Create dated folder<br/>YYYY-MM-DD_project-name]
    NEWP --> CLIPS

    subgraph INTAKE["Intake · stages 01 to 03"]
        CLIPS[02 Raw clips<br/>you drop them in, or give paths and they are copied] --> CLIPOK(["You confirm the clip list"]):::gate
        CLIPOK --> QIN{"03 Are the input clips<br/>9:16 or 16:9?"}
        QIN -->|16:9| QOUT{"Keep 16:9,<br/>or make 9:16 clips?"}
        QIN -->|9:16| SV{"Did you cut the silences,<br/>or should the agent?"}
        QOUT -->|keep 16:9| SH{"Did you cut the silences,<br/>or should the agent?"}
        QOUT -->|make 9:16| SR{"Did you cut the silences,<br/>or should the agent?"}
        SV -->|agent| LV["How many seconds<br/>should the video be?"]
        SV -->|I did| LVM["No length asked:<br/>stage 05 measures your clip"]
        SR --> LR["How many seconds<br/>should each short be?"]
    end

    subgraph HOOKS["Hook fishing · stage 04 · repurpose route"]
        HW[Every word of the long video timed<br/>sentences numbered, with length and energy]
        HW --> HF[[Fishing: the agent reads your hook structures<br/>and the sentences, picks openings and their payoff<br/>word ranges only, never paraphrased]]
        HF --> HS[Hook sheet: verbatim hook + script per short<br/>length, flags, score, best per structure]
        HS --> HP(["You pick one or more hooks"]):::gate
        HP --> SPAWN[One child project per pick<br/>YYYY-MM-DD_project-hook-NN]
        HP -->|a rearranged pick:<br/>hook from later, played first| BR{"What should happen<br/>at the jump back?"}
        BR -->|your instruction is recorded,<br/>stage 07 plans it| SPAWN
        U3["UNFINISHED · U3<br/>your real hook-structure sheet<br/>samples until then"]:::open -.-> HF
        U5["UNFINISHED · U5<br/>learn which structures perform"]:::open -.-> HF
    end

    subgraph PREP["Prep · stage 05"]
        CUT[05 Words timed to the millisecond<br/>agent: silences over 0.2 s out, 30 ms kept each side,<br/>cut to the target · you: kept whole, measured<br/>9:16 crop on the nose, or scaled when the shape matches]
        CUT --> RAW(["You watch the raw clip<br/>no design, no sound: is the flow right?"]):::gate
        CUT -->|you cut it| OWN{"Your clip is N s:<br/>keep it, make it shorter,<br/>or a light tidy?"}
        OWN -->|keep| RAW
        OWN -->|shorter: sentences to drop<br/>shown first, never longer| RAW
        OWN -->|tidy: pauses over 0.6 s<br/>shortened to about 0.3 s| RAW
    end

    LR --> HW
    LV --> CUT
    LVM --> CUT
    SH --> CUT
    SPAWN --> CUT
    RAW -->|9:16| Q3{"06 Which 9:16 preset?"}
    RAW -->|16:9| U1["UNFINISHED · U1<br/>16:9 presets and<br/>making a 16:9 preset"]:::open

    Q3 -->|pick a preset| PLAN
    Q3 -->|Create a custom 9:16 preset| R1

    subgraph PRESET["Preset pipeline · preset-making/"]
        R1[01 References<br/>name the preset, give 10 to 20 links or files] --> R2[Every reference split into frames<br/>one settled frame per scene]
        R1 --> RS[Sound study with Earshot<br/>every sound moment timed and described<br/>music tempo and energy<br/>nearest Earshot sounds, listen-only excerpts]
        R2 --> R3(["You confirm the reference list"]):::gate
        RS --> R3
        R3 --> QB{"02 Sort and describe the board<br/>yourself, or let the agent?"}
        QB -->|yourself| V1[["Your work in Figma<br/>moodboard of 70+ screenshots<br/>sorted into sections<br/>a step-by-step breakdown per section<br/>25 example images to follow"]]:::human
        QB -->|the agent| VA[["You drop 70+ frames you like on a board<br/>and export one PNG"]]:::human
        VA --> VM[The agent finds each frame on the board,<br/>matches it to its full-size original,<br/>sorts into sections, drafts measured breakdowns]
        VM --> V2
        V1 --> V2(["You confirm the sections<br/>and the breakdowns"]):::gate
        V2 --> B1[03 Breakdowns<br/>word-by-word, frame-by-frame, one per reference]
        B1 --> S1[04 Studies<br/>design · animation logic · animation against the script]
        S1 --> P1[05 Preset pack<br/>Breakdowns · Inspiration Guide · Lookbook<br/>rule book · SKILL.md · sound.md · Sound Guide]
        P1 --> P2(["You browse the pack and approve<br/>it joins the 9:16 preset menu"]):::gate
    end
    P2 --> Q3

    subgraph EDIT["Edit pipeline · stages 07 to 11"]
        PLAN[["07 Plan · your work on the planning page<br/>choose palette and fonts<br/>plan every beat, with 3 design options each<br/>plan the sound per beat: 3 Earshot options<br/>beside the reference moment each is modelled on<br/>paste reference images"]]:::human
        PLAN --> PLANOK(["You say it is planned"]):::gate
        PLANOK --> CAP[08 Captions<br/>asset list and collection<br/>one timeline for picture and sound<br/>captions built first]
        CAP --> CAPOK(["You approve the<br/>caption design sheet"]):::gate
        CAPOK --> SB[09 Storyboard<br/>one real still per key moment<br/>hook, each designed scene, the ending]
        SB --> SBOK(["You approve the storyboard<br/>or mark frames to change"]):::gate
        SBOK -->|change frames| SB
        SBOK -->|approved| SC[10 Scenes · Remotion<br/>animate the approved key moments<br/>then fill in the scenes between them<br/>draft render with timecode]
        SC --> SCOK(["You watch the draft<br/>timed revision notes"]):::gate
        SCOK -->|revisions| SC
        SCOK -->|approved| SND[11 Sound · Earshot only<br/>audit starts from your sound plan<br/>effects placed<br/>10 music previews]
        SND --> MUS(["You approve the audit<br/>and pick the music"]):::gate
        MUS --> MASTER[Mix and master<br/>in the project's format]
        MASTER --> DONE(["You watch the master"]):::gate
    end

    RESUME -.-> CUT
    RESUME -.-> PLAN
    DONE --> END([Finished video<br/>in the project's 11_sound folder])

    classDef gate fill:#d7f5dd,stroke:#2e7d32,color:#111;
    classDef human fill:#fff3cd,stroke:#b8860b,color:#111;
    classDef open fill:#ffe0cc,stroke:#e65100,stroke-width:2px,stroke-dasharray:6 4,color:#111;
```

## Reading it

- **Green, rounded**: a check. Nothing moves on until you approve; your approval is recorded in the project folder.
- **Yellow**: work only you do. The agent prepares it and waits.
- **Orange, dashed**: unfinished, to be planned. The route stops there; the agent tells you and reads you the
  suggestion in [_shared/open-items.md](_shared/open-items.md).
- **Everything else**: the agent's work.

## The three routes

| You say | Route | What happens |
|---|---|---|
| 9:16 in | `vertical` | prep to your length, raw review, 9:16 preset, plan, captions, storyboard, scenes, sound |
| 16:9 in, keep 16:9 | `horizontal` | prep (silences only, no crop), raw review, then **stops: U1** |
| 16:9 in, make 9:16 | `repurpose` | hook fishing; every hook you pick becomes its own short, which then goes the `vertical` way |

## Continuing a project

Every check you approve leaves a `check.md` saying `pass` in that stage's folder. When you pick an existing
project, `vp status` reads those files and names the first stage you have not approved yet, and the session opens
there. Example: you approved the raw clip and the plan yesterday; today it opens at 08 captions. Nothing you
approved is done again.

## The three rules behind it

1. **Remotion** renders every picture.
2. **Earshot** is the only source of sound: effects from its sound bank, music from licensed recordings found
   through it. No sound is ever generated by code the agent writes. The reference videos' own sound is studied
   and kept as listen-only examples; it never goes into a mix.
3. **You plan the edit.** The agent offers options and never fills in your plan, the sound plan included.

## Where things are

| You want | Look in |
|---|---|
| a client's raw clips | `clients/<Client>/raw-clips/<YYYY-MM-DD_project>/` |
| a video in progress | `clients/<Client>/<YYYY-MM-DD_project>/` (one folder per stage, 04 to 11) |
| the hook sheet of a long video | `clients/<Client>/<YYYY-MM-DD_project>/04_hooks/hooks.md` |
| the shorts cut from it | `clients/<Client>/<YYYY-MM-DD_project>-hook-NN/` |
| the finished video | `clients/<Client>/<YYYY-MM-DD_project>/11_sound/master.mp4` |
| frames to drag into Figma | `preset-making/runs/<preset>/frames/` |
| a finished preset | `presets/<preset>/` |
| what each stage does | `stages/<NN_name>/CONTEXT.md` |
| what is unfinished | `_shared/open-items.md` |
| where every project stands | run `python _tools/vp.py status` |
