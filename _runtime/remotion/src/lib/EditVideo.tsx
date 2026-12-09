// The whole video, driven by edit.json: the speaker, each beat's scene, the captions, then the review overlays.
import React from "react";
import { AbsoluteFill, Sequence, useCurrentFrame } from "remotion";
import { ARoll, type Camera } from "./ARoll";
import { Captions } from "./Captions";
import { BeatProvider, EditProvider, useEdit, type BeatApi } from "./context";
import { SafeZones } from "./SafeZones";
import { Timecode } from "./Timecode";
import type { CaptionStyle, Edit, EngineProps, WordsFile } from "./types";

/** What a camera function is given: the beat's own clock, without hooks. */
export type CameraInput = Omit<BeatApi, "words">;

/**
 * A file in src/scenes/. Its default export is the beat's design (a React component, drawn over the speaker).
 * It may also export:
 *   camera      where the A-roll camera is on each frame of the beat (a punch-in, a slow push)
 *   lead, tail  frames the design is on screen before the beat starts and after it ends, for an entrance or an
 *               exit that overlaps the neighbouring beat (useBeat().f is negative during the lead)
 */
export type SceneModule = { default?: React.ComponentType; camera?: (b: CameraInput) => Camera; lead?: number; tail?: number };
export type Project = { edit: Edit; words: WordsFile; scenes: Record<string, SceneModule>; captionStyle: CaptionStyle };

const Layers: React.FC<{ project: Project }> = ({ project }) => {
  const { edit, time, props, safe } = useEdit();
  const frame = useCurrentFrame();
  const beat = time.beatAt(frame);
  const range = time.beatRange(beat);
  const mod = props.scenes && beat.scene ? project.scenes[beat.scene] : undefined;
  const camera = mod?.camera?.({
    beat, f: frame - range.from, len: range.to - range.from,
    at: (i) => time.wordFrame(i) - range.from, after: (i) => time.wordEndFrame(i) - range.from, key: time.keyFrame(beat) - range.from,
  });
  return (
    <AbsoluteFill style={{ background: edit.look.palette.ground, overflow: "hidden" }}>
      <ARoll camera={camera} />
      {props.scenes ? edit.beats.map((b) => {
        const m = b.scene ? project.scenes[b.scene] : undefined;
        const Scene = m?.default;
        if (!Scene) return null;
        const r = time.beatRange(b);
        const lead = Math.max(0, Math.round(m?.lead ?? 0)), tail = Math.max(0, Math.round(m?.tail ?? 0));
        return (
          <Sequence key={b.id} name={`${b.id} ${b.scene}`} from={r.from - lead} durationInFrames={Math.max(1, r.to - r.from + lead + tail)}>
            <BeatProvider beat={b} lead={lead}><Scene /></BeatProvider>
          </Sequence>
        );
      }) : null}
      {props.captions ? <Captions style={project.captionStyle} /> : null}
      {props.guides ? <SafeZones safe={safe} width={edit.width} height={edit.height} /> : null}
      {props.timecode ? <Timecode /> : null}
    </AbsoluteFill>
  );
};

export const EditVideo: React.FC<{ project: Project; props: EngineProps }> = ({ project, props }) => (
  <EditProvider edit={project.edit} words={project.words} props={props}>
    <Layers project={project} />
  </EditProvider>
);
