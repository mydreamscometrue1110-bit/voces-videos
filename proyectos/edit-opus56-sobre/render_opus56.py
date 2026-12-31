#!/usr/bin/env python3
"""Edit «haz un edit sobre claude opus 5.6» — parte 2D (5 s → 45 s). La pelea 3D (0–5 s) se renderiza aparte con pelea.html.

Datos que salen en pantalla y su fuente (comprobados el 31-12-2026):
- Opus 5.6 salió el 21-12-2026; contexto de 1M de tokens (docs de Anthropic, página del modelo).
- FrontierCode 2.0: 57,6 % (Opus 5.5: 47,3 %), según la documentación técnica de Anthropic citada por Gate News.
Uso: python3 render_opus56.py SALIDA.mp4 [--frames t1,t2] [--jobs 4]
"""
import sys, os, math, subprocess, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'edit-mira-cancion'))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import render_edit as RE
from render_edit import (F, text_rgba, comp, glow, led, chroma, starburst, blank, to_img, to_arr,
                         ease, eout, lerp, seg, YY, XX, W, H, FPS, caption, splat, text_particles)

T0, T1 = 5.0, 45.0
ORANGE = (255, 122, 52)
CREAM = (246, 238, 226)
PROMPT = '› haz un edit sobre claude opus 5.6.'

def finish(a, t, grain=6.0):
    return RE.finish(a, t, grain)

# ------------------------------------------------------------ B · terminal
def s_typing(t):                       # 5.0 – 7.0
    a = blank((4, 4, 6))
    k = int(seg(t, 5.05, 6.7) * len(PROMPT))
    s = PROMPT[:k]
    f = F('monox', 190)
    im = text_rgba(s + '▌', f, (235, 235, 235))
    # la cámara sigue al cursor
    cx = W / 2 if im.width < W * 0.85 else W * 0.85 - im.width / 2
    a = comp(a, im, cx, 930, 1, angle=lerp(-6, -2, seg(t, 5, 7)))
    a = led(a, 0.65, 10)
    return glow(chroma(a, 6), 24, 0.5)

SPIN = ['·', '✢', '✳', '✶', '✻', '✽']
def spinner_img(t, size):
    i = int(t * 7) % 6
    return starburst(size * (0.35 + 0.65 * (i / 5)), rays=8 + 2 * (i % 3), color=(255, 110, 70))

def s_think(t):                        # 7.0 – 8.4
    a = blank((5, 3, 4))
    sz = 320
    st = spinner_img(t, sz)
    a = comp(a, st, 300, 960, 1, angle=t * 40)
    im = text_rgba('Pensando…', F('monox', 210), (255, 110, 70))
    a = comp(a, im, 520 + im.width / 2, 960, 1)
    a = led(a, 0.8, 14)
    return glow(chroma(a, 5), 26, 0.8)

def terminal(t, lines, think_label, secs):
    im = Image.new('RGBA', (1000, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1000, 60], fill=(40, 40, 44, 255))
    d.text((18, 12), PROMPT, font=F('monor', 30), fill=(170, 170, 175))
    if think_label:
        st = starburst(40, 10, (255, 110, 70))
        im.alpha_composite(st.rotate(t * 90), (18, 102))
        d.text((72, 102), f'{think_label} ({secs})', font=F('mono', 34), fill=(255, 120, 80))
    y = 190
    fb = F('mono', 38)
    for s in lines:
        d.text((18, y), s, font=fb, fill=(236, 236, 236))
        y += 70
    d.line([(0, 470), (1000, 470)], fill=(80, 80, 85, 255), width=2)
    d.text((18, 478), '›', font=F('mono', 30), fill=(160, 160, 165))
    if int(t * 3) % 2 == 0:
        d.rectangle([50, 482, 66, 512], fill=(200, 200, 200, 255))
    return im

def typed(s, t, t0, t1):
    return s[:int(seg(t, t0, t1) * len(s))]

