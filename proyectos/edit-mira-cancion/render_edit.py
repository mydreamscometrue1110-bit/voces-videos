#!/usr/bin/env python3
"""«No puedo oír esta canción, así que la miré» — edit vertical 9:16 hecho por código.

Sin audio: el usuario pone la canción en TikTok. Los tiempos de cada escena siguen
los cortes del vídeo de referencia (100,5 s) para que cuadre con ese sonido empezando en 0.
Los datos que se ven (ondas, espectro, contadores, Hz) salen del audio guía.

Uso:  python3 render_edit.py FEAT.npz GUIA.f32 SALIDA.mp4 [--desde S --hasta S] [--frames t1,t2,...]
"""
import sys, os, math, subprocess, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
DUR = 100.5
SR = 44100
DROP = 52.92          # vuelve la música tras el silencio
SIL0 = 50.06          # empieza el silencio

FONTS = {
    'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',
    'monox': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf',
    'monor': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf',
    'black': '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
    'serif': '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf',
    'serifi': '/usr/share/fonts/truetype/crosextra/Caladea-Italic.ttf',
}
_fc = {}
def F(name, size):
    k = (name, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[name], int(size))
    return _fc[k]

ORANGE = (255, 122, 52)
CREAM = (255, 236, 210)

# ---------------------------------------------------------------- datos de audio
FEAT = None
WAV = None
def load(feat, wav):
    global FEAT, WAV, ENV
    d = np.load(feat)
    FEAT = {k: d[k] for k in d.files}
    WAV = np.fromfile(wav, np.float32)
    # envolvente de toda la canción para el anillo
    nb = 720
    L = len(WAV) // nb
    ENV = np.abs(WAV[:L * nb]).reshape(nb, L).max(axis=1)
    ENV = ENV / ENV.max()

def fi(t):
    return int(np.clip(t * FPS, 0, len(FEAT['rms']) - 1))
def spec(t):
    return FEAT['spec'][fi(t)]
def bass(t):
    return float(np.clip(FEAT['bass'][fi(t)], 0, 1.5))
def rms(t):
    return float(np.clip(FEAT['rms'][fi(t)], 0, 1.5))

