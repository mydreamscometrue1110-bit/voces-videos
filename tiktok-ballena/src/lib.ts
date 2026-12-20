import timing from "./timing.json";

export const FPS = 30;
export type Word = { w: string; line: number; s: number; e: number };
export const WORDS = timing.words as Word[];
export const LINES = timing.lines as { s: number; e: number; t: string }[];

const norm = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9ñ]/g, "");

/** Start time (s) of the first word in a line that contains `match`. */
export const wt = (line: number, match: string, end = false): number => {
  const m = norm(match);
  const w = WORDS.find((x) => x.line === line && norm(x.w).includes(m));
  if (!w) throw new Error(`word ${match} not in line ${line}`);
  return end ? w.e : w.s;
};
export const L = (i: number) => LINES[i];

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ease = (x: number) => {
  const t = clamp(x);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};
/** eased 0..1 between times a and b */
export const ramp = (t: number, a: number, b: number) => ease((t - a) / (b - a));
/** 0→1 at a, 1→0 at b, with fade length f */
export const win = (t: number, a: number, b: number, f = 0.25) =>
  Math.min(ramp(t, a, a + f), 1 - ramp(t, b - f, b));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const lerpP = (a: number[], b: number[], k: number) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];

const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
export const mix = (a: string, b: string, k: number) => {
  const A = hex(a),
    B = hex(b);
  return `rgb(${A.map((v, i) => Math.round(lerp(v, B[i], k))).join(",")})`;
};

/** closed Catmull-Rom spline through points */
export const smoothClosed = (pts: number[][]) => {
  const n = pts.length;
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 0; i < n; i++) {
    const p0 = pts[(i - 1 + n) % n],
      p1 = pts[i],
      p2 = pts[(i + 1) % n],
      p3 = pts[(i + 2) % n];
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${p2[0]},${p2[1]}`;
  }
  return d + "Z";
};
