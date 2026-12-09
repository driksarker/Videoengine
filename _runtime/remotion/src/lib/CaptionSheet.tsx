// The caption design sheet: chosen caption pages, each standing complete over its own frame of the clip,
// with the format's safe zones drawn, plus the fonts, the palette and the style's numbers.
import React from "react";
import { AbsoluteFill, Freeze } from "remotion";
import { ARoll } from "./ARoll";
import { Captions, captionText } from "./Captions";
import { EditProvider, useEdit, useLook } from "./context";
import type { Project } from "./EditVideo";
import { SafeZones } from "./SafeZones";
import type { EngineProps } from "./types";

export type SheetProps = EngineProps & { pages: string[]; cols: number; cell: number };

const GAP = 28, HEAD = 250, LABEL = 96, INK = "#f2f2f2", DIM = "#a9a9a9", PAPER = "#161616";
const UI = "'Segoe UI', Arial, sans-serif";

export const sheetSize = (edit: { width: number; height: number }, p: SheetProps) => {
  const n = Math.max(1, p.pages.length), cols = Math.max(1, Math.min(p.cols, n)), rows = Math.ceil(n / cols);
  const cw = Math.round(edit.width * p.cell), ch = Math.round(edit.height * p.cell);
  return { cols, rows, cw, ch, width: Math.max(1500, cols * cw + (cols + 1) * GAP), height: HEAD + rows * (ch + LABEL + GAP) + GAP };
};

const Header: React.FC<{ project: Project }> = ({ project }) => {
  const { safe } = useEdit();
  const look = useLook();
  const s = project.captionStyle;
  const f = look.fonts;
  const swatch = (name: string, hex: string) => (
    <div key={name} style={{ display: "flex", alignItems: "center", gap: 10 }}>
      <div style={{ width: 44, height: 44, borderRadius: 8, background: hex, border: "2px solid #555" }} />
      <div style={{ fontFamily: UI, fontSize: 22, color: INK, lineHeight: 1.15 }}>{name}<br /><span style={{ color: DIM }}>{hex}</span></div>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: GAP, right: GAP, top: 0, height: HEAD, display: "flex", flexDirection: "column", justifyContent: "center", gap: 14 }}>
      <div style={{ fontFamily: UI, fontSize: 44, fontWeight: 700, color: INK }}>Caption design sheet</div>
      <div style={{ display: "flex", gap: 44, alignItems: "center", flexWrap: "wrap" }}>
        <div style={{ ...look.regular, fontSize: 40, color: INK }}>{f.regular.family} {f.regular.weight ?? 400} <span style={{ fontFamily: UI, fontSize: 22, color: DIM }}>regular</span></div>
        <div style={{ ...look.special, fontSize: 40, color: INK }}>{f.special.family} {f.special.weight ?? 400}{f.special.style === "italic" ? " italic" : ""} <span style={{ fontFamily: UI, fontSize: 22, fontStyle: "normal", fontWeight: 400, color: DIM }}>special</span></div>
        {Object.entries(look.palette).map(([k, v]) => swatch(k, v))}
      </div>
      <div style={{ fontFamily: UI, fontSize: 24, color: DIM }}>
        size {s.size} px · line height {s.lineHeight} · up to {s.maxLines} lines · centre y {s.y} · {s.case} · build: {s.build} · special ×{s.specialScale}
        {" · "}hatched = kept clear (top {safe.top}, bottom {safe.bottom}, left {safe.left}, right {safe.right})
      </div>
    </div>
  );
};

const Cells: React.FC<{ project: Project; p: SheetProps }> = ({ project, p }) => {
  const { edit, words, time, safe } = useEdit();
  const { cols, cw, ch } = sheetSize(edit, p);
  return (
    <>
      {p.pages.map((id, i) => {
        const page = edit.captions.find((c) => c.id === id);
        if (!page) return null;
        const frame = Math.max(0, time.wordEndFrame(page.w1) - 1);
        const x = GAP + (i % cols) * (cw + GAP), y = HEAD + Math.floor(i / cols) * (ch + LABEL + GAP);
        const said = words.slice(page.w0, page.w1 + 1).map((w) => captionText(w.w, project.captionStyle)).join(" ");
        return (
          <div key={id} style={{ position: "absolute", left: x, top: y, width: cw }}>
            <div style={{ width: cw, height: ch, overflow: "hidden", position: "relative", background: "#000" }}>
              <div style={{ width: edit.width, height: edit.height, transform: `scale(${p.cell})`, transformOrigin: "0 0", position: "absolute", left: 0, top: 0 }}>
                <Freeze frame={frame}>
                  <ARoll />
                  <Captions style={project.captionStyle} only={id} settled />
                </Freeze>
                {p.guides ? <SafeZones safe={safe} width={edit.width} height={edit.height} /> : null}
              </div>
            </div>
            <div style={{ fontFamily: UI, fontSize: 24, color: INK, marginTop: 10, lineHeight: 1.25, height: LABEL - 10, overflow: "hidden" }}>
              <b>{id}</b> · {page.beat} · {(frame / edit.fps).toFixed(1)} s{(page.special?.length ?? 0) > 0 ? " · special" : ""}<br />
              <span style={{ color: DIM }}>{said}</span>
            </div>
          </div>
        );
      })}
    </>
  );
};

export const CaptionSheet: React.FC<{ project: Project; props: SheetProps }> = ({ project, props }) => (
  <EditProvider edit={project.edit} words={project.words} props={props}>
    <AbsoluteFill style={{ background: PAPER }}>
      <Header project={project} />
      <Cells project={project} p={props} />
    </AbsoluteFill>
  </EditProvider>
);
