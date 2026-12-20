import React from "react";
import { AbsoluteFill } from "remotion";
import { Creature } from "./Creature";

const txt = (size: number, color = "#fff"): React.CSSProperties => ({
  fontFamily: "M900", fontSize: size, color, WebkitTextStroke: `${size / 6}px #000`, paintOrder: "stroke fill", textAlign: "center", lineHeight: 1.05,
});

export const Avatar: React.FC = () => (
  <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 40%, #7fd6ff, #1a7fb0 70%, #0b3c66)" }}>
    <svg width={1080} height={1080}>
      <g transform="translate(110 260) scale(1.4)">
        <Creature nose={0.5} front={0.5} hind={0.4} tail={0.6} fur={0.5} body={0.5} t={0} antlers swim={0} />
      </g>
    </svg>
    <div style={{ position: "absolute", top: 120, width: 1080, ...txt(150, "#ffe14d") }}>¿Y SI…?</div>
  </AbsoluteFill>
);

export const Cover: React.FC = () => (
  <AbsoluteFill style={{ background: "linear-gradient(#6cc4f5 0%, #d4f1ff 36%, #3cc0e0 36%, #0b3c66 100%)" }}>
    <svg width={1080} height={1920} style={{ position: "absolute" }}>
      <g transform="translate(60 520) scale(1.3)">
        <Creature nose={0} front={0} hind={0} tail={0} fur={0} body={0} t={0} antlers />
      </g>
      <g transform="translate(20 1180) scale(1.55)">
        <Creature nose={1} front={1} hind={1} tail={1} fur={1} body={1} t={0} />
      </g>
      <path d="M800,820 l-50,0 l0,220 l-40,0 l65,90 l65,-90 l-40,0 z" fill="#ffe14d" stroke="#22303a" strokeWidth={10} />
    </svg>
    <div style={{ position: "absolute", top: 150, width: 1080, ...txt(110) }}>SI TU CIERVO<br />VIVIERA EN EL MAR</div>
    <div style={{ position: "absolute", top: 1650, width: 1080, ...txt(96, "#ffe14d") }}>…YA PASÓ</div>
  </AbsoluteFill>
);