def s_terminal(t):                     # 8.4 – 10.0
    a = blank((5, 5, 7))
    l1 = typed('• esto es lo que ves.', t, 8.6, 9.1)
    l2 = typed('• esto es lo que pasa dentro.', t, 9.2, 9.8)
    im = terminal(t, [x for x in (l1, l2) if x], 'Pensando…', f'{int(10 + (t - 8.4) * 3)}s')
    p = seg(t, 8.4, 10.0)
    a = comp(a, im, W / 2, 960, 1, scale=lerp(1.0, 1.12, p), angle=lerp(2, -1, p))
    a = led(a, 0.4, 6)
    return glow(chroma(a, 3), 20, 0.4)

# ------------------------------------------------------------ C · 21 de diciembre
SNOW = np.random.default_rng(3).uniform(0, 1, (700, 3)).astype(np.float32)
def snow(a, t, col=(255, 255, 255)):
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    for x, y, z in SNOW:
        px = (x * W + math.sin(t * .8 + z * 9) * 40) % W
        py = (y * H + t * (60 + 140 * z)) % H
        r = 1 + 4 * z
        d.ellipse([px - r, py - r, px + r, py + r], fill=col + (int(110 + 140 * z),))
    return to_arr(im)

def s_dec(t):                          # 10.0 – 13.5
    p = seg(t, 10.0, 13.5)
    top = np.array([10, 14, 40]); bot = np.array([60, 70, 130])
    a = (top + (bot - top) * (YY / H)[..., None]).astype(np.float32)
    # amanecer de la estrella detrás del texto
    sy = lerp(1500, 1020, ease(seg(t, 11.2, 13.3)))
    g = np.exp(-(((XX - W / 2) ** 2 + (YY - sy) ** 2) / (2 * 300 ** 2)))[..., None]
    a = a + g * np.array([255, 190, 140]) * seg(t, 10.8, 12.5) * 1.1
    a = comp(a, starburst(260, 12, (255, 236, 214)), W / 2, sy, seg(t, 11.0, 11.8), angle=t * 15)
    f = F('black', 250)
    for i, (txt, y) in enumerate([('21 DE', 780), ('DICIEMBRE', 1010)]):
        im = text_rgba(txt, f, (200, 210, 240))
        sc = (W * 0.84) / im.width if txt == 'DICIEMBRE' else 0.82
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.paste((5, 8, 25, 200), (0, 0), im)
        k = eout(seg(t, 10.0 + i * .25, 10.7 + i * .25))
        a = comp(a, sh.filter(ImageFilter.GaussianBlur(8)), W / 2 + 10, y + 18 + (1 - k) * 200, k, scale=sc * lerp(1.0, 1.06, p))
        a = comp(a, im, W / 2, y + (1 - k) * 200, k, scale=sc * lerp(1.0, 1.06, p))
    a = snow(a, t)
    a = caption(a, 'la noche más larga del año.', t, 10.6, 12.2)
    a = caption(a, 'el día que salió opus 5.6.', t, 12.2, 13.5)
    return glow(a, 30, 0.6)

# ------------------------------------------------------------ D · tokens y galaxia
RNG = np.random.default_rng(17)
NP = 26000
P_ANG = RNG.uniform(0, 2 * np.pi, NP).astype(np.float32)
P_R = (RNG.uniform(0, 1, NP) ** 0.55).astype(np.float32)
P_SP = RNG.uniform(0.4, 1.0, NP).astype(np.float32)
P_COL = np.array([[255, 235, 210], [255, 170, 110], [200, 160, 255], [255, 120, 80]], np.float32)[RNG.integers(0, 4, NP)]

