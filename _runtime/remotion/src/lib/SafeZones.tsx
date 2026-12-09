// The format's safe zones, drawn over a frame: the hatched bands are where the apps put their own buttons and text.
import React from "react";
import { AbsoluteFill } from "remotion";
import type { Safe } from "./types";

const HATCH = "repeating-linear-gradient(45deg, rgba(255,40,90,0.26) 0 10px, rgba(255,40,90,0.05) 10px 28px)";
const LINE = "rgba(255,40,90,0.95)";

export const SafeZones: React.FC<{ safe: Safe; width: number; height: number; labels?: boolean }> = ({ safe, width, height, labels = true }) => {
  const band = (style: React.CSSProperties) => <div style={{ position: "absolute", background: HATCH, ...style }} />;
  const tag: React.CSSProperties = {
    position: "absolute", fontFamily: "Consolas, 'Courier New', monospace", fontSize: 30, fontWeight: 700,
    color: "#fff", background: LINE, padding: "4px 12px", whiteSpace: "nowrap",
  };
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {band({ left: 0, top: 0, width, height: safe.top })}
      {band({ left: 0, top: height - safe.bottom, width, height: safe.bottom })}
      {band({ left: 0, top: safe.top, width: safe.left, height: height - safe.top - safe.bottom })}
      {band({ left: width - safe.right, top: safe.top, width: safe.right, height: height - safe.top - safe.bottom })}
      <div style={{ position: "absolute", left: safe.left, top: safe.top, width: width - safe.left - safe.right, height: height - safe.top - safe.bottom,
        border: `4px dashed ${LINE}`, boxSizing: "border-box" }} />
      {labels ? <div style={{ ...tag, left: safe.left, top: safe.top - 46 }}>safe top {safe.top}</div> : null}
      {labels ? <div style={{ ...tag, left: safe.left, top: height - safe.bottom + 6 }}>safe bottom {safe.bottom}</div> : null}
    </AbsoluteFill>
  );
};