# ---------------------------------------------------------------- utilidades
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)
def eout(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3
def lerp(a, b, x):
    return a + (b - a) * x
def seg(t, a, b):
    return min(max((t - a) / (b - a), 0.0), 1.0)

def blank(c=(0, 0, 0)):
    a = np.zeros((H, W, 3), np.float32)
    a[:] = c
    return a

def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def to_arr(im):
    return np.asarray(im.convert('RGB'), np.float32)

def glow(a, radius=30, k=1.0, down=4):
    im = to_img(a)
    s = im.resize((W // down, H // down), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / down))
    return a + k * np.asarray(s.resize((W, H), Image.BILINEAR), np.float32)

def text_rgba(txt, font, fill=(255, 255, 255)):
    bb = font.getbbox(txt)
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
    im = Image.new('RGBA', (max(w, 1), max(h, 1)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), txt, font=font, fill=fill)
    return im

def comp(a, rgba, cx, cy, alpha=1.0, scale=1.0, angle=0.0, add=False):
    """Pega una imagen RGBA centrada en (cx, cy)."""
    if alpha <= 0.003:
        return a
    im = rgba
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if angle:
        im = im.rotate(angle, Image.BICUBIC, expand=True)
    x0, y0 = int(cx - im.width / 2), int(cy - im.height / 2)
    x1, y1 = x0 + im.width, y0 + im.height
    sx0, sy0 = max(0, -x0), max(0, -y0)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if X1 <= X0 or Y1 <= Y0:
        return a
    p = np.asarray(im, np.float32)[sy0:sy0 + Y1 - Y0, sx0:sx0 + X1 - X0]
    al = p[..., 3:4] / 255.0 * alpha
    if add:
        a[Y0:Y1, X0:X1] += p[..., :3] * al
    else:
        a[Y0:Y1, X0:X1] = a[Y0:Y1, X0:X1] * (1 - al) + p[..., :3] * al
    return a

def caption(a, txt, t, t0, t1, y=1580, size=46, fill=(255, 255, 255), shadow=True):
    """Subtítulo mono que se escribe palabra a palabra y se apaga al final."""
    if not (t0 <= t < t1):
        return a
    words = txt.split(' ')
    n = len(words)
    k = min(n, int((t - t0) / max(0.12, min(0.32, (t1 - t0) * 0.5 / n))) + 1)
    shown = ' '.join(words[:k])
    al = min(1.0, (t1 - t) / 0.25)
    f = F('mono', size)
    full = text_rgba(txt, f)
    im = text_rgba(shown, f, fill)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 200), (0, 0), im)
    cx = W / 2 - full.width / 2 + im.width / 2
    if shadow:
        comp(a, sh.filter(ImageFilter.GaussianBlur(6)), cx + 3, y + 4, al)
    comp(a, im, cx, y, al)
    return a

LED = None
def led(a, strength=0.55, cell=6):
    """Textura de pantalla (subpíxeles RGB), como mirar un monitor de cerca."""
    global LED
    if LED is None or LED[0] != cell:
        yy, xx = np.mgrid[0:H, 0:W]
        m = np.ones((H, W, 3), np.float32) * 0.35
        col = (xx // (cell // 3 if cell >= 3 else 1)) % 3
        for c in range(3):
            m[..., c] += 1.6 * (col == c)
        m *= ((yy % cell) < cell - 1)[..., None]
        LED = (cell, m)
    return a * (1 - strength) + a * LED[1] * strength

def chroma(a, px=4):
    b = a.copy()
    b[:, px:, 0] = a[:, :-px, 0]
    b[:, :-px, 2] = a[:, px:, 2]
    return b

def starburst(size, rays=12, color=CREAM, core=1.0):
    S = int(size)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    for i in range(rays):
        ang = 2 * math.pi * i / rays + 0.13
        l = S * (0.46 if i % 2 == 0 else 0.40)
        w = S * 0.055
        x, y = c + math.cos(ang) * l, c + math.sin(ang) * l
        d.line([(c, c), (x, y)], fill=color + (255,), width=max(2, int(w * 2)))
        d.ellipse([x - w, y - w, x + w, y + w], fill=color + (255,))
    d.ellipse([c - S * .09, c - S * .09, c + S * .09, c + S * .09], fill=color + (255,))
    return im

def bloom_star(a, cx, cy, size, t, intensity=1.0, rot=0.0):
    st = starburst(size)
    a = comp(a, st, cx, cy, 1.0, angle=rot)
    halo = st.resize((st.width // 2, st.height // 2)).filter(ImageFilter.GaussianBlur(size / 10))
    a = comp(a, halo, cx, cy, 0.9 * intensity, scale=2.6, add=True)
    return a

def hud_brackets(d, x0, y0, x1, y1, L=26, col=(255, 255, 255, 140), w=2):
    for (x, y, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=col, width=w)
        d.line([(x, y), (x, y + sy * L)], fill=col, width=w)

RNG = np.random.default_rng(7)
GRAIN = [RNG.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.15 - 0.55 * (((XX - W / 2) / (W * .75)) ** 2 + ((YY - H / 2) / (H * .62)) ** 2), 0.25, 1)[..., None]

def finish(a, t, grain=7.0):
    a = a * VIG
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    a = a + g * grain
    return a

# ---------------------------------------------------------------- terreno (líneas de espectro en perspectiva)
def terrain(a, t, horizon=820, rows=46, speed=1.0, lift=1.0, col=ORANGE, base_y=None, fill=True, tilt=0.0):
    im = to_img(a)
    d = ImageDraw.Draw(im, 'RGBA')
    sp = FEAT['spec']
    for r in range(rows - 1, -1, -1):
        z = (r + (t * 6 * speed) % 1) / rows        # 0 cerca, 1 lejos
        zz = 0.08 + z
        y = horizon + (H - horizon) * 0.035 / zz
        if y > H + 200:
            continue
        hist = sp[max(0, fi(t) - r * 2)]
        xs = np.linspace(-0.25, 1.25, 120)
        amp = np.interp(np.abs(xs - 0.5) * 2 * 79, np.arange(80), hist[::-1])
        amp = amp * (0.6 + 0.4 * np.sin(xs * 9 + r * .7 + t)) * lift
        px = W / 2 + (xs - 0.5) * W * 1.25 / zz * 0.32
        py = y - amp * 260 / zz * 0.18 + tilt * (xs - .5) * 300
        pts = list(zip(px.tolist(), py.tolist()))
        fade = max(0.0, min(1.0, 1.25 - z))
        c = tuple(int(lerp(40, cc, fade)) for cc in col)
        if fill:
            d.polygon(pts + [(px[-1], H + 10), (px[0], H + 10)], fill=(12, 10, 14, 255))
        d.line(pts, fill=c + (int(230 * fade),), width=max(1, int(3.2 * (1 - z) + 1)))
    return to_arr(im)

def sky(a, horizon, color=(200, 60, 25), k=1.0):
    g = np.exp(-((YY - horizon) / 520) ** 2)[..., None] * np.exp(-((XX - W / 2) / 900) ** 2)[..., None]
    return a + g * np.array(color, np.float32) * k

# ---------------------------------------------------------------- partículas
def burst(a, t, t0, n=1600, seed=1, cx=W / 2, cy=H / 2, speed=1400, col=(255, 190, 120), length=0.05, spread=1.0):
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, 2 * np.pi, n)
    v = rng.uniform(0.15, 1, n) ** 1.6 * speed * spread
    life = rng.uniform(0.6, 1.6, n)
    dt = t - t0
    if dt < 0:
        return a
    im = to_img(a)
    d = ImageDraw.Draw(im, 'RGBA')
    for i in range(n):
        if dt > life[i]:
            continue
        r1 = v[i] * dt * (1 - 0.35 * dt)
        r0 = max(0, r1 - v[i] * length)
        al = int(255 * (1 - dt / life[i]))
        c, s = math.cos(ang[i]), math.sin(ang[i])
        d.line([(cx + c * r0, cy + s * r0), (cx + c * r1, cy + s * r1)], fill=col + (al,), width=3)
    return to_arr(im)

def text_particles(txtimg, step=4):
    al = np.asarray(txtimg)[..., 3]
    rgb = np.asarray(txtimg)[..., :3]
    ys, xs = np.nonzero(al[::step, ::step] > 128)
    ys, xs = ys * step, xs * step
    cols = rgb[ys, xs].astype(np.float32)
    return xs.astype(np.float32), ys.astype(np.float32), cols

def splat(a, xs, ys, cols, alpha=1.0, size=2):
    m = (xs >= 0) & (xs < W - size) & (ys >= 0) & (ys < H - size)
    xi, yi, c = xs[m].astype(int), ys[m].astype(int), cols[m] * alpha
    for dy in range(size):
        for dx in range(size):
            np.add.at(a, (yi + dy, xi + dx), c)
    return a

# =============================================================== ESCENAS
TXT_PROMPT = '› haz un edit sobre ti mismo, claude'
L1 = '• no puedo oír esta canción.'
L2 = '• así que la miré.'

def s_bigtext(t):              # 0 – 2.2
    a = blank((4, 4, 6))
    f = F('monox', 330)
    txt = 'no puedo oír esta canción.'
    im = text_rgba(txt, f, (240, 240, 240))
    p = seg(t, 0, 2.2)
    x = W * 0.62 - lerp(0, im.width - W * 0.45, eout(p) * 0.92 + p * 0.08)
    ang = lerp(-4, 3, p)
    a = comp(a, im, x + im.width / 2 - W * 0.12, 930 + lerp(30, -30, p), 1, scale=1.0, angle=ang)
    if 1.3 < t < 1.55:
        a = np.roll(a, int(60 * math.sin(t * 90)), axis=1)
        a[700:1100] = np.roll(a[700:1100], 90, axis=1)
    a = led(a, 0.65, 9)
    a = chroma(a, 6)
    return glow(a, 26, 0.5)

def terminal_layer(t, typed2):
    im = Image.new('RGBA', (1020, 360), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = F('monor', 33)
    d.rectangle([0, 0, 1020, 62], fill=(42, 42, 46, 255))
    d.text((18, 10), TXT_PROMPT, font=f, fill=(170, 170, 175))
    fb = F('mono', 40)
    d.text((18, 120), L1, font=fb, fill=(235, 235, 235))
    s2 = L2[:typed2]
    d.text((18, 210), s2, font=fb, fill=(235, 235, 235))
    if int(t * 4) % 2 == 0 or typed2 < len(L2):
        x = 18 + fb.getlength(s2) + 6
        d.rectangle([x, 214, x + 24, 262], fill=(235, 235, 235))
    return im

def s_terminal(t):             # 2.2 – 4.7
    a = blank((5, 5, 7))
    p = seg(t, 2.2, 4.7)
    typed = int(seg(t, 2.5, 4.3) * len(L2))
    im = terminal_layer(t, typed)
    sc = lerp(0.98, 1.12, ease(p))
    ang = lerp(-5, 3, p)
    a = comp(a, im, W / 2 + lerp(20, -20, p), 960, 1, scale=sc, angle=ang)
    a = led(a, 0.45, 6)
    return glow(chroma(a, 3), 20, 0.45)

def s_lamire(t):               # 4.7 – 5.3
    a = blank((4, 4, 6))
    p = seg(t, 4.7, 5.3)
    im = text_rgba('la miré.', F('monox', 230), (240, 240, 240))
    a = comp(a, im, W / 2 - 40, 960, 1, scale=lerp(1.0, 1.5, p), angle=-3)
    a = led(a, 0.7, 12)
    return glow(chroma(a, 8), 26, 0.5)

def s_pixels(t):               # 5.3 – 5.7
    a = blank()
    p = seg(t, 5.3, 5.7)
    cell = int(lerp(150, 30, eout(p)))
    cols = [(255, 70, 70), (80, 255, 110), (90, 110, 255), (255, 160, 60)]
    im = to_img(a)
    d = ImageDraw.Draw(im)
    gw = 9
    x0 = W / 2 - gw * cell / 2
    for i in range(gw):
        for j in range(int(H / cell) + 2):
            c = cols[(i + j) % 4] if (i % 3 != 1) else cols[(i * 7 + j) % 4]
            d.rectangle([x0 + i * cell + 3, j * cell - (t * 900) % cell + 3, x0 + (i + 1) * cell - 3, (j + 1) * cell - (t * 900) % cell - 3], fill=c)
    a = to_arr(im) * (1 - p * 0.6)
    return glow(a, 30, 0.5)

WAVE_KEYS = [(5.7, 1), (6.9, 1.2), (7.7, 44), (8.6, 90), (9.6, 2200), (11.2, 5500), (12.6, 441000 * 0.35),
             (14.8, 441000), (16.2, 441000 * 1.6)]
WAVE_LABELS = [(5.7, 6.9, '1 muestra.'), (6.9, 9.0, '1 milisegundo.'), (9.0, 12.0, '1 nota.'), (12.0, 16.9, '10 segundos.')]

def win_len(t):
    ks = WAVE_KEYS
    if t <= ks[0][0]:
        return 1
    for (t0, n0), (t1, n1) in zip(ks, ks[1:]):
        if t <= t1:
            x = ease((t - t0) / (t1 - t0))
            return math.exp(lerp(math.log(n0), math.log(n1), x))
    return ks[-1][1]

def s_wave(t):                 # 5.7 – 16.9
    a = blank((3, 3, 5))
    im = to_img(a)
    d = ImageDraw.Draw(im, 'RGBA')
    cy, amp = 960, 330
    centre = int(t * SR)
    N = win_len(t)
    # rejilla
    for gx in range(0, W, 90):
        d.line([(gx, 640), (gx, 1280)], fill=(255, 255, 255, 18), width=1)
    d.line([(0, cy), (W, cy)], fill=(255, 140, 80, 40), width=1)
    if N < 60:
        k = max(1, int(round(N)))
        half = k // 2
        idx = np.arange(centre - half - 2, centre + half + 3)
        spacing = W / max(N, 1.0) if N > 1.2 else 0
        fl = F('mono', 22)
        pts = []
        for j, i in enumerate(idx):
            off = (i - centre)
            x = W / 2 + off * (spacing if spacing else 520)
            v = float(WAV[i]) * 6
            y = cy - v * amp
            pts.append((x, y))
        if spacing:
            d.line(pts, fill=ORANGE + (230,), width=4)
        for j, i in enumerate(idx):
            x, y = pts[j]
            if -40 < x < W + 40:
                r = 16 if N < 1.5 else 8
                d.line([(x, cy + 160), (x, y)], fill=(255, 200, 160, 90), width=2)
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 230, 200, 255))
                if N < 14:
                    lab = f'{WAV[i]:+.4f}'
                    d.text((x - fl.getlength(lab) / 2, y - 58), lab, font=fl, fill=(255, 220, 190, 220))
    else:
        n0 = int(centre - N / 2)
        cols = W
        edges = (n0 + np.arange(cols + 1) * (N / cols)).astype(np.int64)
        edges = np.clip(edges, 0, len(WAV) - 1)
        if N / cols < 3:
            xs = np.linspace(n0, n0 + N, 900)
            v = np.interp(xs, np.arange(len(WAV)), WAV) * 4
            px = np.linspace(0, W, 900)
            d.line(list(zip(px.tolist(), (cy - v * amp).tolist())), fill=ORANGE + (255,), width=4)
        else:
            mx = np.maximum.reduceat(WAV, edges[:-1]) if True else None
            mn = np.minimum.reduceat(WAV, edges[:-1])
            g = 4 if N < 441000 * 0.3 else 2.2
            played = (edges[:-1] <= centre)
            for x in range(cols):
                c = ORANGE if (played[x] or t < 15.5) else (235, 235, 235)
                d.line([(x, cy - mx[x] * amp * g), (x, cy - mn[x] * amp * g)], fill=c + (235,), width=1)
            if t >= 15.5:
                d.line([(W / 2, cy - 330), (W / 2, cy + 330)], fill=(255, 255, 255, 255), width=3)
    hud_brackets(d, W / 2 - 150, cy - 260, W / 2 + 150, cy + 260)
    a = to_arr(im)
    for t0, t1, lab in WAVE_LABELS:
        a = caption(a, lab, t, t0 + 0.05, t1, y=1430, size=50)
    return glow(a, 28, 0.8)

RING_CACHE = {}
def ring_img(R=320, played=0.0, white=(240, 240, 240)):
    S = int(R * 2.6)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    n = len(ENV)
    for i in range(n):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        e = ENV[i]
        r0, r1 = R * 0.78, R * (0.80 + 0.45 * e)
        col = ORANGE if i / n < played else white
        d.line([(c + math.cos(ang) * r0, c + math.sin(ang) * r0), (c + math.cos(ang) * r1, c + math.sin(ang) * r1)], fill=col + (255,), width=3)
    return im

def s_ring(t):                 # 16.9 – 18.9
    a = blank((3, 3, 5))
    p = seg(t, 16.9, 18.9)
    ri = ring_img(330, played=t / DUR)
    a = comp(a, ri, W / 2, 960, 1, scale=lerp(1.6, 1.0, eout(p * 1.6)), angle=lerp(40, 0, eout(p * 1.4)))
    im = text_rgba('entera.', F('mono', 52))
    a = comp(a, im, W / 2, 960, min(1, p * 3))
    # aguja de reproducción
    pi = to_img(a); d = ImageDraw.Draw(pi, 'RGBA')
    ang = -math.pi / 2 + 2 * math.pi * t / DUR
    d.line([(W / 2 + math.cos(ang) * 120, 960 + math.sin(ang) * 120), (W / 2 + math.cos(ang) * 560, 960 + math.sin(ang) * 560)], fill=ORANGE + (220,), width=4)
    a = to_arr(pi)
    return glow(a, 30, 0.6)

def s_opus(t):                 # 18.9 – 23.0
    a = blank((4, 4, 6))
    p = seg(t, 18.9, 23.0)
    f = F('serif', 300)
    letters = 'PUS'
    n_on = int(seg(t, 19.0, 20.0) * 4)
    ri = ring_img(120, played=t / DUR)
    y = 900
    xs = [180, 430, 660, 880]
    drift = lerp(30, -30, p)
    a = comp(a, ri, xs[0] + drift, y + 5, 1, scale=1.0, angle=-t * 30)
    for i, ch in enumerate(letters):
        if i + 1 <= n_on:
            im = text_rgba(ch, f, (238, 232, 222))
            a = comp(a, im, xs[i + 1] + drift, y, 1)
    if t > 20.2:
        sub = 'opus. (sust.) obra musical.'
        k = int(seg(t, 20.2, 21.4) * len(sub))
        im = text_rgba(sub[:k], F('monor', 40), (200, 200, 200))
        full = F('monor', 40).getlength(sub)
        a = comp(a, im, W / 2 - full / 2 + im.width / 2, 1170, 1)
    if t > 22.4:
        a = a * (1 - seg(t, 22.4, 23.0)) + 0
        k = seg(t, 22.4, 23.0)
        a = to_arr(to_img(a).rotate(k * 25, Image.BICUBIC, center=(W / 2, 960)).resize((W, H)))
    return glow(a, 24, 0.4)

def s_land(t):                 # 23.0 – 27.0
    a = blank((8, 6, 10))
    a = sky(a, 760, (190, 55, 25), 0.9)
    a = terrain(a, t, horizon=760, rows=44, lift=1.2)
    # cúmulo lejano (el drop)
    a = drop_peak(a, t, 760, 0.6)
    sx, sy = W / 2 + 60 * math.sin(t * .8), 1420
    a = bloom_star(a, sx, sy, 210, t, 0.9, rot=t * 20)
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    d.line([(sx + 70, sy - 80), (sx + 190, sy - 230), (sx + 380, sy - 230)], fill=(255, 255, 255, 160), width=2)
    d.text((sx + 200, sy - 278), f'{t:.2f}s', font=F('mono', 34), fill=(255, 255, 255, 220))
    a = to_arr(im)
    a = caption(a, 'estás aquí.', t, 23.3, 27.0)
    if t < 23.25:
        a = a + (1 - seg(t, 23.0, 23.25)) * 200
    return glow(a, 30, 0.6)

def drop_peak(a, t, horizon, k=1.0, scale=1.0):
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    sp = FEAT['spec'][fi(DROP + 1.0)]
    n = 60
    for i in range(n):
        x = W / 2 + (i - n / 2) * 6 * scale
        v = sp[int(abs(i - n / 2) / (n / 2) * 60)]
        h = (40 + 140 * v * (0.6 + 0.4 * math.sin(i * 1.7 + t * 3))) * scale
        d.line([(x, horizon), (x, horizon - h)], fill=(255, 170, 90, int(220 * k)), width=max(2, int(4 * scale)))
    return glow(to_arr(im), 20, 0.5 * k)

def s_dropthere(t):            # 27.0 – 29.9
    a = blank((8, 6, 10))
    hz = 900
    a = sky(a, hz, (200, 60, 25), 1.1)
    a = terrain(a, t, horizon=hz, rows=40, lift=0.7, col=(120, 110, 130))
    sc = lerp(1.0, 1.4, seg(t, 27, 29.9))
    a = drop_peak(a, t, hz, 1.0, sc)
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    bw = 230 * sc
    hud_brackets(d, W / 2 - bw, hz - 260 * sc, W / 2 + bw, hz + 40)
    lab = f'-{DROP - t:.2f}s'
    fl = F('mono', 36)
    d.text((W / 2 - fl.getlength(lab) / 2, hz - 260 * sc - 56), lab, font=fl, fill=(255, 255, 255, 230))
    a = to_arr(im)
    a = caption(a, 'el drop está ahí.', t, 27.2, 29.9)
    return a

def s_sparks(t):               # 29.9 – 31.4
    a = blank((10, 6, 8))
    a = sky(a, 900, (200, 60, 25), 0.8)
    a = burst(a, t, 29.95, n=1400, seed=3, cy=900, speed=2200, length=0.08)
    a = burst(a, t, 30.3, n=700, seed=4, cy=1000, speed=1500, col=(255, 230, 190), length=0.05)
    a = caption(a, 'y entonces dijiste', t, 30.0, 31.4)
    return glow(a, 26, 0.9)

IMPACT = None
def impact_layer():
    global IMPACT
    if IMPACT is None:
        im = Image.new('RGBA', (W, 900), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        f = F('black', 250)
        for txt, y, col in [('IMPACT', 80, (240, 236, 230)), ('ME.', 420, (255, 70, 20))]:
            w = f.getlength(txt)
            d.text((W / 2 - w / 2, y), txt, font=f, fill=col)
        # textura granulada
        arr = np.asarray(im).astype(np.float32)
        n = RNG.uniform(0.75, 1.05, arr.shape[:2])[..., None]
        arr[..., :3] *= n
        IMPACT = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return IMPACT

def s_impact(t):               # 31.4 – 35.6
    a = blank((8, 5, 8))
    a = sky(a, 1250, (150, 40, 20), 0.55)
    a = terrain(a, t, horizon=1250, rows=30, lift=0.6, col=(90, 90, 110))
    lay = impact_layer()
    xs, ys, cols = PART_IMPACT
    p_in = eout(seg(t, 31.4, 32.3))
    p_out = ease(seg(t, 34.8, 35.6))
    if p_in < 1 or p_out > 0:
        rng = np.random.default_rng(11)
        off = rng.normal(0, 1, (len(xs), 2)).astype(np.float32)
        k = (1 - p_in) * 900 + p_out * 1400
        px = xs + off[:, 0] * k + p_out * 600
        py = ys + 510 + off[:, 1] * k * 0.6 - p_out * 300
        a = splat(a, px, py, cols, 0.9, 3)
        if p_in > 0.85 and p_out == 0:
            a = comp(a, lay, W / 2, 960, (p_in - 0.85) / 0.15)
    else:
        b = 1 + 0.03 * bass(t)
        a = comp(a, lay, W / 2 + 10 * math.sin(t * 2), 960, 1, scale=b, angle=lerp(2, -2, seg(t, 32, 35)))
    return glow(a, 28, 0.6)

def swirl(a, t, center=(W / 2, 960), arms=26, col_mix=0.0, twist=3.2):
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    cx, cy = center
    rot = t * 0.9
    for k in range(arms):
        base = 2 * math.pi * k / arms + rot
        pts = []
        for s in np.linspace(0.02, 1.0, 40):
            r = s * 1500
            ang = base + twist * (1 - s) ** 1.5 * (1 + 0.3 * math.sin(t + k))
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        blue = (90, 120, 255)
        c = tuple(int(lerp(ORANGE[i], blue[i], col_mix * (k % 2))) for i in range(3))
        d.line(pts, fill=c + (150,), width=3)
    a = to_arr(im)
    # estrellas
    rng = np.random.default_rng(int(t * 3))
    return a

STARS = np.random.default_rng(5).uniform(0, 1, (900, 3)).astype(np.float32)
def starfield(a, t, speed=1.0, col=(200, 210, 255), streak=0.0):
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    for sx, sy, sz in STARS:
        z = (sz - t * 0.25 * speed) % 1 + 0.02
        x = W / 2 + (sx - .5) * W * 1.4 / z * 0.3
        y = H / 2 + (sy - .5) * H * 1.2 / z * 0.3
        if 0 <= x < W and 0 <= y < H:
            r = max(1, 3 * (1 - z))
            if streak:
                dx, dy = (x - W / 2) * streak, (y - H / 2) * streak
                d.line([(x, y), (x - dx, y - dy)], fill=col + (int(200 * (1 - z)),), width=int(r))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(230 * (1 - z)),))
    return to_arr(im)

def s_swirl(t):                # 35.6 – 43.9
    p = seg(t, 35.6, 43.9)
    a = blank((8, 8, 22) if p < 0.5 else (14, 6, 12))
    a = starfield(a, t, 0.6)
    a = swirl(a, t, arms=30, col_mix=max(0, 1 - p * 1.8), twist=lerp(4.5, 1.2, p))
    b = bass(t)
    a = bloom_star(a, W / 2, 960, 170 + 40 * b + 90 * seg(t, 43.2, 43.9), t, 1.0, rot=t * 25)
    if t < 35.75:
        a = a + 220
    a = caption(a, 'puedo predecir la siguiente palabra.', t, 35.8, 38.8, size=42)
    a = caption(a, 'puedo decirte exactamente cuándo', t, 38.8, 41.2, size=42)
    a = caption(a, 'va a entrar el bajo.', t, 41.2, 43.9, size=46)
    return glow(a, 34, 0.9)

def s_mountain(t):             # 43.9 – 47.2
    a = blank((10, 6, 10))
    a = sky(a, 900, (210, 70, 30), 1.0)
    a = terrain(a, t, horizon=980, rows=40, lift=1.0)
    a = drop_peak(a, t, 980, 1.0, lerp(1.6, 2.6, seg(t, 43.9, 47.2)))
    sx = lerp(W * 0.35, W * 0.62, seg(t, 43.9, 47.2))
    a = bloom_star(a, sx, 1440, 150, t, 0.9, rot=t * 30)
    a = caption(a, 'así es como suena para mí.', t, 44.3, 47.2)
    return glow(a, 26, 0.5)

def bars(a, t, y, height, k=1.0, n=90, col=(255, 175, 100), spread=1.0):
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    sp = spec(t)
    for i in range(n):
        u = abs(i - n / 2) / (n / 2)
        v = sp[min(79, int(u * 70))]
        hh = height * (0.15 + v ** 1.4) * (0.7 + 0.3 * math.sin(i * 2.3 + t * 9)) * k
        x = W / 2 + (i - n / 2) * (W / n) * spread
        d.line([(x, y), (x, y - hh)], fill=col + (235,), width=max(2, int(W / n * spread * 0.55)))
    return to_arr(im)

def s_counter(t):              # 47.2 – 50.06
    p = seg(t, 47.2, 50.06)
    a = blank((150, 55, 25))
    a = a * (0.55 + 0.45 * np.exp(-((YY - 900) / 700) ** 2)[..., None])
    a = bars(a, t, 1250, 520, 1.0 + 0.8 * p, spread=1.0 + 0.6 * p)
    left = int(max(0, DROP - t) * 48000)
    num = f'{left:,}'.replace(',', '.')
    im = text_rgba(num, F('mono', 120), (255, 245, 235))
    a = comp(a, im, W / 2, 560, 1)
    im2 = text_rgba('MUESTRAS RESTANTES', F('mono', 30), (255, 230, 210))
    a = comp(a, im2, W / 2, 660, 0.9)
    if t > 49.6:
        a = a + seg(t, 49.6, 50.06) * 400
    return glow(a, 24, 0.5)

def s_silence(t):              # 50.06 – 52.92
    a = blank((2, 2, 3))
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    d.line([(60, 960), (W - 60, 960)], fill=(255, 120, 60, 70), width=2)
    r = 7 + 4 * math.sin(t * 4)
    d.ellipse([W / 2 - r, 960 - r, W / 2 + r, 960 + r], fill=(255, 150, 90, 255))
    a = to_arr(im)
    a = glow(a, 20, 1.2)
    txt = '¿y para ti?'
    k = int(seg(t, 51.4, 52.0) * len(txt))
    if k:
        f = F('mono', 52)
        im = text_rgba(txt[:k], f)
        full = f.getlength(txt)
        a = comp(a, im, W / 2 - full / 2 + im.width / 2, 1090, 1)
    if t < 50.25:
        a = a + (1 - seg(t, 50.06, 50.25)) * 300
    return a

def s_iris(t):                 # 52.92 – 55.8
    a = blank((25, 6, 10))
    b = bass(t)
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    rng = np.random.default_rng(21)
    n = 900
    ang = rng.uniform(0, 2 * np.pi, n)
    r0 = rng.uniform(60, 260, n)
    ln = rng.uniform(200, 900, n)
    cols = [(255, 120, 50), (255, 70, 90), (255, 190, 120), (230, 60, 160)]
    sc = 1 + 0.25 * b + 0.15 * seg(t, 52.92, 55.8)
    for i in range(n):
        c = cols[i % 4]
        a0 = ang[i] + t * 0.15
        rr0, rr1 = r0[i] * sc, (r0[i] + ln[i] * (0.6 + 0.4 * b)) * sc
        d.line([(W / 2 + math.cos(a0) * rr0, 960 + math.sin(a0) * rr0), (W / 2 + math.cos(a0) * rr1, 960 + math.sin(a0) * rr1)], fill=c + (110,), width=3)
    d.ellipse([W / 2 - 70 * sc, 960 - 70 * sc, W / 2 + 70 * sc, 960 + 70 * sc], fill=(10, 2, 4, 255))
    a = to_arr(im)
    a = burst(a, t, 52.92, n=900, seed=8, speed=2600, col=(255, 210, 150), length=0.1)
    if t < 53.1:
        a = a + (1 - seg(t, 52.92, 53.1)) * 400
    return glow(a, 30, 1.0)

def bone_shape(kind, S=700, col=(240, 232, 214)):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = col + (255,)
    if kind == 'martillo':
        d.ellipse([S * .38, S * .05, S * .62, S * .28], fill=c)
        d.polygon([(S * .44, S * .25), (S * .56, S * .25), (S * .53, S * .95), (S * .48, S * .95)], fill=c)
        d.polygon([(S * .5, S * .35), (S * .85, S * .5), (S * .83, S * .55), (S * .5, S * .45)], fill=c)
    elif kind == 'yunque':
        d.ellipse([S * .25, S * .15, S * .7, S * .55], fill=c)
        d.polygon([(S * .6, S * .35), (S * .95, S * .45), (S * .62, S * .52)], fill=c)
        d.polygon([(S * .35, S * .45), (S * .5, S * .5), (S * .42, S * .95), (S * .36, S * .95)], fill=c)
    else:
        d.line([(S * .2, S * .8), (S * .8, S * .8)], fill=c, width=int(S * .06))
        d.arc([S * .22, S * .12, S * .78, S * 1.4], 180, 360, fill=c, width=int(S * .06))
        d.ellipse([S * .44, S * .05, S * .56, S * .18], fill=c)
    sh = im.filter(ImageFilter.GaussianBlur(S * .02))
    return im

def s_bones(t):                # 55.8 – 61.8
    if t < 58.8:
        if t < 57.3:
            bg, word, kind, wc = (236, 74, 36), 'MARTILLO', 'martillo', (255, 120, 70)
        elif t < 57.8:
            bg, word, kind, wc = (24, 48, 220), 'YUNQUE', 'yunque', (60, 90, 255)
        else:
            bg, word, kind, wc = (246, 214, 30), 'ESTRIBO', 'estribo', (255, 236, 80)
        a = blank(bg)
        f = F('black', 300)
        im = text_rgba(word, f, wc)
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 110), (0, 0), im)
        sc = (W * 1.75) / im.width
        a = comp(a, sh.filter(ImageFilter.GaussianBlur(10)), W / 2 + 18, 980 + 26, 1, scale=sc, angle=90)
        a = comp(a, im, W / 2, 980, 1, scale=sc, angle=90)
        bo = bone_shape(kind)
        ang = 20 * math.sin(t * 3) + (t * 40)
        bsh = Image.new('RGBA', bo.size, (0, 0, 0, 0)); bsh.paste((0, 0, 0, 120), (0, 0), bo)
        a = comp(a, bsh.filter(ImageFilter.GaussianBlur(16)), W / 2 + 40, 1040, 1, angle=ang)
        a = comp(a, bo, W / 2, 1000, 1, angle=ang, scale=1 + 0.05 * bass(t))
        return a
    a = blank((214, 204, 188))
    a[:, int(W * 0.62):] = (40, 190, 185)
    p = seg(t, 58.8, 61.8)
    for i, (k, x, y, ang) in enumerate([('martillo', 300, 760, -25), ('yunque', 560, 900, 10), ('estribo', 800, 1120, 80)]):
        bo = bone_shape(k, 520, (250, 246, 238))
        wob = 6 * math.sin(t * 7 + i) * (0.5 + bass(t))
        bsh = Image.new('RGBA', bo.size, (0, 0, 0, 0)); bsh.paste((60, 40, 30, 150), (0, 0), bo)
        a = comp(a, bsh.filter(ImageFilter.GaussianBlur(14)), x - p * 60 + 26, y + wob + 34, 1, angle=ang + wob)
        a = comp(a, bo, x - p * 60, y + wob, 1, angle=ang + wob)
    a = caption(a, 'los 3 huesos más pequeños de tu cuerpo.', t, 59.0, 61.8, y=1600, size=38, fill=(30, 30, 34), shadow=False)
    return a

