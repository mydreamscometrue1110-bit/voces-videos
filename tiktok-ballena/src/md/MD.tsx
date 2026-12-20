import React from "react";
import { AbsoluteFill, Audio, Sequence, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import timing from "./timing.json";

const fontHandle = delayRender("fonts-md");
Promise.all(
  [
    ["Anton", "anton.woff2"],
    ["M900", "m900.woff2"],
  ].map(async ([fam, file]) => {
    const f = new FontFace(fam, `url(${staticFile(file)})`);
    await f.load();
    document.fonts.add(f);
  }),
).then(() => continueRender(fontHandle));

const FPS = 30;
const W = 1080,
  H = 1920;
const RED = "#e8141c";
const BLK = "#0b0b0b";
const WHT = "#f4f1ec";

type Word = { w: string; line: number; s: number; e: number };
const WORDS = timing.words as Word[];
const LINES = timing.lines as { s: number; e: number; t: string }[];
export const MD_DUR = Math.ceil((LINES[LINES.length - 1].e + 1.6) * FPS);

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp(x), 3);
const back = (x: number) => {
  const t = clamp(x),
    c = 2.2;
  return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2);
};
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const norm = (s: string) =>
  s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9ñ]/g, "");
const wt = (line: number, m: string, end = false) => {
  const w = WORDS.find((x) => x.line === line && norm(x.w).includes(norm(m)));
  if (!w) return LINES[line].s;
  return end ? w.e : w.s;
};
/** scene i is shown from its line start until next line start */
const sceneStart = (i: number) => (i === 0 ? 0 : LINES[i].s - 0.06);
const sceneEnd = (i: number) => (i + 1 < LINES.length ? LINES[i + 1].s - 0.06 : 999);

// ---------- text ----------
type Hl = { [word: string]: "red" | "big" | "redbig" | "stamp" };
const Headline: React.FC<{
  t: number;
  line: number;
  hl?: Hl;
  top?: number;
  size?: number;
  color?: string;
  align?: "left" | "center";
  serif?: boolean;
  upper?: boolean;
  skip?: number;
}> = ({ t, line, hl = {}, top = 170, size = 120, color = WHT, align = "left", serif, upper = true, skip = 0 }) => {
  const words = WORDS.filter((w) => w.line === line).slice(skip);
  return (
    <div
      style={{
        position: "absolute",
        top,
        left: 70,
        right: 70,
        textAlign: align,
        fontFamily: serif ? "Georgia, 'DejaVu Serif', serif" : "Anton",
        fontStyle: serif ? "italic" : "normal",
        fontSize: size,
        lineHeight: 1.02,
        color,
        textTransform: upper ? "uppercase" : "none",
      }}
    >
      {words.map((w, i) => {
        const k = clamp((t - w.s + 0.04) / 0.1);
        const type = hl[norm(w.w)];
        const isRed = type === "red" || type === "redbig";
        const isBig = type === "big" || type === "redbig";
        const sc = k <= 0 ? 0 : back(k);
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              marginRight: size * 0.22,
              color: isRed ? RED : undefined,
              fontSize: isBig ? size * 1.55 : size,
              transform: `scale(${sc}) translateY(${(1 - k) * 30}px)`,
              transformOrigin: "50% 80%",
              opacity: k > 0 ? 1 : 0,
            }}
          >
            {w.w.replace(/[«»]/g, "")}
          </span>
        );
      })}
    </div>
  );
};

