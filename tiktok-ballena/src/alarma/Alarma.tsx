import React from "react";
import { AbsoluteFill, Audio, Sequence, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import timing from "./timing.json";

const fontHandle = delayRender("fonts-alarma");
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
export const ALARMA_DUR = Math.ceil((LINES[LINES.length - 1].e + 1.6) * FPS);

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

const Clock: React.FC<{ t: number; x: number; y: number; r?: number; ring?: boolean }> = ({ t, x, y, r = 150, ring }) => {
  const sh = ring ? Math.sin(t * 60) * 7 : 0;
  return (
    <g transform={`translate(${x + sh} ${y}) rotate(${ring ? Math.sin(t * 45) * 6 : 0})`}>
      <circle cx={-r * 0.62} cy={-r * 0.82} r={r * 0.32} fill={RED} />
      <circle cx={r * 0.62} cy={-r * 0.82} r={r * 0.32} fill={RED} />
      <circle r={r} fill={BLK} stroke={WHT} strokeWidth={14} />
      <circle r={r * 0.82} fill="none" stroke={RED} strokeWidth={10} />
      <line x1={0} y1={0} x2={0} y2={-r * 0.6} stroke={WHT} strokeWidth={12} strokeLinecap="round" />
      <line x1={0} y1={0} x2={r * 0.4} y2={0} stroke={WHT} strokeWidth={12} strokeLinecap="round" />
      <path d={`M${-r * 0.6},${r * 0.9} l-30,40 M${r * 0.6},${r * 0.9} l30,40`} stroke={WHT} strokeWidth={14} strokeLinecap="round" />
      {ring &&
        [0, 1, 2].map((i) => (
          <path key={i} d={`M${r + 30 + i * 30},${-60} q30,60 0,120 M${-r - 30 - i * 30},${-60} q-30,60 0,120`} stroke={WHT} strokeWidth={9} fill="none" opacity={0.5 + 0.5 * Math.sin(t * 20 + i)} />
        ))}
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
  // 0 ¿sabes qué hora es?
  (t) => ({
    bg: BLK,
    shake: 1,
    el: (
      <>
        <SVG>
          <Phone x={540} y={1250} glow={1}>
            <Digital x={0} y={40} size={150} text="02:00" color={BLK} t={t} />
          </Phone>
          <Stick x={540} y={1760} t={t} s={0.8} c={WHT} />
        </SVG>
        <Headline t={t} line={0} hl={{ hora: "redbig", tu: "red" }} />
      </>
    ),
  }),
  // 1 2 AM
  (t) => ({
    bg: RED,
    shake: 2,
    el: (
      <>
        <SVG>
          <Burst t={t} x={540} y={1100} c="#c50f16" />
          <Digital x={540} y={1260} size={420} text="2:00" color={WHT} blink t={t} />
          <Digital x={540} y={1440} size={130} text="A.M." color={BLK} t={t} />
        </SVG>
        <Headline t={t} line={1} hl={{ aqui: "redbig", sigues: "big" }} size={115} color={BLK} />
      </>
    ),
  }),
  // 2 brillo
  (t) => {
    const bk = easeOut((t - wt(2, "brillo")) / 0.5);
    const ck = easeOut((t - wt(2, "cara")) / 0.6);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <g transform="translate(540 980)">
              <text x={-360} y={20} fontFamily="Anton" fontSize={64} fill={WHT}>☀</text>
              <rect x={-280} y={-14} width={600} height={28} rx={14} fill="#333" />
              <rect x={-280} y={-14} width={600 * bk} height={28} rx={14} fill={RED} />
              <circle cx={-280 + 600 * bk} cy={0} r={34} fill={WHT} />
              <text x={0} y={110} textAnchor="middle" fontFamily="Anton" fontSize={80} fill={RED}>{Math.round(bk * 100)}%</text>
            </g>
            <g transform="translate(0 1480)">
              <circle cx={lerp(200, 430, ck)} cy={0} r={110} fill="none" stroke={WHT} strokeWidth={12} />
              <circle cx={lerp(240, 470, ck)} cy={-20} r={14} fill={WHT} />
              <rect x={640} y={-200} width={40} height={400} rx={12} fill={WHT} />
              <rect x={648} y={-180} width={24} height={360} fill="#cfe8ff" />
              <path d={`M${lerp(330, 560, ck)},170 L630,170`} stroke={RED} strokeWidth={8} />
              <text x={lerp(430, 590, ck)} y={250} textAnchor="middle" fontFamily="Anton" fontSize={70} fill={RED}>10 CM</text>
            </g>
          </SVG>
          <Headline t={t} line={2} size={88} hl={{ maximo: "red", diez: "redbig" }} />
        </>
      ),
    };
  },
  // 3 uno más
  (t) => {
    const n = Math.round(lerp(1, 40, clamp((t - wt(3, "eso")) / (LINES[3].e - wt(3, "eso")))));
    return {
      bg: BLK,
      el: (
        <>
          <div style={{ position: "absolute", top: 260, width: W, textAlign: "center", fontFamily: "Georgia, serif", fontStyle: "italic", fontSize: 100, color: WHT, opacity: clamp((t - LINES[3].s) / 0.2) }}>
            “Uno más y me duermo.”
          </div>
          <SVG>
            <Phone x={540} y={1250} glow={1}>
              <path d="M-50,-70 L70,0 L-50,70 Z" fill={BLK} />
              <text x={0} y={230} textAnchor="middle" fontFamily="Anton" fontSize={56} fill={RED}>VÍDEO {n}</text>
            </Phone>
          </SVG>
          <Headline t={t} line={3} top={1640} size={84} skip={5} align="center" hl={{ cuarenta: "redbig" }} />
        </>
      ),
    };
  },
  // 4 ¡cuarenta!
  (t) => {
    const k = clamp((t - LINES[4].s) / 0.12);
    return {
      bg: RED,
      shake: 3,
      el: (
        <SVG>
          <Burst t={t} x={540} y={980} c={BLK} n={24} />
          <text x={540} y={1180} textAnchor="middle" fontFamily="Anton" fontSize={640} fill={WHT} transform={`translate(540 980) scale(${k ? back(k) : 0}) translate(-540 -980)`}>40</text>
          <text x={540} y={1560} textAnchor="middle" fontFamily="Anton" fontSize={120} fill={BLK}>VÍDEOS</text>
        </SVG>
      ),
    };
  },
  // 5 descansando? NO
  (t) => {
    const drain = easeOut((t - LINES[5].s) / 1.2);
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1200)">
              <rect x={-300} y={-140} width={560} height={280} rx={30} fill="none" stroke={BLK} strokeWidth={16} />
              <rect x={268} y={-55} width={40} height={110} rx={10} fill={BLK} />
              <rect x={-275} y={-115} width={510 * (1 - drain * 0.95)} height={230} rx={14} fill={drain > 0.7 ? RED : BLK} />
            </g>
            <Stamp t={t} a={wt(5, "no")} text="NO" x={540} y={1620} size={260} />
          </SVG>
          <Headline t={t} line={5} color={BLK} hl={{ descansando: "redbig" }} />
        </>
      ),
    };
  },
  // 6 cerebro tragando basura
  (t) => ({
    bg: BLK,
    el: (
      <>
        <SVG>
          <g transform="translate(540 1300)">
            <path d="M-260,60 C-330,-120 -170,-260 -20,-220 C80,-290 300,-210 270,-40 C330,60 230,170 120,150 C40,220 -120,200 -160,140 C-240,170 -300,120 -260,60 Z" fill="#f2a3b4" stroke={WHT} strokeWidth={10} />
            <path d="M-150,-120 q60,40 0,100 M20,-180 q-40,80 30,140 M160,-110 q-60,50 10,120" stroke="#b9506a" strokeWidth={10} fill="none" />
            <path d="M-80,170 Q0,240 80,170 Q0,300 -80,170Z" fill={BLK} />
          </g>
          {Array.from({ length: 8 }).map((_, i) => {
            const ph = (t * 1.4 + i / 8) % 1;
            return (
              <g key={i} transform={`translate(${540 + Math.sin(i * 2.1) * 260 * (1 - ph)} ${1700 - ph * 300}) rotate(${i * 40 + t * 200}) scale(${1 - ph * 0.7})`} opacity={1 - ph * 0.6}>
                <rect x={-45} y={-70} width={90} height={140} rx={14} fill={i % 2 ? RED : WHT} />
                <path d="M-15,-20 L22,0 L-15,20Z" fill={BLK} />
              </g>
            );
          })}
          <Digital x={540} y={1000} size={110} text="3 HORAS" color={RED} t={t} />
        </SVG>
        <Headline t={t} line={6} size={96} hl={{ basura: "redbig", masticar: "red" }} />
      </>
    ),
  }),
  // 7 despertador
  (t) => ({
    bg: BLK,
    shake: t > wt(7, "despertador") ? 0.8 : 0,
    el: (
      <>
        <SVG>
          <Clock t={t} x={540} y={1200} r={220} ring={t > wt(7, "suena")} />
        </SVG>
        <Headline t={t} line={7} hl={{ despertador: "redbig" }} size={120} />
      </>
    ),
  }),
  // 8 zombi
  (t) => {
    const q = clamp((t - wt(8, "dices")) / 0.25);
    return {
      bg: WHT,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1350)" stroke={BLK} strokeWidth={12} strokeLinecap="round" fill="none">
              <circle r={200} fill="#cfe6c4" />
              <path d="M-110,-60 l60,60 M-50,-60 l-60,60 M50,-60 l60,60 M110,-60 l-60,60" />
              <path d="M-90,90 q90,-40 180,0" />
              <path d="M-140,-10 q30,40 70,10 M70,0 q30,30 70,-10" stroke="#7a5aa0" strokeWidth={8} />
            </g>
            {q > 0 && (
              <g transform={`translate(560 820) scale(${back(q)})`}>
                <rect x={-420} y={-110} width={840} height={200} rx={40} fill="#fff" stroke={BLK} strokeWidth={8} />
                <path d="M-40,90 L0,170 L40,90" fill="#fff" stroke={BLK} strokeWidth={8} />
                <text textAnchor="middle" y={20} fontFamily="Georgia, serif" fontStyle="italic" fontSize={64} fill={BLK}>“No he dormido bien.”</text>
              </g>
            )}
          </SVG>
          <Headline t={t} line={8} color={BLK} size={80} top={140} hl={{ zombi: "redbig" }} />
        </>
      ),
    };
  },
  // 9 tortitas
  (t) => {
    const p = clamp((t - wt(9, "tortitas") + 0.4) / 0.5);
    return {
      bg: RED,
      shake: 1.4,
      el: (
        <>
          <SVG>
            <Phone x={540} y={1300} glow={1} rot={Math.sin(t * 4) * 3}>
              <g transform={`translate(0 ${120 - 40 * p})`}>
                {[0, 1, 2, 3, 4].map((i) => (
                  <ellipse key={i} cx={0} cy={-i * 38} rx={110} ry={30} fill="#e0a85a" stroke="#8a5a20" strokeWidth={6} />
                ))}
                <path d="M-50,-170 q50,-40 100,0 q-50,30 -100,0" fill="#7a3d10" />
              </g>
              <Stick x={-60} y={-60} t={t} s={0.55} c={BLK} pose="arms" />
            </Phone>
          </SVG>
          <Headline t={t} line={9} size={88} hl={{ claro: "big", tortitas: "redbig", desconocido: "red" }} color={WHT} />
        </>
      ),
    };
  },
  // 10 algoritmo no se cansa
  (t) => {
    const tu = clamp((t - wt(10, "tu")) / 0.3);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <text x={290} y={1120} textAnchor="middle" fontFamily="Anton" fontSize={70} fill={WHT}>ALGORITMO</text>
            <text x={290} y={1420} textAnchor="middle" fontFamily="Anton" fontSize={300} fill={RED} transform={`rotate(${Math.sin(t * 3) * 6} 290 1330)`}>∞</text>
            <g opacity={tu}>
              <text x={790} y={1120} textAnchor="middle" fontFamily="Anton" fontSize={70} fill={WHT}>TÚ</text>
              <rect x={680} y={1200} width={200} height={110} rx={18} fill="none" stroke={WHT} strokeWidth={10} />
              <rect x={880} y={1230} width={18} height={50} fill={WHT} />
              <rect x={695} y={1215} width={18} height={80} fill={RED} opacity={Math.sin(t * 10) > 0 ? 1 : 0.2} />
              <text x={790} y={1430} textAnchor="middle" fontFamily="Anton" fontSize={90} fill={RED}>3%</text>
            </g>
            <line x1={540} y1={1050} x2={540} y2={1480} stroke="#333" strokeWidth={6} />
          </SVG>
          <Headline t={t} line={10} hl={{ cansa: "red", si: "redbig" }} size={110} />
        </>
      ),
    };
  },
  // 11 feed infinito
  (t) => {
    const off = (t * 900) % 300;
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <g clipPath="url(#feed)">
              <defs>
                <clipPath id="feed">
                  <rect x={330} y={700} width={420} height={1100} rx={40} />
                </clipPath>
              </defs>
              {Array.from({ length: 6 }).map((_, i) => (
                <g key={i} transform={`translate(540 ${640 + i * 300 - off})`}>
                  <rect x={-190} y={0} width={380} height={280} rx={20} fill={i % 2 ? "#1f1f1f" : RED} />
                  <path d="M-25,110 L35,140 L-25,170 Z" fill={WHT} />
                </g>
              ))}
            </g>
            <rect x={330} y={700} width={420} height={1100} rx={40} fill="none" stroke={WHT} strokeWidth={10} />
          </SVG>
          <Headline t={t} line={11} hl={{ siempre: "red", mas: "redbig" }} size={110} />
        </>
      ),
    };
  },
  // 12 dejar de jugar
  (t) => {
    const k = easeOut((t - wt(12, "dejar")) / 1.0);
    return {
      bg: RED,
      el: (
        <>
          <SVG>
            <Phone x={lerp(540, 300, k)} y={1300} s={lerp(1, 0.6, k)}>
              <text x={0} y={-20} textAnchor="middle" fontFamily="Anton" fontSize={60} fill={WHT}>GAME</text>
              <text x={0} y={50} textAnchor="middle" fontFamily="Anton" fontSize={60} fill={WHT}>OVER</text>
            </Phone>
            {k > 0 && <Stick x={lerp(560, 920, k)} y={1700} t={t} s={1.1} c={BLK} pose="run" />}
            <Stamp t={t} a={wt(12, "jugar")} text="DEJA DE JUGAR" x={540} y={950} size={110} color={BLK} />
          </SVG>
          <Headline t={t} line={12} size={100} hl={{ ganar: "big", jugar: "big" }} color={WHT} />
        </>
      ),
    };
  },
  // 13 haz esto ahora
  (t) => ({
    bg: WHT,
    shake: 1,
    el: <Headline t={t} line={13} color={BLK} top={620} size={210} align="center" hl={{ ahora: "red" }} />,
  }),
  // 14 bloquea
  (t) => {
    const k = easeOut((t - wt(14, "pantalla")) / 0.25);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <Phone x={540} y={1250} glow={1 - k}>
              <g transform={`translate(0 0) scale(1.4)`}>
                <path d={`M-45,-20 L-45,${-70 + 20 * k} A45,45 0 0,1 45,${-70 + 20 * k} L45,-20`} stroke={k > 0.5 ? RED : BLK} strokeWidth={16} fill="none" transform={`translate(0 ${-30 * (1 - k)})`} />
                <rect x={-70} y={-20} width={140} height={110} rx={16} fill={k > 0.5 ? RED : BLK} />
              </g>
            </Phone>
          </SVG>
          <Headline t={t} line={14} hl={{ bloquea: "redbig" }} size={130} />
        </>
      ),
    };
  },
  // 15 lejos
  (t) => {
    const k = easeOut((t - wt(15, "lejos")) / 0.6);
    return {
      bg: RED,
      el: (
        <>
          <SVG>
            <Bed x={430} y={1600} c={BLK} t={t} blanket={1} />
            <Phone x={lerp(560, 930, k)} y={lerp(1450, 1200, k)} s={lerp(0.45, 0.32, k)} rot={k * 25} />
            <path d={`M640,1300 L${lerp(640, 860, k)},1300`} stroke={WHT} strokeWidth={10} strokeDasharray="20 14" />
          </SVG>
          <Headline t={t} line={15} hl={{ lejos: "redbig" }} size={125} color={WHT} />
        </>
      ),
    };
  },
  // 16 cierra los ojos
  (t) => {
    const k = easeOut((t - wt(16, "ojos")) / 0.5);
    return {
      bg: BLK,
      el: (
        <>
          <SVG>
            <g transform="translate(540 1250)">
              <path d="M-420,0 Q0,-300 420,0 Q0,300 -420,0 Z" fill={WHT} />
              <circle r={150} fill={BLK} />
              <path d={`M-440,0 Q0,${lerp(-330, 300, k)} 440,0 Q0,-340 -440,0 Z`} fill={BLK} />
              <path d={`M-420,0 Q0,${lerp(-300, 290, k)} 420,0`} stroke={WHT} strokeWidth={12} fill="none" />
            </g>
          </SVG>
          <Headline t={t} line={16} size={140} align="center" hl={{ ojos: "red" }} />
        </>
      ),
    };
  },
  // 17 buenas noches
  (t) => ({
    bg: "#05050d",
    el: (
      <>
        <SVG>
          {Array.from({ length: 80 }).map((_, i) => (
            <circle key={i} cx={(i * 397) % W} cy={(i * 263) % H} r={2 + (i % 3)} fill={WHT} opacity={0.3 + 0.7 * Math.abs(Math.sin(t * 1.5 + i))} />
          ))}
          <path d="M620,820 a170,170 0 1,0 90,300 a135,135 0 1,1 -90,-300 Z" fill={WHT} />
        </SVG>
        <Headline t={t} line={17} top={1260} size={130} align="center" serif upper={false} />
      </>
    ),
  }),
  // 18 si mañana vuelves
  (t) => ({
    bg: "#05050d",
    el: (
      <>
        <SVG>
          <Digital x={540} y={1300} size={300} text="02:00" color={RED} blink t={t} />
        </SVG>
        <Headline t={t} line={18} size={100} hl={{ dos: "red", aqui: "red" }} />
      </>
    ),
  }),
  // 19 te estaré esperando
  (t) => {
    const k = clamp((t - LINES[19].s) / 0.15);
    return {
      bg: RED,
      shake: 3,
      el: (
        <>
          <SVG>
            <Burst t={t} x={540} y={1250} c={BLK} n={22} />
            <g transform={`translate(540 1250) scale(${k ? back(k) : 0})`}>
              <path d="M-380,0 Q0,-280 380,0 Q0,280 -380,0 Z" fill={WHT} />
              <circle cx={Math.sin(t * 3) * 60} r={130} fill={BLK} />
              <circle cx={Math.sin(t * 3) * 60 + 40} cy={-40} r={30} fill={WHT} />
            </g>
          </SVG>
          <Headline t={t} line={19} size={140} align="center" hl={{ esperando: "big" }} color={WHT} />
        </>
      ),
    };
  },
  // 20 sígueme
  (t) => {
    const k = clamp((t - LINES[20].s) / 0.25);
    return {
      bg: BLK,
      el: (
        <div style={{ position: "absolute", top: 820, left: 120, right: 120, height: 260, borderRadius: 50, background: RED, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Anton", fontSize: 150, color: WHT, transform: `scale(${k ? back(k) : 0})` }}>
          SÍGUEME
        </div>
      ),
    };
  },
];

export const Alarma: React.FC = () => {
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
  const shouts = [0, 1, 4, 5, 9, 13, 19];
  return (
    <>
      <Audio src={staticFile("alarma/voz.wav")} />
      {LINES.map((l, i) => (i === 0 ? null : s(i % 2 ? "whoosh_fast_1.mp3" : "swish_soft_1.mp3", l.s - 0.12, 0.22)))}
      {shouts.map((i) => s(i % 2 ? "impact_hit_1.mp3" : "impact_hit_2.mp3", LINES[i].s, 0.3))}
      {s("sub_drop_1.mp3", LINES[19].s, 0.55)}
      {s("ui_pop_1.mp3", wt(5, "no"), 0.4)}
      {s("ui_pop_2.mp3", wt(12, "jugar"), 0.4)}
      {s("clock_tick_1.mp3", wt(14, "pantalla"), 0.5)}
    </>
  );
};