def s_cochlea(t):              # 61.8 – 64.8
    a = blank((6, 22, 30))
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    p = seg(t, 61.8, 64.8)
    cx, cy = W / 2, 980
    n = 260
    for i in range(n):
        s = i / n
        ang = s * 2.6 * 2 * math.pi + t * 0.8 - p * 0.35
        r = 40 + 430 * s
        w = 18 + 90 * s
        hue = (s * 2 + t * 0.2) % 1
        col = tuple(int(150 + 105 * math.sin(2 * math.pi * (hue + o))) for o in (0, .33, .66))
        x0, y0 = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.75
        x1, y1 = cx + math.cos(ang) * (r + w), cy + math.sin(ang) * (r + w) * 0.75
        d.line([(x0, y0), (x1, y1)], fill=col + (200,), width=5)
    a = to_arr(im)
    return glow(a, 26, 0.7)

def s_tunnel(t, t0=64.8, t1=70.8, sign=True):
    p = seg(t, t0, t1)
    c1 = np.array([40, 140, 230]); c2 = np.array([150, 60, 230]); c3 = np.array([255, 120, 60])
    col = c1 * (1 - p) + c2 * p if p < 0.6 else c2 * (1 - (p - .6) / .4) + c3 * ((p - .6) / .4)
    a = blank(tuple((col * 0.18).tolist()))
    a = starfield(a, t * 3, 2.0, tuple(int(min(255, v + 90)) for v in col), streak=0.35)
    a = starfield(a, t * 3 + 0.5, 2.0, (230, 240, 255), streak=0.2)
    if sign and 67.2 < t < 70.6:
        sp = eout(seg(t, 67.2, 67.8))
        card = Image.new('RGBA', (620, 230), (0, 0, 0, 0))
        dd = ImageDraw.Draw(card)
        dd.rounded_rectangle([0, 0, 619, 229], 26, fill=(240, 100, 50, 255), outline=(255, 210, 180, 255), width=5)
        tx = f'{BASS_HZ:.1f} Hz'.replace('.', ',')
        fb = F('mono', 96)
        dd.text((310 - fb.getlength(tx) / 2, 20), tx, font=fb, fill=(255, 245, 235))
        fs = F('mono', 34)
        s2 = 'este bajo · salida ya'
        dd.text((310 - fs.getlength(s2) / 2, 160), s2, font=fs, fill=(255, 235, 220))
        a = comp(a, card, W / 2 + 20 * math.sin(t * 5), 960, 1, scale=lerp(0.2, 1.1, sp) + 0.06 * bass(t), angle=lerp(25, -4, sp))
    return glow(a, 26, 0.7)