def s_tokens(t):                       # 13.5 – 17.5
    a = blank((6, 4, 8))
    p = seg(t, 13.5, 17.5)
    n = int(lerp(800, NP, ease(p)))
    r = (P_R[:n] * lerp(180, 1100, eout(seg(t, 13.5, 16.5)))) * (0.8 + 0.2 * P_SP[:n])
    ang = P_ANG[:n] + t * 0.05
    xs = W / 2 + np.cos(ang) * r
    ys = 960 + np.sin(ang) * r
    a = splat(a, xs, ys, P_COL[:n] * 1.3, 1.0, 3)
    a = comp(a, starburst(160, 12, (255, 236, 214)), W / 2, 960, 1 - seg(t, 13.5, 14.2), angle=t * 50)
    val = int(lerp(0, 1_000_000, ease(seg(t, 13.7, 16.6))))
    num = f'{val:,}'.replace(',', '.')
    im = text_rgba(num, F('monox', 130), (255, 255, 255))
    a = comp(a, im, W / 2, 820, 1)
    im2 = text_rgba('tokens. cada punto es uno.', F('mono', 40), (255, 235, 220))
    a = comp(a, im2, W / 2, 925, 1)
    return glow(a, 22, 0.8)

def s_galaxy(t):                       # 17.5 – 20.0
    a = blank((5, 4, 12))
    p = seg(t, 17.5, 20.0)
    n = NP
    arm = (np.arange(n) % 2) * np.pi
    rr = P_R * 880
    ang = P_ANG * 0.25 + arm + rr / 120 + t * 0.35
    tilt = lerp(0.55, 0.35, p)
    xs = W / 2 + np.cos(ang) * rr + RNG.normal(0, 1, n).astype(np.float32) * 0
    ys = 960 + np.sin(ang) * rr * tilt
    jitter = (np.sin(P_ANG * 50) * 18).astype(np.float32)
    a = splat(a, xs + jitter, ys + jitter * tilt, P_COL * 1.0, 1.0, 3)
    core = np.exp(-(((XX - W / 2) ** 2 + ((YY - 960) / tilt) ** 2) / (2 * 90 ** 2)))[..., None]
    a = a + core * np.array([255, 220, 170]) * 1.2
    a = caption(a, 'todos a la vez.', t, 17.8, 20.0)
    return glow(a, 26, 0.9)

# ------------------------------------------------------------ E · iris
def s_iris(t):                         # 20.0 – 23.0
    a = blank((20, 10, 30))
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    p = seg(t, 20, 23)
    rng = np.random.default_rng(5)
    cx, cy = W / 2, 960
    pupil = lerp(170, 120, ease(seg(t, 20, 21.5))) + 30 * seg(t, 22.4, 23)
    for i in range(1600):
        ang = rng.uniform(0, 2 * np.pi)
        r0 = pupil + rng.uniform(0, 30)
        r1 = r0 + rng.uniform(220, 560)
        w = ang + 0.15 * math.sin(r1 / 80 + t)
        c = [(255, 190, 90), (240, 140, 50), (255, 220, 150), (170, 110, 220), (120, 90, 200)][i % 5]
        d.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(w) * r1, cy + math.sin(w) * r1)],
               fill=c + (90,), width=3)
    d.ellipse([cx - pupil, cy - pupil, cx + pupil, cy + pupil], fill=(4, 2, 6, 255))
    a = to_arr(im)
    sc = lerp(1.0, 1.35, ease(p))
    a = to_arr(to_img(a).resize((int(W * sc), int(H * sc))).crop((int((W * sc - W) / 2), int((H * sc - H) / 2), int((W * sc - W) / 2) + W, int((H * sc - H) / 2) + H)))
    a = caption(a, 'ojos nuevos.', t, 20.4, 23.0)
    return glow(a, 28, 0.7)

