import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  continueRender,
  delayRender,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { Creature } from "./Creature";
import { FPS, L, LINES, WORDS, clamp, lerp, ramp, win, wt } from "./lib";

// ---------- fonts ----------
const fontHandle = delayRender("fonts");
Promise.all(
  [
    ["M900", "m900.woff2"],
    ["M800", "m800.woff2"],
  ].map(async ([fam, file]) => {
    const f = new FontFace(fam, `url(${staticFile(file)})`);
    await f.load();
    document.fonts.add(f);
  }),
).then(() => continueRender(fontHandle));

export const DURATION = Math.ceil((LINES[LINES.length - 1].e + 1.3) * FPS);
const W = 1080,
  H = 1920;
const OUT = "#22303a";

// ---------- key times ----------
const K = {
  sceneB: L(1).s - 0.05,
  dive: [L(4).s - 0.3, L(4).e],
  nose: [L(3).s + 0.2, wt(3, "cabeza")],
  front: [L(5).s + 0.2, wt(5, "remos", true)],
  hind: [L(7).s + 0.2, wt(7, "desaparecer", true)],
  tail: [L(9).s + 0.1, wt(9, "palas", true)],
  fur: [L(11).s + 0.2, wt(11, "grasa", true)],
  twist: L(12).s - 0.05,
  flash: L(13).s - 0.1,
  row: L(15).s,
  back: L(16).s - 0.1,
};

// ---------- backgrounds ----------
const Ocean: React.FC<{ t: number; surface: number; dark?: number }> = ({ t, surface, dark = 0 }) => {
  const wave = Array.from({ length: 28 })
    .map((_, i) => {
      const x = (i / 27) * (W + 80) - 40;
      const y = surface + Math.sin(i * 0.9 + t * 2.2) * 10;
      return `${i === 0 ? "M" : "L"}${x},${y}`;
    })
    .join(" ");
  return (
    <svg width={W} height={H} style={{ position: "absolute" }}>
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#6cc4f5" />
          <stop offset="1" stopColor="#d4f1ff" />
        </linearGradient>
        <linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3cc0e0" />
          <stop offset="0.5" stopColor="#1a7fb0" />
          <stop offset="1" stopColor="#0b3c66" />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill="url(#sky)" />
      <circle cx={860} cy={surface - 330} r={80} fill="#fff6b0" />
      <path d={`${wave} L${W + 40},${H} L-40,${H} Z`} fill="url(#sea)" />
      <path d={wave} stroke="#e9fbff" strokeWidth={8} fill="none" />
      {/* light rays */}
      {[0, 1, 2, 3].map((i) => (
        <polygon
          key={i}
          points={`${150 + i * 260 + Math.sin(t + i) * 20},${surface} ${230 + i * 260 + Math.sin(t + i) * 20},${surface} ${330 + i * 260},${H} ${120 + i * 260},${H}`}
          fill="#ffffff"
          opacity={0.06}
        />
      ))}
      {/* seabed */}
      <path d={`M0,${H - 130} Q200,${H - 190} 420,${H - 140} T820,${H - 150} T1080,${H - 160} L1080,${H} L0,${H} Z`} fill="#e6c98d" />
      <path d={`M90,${H - 150} q-20,-90 10,-160 M120,${H - 150} q30,-70 0,-130`} stroke="#3e9b5a" strokeWidth={14} fill="none" strokeLinecap="round" />
      <path d={`M930,${H - 160} q-25,-110 15,-190 M960,${H - 160} q30,-80 -5,-140`} stroke="#3e9b5a" strokeWidth={14} fill="none" strokeLinecap="round" />
      {/* bubbles */}
      {Array.from({ length: 16 }).map((_, i) => {
        const sp = 60 + (i * 37) % 70;
        const y = H - (((t * sp + i * 173) % (H - surface)) as number);
        const x = (i * 211) % W + Math.sin(t * 2 + i) * 12;
        return y > surface + 20 ? <circle key={i} cx={x} cy={y} r={4 + (i % 4) * 3} fill="none" stroke="#e9fbff" strokeWidth={3} opacity={0.6} /> : null;
      })}
      <rect width={W} height={H} fill="#000" opacity={dark} />
    </svg>
  );
};