// ---------- reusable drawings ----------
const Stick: React.FC<{ x: number; y: number; s?: number; c?: string; pose?: "stand" | "arms" | "run" | "sit"; t: number }> = ({ x, y, s = 1, c = BLK, pose = "stand", t }) => {
  const sw = 9;
  const run = Math.sin(t * 14) * 30;
  const arms =
    pose === "arms"
      ? "M0,-150 L-60,-230 M0,-150 L60,-230"
      : pose === "run"
        ? `M0,-150 L${-40 + run / 2},-100 M0,-150 L${40 - run / 2},-110`
        : "M0,-150 L-35,-90 M0,-150 L35,-90";
  const legs = pose === "run" ? `M0,-80 L${-30 + run},0 M0,-80 L${30 - run},0` : pose === "sit" ? "M0,-80 L50,-80 L50,0" : "M0,-80 L-30,0 M0,-80 L30,0";
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} stroke={c} strokeWidth={sw} strokeLinecap="round" fill="none">
      <circle cx={0} cy={-195} r={26} />
      <path d={`M0,-169 L0,-80 ${arms} ${legs}`} />
    </g>
  );
};

const Burst: React.FC<{ t: number; x: number; y: number; c: string; n?: number }> = ({ t, x, y, c, n = 18 }) => (
  <g transform={`translate(${x} ${y}) rotate(${t * 20})`}>
    {Array.from({ length: n }).map((_, i) => (
      <rect key={i} x={260} y={-10} width={420} height={20} fill={c} transform={`rotate(${(360 / n) * i})`} />
    ))}
  </g>
);

const Stamp: React.FC<{ t: number; a: number; text: string; x: number; y: number; rot?: number; size?: number; color?: string }> = ({ t, a, text, x, y, rot = -8, size = 150, color = RED }) => {
  const k = clamp((t - a) / 0.15);
  if (k <= 0) return null;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${lerp(2.2, 1, easeOut(k))})`} opacity={k}>
      <rect x={-text.length * size * 0.27 - 40} y={-size * 0.78} width={text.length * size * 0.54 + 80} height={size * 1.12} fill="none" stroke={color} strokeWidth={14} />
      <text textAnchor="middle" y={size * 0.18} fontFamily="Anton" fontSize={size} fill={color}>
        {text}
      </text>
    </g>
  );
};

// ---------- scenes ----------
type SceneFn = (t: number) => { bg: string; el: React.ReactNode; shake?: number };
const SVG: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <svg width={W} height={H} style={{ position: "absolute" }}>
    {children}
  </svg>
);
const Poster: React.FC<{ t: number; k: number; x: number; y: number; s?: number }> = ({ t, k, x, y, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s * (k ? back(k) : 0)}) rotate(-3)`}>
    <rect x={-330} y={-430} width={660} height={860} fill={WHT} />
    <rect x={-330} y={-430} width={660} height={170} fill={RED} />
    <text textAnchor="middle" y={-305} fontFamily="Anton" fontSize={130} fill={WHT}>MISSING</text>
    <rect x={-200} y={-230} width={400} height={360} fill="#ddd" />
    <circle cx={0} cy={-110} r={70} fill={BLK} />
    <path d="M-130,130 Q-130,-10 0,-20 Q130,-10 130,130 Z" fill={BLK} />
    <text textAnchor="middle" y={-80} fontFamily="Anton" fontSize={90} fill={WHT}>?</text>
    <text textAnchor="middle" y={215} fontFamily="Anton" fontSize={90} fill={BLK}>YOUR DISCIPLINE</text>
    <text textAnchor="middle" y={300} fontFamily="Anton" fontSize={50} fill={RED}>LAST SEEN: JAN 2</text>
    <text textAnchor="middle" y={370} fontFamily="M900" fontSize={30} fill="#555">IF FOUND, STAND UP.</text>
    <circle cx={-300} cy={-400} r={14} fill="#888" />
    <circle cx={300} cy={-400} r={14} fill="#888" />
  </g>
);
const Checked: React.FC<{ t: number; a: number; label: string; result: string; emoji: string }> = ({ t, a, label, result, emoji }) => {
  const k = clamp((t - a) / 0.2);
  const rk = clamp((t - a - 0.9) / 0.15);
  return (
    <>
      <div style={{ position: "absolute", top: 760, width: W, display: "flex", justifyContent: "center", opacity: k, transform: `scale(${k ? back(k) : 0})` }}>
        <div style={{ width: 420, height: 420, borderRadius: 60, background: WHT, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 260, fontFamily: "Noto Color Emoji" }}>{emoji}</div>
      </div>
      <SVG>
        <g transform={`translate(${720 + Math.sin(t * 3) * 120} ${900 + Math.cos(t * 2.4) * 80})`} opacity={k}>
          <circle r={90} fill="none" stroke={RED} strokeWidth={22} />
          <line x1={64} y1={64} x2={180} y2={180} stroke={RED} strokeWidth={30} strokeLinecap="round" />
        </g>
        <text x={540} y={1360} textAnchor="middle" fontFamily="Anton" fontSize={90} fill={WHT}>{label}</text>
        <Stamp t={t} a={a + 0.9} text={result} x={540} y={1580} size={150} />
        {rk > 0 && <></>}
      </SVG>
    </>
  );
};
const Tape: React.FC<{ y: number; rot: number; t: number }> = ({ y, rot, t }) => (
  <g transform={`translate(540 ${y}) rotate(${rot})`}>
    <rect x={-800} y={-45} width={1600} height={90} fill="#ffd400" />
    {Array.from({ length: 8 }).map((_, i) => (
      <text key={i} x={-760 + i * 400 - ((t * 120) % 400)} y={22} fontFamily="Anton" fontSize={56} fill={BLK}>DO NOT SNOOZE</text>
    ))}
  </g>
);