# ------------------------------------------------------------ F · rosetón
def rose_img(S=860, t=0.0):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    pal = [(220, 40, 60), (40, 90, 230), (250, 190, 40), (40, 170, 90), (170, 60, 210), (250, 120, 40)]
    d.ellipse([0, 0, S, S], fill=(30, 22, 30, 255))
    rings = [(0.48, 0.36, 24), (0.36, 0.25, 16), (0.25, 0.14, 12), (0.14, 0.05, 8)]
    for k, (ro, ri, n) in enumerate(rings):
        for i in range(n):
            a0 = 2 * math.pi * i / n + k * 0.2
            a1 = 2 * math.pi * (i + 1) / n + k * 0.2
            pts = [(c + math.cos(a0) * ri * S, c + math.sin(a0) * ri * S), (c + math.cos((a0 + a1) / 2) * ro * S * 0.98, c + math.sin((a0 + a1) / 2) * ro * S * 0.98),
                   (c + math.cos(a1) * ri * S, c + math.sin(a1) * ri * S)]
            col = pal[(i + k * 2) % 6]
            d.polygon(pts, fill=col + (255,), outline=(20, 14, 18, 255))
            m = ((ri + ro) / 2) * S
            mx, my = c + math.cos((a0 + a1) / 2) * m, c + math.sin((a0 + a1) / 2) * m
            rr = (ro - ri) * S * 0.18
            d.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=pal[(i + k + 3) % 6] + (255,), outline=(20, 14, 18, 255))
    d.ellipse([c - S * .05, c - S * .05, c + S * .05, c + S * .05], fill=(255, 240, 200, 255))
    for r in (0.48, 0.36, 0.25, 0.14):
        d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], outline=(20, 14, 18, 255), width=8)
    return im

ROSE = None
def s_rose(t):                         # 23.0 – 27.0
    global ROSE
    if ROSE is None:
        ROSE = rose_img()
    a = blank((14, 8, 16))
    # arcos góticos
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    for x in (60, 1020):
        d.rectangle([x - 40, 0, x + 40, H], fill=(30, 22, 34, 255))
    a = to_arr(im)
    p = seg(t, 23, 27)
    cy = 640
    rs = lerp(0.95, 1.1, p)
    a = comp(a, ROSE, W / 2, cy, 1, scale=rs, angle=t * 4)
    # rayos de luz hacia el suelo
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    pal = [(220, 40, 60), (40, 90, 230), (250, 190, 40), (40, 170, 90), (170, 60, 210), (250, 120, 40)]
    for i in range(14):
        x0 = W / 2 + (i - 6.5) * 40
        x1 = W / 2 + (i - 6.5) * 170 + 60 * math.sin(t + i)
        d.polygon([(x0 - 14, cy + 200), (x0 + 14, cy + 200), (x1 + 70, H), (x1 - 70, H)], fill=pal[i % 6] + (34,))
    # charcos de luz en el suelo
    for i in range(40):
        x = (i * 97) % W; y = 1500 + (i * 53) % 400
        d.ellipse([x - 70, y - 18, x + 70, y + 18], fill=pal[i % 6] + (60,))
    a = to_arr(im)
    if t > 26.4:
        q = seg(t, 26.4, 27.0)
        a = a * (1 - q) + q * 255
    a = caption(a, 'cada rayo de luz…', t, 23.3, 24.6)
    a = caption(a, '…son solo matemáticas.', t, 24.6, 25.8)
    a = caption(a, 'no parpadees.', t, 25.8, 26.6)
    return glow(a, 30, 1.0)

# ------------------------------------------------------------ G · OPUS 5.6 de partículas
PT = {}
def glitter_text(txt):
    if txt not in PT:
        im = text_rgba(txt, F('black', 360), (255, 255, 255))
        xs, ys, _ = text_particles(im, 4)
        rng = np.random.default_rng(len(txt))
        pal = np.array([[255, 120, 80], [120, 170, 255], [255, 220, 140], [220, 120, 255], [255, 255, 255]], np.float32)
        cols = pal[rng.integers(0, 5, len(xs))]
        PT[txt] = (xs - im.width / 2, ys - im.height / 2, cols, rng.normal(0, 1, (2, len(xs))).astype(np.float32))
    return PT[txt]

def s_opus(t):                         # 27.0 – 30.0
    a = blank((10, 6, 18))
    txt, t0 = ('5.6', 27.0) if t < 28.5 else ('OPUS', 28.5)
    xs, ys, cols, off = glitter_text(txt)
    k = 1 - eout(seg(t, t0, t0 + 0.7))
    out = ease(seg(t, t0 + 1.2, t0 + 1.5))
    px = W / 2 + xs + off[0] * 700 * (k + out)
    py = 960 + ys + off[1] * 900 * (k + out)
    a = splat(a, px, py, cols * 1.5, 1.0, 4)
    if t < 27.25:
        a = a + (1 - seg(t, 27.0, 27.25)) * 255
    return glow(a, 22, 0.9)