const Beach: React.FC<{ t: number; river?: boolean }> = ({ t, river }) => (
  <svg width={W} height={H} style={{ position: "absolute" }}>
    <defs>
      <linearGradient id="sky2" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#6cc4f5" />
        <stop offset="1" stopColor="#d4f1ff" />
      </linearGradient>
    </defs>
    <rect width={W} height={H} fill="url(#sky2)" />
    <circle cx={850} cy={420} r={80} fill="#fff6b0" />
    {river ? (
      <>
        <path d="M0,980 Q300,940 540,980 T1080,960 L1080,1920 L0,1920Z" fill="#7cbf5a" />
        <path d={`M560,1920 C600,1500 640,1250 1080,1120 L1080,1920Z`} fill="#3aa6c9" />
        <path d={`M600,1920 C640,1540 680,1290 1080,1160`} stroke="#d9f6ff" strokeWidth={6} fill="none" opacity={0.6 + 0.2 * Math.sin(t * 3)} />
        {[[160, 980], [330, 960]].map(([x, y], i) => (
          <g key={i}>
            <rect x={x - 12} y={y - 170} width={24} height={175} fill="#7a5230" />
            <circle cx={x} cy={y - 200} r={80} fill="#3f8f3a" />
          </g>
        ))}
      </>
    ) : (
      <>
        <rect y={820} width={W} height={260} fill="#2fb3d6" />
        <path d={`M0,1060 Q270,${1030 + Math.sin(t * 2) * 10} 540,1060 T1080,1060 L1080,1920 L0,1920 Z`} fill="#f0d79c" />
        <path d={`M0,1060 Q270,${1030 + Math.sin(t * 2) * 10} 540,1060 T1080,1060`} stroke="#fff" strokeWidth={10} fill="none" />
        <g transform="translate(130 1060)">
          <path d="M0,0 Q20,-200 -10,-380" stroke="#8a5a34" strokeWidth={26} fill="none" strokeLinecap="round" />
          {[-60, -20, 25, 70, 120].map((a, i) => (
            <ellipse key={i} cx={-10} cy={-380} rx={110} ry={26} fill="#3f9b47" transform={`rotate(${a} -10 -380) translate(80 0)`} />
          ))}
        </g>
      </>
    )}
  </svg>
);

// ---------- captions ----------
const RED = new Set(["problema", "no", "frenan", "fria", "roba", "pez", "pez."]);
const YEL = new Set(["ballena", "ballena.", "espiraculo.", "aletas.", "motor.", "manta.", "cincuenta", "mapache.", "hipopotamo"]);
const n = (s: string) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z.]/g, "");

type Chunk = { words: typeof WORDS; s: number; e: number; big: boolean };
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  let cur: typeof WORDS = [];
  let bigMode = false;
  const flush = () => {
    if (cur.length) out.push({ words: cur, s: cur[0].s, e: cur[cur.length - 1].e, big: bigMode });
    cur = [];
  };
  WORDS.forEach((w, i) => {
    const prev = WORDS[i - 1];
    const startsBig = /^(ese|esa|esas)$/i.test(w.w) && /^(es|son)$/i.test(WORDS[i + 1]?.w ?? "");
    if (startsBig) {
      flush();
      bigMode = true;
    }
    if (prev && prev.line !== w.line) flush();
    cur.push(w);
    const len = cur.map((x) => x.w).join(" ").length;
    const punct = /[.,:?!…]$/.test(w.w);
    if (bigMode) {
      if (/[.]$/.test(w.w)) {
        flush();
        bigMode = false;
      }
    } else if (punct || cur.length >= 3 || len > 15) flush();
  });
  flush();
  // keep chunk on screen until next one
  for (let i = 0; i < out.length; i++) out[i].e = Math.min(out[i + 1]?.s ?? out[i].e + 0.6, out[i].e + 0.6);
  return out;
})();

const Captions: React.FC<{ t: number }> = ({ t }) => {
  const c = CHUNKS.find((x) => t >= x.s - 0.03 && t < x.e);
  if (!c) return null;
  const k = clamp((t - c.s + 0.03) / 0.12);
  const scale = 0.7 + 0.3 * k + (c.big ? 0.08 * Math.sin(k * Math.PI) : 0.06 * Math.sin(k * Math.PI));
  const text = c.big ? c.words.slice(2) : c.words;
  return (
    <div
      style={{
        position: "absolute",
        top: c.big ? 260 : 300,
        width: W,
        padding: "0 70px",
        boxSizing: "border-box",
        textAlign: "center",
        transform: `scale(${scale})`,
        fontFamily: c.big ? "M900" : "M800",
        fontSize: c.big ? 112 : 84,
        lineHeight: 1.1,
        letterSpacing: c.big ? 1 : 0,
        color: "#fff",
        WebkitTextStroke: c.big ? "16px #000" : "13px #000",
        paintOrder: "stroke fill",
        textShadow: "0 8px 0 rgba(0,0,0,0.35)",
      }}
    >
      {text.map((w, i) => {
        const nw = n(w.w);
        const col = RED.has(nw) ? "#ff3b3b" : YEL.has(nw) || c.big ? "#ffe14d" : "#fff";
        const on = t >= w.s - 0.03;
        return (
          <span key={i} style={{ color: col, opacity: on ? 1 : 0.0 }}>
            {(c.big ? w.w.toUpperCase().replace(/[.]/g, "") : w.w.replace(/[.,:]$/, "")) + " "}
          </span>
        );
      })}
    </div>
  );
};

