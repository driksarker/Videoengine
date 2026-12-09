// Captions: built word by word from words.json and edit.json's caption pages, in the look's two fonts.
// A page is laid out once, as it will stand when every word is on screen, so words never move as others arrive.
// The block is fitted: if a page would leave the safe zones at the style's size, that page is set smaller.
import { measureText } from "@remotion/layout-utils";
import React, { useMemo } from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { useEdit, useLook, type LookApi } from "./context";
import type { CaptionPage, CaptionStyle, Edit, Safe, Word } from "./types";

type Cell = { index: number; text: string; special: boolean; width: number };
type Laid = { size: number; lines: Cell[][]; space: number; lineH: number; width: number; height: number; cx: number; top: number; shrunk: boolean };

const STRIP = /^[\s"“”'‘(\[]+|[\s"“”.,!?;:)\]…]+$/g;

export const captionText = (w: string, style: CaptionStyle) => {
  let t = w.trim();
  if (style.punctuation === "strip") t = t.replace(STRIP, "");
  if (style.case === "upper") t = t.toUpperCase();
  if (style.case === "lower") t = t.toLowerCase();
  if (style.case === "title") t = t.charAt(0).toUpperCase() + t.slice(1);
  return t.replace(/'/g, "’");
};

/** Every way to cut n words into k lines, as the index each line starts at. */
const splits = (n: number, k: number): number[][] => {
  if (k === 1) return [[0]];
  const out: number[][] = [];
  const walk = (start: number, left: number, acc: number[]) => {
    if (left === 0) { out.push(acc); return; }
    for (let i = start; i <= n - left; i++) walk(i + 1, left - 1, [...acc, i]);
  };
  walk(1, k - 1, [0]);
  return out;
};

export const layoutPage = (page: CaptionPage, words: Word[], style: CaptionStyle, look: LookApi, edit: Edit, safe: Safe): Laid => {
  const padX = style.band?.padX ?? 0, padY = style.band?.padY ?? 0;
  const cx = style.centerOn === "frame" ? edit.width / 2 : safe.left + (edit.width - safe.left - safe.right) / 2;
  const maxW = 2 * Math.min(cx - safe.left - style.margin, edit.width - safe.right - style.margin - cx) - 2 * padX;
  const maxH = edit.height - safe.top - safe.bottom - 2 * style.margin - 2 * padY;
  const special = new Set(page.special ?? []);
  const items = [];
  for (let i = page.w0; i <= page.w1; i++) {
    const text = captionText(words[i]?.w ?? "", style);
    if (text) items.push({ index: i, text, special: special.has(i) });
  }
  const measure = (text: string, isSpecial: boolean, size: number) => {
    const font = isSpecial ? look.special : look.regular;
    return measureText({
      text, fontFamily: String(font.fontFamily), fontSize: isSpecial ? size * style.specialScale : size,
      fontWeight: String(font.fontWeight ?? 400), letterSpacing: `${style.tracking}em`,
      additionalStyles: { fontStyle: String(font.fontStyle ?? "normal") }, validateFontIsLoaded: false,
    }).width;
  };
  let size = style.size;
  for (let step = 0; step < 30; step++, size *= 0.95) {
    const cells: Cell[] = items.map((it) => ({ ...it, width: measure(it.text, it.special, size) }));
    const space = measure("n n", false, size) - measure("nn", false, size);
    const lineH = size * style.lineHeight;
    const widthOf = (line: Cell[]) => line.reduce((s, c) => s + c.width, 0) + space * Math.max(0, line.length - 1);
    for (let k = 1; k <= Math.min(style.maxLines, Math.max(1, cells.length)); k++) {
      if (k * lineH > maxH) break;
      let best: Cell[][] | null = null, bestW = Infinity;
      for (const s of splits(cells.length, k)) {
        const lines = s.map((a, j) => cells.slice(a, s[j + 1] ?? cells.length));
        const w = Math.max(...lines.map(widthOf));
        if (w < bestW) { bestW = w; best = lines; }
      }
      if (best && bestW <= maxW) {
        const height = k * lineH;
        const lo = safe.top + style.margin + padY, hi = edit.height - safe.bottom - style.margin - padY - height;
        const top = Math.max(lo, Math.min(hi, style.y - height / 2));
        return { size, lines: best, space, lineH, width: bestW, height, cx, top, shrunk: step > 0 };
      }
    }
  }
  // nothing fits even at the smallest size: one word per line at that size (the check reports such a page)
  const cells: Cell[] = items.map((it) => ({ ...it, width: measure(it.text, it.special, size) }));
  const lineH = size * style.lineHeight;
  return { size, lines: cells.map((c) => [c]), space: 0, lineH, width: Math.max(0, ...cells.map((c) => c.width)), height: cells.length * lineH,
    cx, top: safe.top + style.margin, shrunk: true };
};

const Page: React.FC<{ page: CaptionPage; style: CaptionStyle; settled: boolean }> = ({ page, style, settled }) => {
  const { edit, words, time, safe } = useEdit();
  const look = useLook();
  const frame = useCurrentFrame();
  const laid = useMemo(() => layoutPage(page, words, style, look, edit, safe), [page, words, style, look, edit, safe]);
  const padX = style.band?.padX ?? 0, padY = style.band?.padY ?? 0;
  const shadow = style.shadow ? `0 ${style.shadow.y}px ${style.shadow.blur}px ${look.alpha(style.shadow.color, style.shadow.opacity)}` : undefined;
  const arrive = (index: number) => {
    if (settled) return 1;
    const t = time.wordFrame(style.build === "page" ? page.w0 : index) - 1;
    return interpolate(frame, [t, t + Math.max(1, style.wordIn.frames)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  };
  return (
    <div style={{ position: "absolute", left: laid.cx - laid.width / 2 - padX, top: laid.top - padY, width: laid.width + 2 * padX, height: laid.height + 2 * padY,
      padding: `${padY}px ${padX}px`, boxSizing: "border-box", borderRadius: style.band?.radius ?? 0,
      background: style.band ? look.alpha(style.band.color, style.band.opacity) : undefined }}>
      {laid.lines.map((line, li) => (
        <div key={li} style={{ display: "flex", justifyContent: "center", alignItems: "baseline", gap: laid.space, height: laid.lineH, whiteSpace: "nowrap" }}>
          {line.map((c) => {
            const p = arrive(c.index);
            const font = c.special ? look.special : look.regular;
            return (
              <span key={c.index} style={{ ...font, display: "inline-block", fontSize: c.special ? laid.size * style.specialScale : laid.size,
                lineHeight: `${laid.lineH}px`, letterSpacing: `${style.tracking}em`,
                color: look.palette[c.special ? style.specialColor : style.color], textShadow: shadow,
                WebkitTextStroke: style.stroke ? `${style.stroke.width}px ${look.palette[style.stroke.color]}` : undefined, paintOrder: "stroke fill",
                opacity: style.unspoken + (1 - style.unspoken) * p,
                transform: `translateY(${(1 - p) * style.wordIn.rise}px) scale(${style.wordIn.scale + (1 - style.wordIn.scale) * p})` }}>
                {c.text}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

/**
 * The captions layer. With no props it shows the page that belongs to the current frame.
 * `only` shows one page whatever the frame; `settled` shows every word of the page in place (the design sheet).
 */
export const Captions: React.FC<{ style: CaptionStyle; only?: string; settled?: boolean }> = ({ style, only, settled = false }) => {
  const { edit, time, fontsReady } = useEdit();
  const frame = useCurrentFrame();
  if (!fontsReady) return null;
  const page = only
    ? edit.captions.find((c) => c.id === only)
    : edit.captions.find((c) => { const r = time.captionRange(c, style.lead, style.hold); return frame >= r.from && frame < r.to; });
  if (!page) return null;
  return <Page key={page.id} page={page} style={style} settled={settled} />;
};