# ------------------------------------------------------------ H · benchmark
def s_bench(t):                        # 30.0 – 32.0
    a = blank(CREAM)
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    cx, cy, R = W / 2, 1080, 430
    for i in range(51):
        ang = math.pi + math.pi * i / 50
        r0 = R - (40 if i % 5 == 0 else 20)
        d.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(ang) * R, cy + math.sin(ang) * R)], fill=(60, 50, 45, 255), width=4 if i % 5 == 0 else 2)
    v = lerp(47.3, 57.6, eout(seg(t, 30.3, 31.3)))
    # aguja fantasma de 5.5
    a55 = math.pi + math.pi * 47.3 / 100
    d.line([(cx, cy), (cx + math.cos(a55) * (R - 60), cy + math.sin(a55) * (R - 60))], fill=(200, 120, 100, 120), width=14)
    av = math.pi + math.pi * v / 100
    d.line([(cx, cy), (cx + math.cos(av) * (R - 40), cy + math.sin(av) * (R - 40))], fill=(232, 100, 70, 255), width=20)
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(25, 20, 20, 255))
    a = to_arr(im)
    num = f'{v:.1f} %'.replace('.', ',')
    a = comp(a, text_rgba(num, F('black', 170), (25, 20, 20)), W / 2, 760, 1)
    a = comp(a, text_rgba('FrontierCode 2.0', F('mono', 46), (90, 60, 50)), W / 2, 1180, 1)
    a = comp(a, text_rgba('opus 5.5: 47,3 %  ·  fuente: Anthropic', F('monor', 30), (120, 100, 90)), W / 2, 1250, 1)
    return a

# ------------------------------------------------------------ I · palabras del spinner
WORDS = [('MOONWALKING', (24, 30, 90), (255, 230, 200)), ('ZIGZAGGING', (220, 40, 130), (255, 255, 255)),
         ('SMOOSHING', (226, 84, 60), (255, 245, 230)), ('LEVITATING', (120, 190, 255), (30, 40, 120)),
         ('FLIBBERTI-\nGIBBETING', (20, 20, 24), (255, 255, 255)), ('HYPERSPACING', (14, 20, 60), (255, 255, 255))]
