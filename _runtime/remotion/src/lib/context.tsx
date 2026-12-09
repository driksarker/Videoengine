// What every layer of an edit shares: the timeline (edit.json + words.json), the look, the safe zones.
// Scene code reaches all of it through three hooks: useEdit(), useLook(), useBeat().
import React, { createContext, useContext, useMemo } from "react";
import { useCurrentFrame } from "remotion";
import { useLookFonts } from "./fonts";
import { makeTimeline, type Range, type Timeline } from "./time";
import type { Beat, Edit, EngineProps, FontSpec, Look, Safe, Tone, Word, WordsFile } from "./types";

type EditCtx = { edit: Edit; words: Word[]; time: Timeline; safe: Safe; props: EngineProps; fontsReady: boolean };
const Ctx = createContext<EditCtx | null>(null);

export const EditProvider: React.FC<{ edit: Edit; words: WordsFile; props: EngineProps; children: React.ReactNode }> = ({ edit, words, props, children }) => {
  const fontsReady = useLookFonts(edit.look);
  const value = useMemo<EditCtx>(
    () => ({ edit, words: words.words, time: makeTimeline(edit, words.words), safe: props.safe, props, fontsReady }),
    [edit, words, props, fontsReady],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
};

/** The edit, its words, the frame helpers (time.wordFrame(i), time.beatRange(id), ...) and the safe zones. */
export const useEdit = (): EditCtx => {
  const v = useContext(Ctx);
  if (!v) throw new Error("useEdit() needs an <EditProvider> above it (the engine's compositions provide one).");
  return v;
};

const hexToRgb = (hex: string): [number, number, number] => {
  let h = hex.trim().replace(/^#/, "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h.slice(0, 6), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

const fontCss = (f: FontSpec): React.CSSProperties => ({
  fontFamily: `"${f.family}", sans-serif`, fontWeight: f.weight ?? 400, fontStyle: f.style ?? "normal",
});

export type LookApi = {
  /** the palette the person chose: palette.text, palette.special, palette.shapes, palette.ground */
  palette: Look["palette"];
  /** spread into a style: {...look.regular} sets family, weight and style of the regular font */
  regular: React.CSSProperties;
  /** the same for the special font */
  special: React.CSSProperties;
  /** a palette colour with opacity: look.alpha("ground", 0.8) */
  alpha: (tone: Tone, opacity: number) => string;
  fonts: Look["fonts"];
};

/** Colours and fonts for scene code. A scene takes them only from here: no hex values, no font names. */
export const useLook = (): LookApi => {
  const { edit } = useEdit();
  return useMemo(() => {
    const { palette, fonts } = edit.look;
    const alpha = (tone: Tone, opacity: number) => {
      const c = palette[tone];
      if (!c) throw new Error(`the look has no colour "${tone}" (edit.json look.palette)`);
      const [r, g, b] = hexToRgb(c);
      return `rgba(${r}, ${g}, ${b}, ${opacity})`;
    };
    // a misspelt colour name stops the render with its name, instead of drawing nothing
    const named = new Proxy(palette, {
      get: (target, key) => {
        if (typeof key === "string" && !(key in target)) throw new Error(`the look has no colour "${key}" (edit.json look.palette has: ${Object.keys(target).join(", ")})`);
        return target[key as string];
      },
    });
    return { palette: named, regular: fontCss(fonts.regular), special: fontCss(fonts.special), alpha, fonts };
  }, [edit.look]);
};

type BeatCtx = { beat: Beat; range: Range; lead: number };
const BeatContext = createContext<BeatCtx | null>(null);
export const BeatProvider: React.FC<{ beat: Beat; lead?: number; children: React.ReactNode }> = ({ beat, lead = 0, children }) => {
  const { time } = useEdit();
  const value = useMemo(() => ({ beat, range: time.beatRange(beat), lead }), [beat, time, lead]);
  return <BeatContext.Provider value={value}>{children}</BeatContext.Provider>;
};

export type BeatApi = {
  beat: Beat;
  /** frames since the beat began (0 on its first frame; negative during a scene's lead, past len during its tail) */
  f: number;
  /** how many frames the beat lasts */
  len: number;
  /** the frame, counted from the beat's start, on which word i is said */
  at: (wordIndex: number) => number;
  /** the same for the end of word i */
  after: (wordIndex: number) => number;
  /** the storyboard frame, counted from the beat's start */
  key: number;
  /** the beat's words */
  words: Word[];
};

/** Inside a scene: where this beat is in time. All frames count from the beat's own start. */
export const useBeat = (): BeatApi => {
  const b = useContext(BeatContext);
  const { time, words } = useEdit();
  const frame = useCurrentFrame();
  if (!b) throw new Error("useBeat() only works inside a beat's scene component.");
  const { beat, range } = b;
  const f = frame - b.lead;
  return {
    beat, f, len: range.to - range.from,
    at: (i) => time.wordFrame(i) - range.from,
    after: (i) => time.wordEndFrame(i) - range.from,
    key: time.keyFrame(beat) - range.from,
    words: words.slice(beat.w0, beat.w1 + 1),
  };
};