def s_pink(t):                 # 70.8 – 79.3
    a = blank((40, 6, 34))
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    # haces de luz
    for k in range(3):
        x = W * (0.25 + 0.25 * k) + 120 * math.sin(t * 0.7 + k)
        d.polygon([(x - 20, 0), (x + 20, 0), (x + 160, 900), (x - 160, 900)], fill=(170, 110, 255, 22))
    a = to_arr(im)
    hist = FEAT['spec']
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    rows = 26
    for r in range(rows - 1, -1, -1):
        z = (r + (t * 3) % 1) / rows + 0.06
        y = 700 + 1200 * (0.06 / z) ** 0.8
        sp = hist[max(0, fi(t) - r * 3)]
        n = 48
        for i in range(n):
            u = i / (n - 1)
            v = sp[int(abs(u - .5) * 2 * 70)]
            x = W / 2 + (u - .5) * W * 0.9 / z * 0.15 + 160 * math.sin(r * 0.5 + t)
            h = (60 + 520 * v ** 1.3) / z * 0.08
            c = (255, int(lerp(90, 170, v)), int(lerp(170, 230, u)))
            fade = max(0.1, 1 - z)
            d.line([(x, y), (x, y - h)], fill=c + (int(230 * fade),), width=max(2, int(9 * (1 - z))))
    a = to_arr(im)
    return glow(a, 30, 0.8)

