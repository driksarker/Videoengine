// The shapes of the two files every project's Remotion entry reads: src/edit.json (_shared/edit-json.md)
// and src/words.json (a copy of 05_prep/words.json).
export type Word = { w: string; t0: number; t1: number; p?: number };
export type WordsFile = { language?: string; model?: string; words: Word[] };

export type FontSpec = { family: string; weight?: number; style?: "normal" | "italic"; file?: string };
export type Palette = { special: string; shapes: string; text: string; ground: string } & Record<string, string>;
export type Look = { palette: Palette; fonts: { regular: FontSpec; special: FontSpec } };

export type BeatKind = "aroll" | "overlay" | "cutaway";
export type Beat = {
  id: string; w0: number; w1: number; kind: BeatKind;
  key?: boolean; keyWord?: number; keyOffset?: number;
  scene?: string; entry?: string; plan?: string;
};
export type CaptionPage = { id: string; beat: string; w0: number; w1: number; special?: number[] };
export type Cue = { id: string; beat: string; word: number; offset?: number; event?: string; sound?: string; gain_db?: number };

export type Edit = {
  fps: number; width: number; height: number; durationInFrames: number;
  aroll: string; look: Look; beats: Beat[]; captions: CaptionPage[]; cues?: Cue[];
};

/** Pixels kept clear of text on each edge: the format file's safe_* values. */
export type Safe = { top: number; bottom: number; left: number; right: number };

/** What `vp` passes to every composition as input props. */
export type EngineProps = {
  safe: Safe;
  /** frames in public/aroll.mp4; past it the last frame is held */
  clipFrames: number | null;
  /** burn in time + beat id (drafts, scene clips) */
  timecode: boolean;
  /** draw the safe zones over the picture */
  guides: boolean;
  /** mount the beats' scene components */
  scenes: boolean;
  /** show the captions */
  captions: boolean;
};

export const DEFAULT_PROPS: EngineProps = {
  safe: { top: 0, bottom: 0, left: 0, right: 0 },
  clipFrames: null, timecode: false, guides: false, scenes: true, captions: true,
};

/** A key of the palette ("text", "special", "shapes", "ground", or one the plan added). */
export type Tone = keyof Palette & string;

/** How the captions look and build. A project sets it in src/captionStyle.ts from the preset's caption rules. */
export type CaptionStyle = {
  /** font size in px at the format's size; shrunk per page only when a page would leave the safe zones */
  size: number;
  lineHeight: number;
  maxLines: number;
  /** centre of the caption block, px from the top of the frame */
  y: number;
  /** centre the block on the whole frame, or on the area between the left and right safe zones */
  centerOn: "frame" | "safe";
  /** extra px kept clear inside the safe zones */
  margin: number;
  case: "as-said" | "upper" | "lower" | "title";
  punctuation: "keep" | "strip";
  /** letter spacing in em */
  tracking: number;
  color: Tone;
  specialColor: Tone;
  /** size of a special word against the others */
  specialScale: number;
  /** a band behind the block, or null */
  band: { color: Tone; opacity: number; padX: number; padY: number; radius: number } | null;
  /** a soft shadow under the letters, or null */
  shadow: { color: Tone; opacity: number; blur: number; y: number } | null;
  /** an outline round the letters, or null */
  stroke: { color: Tone; width: number } | null;
  /** "word": each word arrives as it is said. "page": the whole page arrives with its first word. */
  build: "word" | "page";
  /** how one word (or the page) arrives: frames, px it rises, scale it starts from */
  wordIn: { frames: number; rise: number; scale: number };
  /** opacity of words not said yet (0 hides them; 0.35 shows them dim) */
  unspoken: number;
  /** frames a page appears before its first word, and stays after its last */
  lead: number;
  hold: number;
};

export const DEFAULT_CAPTION_STYLE: CaptionStyle = {
  size: 68, lineHeight: 1.14, maxLines: 2, y: 1290, centerOn: "frame", margin: 20,
  case: "as-said", punctuation: "keep", tracking: -0.01,
  color: "text", specialColor: "special", specialScale: 1.12,
  band: null, shadow: { color: "ground", opacity: 0.75, blur: 18, y: 4 }, stroke: null,
  build: "word", wordIn: { frames: 4, rise: 14, scale: 0.92 }, unspoken: 0, lead: 2, hold: 10,
};
