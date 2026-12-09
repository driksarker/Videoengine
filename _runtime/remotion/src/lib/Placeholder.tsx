// A missing asset is shown as a labelled box, never guessed. It looks like a placeholder on purpose:
// its colours do not come from the look, so it can never pass for design.
import React from "react";
import { Img, OffthreadVideo, getStaticFiles, staticFile } from "remotion";

const HATCH = "repeating-linear-gradient(-45deg, #2b2b2b 0 22px, #3a3a3a 22px 44px)";

export const Placeholder: React.FC<{ label: string; note?: string; style?: React.CSSProperties }> = ({ label, note = "needs from you", style }) => (
  <div style={{ background: HATCH, border: "5px dashed #ff4fa3", boxSizing: "border-box", display: "flex", flexDirection: "column",
    alignItems: "center", justifyContent: "center", gap: 10, padding: 18, overflow: "hidden", textAlign: "center",
    fontFamily: "Consolas, 'Courier New', monospace", color: "#fff", width: "100%", height: "100%", ...style }}>
    <div style={{ fontSize: 24, fontWeight: 700, letterSpacing: "0.14em", color: "#ff4fa3" }}>PLACEHOLDER</div>
    <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.15 }}>{label}</div>
    {note ? <div style={{ fontSize: 24, opacity: 0.8 }}>{note}</div> : null}
  </div>
);

const VIDEO = /\.(mp4|mov|webm|m4v)$/i;

/** True when the file is in the project's public/ folder. */
export const hasAsset = (src: string) => getStaticFiles().some((f) => f.name === src);

/**
 * An image or clip from the project's public/ folder (src like "assets/logo.png"). While the file is not there
 * it draws a Placeholder with the label, the same size, so the layout is real and the gap is plain to see.
 */
export const Asset: React.FC<{ src: string; label: string; note?: string; fit?: "cover" | "contain"; style?: React.CSSProperties }> = ({ src, label, note, fit = "cover", style }) => {
  if (!hasAsset(src)) return <Placeholder label={label} note={note ?? `needs from you: ${src}`} style={style} />;
  const css: React.CSSProperties = { width: "100%", height: "100%", objectFit: fit, display: "block", ...style };
  return VIDEO.test(src) ? <OffthreadVideo src={staticFile(src)} muted style={css} /> : <Img src={staticFile(src)} style={css} />;
};