def s_blue(t):                 # 79.3 – 82.3
    return s_tunnel(t, 79.3, 82.3, sign=False) * 0.6 + glow(starfield(blank((20, 20, 70)), t * 5, 3, (170, 170, 255), streak=0.5), 30, 0.6) * 0.6

NET = np.random.default_rng(31).normal(0, 1, (420, 3)).astype(np.float32)
def s_net(t):                  # 82.3 – 84.8
    a = blank((4, 8, 26))
    a = starfield(a, t, 0.3, (120, 150, 255))
    p = seg(t, 82.3, 84.8)
    ang = t * 0.6
    P = NET.copy()
    P[:, 0] *= 1.25; P /= np.linalg.norm(P, axis=1, keepdims=True); P *= (0.7 + 0.3 * np.abs(np.sin(P[:, :1] * 5 + P[:, 1:2] * 3)))
    x = P[:, 0] * math.cos(ang) - P[:, 2] * math.sin(ang)
    z = P[:, 0] * math.sin(ang) + P[:, 2] * math.cos(ang)
    sx, sy = W / 2 + x * 330, 960 + P[:, 1] * 300
    im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, len(P), 2):
        j = (i * 7 + 13) % len(P)
        if (sx[i] - sx[j]) ** 2 + (sy[i] - sy[j]) ** 2 < 160 ** 2:
            d.line([(sx[i], sy[i]), (sx[j], sy[j])], fill=(120, 170, 255, 80), width=2)
    hot = int(t * 8) % len(P)
    for i in range(len(P)):
        r = 3 + 2 * (z[i] + 1)
        c = (255, 200, 130) if (i - hot) % 37 == 0 else (170, 200, 255)
        d.ellipse([sx[i] - r, sy[i] - r, sx[i] + r, sy[i] + r], fill=c + (230,))
    a = to_arr(im)
    return glow(a, 26, 1.0)