const S: SceneFn[] = [
  // 0 hook
  (t) => {
    const k = clamp(t / 0.25);
    return {
      bg: BLK,
      shake: 1.2,
      el: (
        <>
          <SVG>
            <circle cx={540} cy={1150} r={600} fill={t % 0.5 < 0.25 ? "#3a0003" : "#00103a"} opacity={0.8} />
            <Poster t={t} k={k} x={540} y={1200} s={0.95} />
          </SVG>
          <div style={{ position: "absolute", top: 120, left: 60, right: 60, fontFamily: "Anton", fontSize: 120, lineHeight: 1, color: WHT, textAlign: "center" }}>
            YOUR DISCIPLINE <span style={{ color: RED }}>IS MISSING.</span>
          </div>
        </>
      ),
    };
  },
  // 1 last seen
  (t) => {
    const items: [string, string][] = [["january", "📍 JAN 2"], ["shoes", "👟 SHOES ON"], ["bottle", "💧 BOTTLE FULL"]];
    return {
      bg: WHT,
      el: (
        <>
          {items.map(([w, label], i) => {
            const k = clamp((t - wt(1, w)) / 0.2);
            return (
              <div key={i} style={{ position: "absolute", top: 700 + i * 300, left: 120, right: 120, height: 220, background: i === 0 ? RED : BLK, color: WHT, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Anton", fontSize: 110, transform: `rotate(${(i - 1) * 2}deg) scale(${k ? back(k) : 0})` }}>
                <span style={{ fontFamily: "Noto Color Emoji", marginRight: 20 }}>{label.split(" ")[0]}</span>
                {label.split(" ").slice(1).join(" ")}
              </div>
            );
          })}
          <div style={{ position: "absolute", top: 260, width: W, textAlign: "center", fontFamily: "Anton", fontSize: 140, color: BLK }}>LAST SEEN:</div>
        </>
      ),
    };
  },
  // 2 then nothing - flatline
  (t) => {
    const a = LINES[2].s;
    const p = clamp((t - a) / 1.2);
    const pts = Array.from({ length: 60 }).map((_, i) => {
      const x = 60 + i * 16;
      const y = i < 18 ? 1150 - (i % 6 === 3 ? 260 : i % 6 === 4 ? -120 : 0) : 1150;
      return `${i ? "L" : "M"}${x},${y}`;
    });
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <path d={pts.join(" ")} stroke={RED} strokeWidth={12} fill="none" strokeDasharray={2400} strokeDashoffset={2400 * (1 - p)} />
          </SVG>
          <Headline t={t} line={2} size={170} align="center" top={420} hl={{ nothing: "red" }} />
        </>
      ),
    };
  },
  // 3 no workouts...
  (t) => {
    const items: [string, string][] = [["workouts", "WORKOUTS"], ["early", "EARLY MORNINGS"], ["progress", "PROGRESS"]];
    return {
      bg: RED,
      el: (
        <SVG>
          {items.map(([w, label], i) => {
            const k = clamp((t - wt(3, w)) / 0.15);
            return k > 0 ? (
              <g key={i} transform={`translate(540 ${700 + i * 300}) scale(${back(k)})`}>
                <text textAnchor="middle" y={40} fontFamily="Anton" fontSize={130} fill={WHT}>{label}</text>
                <line x1={-420} y1={0} x2={lerp(-420, 420, clamp((t - wt(3, w) - 0.15) / 0.2))} y2={0} stroke={BLK} strokeWidth={22} />
                <text x={-470} y={45} textAnchor="middle" fontFamily="Anton" fontSize={120} fill={BLK}>0</text>
              </g>
            ) : null;
          })}
        </SVG>
      ),
    };
  },
  // 4 gym
  (t) => ({ bg: BLK, el: (<><Checked t={t} a={LINES[4].s} label="THE GYM" result="NOT THERE" emoji="🏋️" /><Headline t={t} line={4} size={110} /></>) }),
  // 5 goals list
  (t) => ({ bg: BLK, el: (<><Checked t={t} a={LINES[5].s} label="YOUR GOALS LIST" result="DUST" emoji="📋" /><Headline t={t} line={5} size={110} /></>) }),
  // 6 bank
  (t) => {
    const k = clamp((t - wt(6, "bank")) / 0.8);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <rect x={190} y={800} width={700} height={460} rx={40} fill={WHT} />
            <text x={540} y={900} textAnchor="middle" fontFamily="M900" fontSize={44} fill="#777">AVAILABLE BALANCE</text>
            <text x={540} y={1090} textAnchor="middle" fontFamily="Anton" fontSize={190} fill={RED}>${(lerp(1200, 3.12, easeOut(k))).toFixed(2)}</text>
            <Stamp t={t} a={wt(6, "ask")} text="DON'T ASK" x={540} y={1520} size={150} />
          </SVG>
          <Headline t={t} line={6} size={100} hl={{ ask: "red" }} />
        </>
      ),
    };
  },
  // 7 interrogation lamp
  (t) => ({
    bg: BLK,
    el: (
      <>
        <SVG>
          <path d={`M540,560 L${200 + Math.sin(t * 2) * 30},1800 L${880 + Math.sin(t * 2) * 30},1800 Z`} fill="#fff7c0" opacity={0.18} />
          <path d="M440,560 L640,560 L600,480 L480,480 Z" fill={WHT} />
          <rect x={300} y={1500} width={480} height={30} fill={WHT} />
          <rect x={440} y={1530} width={20} height={300} fill={WHT} />
          <rect x={620} y={1530} width={20} height={300} fill={WHT} />
          <Stick x={540} y={1500} t={t} s={1.2} c={WHT} pose="sit" />
        </SVG>
        <Headline t={t} line={7} size={110} top={700} align="center" hl={{ where: "red", directly: "red" }} />
      </>
    ),
  }),
  // 8 WHERE IS IT
  (t) => {
    const k = clamp((t - LINES[8].s) / 0.12);
    return {
      bg: RED,
      shake: 3.2,
      el: (
        <SVG>
          <Burst t={t} x={540} y={980} c={BLK} n={26} />
          <g transform={`translate(540 980) scale(${k ? back(k) : 0})`}>
            <text textAnchor="middle" y={-110} fontFamily="Anton" fontSize={280} fill={WHT}>WHERE</text>
            <text textAnchor="middle" y={250} fontFamily="Anton" fontSize={280} fill={BLK}>IS IT?!</text>
          </g>
        </SVG>
      ),
    };
  },
  // 9 I'll tell you where
  (t) => ({ bg: BLK, el: <Headline t={t} line={9} size={170} top={700} align="center" hl={{ where: "red" }} /> }),
  // 10 under blanket
  (t) => {
    const lift = easeOut((t - wt(10, "blanket")) / 0.5);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <defs>
              <radialGradient id="dglow"><stop offset="0" stopColor="#ffd400" stopOpacity={0.9} /><stop offset="1" stopColor="#ffd400" stopOpacity={0} /></radialGradient>
            </defs>
            <circle cx={540} cy={1420} r={330 * lift} fill="url(#dglow)" />
            <g transform={`translate(540 1430) scale(${0.6 + 0.4 * lift})`} opacity={lift}>
              <path d="M0,-150 L130,-80 L130,40 Q130,130 0,180 Q-130,130 -130,40 L-130,-80 Z" fill="#ffd400" stroke={BLK} strokeWidth={10} />
              <text textAnchor="middle" y={40} fontFamily="Anton" fontSize={64} fill={BLK}>DISCIPLINE</text>
            </g>
            <g transform={`translate(${lerp(0, 700, lift)} ${-lerp(0, 300, lift)}) rotate(${lift * 25} 540 1400)`}>
              <path d="M140,1250 Q540,1150 940,1250 L960,1620 Q540,1580 120,1620 Z" fill={RED} stroke={BLK} strokeWidth={10} />
            </g>
            {[["snoozes", "5 SNOOZES", 300, 1700], ["scrolling", "3H SCROLLING", 760, 1760]].map(([w, label, x, y], i) => {
              const k = clamp((t - wt(10, w as string)) / 0.15);
              return k > 0 ? (
                <g key={i} transform={`translate(${x} ${y}) rotate(${i ? 5 : -5}) scale(${back(k)})`}>
                  <rect x={-220} y={-60} width={440} height={120} fill={WHT} />
                  <text textAnchor="middle" y={35} fontFamily="Anton" fontSize={84} fill={BLK}>{label}</text>
                </g>
              ) : null;
            })}
          </SVG>
          <Headline t={t} line={10} size={94} hl={{ blanket: "redbig" }} />
        </>
      ),
    };
  },
  // 11 you left it there
  (t) => ({
    bg: WHT,
    shake: t > wt(11, "left") ? 1.2 : 0,
    el: (
      <>
        <SVG>
          {Array.from({ length: 6 }).map((_, i) => {
            const k = clamp((t - LINES[11].s - i * 0.15) / 0.1);
            return <ellipse key={i} cx={300 + i * 100 + (i % 2) * 30} cy={1500 - i * 60 + (i % 2) * 40} rx={28} ry={46} fill={BLK} opacity={k} transform={`rotate(60 ${300 + i * 100} ${1500 - i * 60})`} />;
          })}
        </SVG>
        <Headline t={t} line={11} color={BLK} size={140} hl={{ you: "red", left: "redbig" }} />
      </>
    ),
  }),
  // 12 nobody tells you
  (t) => ({
    bg: BLK,
    el: (
      <>
        <SVG>
          <g transform="translate(540 1300)">
            <rect x={-260} y={-180} width={520} height={360} rx={20} fill={WHT} />
            <path d="M-260,-180 L0,40 L260,-180" stroke={BLK} strokeWidth={14} fill="none" />
            <circle cx={0} cy={60} r={50} fill={RED} />
            <text textAnchor="middle" y={84} fontFamily="Anton" fontSize={64} fill={WHT}>!</text>
          </g>
          <text x={540} y={1620} textAnchor="middle" fontFamily="Anton" fontSize={70} fill={RED}>CLASSIFIED</text>
        </SVG>
        <Headline t={t} line={12} size={120} hl={{ nobody: "redbig" }} />
      </>
    ),
  }),
  // 13 go get it
  (t) => {
    const k = easeOut((t - wt(13, "get")) / 0.6);
    return {
      bg: RED,
      el: (
        <>
          <SVG>
            <Stick x={lerp(250, 650, k)} y={1700} t={t} s={1.3} c={WHT} pose={k > 0 && k < 1 ? "run" : "stand"} />
            <g transform="translate(860 1560)">
              <path d="M0,-110 L90,-55 L90,30 Q90,90 0,125 Q-90,90 -90,30 L-90,-55 Z" fill="#ffd400" stroke={BLK} strokeWidth={8} />
            </g>
          </SVG>
          <Headline t={t} line={13} size={100} hl={{ get: "big", go: "big" }} color={WHT} />
        </>
      ),
    };
  },
  // 14 one rep one page one cold shower
  (t) => {
    const items: [string, string, string][] = [["rep", "🏋️", "ONE REP"], ["page", "📖", "ONE PAGE"], ["shower", "🚿", "ONE COLD SHOWER"]];
    return {
      bg: BLK,
      el: (
        <>
          {items.map(([w, em, label], i) => {
            const k = clamp((t - wt(14, w)) / 0.2);
            return (
              <div key={i} style={{ position: "absolute", top: 450 + i * 400, left: 90, display: "flex", alignItems: "center", gap: 50, opacity: k > 0 ? 1 : 0, transform: `translateX(${(1 - easeOut(k)) * 140}px)` }}>
                <div style={{ width: 260, height: 260, borderRadius: 40, background: i === 2 ? RED : WHT, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 160, fontFamily: "Noto Color Emoji" }}>{em}</div>
                <div style={{ fontFamily: "Anton", fontSize: 110, color: WHT, maxWidth: 560, lineHeight: 1 }}>{label}</div>
              </div>
            );
          })}
        </>
      ),
    };
  },
  // 15 bring it home
  (t) => {
    const k = easeOut((t - LINES[15].s) / 0.9);
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1400)">
              <path d="M-300,0 L0,-260 L300,0 L300,320 L-300,320 Z" fill={BLK} />
              <rect x={-70} y={140} width={140} height={180} fill={RED} />
            </g>
            <g transform={`translate(${lerp(120, 540, k)} ${lerp(1700, 1330, k)}) scale(${lerp(0.6, 1, k)})`}>
              <path d="M0,-90 L75,-45 L75,25 Q75,75 0,100 Q-75,75 -75,25 L-75,-45 Z" fill="#ffd400" stroke={BLK} strokeWidth={8} />
            </g>
          </SVG>
          <Headline t={t} line={15} color={BLK} size={130} hl={{ home: "redbig" }} />
        </>
      ),
    };
  },
  // 16 so stand up
  (t) => {
    const up = t > wt(16, "up") - 0.05;
    return {
      bg: BLK,
      shake: up ? 1.4 : 0,
      el: (
        <>
          <SVG>
            <Stick x={540} y={1650} t={t} s={2.2} c={WHT} pose={up ? "arms" : "sit"} />
            <rect x={0} y={1650} width={W} height={16} fill={WHT} />
          </SVG>
          <Headline t={t} line={16} size={240} align="center" hl={{ up: "red" }} />
        </>
      ),
    };
  },
  // 17 case closes
  (t) => {
    const hit = clamp((t - wt(17, "floor")) / 0.2);
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1300) rotate(-2)">
              <rect x={-340} y={-260} width={680} height={520} fill="#e9d6a8" stroke={BLK} strokeWidth={8} />
              <rect x={-340} y={-320} width={260} height={70} fill="#e9d6a8" stroke={BLK} strokeWidth={8} />
              <text x={-300} y={-140} fontFamily="M900" fontSize={46} fill={BLK}>CASE #0102</text>
              <text x={-300} y={-60} fontFamily="M900" fontSize={36} fill="#444">SUBJECT: YOUR DISCIPLINE</text>
            </g>
            <Stamp t={t} a={wt(17, "floor")} text="CASE CLOSED" x={540} y={1380} size={140} />
            {hit > 0 && <Tape y={1750} rot={-4} t={t} />}
          </SVG>
          <Headline t={t} line={17} color={BLK} size={100} hl={{ feet: "red", floor: "redbig" }} />
        </>
      ),
    };
  },
  // 18 MOVE
  (t) => {
    const k = clamp((t - LINES[18].s) / 0.1);
    return {
      bg: RED,
      shake: 3.4,
      el: (
        <SVG>
          <Burst t={t} x={540} y={960} c={BLK} n={28} />
          <text x={540} y={1130} textAnchor="middle" fontFamily="Anton" fontSize={460} fill={WHT} transform={`translate(540 960) scale(${k ? back(k) : 0}) translate(-540 -960)`}>MOVE!</text>
        </SVG>
      ),
    };
  },
  // 19 follow
  (t) => {
    const k = clamp((t - LINES[19].s) / 0.25);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <Tape y={420} rot={-6} t={t} />
            <Tape y={1650} rot={5} t={t} />
          </SVG>
          <div style={{ position: "absolute", top: 760, left: 120, right: 120, height: 260, borderRadius: 50, background: RED, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Anton", fontSize: 170, color: WHT, transform: `scale(${k ? back(k) : 0})` }}>FOLLOW</div>
          <Headline t={t} line={19} top={1100} size={100} align="center" skip={1} hl={{ yours: "redbig" }} />
        </>
      ),
    };
  },
];

