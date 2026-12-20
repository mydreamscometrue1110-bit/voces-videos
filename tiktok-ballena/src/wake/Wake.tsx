import React from "react";
import { AbsoluteFill, Audio, Sequence, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import timing from "./timing.json";

const fontHandle = delayRender("fonts-wake");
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
export const WAKE_DUR = Math.ceil((LINES[LINES.length - 1].e + 1.6) * FPS);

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

const Bed: React.FC<{ x: number; y: number; c?: string; blanket?: number; t: number; sleeper?: boolean }> = ({ x, y, c = WHT, blanket = 1, t, sleeper = true }) => (
  <g transform={`translate(${x} ${y})`} stroke={c} strokeWidth={10} strokeLinecap="round" fill="none">
    <path d="M-300,0 L-300,-170 M-300,-60 L300,-60 L300,0 M300,-60 L300,-110" />
    {sleeper && (
      <>
        <circle cx={-230} cy={-95} r={26} />
        <path d="M-200,-90 L120,-90" />
      </>
    )}
    <path d={`M${lerp(300, -180, blanket)},-130 L280,-130 Q300,-110 280,-70 L${lerp(300, -180, blanket)},-70 Z`} fill={RED} stroke="none" opacity={blanket > 0.02 ? 1 : 0} />
    {sleeper && (
      <text x={-200} y={-170 - Math.abs(Math.sin(t * 2)) * 30} fill={c} stroke="none" fontFamily="Anton" fontSize={60}>
        z z z
      </text>
    )}
  </g>
);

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
const Phone: React.FC<{ x: number; y: number; s?: number; glow?: number; children?: React.ReactNode; rot?: number }> = ({ x, y, s = 1, glow = 0, children, rot = 0 }) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    {glow > 0 && (
      <>
        <defs>
          <radialGradient id="pglow">
            <stop offset="0" stopColor="#bfe3ff" stopOpacity={0.45} />
            <stop offset="1" stopColor="#bfe3ff" stopOpacity={0} />
          </radialGradient>
        </defs>
        <ellipse rx={560} ry={680} fill="url(#pglow)" opacity={glow} />
      </>
    )}
    <rect x={-170} y={-320} width={340} height={640} rx={44} fill="#151515" stroke={WHT} strokeWidth={10} />
    <rect x={-145} y={-290} width={290} height={580} rx={26} fill={glow > 0 ? "#dff1ff" : "#000"} />
    {children}
  </g>
);
const Digital: React.FC<{ x: number; y: number; size: number; text: string; color: string; blink?: boolean; t: number }> = ({ x, y, size, text, color, blink, t }) => (
  <text x={x} y={y} textAnchor="middle" fontFamily="Anton" fontSize={size} fill={color} opacity={blink && Math.sin(t * 8) < -0.3 ? 0.35 : 1}>
    {text}
  </text>
);