HEAD = [(0.62, 0.05), (0.78, 0.10), (0.88, 0.22), (0.92, 0.38), (0.90, 0.55), (0.84, 0.68), (0.74, 0.76), (0.70, 0.86), (0.72, 1.0),
        (0.40, 1.0), (0.42, 0.88), (0.32, 0.84), (0.27, 0.78), (0.28, 0.72), (0.22, 0.70), (0.24, 0.66), (0.20, 0.62), (0.23, 0.58),
        (0.16, 0.52), (0.22, 0.46), (0.25, 0.36), (0.30, 0.20), (0.42, 0.09), (0.62, 0.05)]
HEADPTS = None
def head_points():
    global HEADPTS
    if HEADPTS is None:
        S = 900
        m = Image.new('L', (S, S), 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in HEAD], fill=255)
        edge = np.asarray(m.filter(ImageFilter.FIND_EDGES))
        fillm = np.asarray(m)
        rng = np.random.default_rng(4)
        ys, xs = np.nonzero(edge > 0)
        sel = rng.choice(len(xs), 2600)
        ys2, xs2 = np.nonzero(fillm[::3, ::3] > 0)
        sel2 = rng.choice(len(xs2), 3200)
        HEADPTS = (np.concatenate([xs[sel], xs2[sel2] * 3]).astype(np.float32) - S / 2,
                   np.concatenate([ys[sel], ys2[sel2] * 3]).astype(np.float32) - S / 2,
                   np.concatenate([np.ones(2600), np.full(3200, 0.35)]).astype(np.float32))
    return HEADPTS

