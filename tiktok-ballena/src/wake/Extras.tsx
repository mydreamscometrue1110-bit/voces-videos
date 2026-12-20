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

export const AvatarBed: React.FC = () => {
  const W = "#f4f1ec";
  return (
    <AbsoluteFill style={{ background: "#050505" }}>
      <svg width={1080} height={1080}>
        <defs>
          <radialGradient id="faceglow" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0" stopColor="#cfe9ff" stopOpacity={0.75} />
            <stop offset="0.45" stopColor="#7fb8ff" stopOpacity={0.25} />
            <stop offset="1" stopColor="#7fb8ff" stopOpacity={0} />
          </radialGradient>
        </defs>
        {/* glow around face and phone */}
        <ellipse cx={420} cy={470} rx={330} ry={260} fill="url(#faceglow)" />
        {/* bed */}
        <g stroke={W} strokeWidth={16} strokeLinecap="round" fill="none">
          <path d="M150,760 L150,440 M150,640 L930,640 L930,760 M930,640 L930,560" />
        </g>
        {/* pillow */}
        <rect x={175} y={560} width={190} height={70} rx={35} fill={W} />
        {/* blanket */}
        <path d="M430,520 Q600,490 910,520 Q930,560 910,620 L430,620 Z" fill="#e8141c" />
        {/* stickman: head on pillow, arm up holding phone */}
        <g stroke={W} strokeWidth={14} strokeLinecap="round" fill="none">
          <circle cx={290} cy={520} r={48} fill="#050505" />
          <path d="M335,545 L440,560" />
          <path d="M360,550 L410,470 L380,405" />
        </g>
        {/* phone */}
        <g transform="translate(372 375) rotate(-30)">
          <rect x={-42} y={-70} width={84} height={140} rx={14} fill="#111" stroke={W} strokeWidth={8} />
          <rect x={-32} y={-58} width={64} height={116} rx={6} fill="#dff1ff" />
        </g>
        {/* lit face: eyes wide open */}
        <circle cx={278} cy={510} r={8} fill={W} />
        <circle cx={306} cy={500} r={8} fill={W} />
        {/* time */}
        <text x={540} y={300} textAnchor="middle" fontFamily="Anton" fontSize={150} fill="#e8141c">3:07 AM</text>
      </svg>
    </AbsoluteFill>
  );
};