const S: SceneFn[] = [
  // 0 hook
  (t) => {
    const lk = clamp((t - wt(0, "losing")) / 0.12);
    return {
      bg: BLK,
      shake: t > wt(0, "losing") ? 1.4 : 0,
      el: (
        <>
          <SVG>
            <Bed x={560} y={1520} c={WHT} t={t} blanket={1} />
            <Phone x={330} y={1300} s={0.32} glow={1} rot={-15} />
            {lk > 0 && (
              <g transform={`translate(540 1000) scale(${back(lk)}) rotate(-6)`}>
                <rect x={-400} y={-130} width={800} height={240} fill={RED} />
                <text textAnchor="middle" y={75} fontFamily="Anton" fontSize={210} fill={WHT}>LOSING</text>
              </g>
            )}
          </SVG>
          <div style={{ position: "absolute", top: 160, left: 70, right: 70, fontFamily: "Anton", fontSize: 128, lineHeight: 1.02, color: WHT }}>
            IF YOU'RE WATCHING THIS <span style={{ color: RED }}>IN BED…</span>
          </div>
        </>
      ),
    };
  },
  // 1 someone with half your talent
  (t) => {
    const hk = easeOut((t - wt(1, "half")) / 0.5);
    const up = t > wt(1, "up");
    return {
      bg: RED,
      el: (
        <>
          <SVG>
            <Digital x={540} y={900} size={170} text="5:00 AM" color={BLK} t={t} />
            <text x={540} y={1060} textAnchor="middle" fontFamily="Anton" fontSize={56} fill={WHT}>TALENT</text>
            <rect x={240} y={1090} width={600} height={50} rx={25} fill="none" stroke={BLK} strokeWidth={8} />
            <rect x={250} y={1100} width={580 * 0.5 * hk} height={30} rx={15} fill={WHT} />
            <Stick x={540} y={1700} t={t} s={1.4} c={BLK} pose={up ? "arms" : "sit"} />
          </SVG>
          <Headline t={t} line={1} size={100} hl={{ half: "big", up: "big" }} color={WHT} />
        </>
      ),
    };
  },
  // 2 already x3
  (t) => {
    const tags: [string, string][] = [["training", "TRAINING"], ["building", "BUILDING"], ["ahead", "AHEAD OF YOU"]];
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            {tags.map(([w, label], i) => {
              const k = clamp((t - wt(2, w)) / 0.15);
              return k > 0 ? (
                <g key={i} transform={`translate(540 ${900 + i * 260}) rotate(${(i - 1) * 3}) scale(${back(k)})`}>
                  <rect x={-380} y={-95} width={760} height={190} fill={i === 2 ? RED : WHT} />
                  <text textAnchor="middle" y={55} fontFamily="Anton" fontSize={130} fill={i === 2 ? WHT : BLK}>{label}</text>
                </g>
              ) : null;
            })}
          </SVG>
          <div style={{ position: "absolute", top: 230, width: W, textAlign: "center", fontFamily: "Anton", fontSize: 150, color: WHT }}>ALREADY.</div>
        </>
      ),
    };
  },
  // 3 negotiating with a pillow
  (t) => {
    const q = clamp((t - wt(3, "negotiating")) / 0.25);
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform={`translate(540 1350) rotate(${Math.sin(t * 2) * 3})`}>
              <rect x={-330} y={-170} width={660} height={340} rx={150} fill="#fff" stroke={BLK} strokeWidth={14} />
              <circle cx={-90} cy={-20} r={16} fill={BLK} />
              <circle cx={90} cy={-20} r={16} fill={BLK} />
              <path d="M-70,60 q70,50 140,0" stroke={BLK} strokeWidth={12} fill="none" strokeLinecap="round" />
            </g>
            {q > 0 && (
              <g transform={`translate(560 950) scale(${back(q)})`}>
                <rect x={-360} y={-100} width={720} height={180} rx={40} fill={BLK} />
                <path d="M-40,80 L0,150 L40,80" fill={BLK} />
                <text textAnchor="middle" y={25} fontFamily="Georgia, serif" fontStyle="italic" fontSize={66} fill={WHT}>“5 more minutes?”</text>
              </g>
            )}
          </SVG>
          <Headline t={t} line={3} color={BLK} size={110} hl={{ pillow: "redbig", you: "red" }} />
        </>
      ),
    };
  },
  // 4 GET UP
  (t) => {
    const ws = WORDS.filter((w) => w.line === 4);
    return {
      bg: RED,
      shake: 3,
      el: (
        <SVG>
          <Burst t={t} x={540} y={960} c="#c50f16" n={24} />
          {ws.map((w, i) => {
            const k = clamp((t - w.s) / 0.1);
            return (
              <text key={i} x={540} y={820 + i * 560} textAnchor="middle" fontFamily="Anton" fontSize={i ? 560 : 400} fill={i ? WHT : BLK} transform={`translate(540 ${700 + i * 500}) scale(${k ? back(k) : 0}) translate(-540 ${-700 - i * 500})`}>
                {w.w.replace(/[.!]/g, "").toUpperCase() + (i ? "!" : ".")}
              </text>
            );
          })}
        </SVG>
      ),
    };
  },
  // 5 feet on the floor
  (t) => {
    const k = easeOut((t - wt(5, "feet")) / 0.25);
    const imp = clamp((t - wt(5, "floor")) / 0.3);
    return {
      bg: BLK,
      shake: t > wt(5, "floor") ? 1.2 : 0,
      el: (
        <>
          <SVG>
            <rect x={0} y={1600} width={W} height={20} fill={WHT} />
            {[-1, 1].map((sd) => (
              <g key={sd} transform={`translate(${540 + sd * 150} ${lerp(1150, 1600, k)})`}>
                <rect x={-40} y={-380} width={80} height={330} fill={WHT} />
                <path d={`M-50,-60 L50,-60 Q${sd * 0 + 160},-40 150,0 L-50,0 Z`} fill={WHT} transform={sd < 0 ? "scale(-1 1)" : undefined} />
              </g>
            ))}
            {imp > 0 && imp < 1 &&
              [-1, 1].map((sd) => [0, 1, 2].map((i) => <line key={sd + "" + i} x1={540 + sd * 340} y1={1580 - i * 40} x2={540 + sd * (380 + 120 * imp)} y2={1560 - i * 70 - 40 * imp} stroke={RED} strokeWidth={10} strokeLinecap="round" opacity={1 - imp} />))}
          </SVG>
          <Headline t={t} line={5} size={100} hl={{ motivation: "red", feet: "redbig", floor: "redbig" }} />
        </>
      ),
    };
  },
  // 6 feelings lie
  (t) => {
    const needle = Math.sin(t * 5) * 60;
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1400)">
              <path d="M-330,0 A330,330 0 0,1 330,0" stroke={BLK} strokeWidth={30} fill="none" />
              <text x={-330} y={80} textAnchor="middle" fontFamily="Anton" fontSize={50} fill={BLK}>MEH</text>
              <text x={330} y={80} textAnchor="middle" fontFamily="Anton" fontSize={50} fill={BLK}>HYPED</text>
              <line x1={0} y1={0} x2={0} y2={-280} stroke={RED} strokeWidth={16} strokeLinecap="round" transform={`rotate(${needle})`} />
              <circle r={30} fill={BLK} />
            </g>
            <Stamp t={t} a={wt(6, "lie")} text="LIARS" x={540} y={1700} size={150} />
          </SVG>
          <Headline t={t} line={6} color={BLK} size={120} hl={{ lie: "redbig" }} />
        </>
      ),
    };
  },
  // 7 discipline grid
  (t) => {
    const a = LINES[7].s;
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            {Array.from({ length: 28 }).map((_, i) => {
              const x = 180 + (i % 7) * 120,
                y = 900 + Math.floor(i / 7) * 150;
              const k = clamp((t - a - i * 0.05) / 0.15);
              return (
                <g key={i} transform={`translate(${x} ${y})`}>
                  <rect x={-48} y={-48} width={96} height={96} rx={12} fill="none" stroke="#444" strokeWidth={6} />
                  <path d="M-25,0 L-5,22 L28,-24" stroke={RED} strokeWidth={14} fill="none" strokeLinecap="round" strokeDasharray={90} strokeDashoffset={90 * (1 - k)} />
                </g>
              );
            })}
            <text x={540} y={1560} textAnchor="middle" fontFamily="Anton" fontSize={70} fill={WHT}>RAIN. TIRED. SAD. DOESN'T MATTER.</text>
          </SVG>
          <Headline t={t} line={7} size={120} hl={{ discipline: "redbig" }} />
        </>
      ),
    };
  },
  // 8 next monday x52
  (t) => {
    const n = Math.round(lerp(1, 52, clamp((t - wt(8, "monday")) / (LINES[8].e - wt(8, "monday")))));
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1300)">
              <rect x={-300} y={-260} width={600} height={520} rx={30} fill="#fff" stroke={BLK} strokeWidth={12} />
              <rect x={-300} y={-260} width={600} height={140} rx={30} fill={RED} />
              <text textAnchor="middle" y={-162} fontFamily="Anton" fontSize={76} fill={WHT}>NEXT MONDAY</text>
              <text textAnchor="middle" y={160} fontFamily="Anton" fontSize={300} fill={BLK}>×{n}</text>
            </g>
          </SVG>
          <Headline t={t} line={8} color={BLK} size={110} hl={{ next: "red", monday: "red" }} />
        </>
      ),
    };
  },
  // 9 FIFTY-TWO
  (t) => {
    const k = clamp((t - LINES[9].s) / 0.12);
    return {
      bg: RED,
      shake: 3,
      el: (
        <SVG>
          <Burst t={t} x={540} y={980} c={BLK} n={24} />
          <text x={540} y={1190} textAnchor="middle" fontFamily="Anton" fontSize={640} fill={WHT} transform={`translate(540 980) scale(${k ? back(k) : 0}) translate(-540 -980)`}>52</text>
          <text x={540} y={1580} textAnchor="middle" fontFamily="Anton" fontSize={110} fill={BLK}>TIMES</text>
        </SVG>
      ),
    };
  },
  // 10 trash
  (t) => {
    const a = LINES[10].s;
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            {Array.from({ length: 7 }).map((_, i) => {
              const ph = clamp((t - a - i * 0.3) / 0.8);
              if (ph <= 0) return null;
              return (
                <g key={i} transform={`translate(${540 + Math.sin(i * 2) * 200 * (1 - ph)} ${lerp(650, 1350, ph * ph)}) rotate(${i * 50 + ph * 200}) scale(${1 - ph * 0.4})`} opacity={ph < 0.95 ? 1 : 0}>
                  <rect x={-90} y={-80} width={180} height={160} rx={12} fill="#fff" />
                  <rect x={-90} y={-80} width={180} height={50} rx={12} fill={RED} />
                  <text textAnchor="middle" y={60} fontFamily="Anton" fontSize={60} fill={BLK}>MON</text>
                </g>
              );
            })}
            <g transform="translate(540 1500)">
              <path d="M-200,-120 L200,-120 L160,260 L-160,260 Z" fill="#2a2a2a" stroke={WHT} strokeWidth={10} />
              <rect x={-240} y={-160} width={480} height={50} rx={10} fill={WHT} />
              {[-80, 0, 80].map((x) => <line key={x} x1={x} y1={-60} x2={x * 0.85} y2={210} stroke={WHT} strokeWidth={8} />)}
            </g>
          </SVG>
          <Headline t={t} line={10} size={100} hl={{ year: "red", trash: "redbig" }} />
        </>
      ),
    };
  },
  // 11 NOT TODAY
  (t) => ({
    bg: WHT,
    shake: 2,
    el: (
      <>
        <SVG>
          <Stamp t={t} a={LINES[11].s + 0.05} text="NOT TODAY" x={540} y={1050} size={210} rot={-6} />
        </SVG>
      </>
    ),
  }),
  // 12 open your eyes, hard thing first
  (t) => {
    const k = easeOut((t - wt(12, "open")) / 0.5);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1350)">
              <path d="M-420,0 Q0,-300 420,0 Q0,300 -420,0 Z" fill={WHT} />
              <circle r={150} fill={BLK} />
              <circle cx={50} cy={-50} r={34} fill={WHT} />
              <path d={`M-440,0 Q0,${lerp(300, -330, k)} 440,0 Q0,-340 -440,0 Z`} fill={BLK} />
              <path d={`M-420,0 Q0,${lerp(290, -300, k)} 420,0`} stroke={WHT} strokeWidth={12} fill="none" />
            </g>
          </SVG>
          <Headline t={t} line={12} size={100} hl={{ hard: "redbig", first: "red" }} />
        </>
      ),
    };
  },
  // 13 routine checklist
  (t) => {
    const items: [string, string, string][] = [["cold", "💧", "COLD WATER"], ["bed", "🛏️", "BED MADE"], ["phone", "📵", "PHONE DOWN"]];
    return {
      bg: RED,
      el: (
        <>
          {items.map(([w, em, label], i) => {
            const k = clamp((t - wt(13, w)) / 0.2);
            return (
              <div key={i} style={{ position: "absolute", top: 520 + i * 360, left: 110, display: "flex", alignItems: "center", gap: 50, opacity: k > 0 ? 1 : 0, transform: `translateX(${(1 - easeOut(k)) * 120}px)` }}>
                <div style={{ width: 230, height: 230, borderRadius: 40, background: WHT, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 140, fontFamily: "Noto Color Emoji" }}>{em}</div>
                <div style={{ fontFamily: "Anton", fontSize: 110, color: WHT }}>{label}</div>
              </div>
            );
          })}
        </>
      ),
    };
  },
  // 14 person you want to become
  (t) => {
    const k = easeOut((t - wt(14, "person")) / 1.2);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <defs>
              <radialGradient id="aura">
                <stop offset="0" stopColor={RED} stopOpacity={0.8} />
                <stop offset="1" stopColor={RED} stopOpacity={0} />
              </radialGradient>
            </defs>
            <circle cx={540} cy={1300} r={lerp(100, 520, k)} fill="url(#aura)" />
            <Stick x={540} y={1600} t={t} s={2} c={WHT} pose="arms" />
          </SVG>
          <Headline t={t} line={14} size={110} hl={{ become: "redbig" }} />
        </>
      ),
    };
  },
  // 15 other side of the blanket
  (t) => {
    const k = easeOut((t - wt(15, "blanket") + 0.1) / 0.5);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <circle cx={540} cy={1300} r={480} fill={RED} opacity={0.35} />
            <Stick x={540} y={1600} t={t} s={2} c={WHT} pose="arms" />
            <g transform={`translate(${lerp(0, -1100, k)} 0)`}>
              <path d={`M80,700 Q540,${660 + Math.sin(t * 3) * 20} 1000,700 L1000,1750 Q540,1700 80,1750 Z`} fill={RED} stroke={BLK} strokeWidth={10} />
              {[250, 420, 590, 760].map((x) => <line key={x} x1={x} y1={720} x2={x} y2={1730} stroke="#b00f15" strokeWidth={10} />)}
            </g>
          </SVG>
          <Headline t={t} line={15} size={100} hl={{ waiting: "red", blanket: "redbig" }} />
        </>
      ),
    };
  },
  // 16 stop scrolling
  (t) => {
    const stop = t > wt(16, "scrolling");
    const off = stop ? 0 : (t * 900) % 300;
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <defs>
              <clipPath id="feed2"><rect x={330} y={700} width={420} height={1000} rx={40} /></clipPath>
            </defs>
            <g clipPath="url(#feed2)">
              {Array.from({ length: 6 }).map((_, i) => (
                <g key={i} transform={`translate(540 ${640 + i * 300 - off})`}>
                  <rect x={-190} y={0} width={380} height={280} rx={20} fill={i % 2 ? "#1f1f1f" : "#333"} />
                  <path d="M-25,110 L35,140 L-25,170 Z" fill={WHT} />
                </g>
              ))}
            </g>
            <rect x={330} y={700} width={420} height={1000} rx={40} fill="none" stroke={WHT} strokeWidth={10} />
            <Stamp t={t} a={wt(16, "scrolling")} text="STOP" x={540} y={1200} size={230} />
          </SVG>
          <Headline t={t} line={16} size={140} hl={{ scrolling: "redbig" }} />
        </>
      ),
    };
  },
  // 17 stand up
  (t) => {
    const up = t > wt(17, "up") - 0.05;
    return {
      bg: WHT,
      shake: up ? 1.5 : 0,
      el: (
        <>
          <SVG>
            <Stick x={540} y={1650} t={t} s={2.2} c={BLK} pose={up ? "arms" : "sit"} />
            <rect x={0} y={1650} width={W} height={16} fill={BLK} />
          </SVG>
          <Headline t={t} line={17} color={BLK} size={260} align="center" hl={{ up: "red" }} />
        </>
      ),
    };
  },
  // 18 take your spot back
  (t) => {
    const k = clamp((t - LINES[18].s) / 0.4);
    return {
      bg: RED,
      shake: 2.5,
      el: (
        <>
          <SVG>
            <Burst t={t} x={540} y={1300} c="#c50f16" n={24} />
            <g transform={`translate(540 ${lerp(1900, 1500, easeOut(k))})`}>
              <rect x={-170} y={0} width={340} height={420} fill={BLK} />
              <text textAnchor="middle" y={250} fontFamily="Anton" fontSize={220} fill={WHT}>1</text>
              <rect x={-470} y={150} width={300} height={270} fill="#1a1a1a" />
              <rect x={170} y={220} width={300} height={200} fill="#1a1a1a" />
            </g>
            <Stick x={540} y={lerp(1900, 1500, easeOut(k))} t={t} s={1.8} c={WHT} pose="arms" />
          </SVG>
          <Headline t={t} line={18} size={150} align="center" hl={{ spot: "big", back: "big" }} color={WHT} />
        </>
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
          <div style={{ position: "absolute", top: 700, left: 120, right: 120, height: 260, borderRadius: 50, background: RED, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Anton", fontSize: 170, color: WHT, transform: `scale(${k ? back(k) : 0})` }}>
            FOLLOW
          </div>
          <Headline t={t} line={19} top={1080} size={110} align="center" skip={1} hl={{ louder: "redbig" }} />
        </>
      ),
    };
  },
];

export const Wake: React.FC = () => {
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
  const shouts = [0, 4, 9, 11, 17, 18];
  return (
    <>
      <Audio src={staticFile("wake/voz.wav")} />
      {LINES.map((l, i) => (i === 0 ? null : s(i % 2 ? "whoosh_fast_1.mp3" : "swish_soft_1.mp3", l.s - 0.12, 0.22)))}
      {shouts.map((i) => s(i % 2 ? "impact_hit_1.mp3" : "impact_hit_2.mp3", LINES[i].s, 0.3))}
      {s("sub_drop_1.mp3", LINES[4].s, 0.5)}
      {s("sub_drop_1.mp3", LINES[18].s, 0.55)}
      {s("ui_pop_1.mp3", wt(0, "losing"), 0.45)}
      {s("ui_pop_2.mp3", wt(6, "lie"), 0.4)}
      {s("ui_pop_2.mp3", wt(16, "scrolling"), 0.4)}
    </>
  );
};