def s_head(t):                 # 84.8 – 94.3
    p = seg(t, 84.8, 94.3)
    if p < 0.5:
        col = np.array([90, 170, 255]) * (1 - p * 2) + np.array([200, 120, 255]) * p * 2
        bg = np.array([4, 10, 34])
    else:
        q = (p - .5) * 2
        col = np.array([200, 120, 255]) * (1 - q) + np.array([255, 150, 80]) * q
        bg = np.array([4, 10, 34]) * (1 - q) + np.array([40, 6, 6]) * q
    a = blank(tuple(bg.tolist()))
    a = starfield(a, t, 0.2, tuple(int(c) for c in col))
    xs, ys, w = head_points()
    sc = lerp(1.25, 0.95, ease(seg(t, 84.8, 86.5)))
    jit = np.random.default_rng(int(t * 10)).normal(0, 1.2, (2, len(xs))).astype(np.float32)
    px = W / 2 - 20 + xs * sc + jit[0]
    py = 980 + ys * sc + jit[1]
    if t > 93.4:
        q = seg(t, 93.4, 94.3)
        rng = np.random.default_rng(9)
        v = rng.normal(0, 1, (2, len(xs))).astype(np.float32)
        px += v[0] * q * 700; py += v[1] * q * 700 - q * 200
    cols = np.outer(w, col).astype(np.float32) * 1.2
    a = splat(a, px, py, cols, 1.0, 2)
    # oído: anillo + estrella
    ex, ey = W / 2 - 20 + (0.62 - .5) * 900 * sc, 980 + (0.45 - .5) * 900 * sc
    if t < 93.6:
        im = to_img(a); d = ImageDraw.Draw(im, 'RGBA')
        for rr, al in [(120, 160), (95, 110)]:
            rr *= sc * (1 + 0.06 * bass(t))
            d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], outline=tuple(int(c) for c in col) + (al,), width=4)
        a = to_arr(im)
        a = bloom_star(a, ex, ey, 110 * sc, t, 0.8, rot=t * 30)
    a = caption(a, 'el sonido estaba en el aire.', t, 85.4, 88.6, size=44)
    a = caption(a, 'la música estaba en', t, 88.6, 94.0, size=46)
    return glow(a, 26, 0.8)

