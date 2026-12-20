import React from "react";
import { AbsoluteFill } from "remotion";

const RED = "#e8141c";
export const AvatarSE: React.FC = () => (
  <AbsoluteFill style={{ background: RED, alignItems: "center", justifyContent: "center" }}>
    <svg width={1080} height={1080} style={{ position: "absolute" }}>
      <g transform="translate(540 560)">
        <path d="M-380,0 Q0,-300 380,0 Q0,300 -380,0 Z" fill="#f4f1ec" />
        <circle r={140} fill="#0b0b0b" />
        <circle cx={45} cy={-45} r={34} fill="#f4f1ec" />
      </g>
    </svg>
    <div style={{ position: "absolute", top: 120, fontFamily: "Anton", fontSize: 150, color: "#0b0b0b" }}>SIN</div>
    <div style={{ position: "absolute", bottom: 90, fontFamily: "Anton", fontSize: 150, color: "#0b0b0b" }}>EXCUSAS</div>
  </AbsoluteFill>
);

export const CoverSE: React.FC = () => (
  <AbsoluteFill style={{ background: "#0b0b0b" }}>
    <svg width={1080} height={1920} style={{ position: "absolute" }}>
      <rect x={0} y={760} width={1080} height={560} fill={RED} />
      <text x={540} y={1180} textAnchor="middle" fontFamily="Anton" fontSize={400} fill="#f4f1ec">2:00</text>
    </svg>
    <div style={{ position: "absolute", top: 260, width: 1080, textAlign: "center", fontFamily: "Anton", fontSize: 170, color: "#f4f1ec", lineHeight: 1 }}>¿SIGUES<br />AQUÍ?</div>
    <div style={{ position: "absolute", top: 1430, width: 1080, textAlign: "center", fontFamily: "Anton", fontSize: 190, color: RED, lineHeight: 1 }}>SUELTA<br />EL MÓVIL</div>
  </AbsoluteFill>
);
