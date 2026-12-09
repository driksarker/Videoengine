// Burn-in for drafts and scene clips: time, frame and the beat on screen, so a note can name its moment.
import React from "react";
import { useCurrentFrame } from "remotion";
import { useEdit } from "./context";
import { clock } from "./time";

export const Timecode: React.FC = () => {
  const { edit, time } = useEdit();
  const frame = useCurrentFrame();
  const beat = time.beatAt(frame);
  return (
    <div style={{ position: "absolute", left: 28, top: 28, display: "flex", gap: 18, alignItems: "baseline",
      fontFamily: "Consolas, 'Courier New', monospace", fontWeight: 700, color: "#fff", background: "rgba(0,0,0,0.78)",
      padding: "10px 20px 12px", borderRadius: 10, whiteSpace: "nowrap" }}>
      <span style={{ fontSize: 50 }}>{clock(frame, edit.fps)}</span>
      <span style={{ fontSize: 40, color: "#ffd84a" }}>{beat.id}</span>
      <span style={{ fontSize: 30, opacity: 0.75 }}>f{frame}</span>
    </div>
  );
};
