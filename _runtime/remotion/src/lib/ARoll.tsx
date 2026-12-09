// The speaker: the prepped clip (public/aroll.mp4), filling the frame. A beat's scene may move the camera.
import React from "react";
import { AbsoluteFill, Freeze, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { useEdit } from "./context";

/** A camera position on the A-roll: scale 1 = the full frame; x, y = the point (px) the zoom is about. */
export type Camera = { scale: number; x?: number; y?: number };

export const ARoll: React.FC<{ camera?: Camera; style?: React.CSSProperties }> = ({ camera, style }) => {
  const { edit, props } = useEdit();
  const frame = useCurrentFrame();
  const lastClip = props.clipFrames ? props.clipFrames - 1 : null;
  const cam = camera ?? { scale: 1 };
  const video = (
    <OffthreadVideo
      src={staticFile(edit.aroll)}
      muted
      style={{
        position: "absolute", left: 0, top: 0, width: edit.width, height: edit.height, objectFit: "cover",
        transform: `scale(${cam.scale})`, transformOrigin: `${cam.x ?? edit.width / 2}px ${cam.y ?? edit.height / 2}px`,
        ...style,
      }}
    />
  );
  return (
    <AbsoluteFill>
      {lastClip !== null && frame >= lastClip ? <Freeze frame={lastClip}>{video}</Freeze> : video}
    </AbsoluteFill>
  );
};
