import React from "react";
import { AbsoluteFill } from "remotion";
const RED = "#e8141c";
export const AvatarEN: React.FC = () => (
  <AbsoluteFill style={{ background: "#0b0b0b", alignItems: "center", justifyContent: "center" }}>
    <div style={{ width: 860, height: 860, borderRadius: 430, background: RED, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: "Anton", color: "#f4f1ec", lineHeight: 0.95 }}>
      <div style={{ fontSize: 210 }}>WAKE</div>
      <div style={{ fontSize: 210, color: "#0b0b0b" }}>UP!</div>
    </div>
  </AbsoluteFill>
);
export const CoverEN: React.FC = () => (
  <AbsoluteFill style={{ background: "#0b0b0b", fontFamily: "Anton", color: "#f4f1ec", textAlign: "center" }}>
    <div style={{ position: "absolute", top: 280, width: 1080, fontSize: 170, lineHeight: 1 }}>STILL IN<br />BED?</div>
    <div style={{ position: "absolute", top: 820, width: 1080, height: 380, background: RED, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 190, whiteSpace: "nowrap", transform: "rotate(-5deg)" }}>YOU'RE LOSING</div>
    <div style={{ position: "absolute", top: 1420, width: 1080, fontSize: 130, color: RED, lineHeight: 1 }}>WATCH THIS<br />FIRST</div>
  </AbsoluteFill>
);