def s_words(t):                        # 32.0 – 37.4
    i = min(5, int((t - 32.0) / 0.9))
    lt = (t - 32.0) - i * 0.9
    word, bg, fg = WORDS[i]
    a = blank(bg)
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    if i == 0:
        d.ellipse([560, 300, 1000, 740], fill=(250, 220, 160, 255))
    elif i == 1:
        for y in range(-200, H + 200, 90):
            pts = [(x, y + (45 if (x // 90) % 2 else 0) + lt * 100) for x in range(0, W + 90, 90)]
            d.line(pts, fill=(255, 150, 200, 160), width=24)
    elif i == 3:
        for k in range(6):
            x = (k * 230 + lt * 80) % (W + 300) - 150
            d.ellipse([x, 300 + k * 230, x + 300, 380 + k * 230], fill=(255, 255, 255, 220))
    elif i == 4:
        rng = np.random.default_rng(int(t * 10))
        for _ in range(60):
            x, y = rng.integers(0, 12) * 90, rng.integers(0, 22) * 90
            d.rectangle([x, y, x + 86, y + 86], fill=[(230, 90, 70), (80, 120, 230), (60, 60, 66)][rng.integers(0, 3)] + (255,))
    elif i == 5:
        rng = np.random.default_rng(1)
        for _ in range(300):
            ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(50, 300) * (1 + lt * 3); r1 = r0 + rng.uniform(100, 500) * (1 + lt * 2)
            d.line([(W / 2 + math.cos(ang) * r0, 960 + math.sin(ang) * r0), (W / 2 + math.cos(ang) * r1, 960 + math.sin(ang) * r1)], fill=(200, 220, 255, 180), width=4)
    a = to_arr(im)
    lines = word.split('\n')
    f = F('black', 150)
    for j, ln in enumerate(lines):
        tim = text_rgba(ln, f, fg)
        sc = min(1.0, (W * 0.94) / tim.width)
        y = 960 + (j - (len(lines) - 1) / 2) * 170
        if i == 1:      # letras que saltan
            for ci, ch in enumerate(ln):
                cim = text_rgba(ch, f, fg)
                x = W / 2 - tim.width * sc / 2 + f.getlength(ln[:ci]) * sc + cim.width * sc / 2
                a = comp(a, cim, x, y + 60 * math.sin(lt * 14 + ci), 1, scale=sc, angle=15 * math.sin(lt * 10 + ci))
            continue
        sx = sc * (1 + (0.25 * math.sin(lt * 18) if i == 2 else 0))
        sy = sc * (1 - (0.25 * math.sin(lt * 18) if i == 2 else 0))
        tim2 = tim.resize((max(1, int(tim.width * sx)), max(1, int(tim.height * sy))))
        dy = -40 * math.sin(lt * 6) if i == 3 else 0
        sc_in = 1 + 0.5 * (1 - eout(min(1, lt / 0.2)))
        sh = Image.new('RGBA', tim2.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 120), (0, 0), tim2)
        a = comp(a, sh, W / 2 + 12, y + 14 + dy, 1, scale=sc_in)
        a = comp(a, tim2, W / 2, y + dy, 1, scale=sc_in, angle=-4 if i == 0 else 0)
    return a

# ------------------------------------------------------------ J · variaciones de la estrella
def kaleido(t):
    a = blank((30, 10, 40))
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    cx, cy = W / 2, 960
    for ring in range(9, 0, -1):
        n = 6 + ring * 2
        r = ring * 110
        col = [(255, 200, 120), (230, 90, 70), (120, 80, 220), (255, 240, 220)][ring % 4]
        for i in range(n):
            ang = 2 * math.pi * i / n + t * (0.6 if ring % 2 else -0.6)
            pts = [(cx, cy), (cx + math.cos(ang - .12) * r, cy + math.sin(ang - .12) * r), (cx + math.cos(ang) * (r + 80), cy + math.sin(ang) * (r + 80)), (cx + math.cos(ang + .12) * r, cy + math.sin(ang + .12) * r)]
            d.polygon(pts, fill=col + (70,))
    return glow(to_arr(im), 30, 1.0)

def star3d(bg, c1, c2, t, stripes=False):
    a = blank(bg)
    S = 640
    st = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    c = S / 2
    for i in range(12):
        ang = 2 * math.pi * i / 12 + t * 0.8
        for k in range(14):
            r = 60 + k * 18
            x, y = c + math.cos(ang) * r, c + math.sin(ang) * r
            w = 34 - k
            col = c1 if not stripes or (k // 2) % 2 == 0 else c2
            d.ellipse([x - w, y - w, x + w, y + w], fill=col + (255,))
            d.ellipse([x - w * .5 - 6, y - w * .5 - 8, x - w * .5 + 6, y - w * .5 + 2], fill=(255, 255, 255, 200))
    d.ellipse([c - 70, c - 70, c + 70, c + 70], fill=c2 + (255,))
    sh = Image.new('RGBA', st.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 90), (0, 0), st)
    a = comp(a, sh.filter(ImageFilter.GaussianBlur(20)), W / 2 + 40, 1010, 1)
    a = comp(a, st, W / 2, 960, 1)
    return a

def s_stars(t):                        # 37.4 – 40.4
    if t < 38.6:
        return kaleido(t)
    i = min(3, int((t - 38.6) / 0.45))
    v = [((20, 22, 26), (225, 230, 240), (160, 170, 185), False), ((26, 80, 48), (250, 205, 90), (200, 150, 40), False),
         ((250, 214, 60), (230, 60, 110), (255, 255, 255), True), ((250, 200, 210), (236, 104, 86), (250, 150, 130), False)][i]
    return star3d(v[0], v[1], v[2], t, v[3])

# ------------------------------------------------------------ K · título
def s_title(t):                        # 40.4 – 42.6
    a = blank(CREAM)
    a = comp(a, starburst(200, 12, (222, 110, 80)), W / 2, 760, eout(seg(t, 40.4, 40.8)), angle=t * 20)
    txt = 'Claude Opus 5.6'
    k = int(seg(t, 40.6, 41.6) * len(txt))
    f = F('serif', 120)
    full = f.getlength(txt)
    im = text_rgba(txt[:k], f, (30, 26, 24))
    if k:
        a = comp(a, im, W / 2 - full / 2 + im.width / 2, 960, 1)
    if t > 42.2:
        a = a * (1 - seg(t, 42.2, 42.6)) + seg(t, 42.2, 42.6) * 0
    return a

# ------------------------------------------------------------ L · final terminal
def s_end(t):                          # 42.6 – 45.0
    a = blank((5, 5, 7))
    if t < 43.2:
        a = comp(a, starburst(lerp(500, 120, eout(seg(t, 42.6, 43.2))), 12, (255, 110, 70)), W / 2, 960, 1, angle=t * 30)
        a = led(a, 0.85, 14)
        return glow(chroma(a, 6), 26, 0.8)
    im = Image.new('RGBA', (1000, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1000, 60], fill=(40, 40, 44, 255))
    d.text((18, 12), PROMPT, font=F('monor', 30), fill=(170, 170, 175))
    im.alpha_composite(starburst(40, 10, (255, 110, 70)), (18, 102))
    d.text((72, 102), 'Hecho.', font=F('mono', 34), fill=(255, 120, 80))
    d.text((18, 190), '• esto es lo que ves.', font=F('mono', 38), fill=(236, 236, 236))
    d.text((18, 260), '• esto es lo que pasa dentro.', font=F('mono', 38), fill=(236, 236, 236))
    p = seg(t, 43.2, 45.0)
    a = comp(a, im, W / 2, 960, 1 - seg(t, 44.5, 45.0), scale=lerp(1.25, 1.05, eout(p)), angle=lerp(-3, 0, p))
    a = led(a, 0.45, 6)
    return glow(chroma(a, 3), 20, 0.4)

SCENES = [(5.0, 7.0, s_typing), (7.0, 8.4, s_think), (8.4, 10.0, s_terminal), (10.0, 13.5, s_dec),
          (13.5, 17.5, s_tokens), (17.5, 20.0, s_galaxy), (20.0, 23.0, s_iris), (23.0, 27.0, s_rose),
          (27.0, 30.0, s_opus), (30.0, 32.0, s_bench), (32.0, 37.4, s_words), (37.4, 40.4, s_stars),
          (40.4, 42.6, s_title), (42.6, 45.1, s_end)]

def frame(t):
    for a0, a1, fn in SCENES:
        if a0 <= t < a1:
            a = fn(t)
            break
    for a0, _, _ in SCENES[1:]:
        if 0 <= t - a0 < 0.07:
            a = a * 1.3 + 20
    return finish(a, t)

def render_range(args):
    i0, i1, out = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(np.clip(frame(i / FPS), 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--frames', default=''); ap.add_argument('--jobs', type=int, default=4)
    A = ap.parse_args()
    if A.frames:
        for ts in A.frames.split(','):
            t = float(ts)
            to_img(frame(t)).save(f'{A.out}_{t:06.2f}.jpg', quality=90)
        sys.exit()
    from multiprocessing import Pool
    n0, n1 = int(T0 * FPS), int(T1 * FPS)
    step = math.ceil((n1 - n0) / (A.jobs * 3))
    parts = [(i, min(i + step, n1), f'{A.out}.part{k:03d}.mp4') for k, i in enumerate(range(n0, n1, step))]
    with Pool(A.jobs) as pool:
        outs = pool.map(render_range, parts)
    with open(A.out + '.txt', 'w') as fh:
        for o in outs:
            fh.write(f"file '{os.path.abspath(o)}'\n")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', A.out + '.txt', '-c', 'copy', A.out], check=True)
    for o in outs:
        os.remove(o)
    os.remove(A.out + '.txt')
    print('OK', A.out)