export const MD: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  let i = LINES.findIndex((_, j) => t >= sceneStart(j) && t < sceneEnd(j));
  if (i < 0) i = LINES.length - 1;
  const sc = S[i](t);
  const inK = clamp((t - sceneStart(i)) / 0.12);
  const shakeAmt = (sc.shake ?? 0) * 10 * Math.max(0.25, 1 - (t - sceneStart(i)) / 0.6);
  const sx = Math.sin(t * 73) * shakeAmt,
    sy = Math.cos(t * 61) * shakeAmt;
  return (
    <AbsoluteFill style={{ background: sc.bg, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translate(${sx}px, ${sy}px) scale(${lerp(1.12, 1, easeOut(inK)) + 0.02 * ((t - sceneStart(i)) / 3)})` }}>{sc.el}</AbsoluteFill>
      {/* vignette + grain */}
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.45) 100%)" }} />
      <AbsoluteFill style={{ background: "#fff", opacity: inK < 1 ? 0.35 * (1 - inK) : 0 }} />
      <AlarmaSound />
    </AbsoluteFill>
  );
};

const AlarmaSound: React.FC = () => {
  const s = (name: string, at: number, vol = 0.35) => (
    <Sequence key={name + at} from={Math.max(0, Math.round(at * FPS))} durationInFrames={90}>
      <Audio src={staticFile(name)} volume={vol} />
    </Sequence>
  );
  const shouts = [0, 8, 11, 16, 18];
  return (
    <>
      <Audio src={staticFile("md/voz.wav")} />
      {LINES.map((l, i) => (i === 0 ? null : s(i % 2 ? "whoosh_fast_1.mp3" : "swish_soft_1.mp3", l.s - 0.12, 0.22)))}
      {shouts.map((i) => s(i % 2 ? "impact_hit_1.mp3" : "impact_hit_2.mp3", LINES[i].s, 0.3))}
      {s("sub_drop_1.mp3", LINES[8].s, 0.5)}
      {s("sub_drop_1.mp3", LINES[18].s, 0.55)}
      {s("ui_pop_2.mp3", LINES[4].s + 0.9, 0.4)}
      {s("ui_pop_2.mp3", LINES[5].s + 0.9, 0.4)}
      {s("ui_pop_1.mp3", wt(6, "ask"), 0.4)}
      {s("impact_hit_1.mp3", wt(17, "floor"), 0.45)}
    </>
  );
};
