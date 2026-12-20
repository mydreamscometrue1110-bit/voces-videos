import React, { useId } from "react";
import { lerp, lerpP, mix, smoothClosed, clamp } from "./lib";

export type CreatureProps = {
  nose: number; // 0 nostril on snout tip -> 1 on top of head
  front: number; // 0 deer leg -> 1 flipper
  hind: number; // 0 legs -> 1 gone
  tail: number; // 0 deer tuft -> 1 flukes
  fur: number; // 0 brown fur -> 1 smooth grey-blue
  body: number; // 0 deer shape -> 1 whale shape
  t: number; // seconds, for idle motion
  swim?: number; // tail swing amount
  antlers?: boolean;
  longTail?: boolean;
  xray?: number; // finger bones
  hip?: number; // hip bone glow
  blubber?: number;
  nostrilGlow?: number;
  shiver?: number;
  walk?: number;
  silhouette?: string; // draw as flat silhouette
  labels?: { nostril?: number; bones?: number; hip?: number; blubber?: number; tail?: number };
};

const DEER_BODY = [
  [175, 150], [265, 132], [365, 138], [425, 172], [412, 242], [300, 258], [190, 248], [150, 200],
];
const WHALE_BODY = [
  [130, 168], [280, 128], [440, 138], [566, 186], [548, 240], [380, 268], [200, 246], [112, 206],
];

const OUT = "#22303a";

const legPath = (base: number[], L: number, w0: number, wm: number, w1: number, ang: number) => {
  // leg pointing down, rotated by ang (deg, positive = backwards/left)
  const a = (ang * Math.PI) / 180;
  const dir = [-Math.sin(a), Math.cos(a)];
  const nrm = [dir[1], -dir[0]];
  const P = (along: number, side: number) => [
    base[0] + dir[0] * along + nrm[0] * side,
    base[1] + dir[1] * along + nrm[1] * side,
  ];
  const pts = [P(-10, w0 / 2), P(L * 0.45, wm / 2), P(L, w1 / 2), P(L + w1 * 0.4, 0), P(L, -w1 / 2), P(L * 0.45, -wm / 2), P(-10, -w0 / 2)];
  return { d: smoothClosed(pts), tip: P(L, 0), P };
};