// ---------- bubble (comparison icon) ----------
const Bubble: React.FC<{ t: number; a: number; b: number; x: number; y: number; emoji: string; size?: number; cross?: boolean; sub?: string }> = ({
  t,
  a,
  b,
  x,
  y,
  emoji,
  size = 230,
  cross,
  sub,
}) => {
  if (t < a || t > b) return null;
  const k = Math.min(clamp((t - a) / 0.18), 1 - clamp((t - (b - 0.15)) / 0.15));
  const pop = k < 1 ? k * (1 + 0.25 * Math.sin(k * Math.PI)) : 1;
  return (
    <div
      style={{
        position: "absolute",
        left: x - size / 2,
        top: y - size / 2,
        width: size,
        height: size,
        borderRadius: size,
        background: "#ffffff",
        border: `9px solid ${OUT}`,
        boxShadow: "0 12px 0 rgba(0,0,0,0.25)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontSize: size * 0.55,
        transform: `scale(${pop}) rotate(${Math.sin(t * 3) * 4}deg)`,
        fontFamily: "Noto Color Emoji",
      }}
    >
      {emoji}
      {cross && <div style={{ position: "absolute", fontSize: size * 0.7, color: "#ff2b2b", opacity: 0.9, fontFamily: "M900", WebkitTextStroke: "8px #000", paintOrder: "stroke fill" }}>✕</div>}
      {sub && (
        <div style={{ position: "absolute", bottom: -64, fontFamily: "M900", fontSize: 40, color: "#fff", WebkitTextStroke: "9px #000", paintOrder: "stroke fill", whiteSpace: "nowrap" }}>
          {sub}
        </div>
      )}
    </div>
  );
};

// ---------- evolution meter ----------
const Meter: React.FC<{ t: number; steps: number[] }> = ({ t, steps }) => {
  const names = ["nariz", "aletas", "patas", "cola", "piel"];
  return (
    <div style={{ position: "absolute", top: 120, left: 0, width: W, display: "flex", justifyContent: "center", gap: 14 }}>
      {steps.map((s, i) => (
        <div key={i} style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div
            style={{
              width: 120,
              height: 22,
              borderRadius: 11,
              border: `5px solid ${OUT}`,
              background: `linear-gradient(90deg, #ffe14d ${s * 100}%, rgba(255,255,255,0.7) ${s * 100}%)`,
              transform: `scale(${1 + 0.25 * Math.sin(clamp(s) * Math.PI)})`,
            }}
          />
          <div style={{ fontFamily: "M800", fontSize: 24, color: "#fff", WebkitTextStroke: "6px #000", paintOrder: "stroke fill", marginTop: 4 }}>{names[i]}</div>
        </div>
      ))}
    </div>
  );
};

