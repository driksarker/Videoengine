// Every frame in an edit is derived from a word index. Nothing else holds a time.
//   frame = round(seconds * fps)        (the same rule _tools/build.py uses)
import type { Beat, CaptionPage, Cue, Edit, Word } from "./types";

export type Range = { from: number; to: number };

export type Timeline = {
  fps: number;
  total: number;
  words: Word[];
  /** the frame a word starts on */
  wordFrame: (i: number) => number;
  /** the first frame after a word has been said */
  wordEndFrame: (i: number) => number;
  /** a beat's frames: from its first word to the next beat's first word (the first beat starts at 0, the last ends with the video) */
  beatRange: (beat: Beat | string) => Range;
  /** the beat's storyboard frame: the last frame of its key word (plus keyOffset seconds), inside the beat */
  keyFrame: (beat: Beat | string) => number;
  beatAt: (frame: number) => Beat;
  /** a caption page's frames */
  captionRange: (page: CaptionPage, lead?: number, hold?: number) => Range;
  /** the frame a sound cue hangs on */
  cueFrame: (cue: Cue) => number;
  beat: (id: string) => Beat;
};

const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));

export const makeTimeline = (edit: Edit, words: Word[]): Timeline => {
  const { fps, durationInFrames: total, beats, captions } = edit;
  const last = Math.max(0, total - 1);
  const f = (t: number) => clamp(Math.round(t * fps), 0, last);
  const word = (i: number) => words[clamp(i, 0, words.length - 1)];
  const wordFrame = (i: number) => f(word(i).t0);
  const wordEndFrame = (i: number) => clamp(Math.round(word(i).t1 * fps), 0, total);
  const beat = (id: string) => {
    const b = beats.find((x) => x.id === id);
    if (!b) throw new Error(`edit.json has no beat "${id}"`);
    return b;
  };
  const resolve = (b: Beat | string) => (typeof b === "string" ? beat(b) : b);
  const beatRange = (b0: Beat | string): Range => {
    const b = resolve(b0);
    const i = beats.indexOf(b);
    return { from: i <= 0 ? 0 : wordFrame(b.w0), to: i === beats.length - 1 ? total : wordFrame(beats[i + 1].w0) };
  };
  const keyFrame = (b0: Beat | string) => {
    const b = resolve(b0);
    const r = beatRange(b);
    const kw = b.keyWord ?? Math.round((b.w0 + b.w1) / 2);
    const at = Math.round((word(kw).t1 + (b.keyOffset ?? 0)) * fps) - 1;
    return clamp(at, r.from, Math.max(r.from, r.to - 1));
  };
  const beatAt = (frame: number) => {
    let hit = beats[0];
    for (const b of beats) if (frame >= beatRange(b).from) hit = b;
    return hit;
  };
  const captionRange = (page: CaptionPage, lead = 0, hold = 0): Range => {
    const i = captions.indexOf(page);
    const b = beatRange(page.beat);
    const prevEnd = i > 0 ? wordFrame(captions[i - 1].w1) + 1 : 0;
    const from = Math.max(b.from, prevEnd, wordFrame(page.w0) - lead);
    const next = i >= 0 && i < captions.length - 1 ? Math.max(wordFrame(captions[i + 1].w0) - lead, wordFrame(page.w1) + 1) : total;
    const to = Math.max(from + 1, Math.min(b.to, next, wordEndFrame(page.w1) + hold));
    return { from, to };
  };
  const cueFrame = (cue: Cue) => f(word(cue.word).t0 + (cue.offset ?? 0));
  return { fps, total, words, wordFrame, wordEndFrame, beatRange, keyFrame, beatAt, captionRange, cueFrame, beat };
};

/** seconds as m:ss.ff (frames) for the burn-in */
export const clock = (frame: number, fps: number) => {
  const s = Math.floor(frame / fps);
  const ff = String(frame % fps).padStart(2, "0");
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}.${ff}`;
};