export const Creature: React.FC<CreatureProps> = (p) => {
  const b = clamp(p.body);
  const furK = clamp(p.fur);
  const pts = DEER_BODY.map((d, i) => lerpP(d, WHALE_BODY[i], b));
  const bodyD = smoothClosed(pts);
  const skin = p.silhouette ?? mix("#b8743d", "#4f74a8", furK);
  const skinDark = p.silhouette ?? mix("#8a5428", "#3b5b88", furK);
  const belly = p.silhouette ?? mix("#f1d9b5", "#d5e1ee", furK);

  // head
  const headC = lerpP([462, 92], [500, 192], b);
  const hrx = lerp(50, 72, b),
    hry = lerp(30, 54, b);
  const snout = [headC[0] + hrx * 0.92, headC[1] + lerp(6, 4, b)];
  const headTop = [headC[0] - hrx * 0.15, headC[1] - hry * 0.97];
  const nostril = lerpP(snout, headTop, clamp(p.nose));
  const eye = lerpP([headC[0] + 8, headC[1] - 9], [headC[0] + 22, headC[1] + 12], b);

  const walk = p.walk ?? 0;
  const sw = Math.sin(p.t * 7) * 14 * walk;

  // legs
  const fr = clamp(p.front);
  const frontLeg = (dx: number, phase: number) =>
    legPath([lerp(392, 440, b) + dx, lerp(228, 238, b)], lerp(125, 115, fr), lerp(30, 46, fr), lerp(22, 62, fr), lerp(11, 14, fr), lerp(phase * sw, 52, fr));
  const hk = 1 - clamp(p.hind);
  const hindLeg = (dx: number, phase: number) =>
    legPath([lerp(205, 210, b) + dx, lerp(228, 232, b)], 125 * hk, 34 * Math.max(hk, 0.15), 22 * hk, 11 * hk, phase * sw + lerp(0, 40, 1 - hk));

  const legsFar = [frontLeg(-26, -1), hindLeg(-24, 1)];
  const legsNear = [frontLeg(0, 1), hindLeg(0, -1)];

  // tail
  const tk = clamp(p.tail);
  const swing = Math.sin(p.t * 6) * 13 * (p.swim ?? 0);
  const tailBase = lerpP([152, 178], [116, 204], b);
  const stockL = lerp(0, 105, tk);
  const fluke = lerp(0, 1, tk);
  const tx = tailBase[0] - stockL;
  const ty = tailBase[1];
  const stockD = `M${tailBase[0] + 10},${ty - 26} Q${tailBase[0] - stockL * 0.5},${ty - 14} ${tx},${ty - 5} L${tx},${ty + 5} Q${tailBase[0] - stockL * 0.5},${ty + 16} ${tailBase[0] + 10},${ty + 26} Z`;
  const flukeD = `M${tx + 6},${ty} C${tx - 20},${ty - 15} ${tx - 50},${ty - 55} ${tx - 78},${ty - 62} C${tx - 60},${ty - 30} ${tx - 50},${ty - 8} ${tx - 30},${ty} C${tx - 50},${ty + 8} ${tx - 60},${ty + 30} ${tx - 78},${ty + 62} C${tx - 50},${ty + 55} ${tx - 20},${ty + 15} ${tx + 6},${ty} Z`;
  const tuftD = p.longTail
    ? `M${tailBase[0] + 6},${tailBase[1] - 6} C${tailBase[0] - 60},${tailBase[1] + 10} ${tailBase[0] - 90},${tailBase[1] + 60} ${tailBase[0] - 120},${tailBase[1] + 40} C${tailBase[0] - 90},${tailBase[1] + 75} ${tailBase[0] - 50},${tailBase[1] + 30} ${tailBase[0] + 6},${tailBase[1] + 10} Z`
    : `M${tailBase[0] + 5},${tailBase[1] - 8} C${tailBase[0] - 18},${tailBase[1] - 40} ${tailBase[0] - 40},${tailBase[1] - 30} ${tailBase[0] - 30},${tailBase[1] - 8} C${tailBase[0] - 25},${tailBase[1] + 4} ${tailBase[0] - 8},${tailBase[1] + 8} ${tailBase[0] + 5},${tailBase[1] + 8} Z`;
  const tuftOp = 1 - tk;

  const earOp = clamp(1 - b * 1.6);
  const antOp = p.antlers ? clamp(1 - b * 2.2) : 0;
  const neckW = lerp(62, 0, clamp(b * 1.3));
  const neckFrom = lerpP([395, 170], [470, 190], b);

  const shiver = (p.shiver ?? 0) * Math.sin(p.t * 60) * 3;

  // all silhouette shapes (drawn twice: outline pass, fill pass)
  const shapes = (mode: "out" | "fill") => {
    const sk = mode === "out" ? OUT : skin;
    const skd = mode === "out" ? OUT : skinDark;
    const sw2 = mode === "out" ? 14 : 0;
    const common = { stroke: mode === "out" ? OUT : "none", strokeWidth: sw2, strokeLinejoin: "round" as const };
    return (
      <g>
        {legsFar.map((l, i) => (hk > 0.02 || i === 0 ? <path key={i} d={l.d} fill={skd} {...common} /> : null))}
        <g transform={`rotate(${swing} ${tailBase[0]} ${tailBase[1]})`}>
          {tk > 0.01 && <path d={stockD} fill={sk} {...common} />}
          {tk > 0.01 && <path d={flukeD} fill={sk} {...common} transform={`translate(${tx} ${ty}) scale(${fluke}) translate(${-tx} ${-ty})`} />}
        </g>
        {tuftOp > 0.02 && <path d={tuftD} fill={sk} opacity={mode === "out" ? tuftOp : tuftOp} {...common} />}
        {neckW > 1 && <line x1={neckFrom[0]} y1={neckFrom[1]} x2={headC[0] - 15} y2={headC[1] + 5} stroke={mode === "out" ? OUT : skin} strokeWidth={neckW + sw2} strokeLinecap="round" />}
        <path d={bodyD} fill={sk} {...common} />
        <ellipse cx={headC[0]} cy={headC[1]} rx={hrx} ry={hry} fill={sk} {...common} />
        {earOp > 0.02 && (
          <g opacity={earOp}>
            <ellipse cx={headC[0] - 30} cy={headC[1] - 34} rx={11} ry={24} transform={`rotate(-35 ${headC[0] - 30} ${headC[1] - 34})`} fill={sk} {...common} />
          </g>
        )}
        {legsNear.map((l, i) => (hk > 0.02 || i === 0 ? <path key={i} d={l.d} fill={sk} {...common} /> : null))}
      </g>
    );
  };

  const fl = legsNear[0];
  const hipPos = [lerp(205, 210, b), lerp(220, 225, b)];
  const lb = p.labels ?? {};
  const cid = "bc" + useId().replace(/:/g, "");

  return (
    <g transform={`translate(0 ${shiver})`}>
      <defs>
        <clipPath id={cid}>
          <path d={bodyD} />
          <ellipse cx={headC[0]} cy={headC[1]} rx={hrx} ry={hry} />
        </clipPath>
      </defs>
      {antOp > 0.01 && (
        <g opacity={antOp} stroke="#6b4423" strokeWidth={8} strokeLinecap="round" fill="none">
          <path d={`M${headC[0] - 12},${headC[1] - 26} L${headC[0] - 22},${headC[1] - 78} M${headC[0] - 19},${headC[1] - 60} L${headC[0] - 2},${headC[1] - 80} M${headC[0] - 21},${headC[1] - 70} L${headC[0] - 42},${headC[1] - 92}`} />
        </g>
      )}
      {shapes("out")}
      {shapes("fill")}
      {!p.silhouette && (
        <g clipPath={`url(#${cid})`}>
          <ellipse cx={lerp(300, 345, b)} cy={lerp(262, 270, b)} rx={lerp(130, 230, b)} ry={lerp(34, 44, b)} fill={belly} />
          {/* fawn spots */}
          <g fill="#fff6e6" opacity={0.85 * (1 - furK)}>
            {[[230, 165], [270, 155], [310, 160], [350, 158], [250, 190], [290, 185], [330, 183], [210, 185]].map(([x, y], i) => (
              <circle key={i} cx={lerp(x, x + 40, b)} cy={y} r={7} />
            ))}
          </g>
          {/* fur strokes */}
          <g stroke="#7a4a22" strokeWidth={4} strokeLinecap="round" opacity={0.55 * (1 - furK)}>
            {Array.from({ length: 14 }).map((_, i) => {
              const x = 180 + i * 17;
              return <line key={i} x1={x} y1={142 + (i % 3) * 3} x2={x - 8} y2={152 + (i % 3) * 3} />;
            })}
          </g>
          {/* blubber */}
          <path d={bodyD} fill="none" stroke="#ffd23f" strokeWidth={46} opacity={0.85 * (p.blubber ?? 0)} />
          {/* whale throat grooves */}
          <g stroke="#9fb3cc" strokeWidth={4} opacity={b * furK}>
            {[0, 1, 2, 3].map((i) => (
              <line key={i} x1={420 + i * 6} y1={238 + i * 6} x2={560 - i * 4} y2={216 + i * 6} />
            ))}
          </g>
        </g>
      )}
      {!p.silhouette && (
        <>
          {/* hooves */}
          <g opacity={1 - fr}>
            <circle cx={fl.tip[0]} cy={fl.tip[1]} r={9} fill="#2b1d14" />
          </g>
          {hk > 0.05 && (
            <g opacity={hk}>
              <circle cx={legsNear[1].tip[0]} cy={legsNear[1].tip[1]} r={9 * hk} fill="#2b1d14" />
            </g>
          )}
          {/* x-ray finger bones */}
          {(p.xray ?? 0) > 0.01 && (
            <g opacity={p.xray} stroke="#ffffff" strokeWidth={6} strokeLinecap="round">
              {[-14, -4, 6, 16].map((s, i) => {
                const a = fl.P(10, s * 0.8),
                  m = fl.P(55, s * 1.4),
                  e = fl.P(100, s * 0.5);
                return <path key={i} d={`M${a[0]},${a[1]} L${m[0]},${m[1]} L${e[0]},${e[1]}`} fill="none" />;
              })}
            </g>
          )}
          {/* hip bone */}
          {(p.hip ?? 0) > 0.01 && (
            <g opacity={p.hip}>
              <circle cx={hipPos[0]} cy={hipPos[1]} r={34} fill="#fff59d" opacity={0.45} />
              <ellipse cx={hipPos[0]} cy={hipPos[1]} rx={18} ry={6} fill="#ffffff" stroke={OUT} strokeWidth={3} transform={`rotate(20 ${hipPos[0]} ${hipPos[1]})`} />
            </g>
          )}
          {/* mouth */}
          <path d={`M${headC[0] + hrx * 0.9},${headC[1] + lerp(10, 22, b)} Q${headC[0] + 10},${headC[1] + lerp(18, 40, b)} ${headC[0] - lerp(0, 40, b)},${headC[1] + lerp(14, 30, b)}`} stroke={OUT} strokeWidth={4} fill="none" opacity={0.8} />
          {/* nostril */}
          {(p.nostrilGlow ?? 0) > 0.01 && <circle cx={nostril[0]} cy={nostril[1]} r={26} fill="#fff59d" opacity={0.55 * (p.nostrilGlow ?? 0)} />}
          <ellipse cx={nostril[0]} cy={nostril[1]} rx={lerp(5, 9, p.nose)} ry={lerp(6, 4, p.nose)} fill={OUT} />
          {/* eye */}
          <circle cx={eye[0]} cy={eye[1]} r={11} fill="#fff" stroke={OUT} strokeWidth={3} />
          <circle cx={eye[0] + 3} cy={eye[1]} r={6} fill="#111" />
          <circle cx={eye[0] + 5} cy={eye[1] - 3} r={2} fill="#fff" />
          {/* labels */}
          <Tag x={nostril[0]} y={nostril[1]} k={lb.nostril ?? 0} text="espiráculo" dx={-60} dy={-95} />
          <Tag x={fl.P(60, 0)[0]} y={fl.P(60, 0)[1]} k={lb.bones ?? 0} text="huesos de dedos" dx={-40} dy={120} />
          <Tag x={hipPos[0]} y={hipPos[1]} k={lb.hip ?? 0} text="cadera" dx={-80} dy={110} />
          <Tag x={300} y={140} k={lb.blubber ?? 0} text="grasa" dx={-10} dy={-110} />
          <Tag x={tx - 40} y={ty} k={lb.tail ?? 0} text="cola" dx={0} dy={-120} />
        </>
      )}
    </g>
  );
};

const Tag: React.FC<{ x: number; y: number; k: number; text: string; dx: number; dy: number }> = ({ x, y, k, text, dx, dy }) => {
  if (k < 0.01) return null;
  const tx = x + dx,
    ty = y + dy;
  const w = text.length * 17 + 30;
  return (
    <g opacity={k}>
      <line x1={x} y1={y} x2={tx} y2={ty} stroke="#fff" strokeWidth={4} strokeDasharray="8 6" />
      <circle cx={x} cy={y} r={6} fill="#fff" />
      <g transform={`translate(${tx} ${ty}) scale(${0.6 + 0.4 * k})`}>
        <rect x={-w / 2} y={-24} width={w} height={48} rx={24} fill="#ffe14d" stroke={OUT} strokeWidth={4} />
        <text x={0} y={10} textAnchor="middle" fontFamily="M800" fontSize={28} fill="#1b1b1b">
          {text}
        </text>
      </g>
    </g>
  );
};