// ---------- main ----------
export const Main: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;

  const nose = ramp(t, K.nose[0], K.nose[1]);
  const front = ramp(t, K.front[0], K.front[1]);
  const hind = ramp(t, K.hind[0], K.hind[1]);
  const tail = ramp(t, K.tail[0], K.tail[1]);
  const fur = ramp(t, K.fur[0], K.fur[1]);
  const body = (nose + front + hind + tail + fur) / 5;

  let scene: React.ReactNode;
  // camera punch on stage reveals
  const punches = [wt(3, "espiraculo"), wt(5, "aletas"), wt(7, "desaparecer"), wt(9, "motor"), wt(11, "manta"), K.twist];
  const punch = punches.reduce((acc, p) => acc + 0.07 * Math.exp(-Math.pow((t - p) / 0.18, 2)), 0);

  if (t < K.sceneB) {
    // Scene A: deer on the beach
    const zoom = 1 + 0.05 * (t / K.sceneB);
    scene = (
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <Beach t={t} />
        <svg width={W} height={H} style={{ position: "absolute" }}>
          <g transform={`translate(${540 - 330 * 1.55} ${1140 - 200 * 1.55 + Math.sin(t * 3) * 4}) scale(1.55)`}>
            <Creature nose={0} front={0} hind={0} tail={0} fur={0} body={0} t={t} antlers walk={0.2} />
          </g>
        </svg>
      </AbsoluteFill>
    );
  } else if (t < K.flash) {
    // Scene B: the transformation in the sea
    const surface = 700;
    const diveK = ramp(t, K.dive[0], K.dive[1]);
    const twistK = ramp(t, K.twist, K.twist + 0.6);
    const cy = lerp(surface + 95, 1160, diveK) + Math.sin(t * 2.2) * 10;
    const cx = 540 + Math.sin(t * 0.8) * 15;
    const sc = lerp(1.5, 1.55, body) * (1 + punch) * (1 + 0.15 * twistK);
    const shiver = win(t, L(10).s, L(11).s + 0.3, 0.2);
    const zoom = 1 + 0.04 * ((t - K.sceneB) % 4) / 4;
    scene = (
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <Ocean t={t} surface={surface} dark={0.55 * twistK} />
        {/* frost */}
        <AbsoluteFill style={{ boxShadow: `inset 0 0 220px 60px rgba(200,240,255,${0.8 * shiver})` }} />
        <svg width={W} height={H} style={{ position: "absolute" }}>
          <g transform={`translate(${cx - 330 * sc} ${cy - 200 * sc}) scale(${sc})`}>
            <Creature
              nose={nose}
              front={front}
              hind={hind}
              tail={tail}
              fur={fur}
              body={body}
              t={t}
              antlers
              swim={clamp(tail * 1.5) * (0.5 + 0.5 * win(t, wt(9, "arriba"), wt(9, "galopar", true) + 0.3))}
              xray={win(t, wt(5, "dentro"), L(6).s, 0.2)}
              hip={win(t, wt(7, "algunas"), L(8).s, 0.2)}
              blubber={win(t, wt(11, "grasa"), L(12).s, 0.2)}
              nostrilGlow={win(t, wt(3, "espiraculo") - 0.4, L(4).s, 0.2)}
              shiver={shiver}
              walk={win(t, L(4).s, L(5).s) * 1.2}
              labels={{
                nostril: win(t, wt(3, "espiraculo"), L(4).s + 0.4, 0.15),
                bones: win(t, wt(5, "huesos"), L(6).s, 0.15),
                hip: win(t, wt(7, "huesecillo"), L(8).s, 0.15),
                blubber: win(t, wt(11, "grasa"), L(12).s, 0.15),
              }}
            />
          </g>
          <rect x={0} y={surface + Math.sin(t * 2.2) * 6} width={W} height={H} fill="#1f8fc0" opacity={0.28} />
          <path d={`M0,${surface} Q270,${surface - 10} 540,${surface} T1080,${surface}`} stroke="#e9fbff" strokeWidth={6} fill="none" opacity={0.8} />
          {/* up/down arrows for tail */}
          {win(t, wt(9, "arriba"), wt(9, "peces"), 0.15) > 0 && (
            <g opacity={win(t, wt(9, "arriba"), wt(9, "peces"), 0.15)} transform={`translate(${cx - 330 * sc + 40 * sc} ${cy})`}>
              <path d="M0,-200 l-40,60 h25 v280 h30 v-280 h25 z" fill="#ffe14d" stroke={OUT} strokeWidth={7} transform={`translate(0 ${Math.sin(t * 6) * 20})`} />
            </g>
          )}
        </svg>
        <Meter t={t} steps={[nose, front, hind, tail, fur]} />
        <Bubble t={t} a={wt(2, "como")} b={L(3).s} x={800} y={1050} emoji="🤿" />
        <Bubble t={t} a={wt(9, "perro")} b={wt(9, "peces")} x={820} y={1480} emoji="🐕" sub="arriba y abajo" />
        <Bubble t={t} a={wt(9, "peces")} b={L(10).s} x={820} y={1480} emoji="🐟" sub="de lado" />
        <Bubble t={t} a={wt(10, "fria")} b={wt(11, "grasa")} x={820} y={1480} emoji="🥶" />
        {twistK > 0 && (
          <div
            style={{
              position: "absolute",
              top: 1500,
              width: W,
              textAlign: "center",
              fontFamily: "M900",
              fontSize: 120,
              color: "#ffe14d",
              WebkitTextStroke: "16px #000",
              paintOrder: "stroke fill",
              opacity: twistK,
              transform: `scale(${0.6 + 0.4 * twistK})`,
            }}
          >
            ¿?
          </div>
        )}
      </AbsoluteFill>
    );
  } else if (t < K.back) {
    // Scene C: flashback 50 million years ago
    const sep = "sepia(0.55) saturate(1.1) contrast(1.05)";
    const inRow = t >= K.row;
    if (!inRow) {
      const jump = ramp(t, wt(14, "saltaba") - 0.1, wt(14, "agua", true) + 0.2);
      const run = ramp(t, wt(14, "perseguian"), wt(14, "saltaba"));
      const x = lerp(330, 820, jump) + run * 60;
      const y = lerp(1060, 1330, jump) - Math.sin(jump * Math.PI) * 330;
      const sc = 1.05;
      const splash = win(t, wt(14, "esconderse") - 0.1, L(15).s, 0.2);
      scene = (
        <AbsoluteFill style={{ filter: sep }}>
          <Beach t={t} river />
          <svg width={W} height={H} style={{ position: "absolute" }}>
            <g transform={`translate(${x - 330 * sc} ${y - 200 * sc}) scale(${sc}) rotate(${jump * 25 * Math.sin(jump * Math.PI)} 330 200)`}>
              <Creature nose={0} front={0} hind={0} tail={0} fur={0.15} body={0} t={t} longTail walk={jump > 0 && jump < 1 ? 0 : 0.6} />
            </g>
            {splash > 0 &&
              [0, 1, 2, 3, 4, 5, 6].map((i) => (
                <circle key={i} cx={820 + Math.cos(i) * 140 * splash} cy={1360 - Math.abs(Math.sin(i * 1.3)) * 200 * splash} r={18 * (1 - splash * 0.5)} fill="#d9f6ff" opacity={1 - splash * 0.3} />
              ))}
          </svg>
          <Bubble t={t} a={wt(13, "mapache") - 0.15} b={L(14).s} x={830} y={1500} emoji="🦝" sub="tamaño mapache" />
          <Stamp t={t} a={K.flash} text="HACE 50 MILLONES DE AÑOS" />
        </AbsoluteFill>
      );
    } else {
      const stagesP = [0, 0.33, 0.66, 1];
      const lab = ["tierra", "orilla", "río", "mar"];
      const dur = L(15).e - K.row;
      scene = (
        <AbsoluteFill style={{ filter: sep }}>
          <Ocean t={t} surface={-50} />
          <svg width={W} height={H} style={{ position: "absolute" }}>
            {stagesP.map((s, i) => {
              const k = ramp(t, K.row + (i * dur) / 4.2, K.row + (i * dur) / 4.2 + 0.35);
              const y = 640 + i * 300;
              return (
                <g key={i} opacity={k} transform={`translate(${300 + 40} ${y - 100}) scale(${0.62 * (0.8 + 0.2 * k)})`}>
                  <Creature nose={s} front={s} hind={s} tail={s} fur={s} body={s} t={t} longTail={i === 0} swim={s} />
                  <text x={-260} y={220} fontFamily="M900" fontSize={64} fill="#ffe14d" stroke="#000" strokeWidth={14} paintOrder="stroke" textAnchor="middle">
                    {lab[i]}
                  </text>
                </g>
              );
            })}
          </svg>
        </AbsoluteFill>
      );
    }
  } else {
    // Scene D: back to the sea, final whale
    const surface = 700;
    const rise = ramp(t, L(17).s, wt(17, "superficie", true) + 0.3);
    const cy = lerp(1150, surface + 60, rise) + Math.sin(t * 2) * 8;
    const sc = 1.6;
    const spout = Math.max(win(t, wt(17, "sopla") - 0.05, wt(17, "chorro") + 0.6, 0.15), win(t, wt(17, "chorro", true), LINES[17].e + 1.3, 0.2));
    const nos = [540 - 330 * sc + 466 * sc, cy - 200 * sc + 142 * sc];
    scene = (
      <AbsoluteFill>
        <Ocean t={t} surface={surface} />
        <svg width={W} height={H} style={{ position: "absolute" }}>
          <g transform={`translate(${540 - 330 * sc} ${cy - 200 * sc}) scale(${sc})`}>
            <Creature nose={1} front={1} hind={1} tail={1} fur={1} body={1} t={t} swim={0.6} />
          </g>
          {spout > 0 &&
            Array.from({ length: 22 }).map((_, i) => {
              const ph = ((t * 1.6 + i / 22) % 1) as number;
              const ang = -Math.PI / 2 + (((i * 47) % 9) - 4) * 0.09;
              const d = ph * 420 * spout;
              return <circle key={i} cx={nos[0] + Math.cos(ang) * d} cy={nos[1] + Math.sin(ang) * d + ph * ph * 120} r={16 + ph * 22} fill="#ffffff" opacity={(1 - ph) * 0.9 * spout} />;
            })}
        </svg>
        <Bubble t={t} a={wt(16, "pez") - 0.2} b={wt(16, "pariente")} x={820} y={1500} emoji="🐟" cross />
        <Bubble t={t} a={wt(16, "hipopotamo") - 0.15} b={L(17).s} x={290} y={1500} emoji="🦛" />
        <Bubble t={t} a={wt(16, "ciervo") - 0.15} b={L(17).s} x={790} y={1500} emoji="🦌" />
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {scene}
      <Captions t={t} />
      <Flash t={t} times={[K.sceneB, K.flash, K.back]} />
    </AbsoluteFill>
  );
};