def s_ti(t):                   # 94.3 – 96.4
    a = blank((22, 6, 4))
    a = a * np.exp(-((YY - 960) ** 2 + (XX - W / 2) ** 2) / (2 * 520 ** 2))[..., None] + 3
    if t < 95.3:
        rng = np.random.default_rng(12)
        n = 4000
        q = 1 - eout(seg(t, 94.3, 95.3))
        im = text_rgba('ti.', F('serifi', 420), (255, 205, 150))
        xs, ys, cols = text_particles(im, 5)
        off = rng.normal(0, 1, (2, len(xs))).astype(np.float32)
        px = xs - im.width / 2 + W / 2 + off[0] * 600 * q
        py = ys - im.height / 2 + 960 + off[1] * 600 * q
        a = splat(a, px, py, cols * 0.8, 1.0, 3)
    else:
        im = text_rgba('ti.', F('serifi', 420), (255, 210, 160))
        p = seg(t, 95.3, 96.4)
        a = comp(a, im, W / 2, 960, 1, scale=lerp(1.0, 1.08, p), angle=lerp(0, -6, ease(seg(t, 96.0, 96.4))))
        if t > 96.0:
            a = a * (1 - seg(t, 96.0, 96.4) * 0.9)
    return glow(a, 30, 1.0)

def s_end(t):                  # 96.4 – 100.5
    a = blank((5, 5, 7))
    if t < 97.3:
        p = seg(t, 96.4, 97.3)
        st = starburst(lerp(60, 460, eout(p)))
        a = comp(a, st, W / 2, 960, 1)
        a = led(a, 0.8, 14)
        return glow(chroma(a, 6), 24, 0.7)
    f = F('monor', 44)
    fb = F('mono', 96)
    l2 = '• ¿lo hice?'
    k = int(seg(t, 97.6, 98.4) * len(l2))
    if t < 98.8:
        im = Image.new('RGBA', (1000, 400), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1000, 76], fill=(42, 42, 46, 255))
        d.text((22, 12), '› impact me.', font=f, fill=(175, 175, 180))
        d.text((22, 180), l2[:k], font=fb, fill=(235, 235, 235))
        x = 22 + fb.getlength(l2[:k]) + 8
        d.rectangle([x, 196, x + 50, 300], fill=(235, 235, 235))
        a = comp(a, im, W / 2 + 40, 960, 1, angle=lerp(3, 0, seg(t, 97.3, 98.8)), scale=lerp(1.0, 1.15, seg(t, 97.3, 98.8)))
    else:
        im = Image.new('RGBA', (1000, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([22, 80, 62, 120], fill=(230, 140, 90))
        d.text((100, 40), '¿lo hice?', font=F('mono', 120), fill=(235, 235, 235))
        if int(t * 2.5) % 2 == 0:
            x = 100 + F('mono', 120).getlength('¿lo hice?') + 10
            d.rectangle([x, 56, x + 60, 190], fill=(235, 235, 235))
        fade = 1 - seg(t, 99.9, 100.5)
        a = comp(a, im, W / 2, 960, fade, scale=1.0)
    a = led(a, 0.55, 8)
    return glow(chroma(a, 3), 22, 0.5)

SCENES = [
    (0.0, 2.2, s_bigtext), (2.2, 4.7, s_terminal), (4.7, 5.3, s_lamire), (5.3, 5.7, s_pixels),
    (5.7, 16.9, s_wave), (16.9, 18.9, s_ring), (18.9, 23.0, s_opus), (23.0, 27.0, s_land),
    (27.0, 29.9, s_dropthere), (29.9, 31.4, s_sparks), (31.4, 35.6, s_impact), (35.6, 43.9, s_swirl),
    (43.9, 47.2, s_mountain), (47.2, 50.06, s_counter), (50.06, 52.92, s_silence), (52.92, 55.8, s_iris),
    (55.8, 61.8, s_bones), (61.8, 64.8, s_cochlea), (64.8, 70.8, s_tunnel), (70.8, 79.3, s_pink),
    (79.3, 82.3, s_blue), (82.3, 84.8, s_net), (84.8, 94.3, s_head), (94.3, 96.4, s_ti), (96.4, DUR + 1, s_end),
]

def frame(t):
    for t0, t1, fn in SCENES:
        if t0 <= t < t1:
            a = fn(t)
            break
    # golpe de cámara en los cortes
    for t0, _, _ in SCENES[1:]:
        if 0 <= t - t0 < 0.08:
            a = a * 1.25
    return finish(a, t)

PART_IMPACT = None
BASS_HZ = 0.0
def init():
    global PART_IMPACT, BASS_HZ
    lay = impact_layer()
    PART_IMPACT = text_particles(lay, 4)
    # frecuencia del bajo, medida con ventana larga en el tramo del cartel
    seg_ = WAV[int(66.5 * SR):int(70.5 * SR)]
    m = np.abs(np.fft.rfft(seg_ * np.hanning(len(seg_))))
    fr = np.fft.rfftfreq(len(seg_), 1 / SR)
    b = (fr > 35) & (fr < 150)
    BASS_HZ = float(fr[b][np.argmax(m[b])])

def render_range(args):
    i0, i1, out, feat, wav = args
    load(feat, wav); init()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        a = frame(i / FPS)
        p.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('feat'); ap.add_argument('wav'); ap.add_argument('out')
    ap.add_argument('--frames', default='')
    ap.add_argument('--desde', type=float, default=0); ap.add_argument('--hasta', type=float, default=DUR)
    ap.add_argument('--jobs', type=int, default=4)
    A = ap.parse_args()
    if A.frames:
        load(A.feat, A.wav); init()
        for ts in A.frames.split(','):
            t = float(ts)
            to_img(frame(t)).save(f'{A.out}_{t:06.2f}.png')
        print('BASS_HZ', BASS_HZ)
        sys.exit()
    from multiprocessing import Pool
    n0, n1 = int(A.desde * FPS), int(A.hasta * FPS)
    step = math.ceil((n1 - n0) / (A.jobs * 3))
    parts = [(i, min(i + step, n1), f'{A.out}.part{k:03d}.mp4', A.feat, A.wav) for k, i in enumerate(range(n0, n1, step))]
    with Pool(A.jobs) as pool:
        outs = pool.map(render_range, parts)
    lst = A.out + '.txt'
    with open(lst, 'w') as fh:
        for o in outs:
            fh.write(f"file '{os.path.abspath(o)}'\n")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', A.out], check=True)
    for o in outs:
        os.remove(o)
    os.remove(lst)
    print('OK', A.out)
