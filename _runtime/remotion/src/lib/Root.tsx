// The compositions every project registers, made from the project's own edit.json, words.json and scenes:
//   Edit          the whole video
//   Beat          one beat (props.beat), with props.pad frames of the edit either side
//   CaptionSheet  a still: chosen caption pages over real frames, with the safe zones
import React from "react";
import { Composition, Sequence, type CalculateMetadataFunction } from "remotion";
import { CaptionSheet, sheetSize, type SheetProps } from "./CaptionSheet";
import { EditVideo, type Project } from "./EditVideo";
import { makeTimeline } from "./time";
import { DEFAULT_PROPS, type EngineProps } from "./types";

export type BeatProps = EngineProps & { beat: string; pad: number };

export const makeRoot = (project: Project): React.FC => {
  const { edit, words } = project;
  const time = makeTimeline(edit, words.words);
  const size = { width: edit.width, height: edit.height, fps: edit.fps };

  const window = (p: BeatProps) => {
    const r = edit.beats.some((b) => b.id === p.beat) ? time.beatRange(p.beat) : { from: 0, to: edit.durationInFrames };
    return { from: Math.max(0, r.from - p.pad), to: Math.min(edit.durationInFrames, r.to + p.pad) };
  };

  const EditComp: React.FC<EngineProps> = (p) => <EditVideo project={project} props={p} />;
  const BeatComp: React.FC<BeatProps> = (p) => (
    <Sequence from={-window(p).from} layout="none"><EditVideo project={project} props={p} /></Sequence>
  );
  const SheetComp: React.FC<SheetProps> = (p) => <CaptionSheet project={project} props={p} />;

  const beatMeta: CalculateMetadataFunction<BeatProps> = ({ props }) => {
    const w = window(props);
    return { durationInFrames: Math.max(1, w.to - w.from) };
  };
  const sheetMeta: CalculateMetadataFunction<SheetProps> = ({ props }) => {
    const s = sheetSize(edit, props);
    return { width: s.width, height: s.height, durationInFrames: 1 };
  };

  const Root: React.FC = () => (
    <>
      <Composition id="Edit" component={EditComp} {...size} durationInFrames={edit.durationInFrames} defaultProps={DEFAULT_PROPS} />
      <Composition id="Beat" component={BeatComp} {...size} durationInFrames={edit.durationInFrames}
        defaultProps={{ ...DEFAULT_PROPS, beat: edit.beats[0]?.id ?? "B01", pad: 0 }} calculateMetadata={beatMeta} />
      <Composition id="CaptionSheet" component={SheetComp} {...size} durationInFrames={1}
        defaultProps={{ ...DEFAULT_PROPS, guides: true, pages: edit.captions.slice(0, 8).map((c) => c.id), cols: 4, cell: 0.5 }} calculateMetadata={sheetMeta} />
    </>
  );
  return Root;
};