const Stamp: React.FC<{ t: number; a: number; text: string }> = ({ t, a, text }) => {
  const k = clamp((t - a - 0.2) / 0.2);
  if (k <= 0) return null;
  return (
    <div
      style={{
        position: "absolute",
        top: 560,
        width: W,
        textAlign: "center",
        fontFamily: "M900",
        fontSize: 64,
        color: "#fff",
        WebkitTextStroke: "12px #000",
        paintOrder: "stroke fill",
        transform: `scale(${lerp(1.6, 1, k)}) rotate(-4deg)`,
        opacity: k,
      }}
    >
      {text}
    </div>
  );
};

const Flash: React.FC<{ t: number; times: number[] }> = ({ t, times }) => {
  const o = times.reduce((acc, x) => Math.max(acc, 1 - Math.abs(t - x) / 0.12), 0);
  return o > 0 ? <AbsoluteFill style={{ background: "#fff", opacity: o * 0.85 }} /> : null;
};

// ---------- audio ----------
export const Sound: React.FC = () => {
  const s = (name: string, at: number, vol = 0.35) => (
    <Sequence key={name + at} from={Math.max(0, Math.round(at * FPS))}>
      <Audio src={staticFile(name)} volume={vol} />
    </Sequence>
  );
  return (
    <>
      <Audio src={staticFile("voz.wav")} />
      {s("whoosh_fast_1.mp3", K.sceneB - 0.15, 0.4)}
      {s("ui_pop_1.mp3", wt(0, "ballena"), 0.4)}
      {s("swish_soft_1.mp3", K.nose[0], 0.3)}
      {s("ui_pop_2.mp3", wt(3, "espiraculo"), 0.45)}
      {s("swish_soft_1.mp3", K.front[0], 0.3)}
      {s("ui_pop_2.mp3", wt(5, "aletas"), 0.45)}
      {s("swish_soft_1.mp3", K.hind[0], 0.3)}
      {s("ui_pop_1.mp3", wt(7, "huesecillo"), 0.4)}
      {s("swish_soft_1.mp3", K.tail[0], 0.3)}
      {s("ui_pop_2.mp3", wt(9, "motor"), 0.45)}
      {s("swish_soft_1.mp3", K.fur[0], 0.3)}
      {s("ui_pop_2.mp3", wt(11, "manta"), 0.45)}
      {s("riser_1.mp3", K.twist - 1.2, 0.3)}
      {s("sub_drop_1.mp3", K.twist, 0.5)}
      {s("whoosh_deep_1.mp3", K.flash - 0.2, 0.4)}
      {s("impact_hit_1.mp3", K.flash + 0.2, 0.35)}
      {s("whoosh_fast_1.mp3", wt(14, "saltaba"), 0.35)}
      {s("whoosh_deep_1.mp3", K.back - 0.2, 0.4)}
      {s("ui_pop_1.mp3", wt(16, "hipopotamo"), 0.4)}
      {s("ui_pop_1.mp3", wt(16, "ciervo"), 0.4)}
      {s("whoosh_fast_1.mp3", wt(17, "sopla"), 0.35)}
    </>
  );
};

export const Ballena: React.FC = () => (
  <AbsoluteFill>
    <Main />
    <Sound />
  </AbsoluteFill>
);
