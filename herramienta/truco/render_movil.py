#!/usr/bin/env python3
"""«DÍA 1 → DÍA 365»: SCROLL vs DISCIPLINA. Vídeo sin voz (música + efectos), estilo muñecos blancos sobre negro.

  python herramienta/truco/render_movil.py proyectos/movil-365 [--prueba 0,3,8,14]

Escribe <proyecto>/video.mp4 (con música propia) y <proyecto>/video-sin-musica.mp4 (solo efectos, para poner un sonido en tendencia en TikTok).
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, fuente, clamp, ease_out, ease_io,
                          back_out, ventana, capa_foco, texto_centro)
import render_truco

SUELO = 1200
render_truco.SUELO_Y = SUELO          # los charcos de luz de capa_foco van a este suelo
XL, XR = 290, 800                     # muñeco izquierdo (scroll) y derecho (disciplina)
ESC = .9
BH = 48                               # alto de cada bloque
NBLOQ = 10
ROJO = (235, 64, 64)
AZUL = (110, 170, 255)
HABITOS = ["LEER", "ENTRENAR", "ESTUDIAR", "DORMIR BIEN", "AHORRAR", "CREAR", "APRENDER", "CONSTANCIA", "PACIENCIA", "DISCIPLINA"]

DIAS = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 240, 300, 365]
T_INI = 1.3
_g = np.linspace(.95, .62, len(DIAS) - 1)
TD = [T_INI] + list(T_INI + np.cumsum(_g))         # instante en que aparece cada día
T365 = TD[-1]
T45 = TD[DIAS.index(45)]
T60 = TD[DIAS.index(60)]
S1, S2, S3, S4 = T365 + 1.7, T365 + 2.5, T365 + 3.4, T365 + 4.5   # líneas del dato
TQ = T365 + 6.9                                                  # ¿cuál eres tú?
DUR = T365 + 10.2

# ---------- muñeco articulado ----------
P_PIE = dict(hip=(0, -80), k1=(-11, -40), f1=(-12, 0), k2=(11, -40), f2=(12, 0), sh=(0, -150),
             e1=(-34, -112), h1=(-38, -72), e2=(34, -112), h2=(38, -72), hd=(0, -198))
P_ARRIBA = dict(P_PIE, e1=(-46, -186), h1=(-62, -232), e2=(46, -186), h2=(62, -232))
P_MOVIL = dict(hip=(0, -16), k1=(38, -58), f1=(80, 0), k2=(48, -52), f2=(90, 0), sh=(-4, -92),
               e1=(16, -52), h1=(44, -82), e2=(24, -50), h2=(48, -78), hd=(12, -134))
P_AGACHA = dict(hip=(0, -52), k1=(-24, -34), f1=(-14, 0), k2=(24, -34), f2=(14, 0), sh=(10, -118),
                e1=(-10, -80), h1=(-30, -40), e2=(40, -84), h2=(46, -44), hd=(16, -162))


def mezcla_pose(a, b, u):
    return {k: (a[k][0] + (b[k][0] - a[k][0]) * u, a[k][1] + (b[k][1] - a[k][1]) * u) for k in a}


def muneco(d, x, y, s, pose, dire=1, col=(236, 236, 236)):
    P = {k: (x + dire * v[0] * s, y + v[1] * s) for k, v in pose.items()}
    def L(a, b, w):
        d.line([P[a], P[b]], fill=col, width=int(w * s))
        for p in (a, b):
            r = w * s / 2; d.ellipse([P[p][0] - r, P[p][1] - r, P[p][0] + r, P[p][1] + r], fill=col)
    L("hip", "k1", 19); L("k1", "f1", 19); L("hip", "k2", 19); L("k2", "f2", 19)
    L("hip", "sh", 52)
    L("sh", "e1", 16); L("e1", "h1", 16); L("sh", "e2", 16); L("e2", "h2", 16)
    hx, hy = P["hd"]; r = 27 * s
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    return P


def corazon(d, cx, cy, r, col):
    d.ellipse([cx - r, cy - r * .9, cx, cy + r * .1], fill=col)
    d.ellipse([cx, cy - r * .9, cx + r, cy + r * .1], fill=col)
    d.polygon([(cx - r * .97, cy - r * .25), (cx + r * .97, cy - r * .25), (cx, cy + r * 1.05)], fill=col)


def dia_en(t):
    i = max(k for k in range(len(TD)) if t >= TD[k]) if t >= TD[0] else 0
    return i


def bloques_en(t):
    """altura de la columna en bloques (float, animada)."""
    def obj(i): return round(math.sqrt(DIAS[i] / 365) * NBLOQ)
    if t < TD[0]: return 0.
    i = dia_en(t)
    a = obj(i - 1) if i > 0 else 0
    return a + (obj(i) - a) * back_out((t - TD[i]) / .28)


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.full((H, W), .012, np.float32)
    base += (yy > SUELO) * .035 * np.exp(-(yy - SUELO) / 260)
    base += np.exp(-((yy - SUELO) / 3) ** 2) * .05
    base *= np.clip(1 - .55 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - 900) / (H * .6)) ** 2), .2, 1)
    fL = capa_foco(XL, 60, 420, -40, SUELO)
    fR = capa_foco(XR, 60, 420, -40, SUELO)
    rng = np.random.default_rng(7)
    flick = rng.normal(0, 1, int(DUR * FPS) + 10)
    corazones = [(T_INI + .4 + k * .33 + rng.uniform(0, .12), rng.uniform(-30, 40), rng.uniform(.8, 1.2)) for k in range(80)]

    def fotograma(t, n):
        fin = t >= T365
        # luces: al final, la izquierda se apaga un poco y la derecha se vuelve dorada
        lL = 1 - .45 * ease_out((t - T365) / .8)
        lR = 1 + .5 * ease_out((t - T365) / .5)
        lum = base + fL * lL * (1 + .02 * flick[n])
        img = np.repeat(lum[..., None], 3, 2) + fR[..., None] * lR * (1 + .015 * flick[n - 1])
        if fin:
            k = ease_out((t - T365) / .6)
            img += fR[..., None] * k * .55 * np.array([1, .72, .25], np.float32)
        if T365 <= t < T365 + .35:
            img += .2 * (1 - (t - T365) / .35)
        im = Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8)).convert("RGBA")

        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)
        i = dia_en(t); dia = DIAS[i]

        # ---------- izquierda: SCROLL (se hunde) ----------
        prof = 0 if t < TD[0] else 230 * math.sqrt(DIAS[i] / 365) if i == 0 else \
            230 * (math.sqrt(DIAS[i - 1] / 365) + (math.sqrt(DIAS[i] / 365) - math.sqrt(DIAS[i - 1] / 365)) * ease_io((t - TD[i]) / .4))
        if prof > 2:
            ancho = 150
            d.rectangle([XL - ancho, SUELO, XL + ancho, SUELO + prof], fill=(6, 6, 6, 255))
            d.line([XL - ancho, SUELO, XL - ancho, SUELO + prof], fill=(70, 70, 70, 255), width=3)
            d.line([XL + ancho, SUELO, XL + ancho, SUELO + prof], fill=(70, 70, 70, 255), width=3)
            d.line([XL - ancho, SUELO + prof, XL + ancho, SUELO + prof], fill=(50, 50, 50, 255), width=3)
        u_sent = ease_io((t - T_INI) / .45)
        pose = mezcla_pose(P_PIE, P_MOVIL, u_sent)
        pose["hd"] = (pose["hd"][0], pose["hd"][1] + (2 * math.sin(t * 9) if u_sent > .9 else 0))
        PL = muneco(d, XL - 30 * u_sent, SUELO + prof, ESC, pose, 1)
        if u_sent > .5:
            a = clamp((u_sent - .5) * 2)
            hx, hy = PL["h1"]
            d.rounded_rectangle([hx - 4, hy - 30, hx + 14, hy + 4], 4, fill=(20, 20, 30, int(255 * a)), outline=AZUL + (int(255 * a),), width=3)
            dg.ellipse([hx - 70, hy - 110, hx + 60, hy + 30], fill=AZUL + (int(120 * a * (1 + .1 * math.sin(t * 13))),))
            for (tc, dx, sc) in corazones:
                if tc <= t < tc + 1.1 and not (t > TQ):
                    u = (t - tc) / 1.1
                    al = int(255 * (1 - u) * a)
                    corazon(d, hx + dx + 10 * math.sin(u * 6), hy - 40 - 150 * u, 13 * sc, (255, 70, 110, al))
        # etiqueta
        colL = ROJO if fin else (200, 200, 200)
        aL = 1.
        texto_centro(capa, "SCROLL", XL, 900, 46, colL, aL, fnt=F_BLACK, espaciado=4)
        if fin: texto_centro(glow, "SCROLL", XL, 900, 46, ROJO, .8, fnt=F_BLACK, espaciado=4)

        # ---------- derecha: DISCIPLINA (sube) ----------
        nb = bloques_en(t)
        # caída del día 45: un bloque rojo «FALLO» se rompe y el muñeco cae un bloque
        extra = 0.
        if T45 <= t < T45 + .45: extra = BH * back_out((t - T45) / .2)
        caida = 0.
        if T45 + .45 <= t < T45 + 1.0:
            u = (t - T45 - .45) / .55
            extra = BH * (1 - u * u) if u < 1 else 0
        top = SUELO - nb * BH
        bw = 250
        llenos = int(nb + 1e-6)
        for b in range(llenos):
            y1 = SUELO - b * BH; y0 = y1 - BH + 4
            dorado = fin and b == llenos - 1
            c = ORO if dorado else (225, 225, 225)
            d.rounded_rectangle([XR - bw / 2, y0, XR + bw / 2, y1], 6, fill=c + (255,))
            texto_centro(capa, HABITOS[b % len(HABITOS)], XR, (y0 + y1) / 2 + 1, 25, (20, 20, 20), 1, fnt=F_BLACK, espaciado=2)
        frac = nb - llenos
        if frac > .02:
            y1 = SUELO - llenos * BH; y0 = y1 - (BH - 4) * frac
            d.rounded_rectangle([XR - bw / 2, y0, XR + bw / 2, y1], 6, fill=(225, 225, 225, 255))
        # bloque rojo
        if T45 <= t < T45 + 1.6:
            if t < T45 + .45:
                sh = 6 * math.sin(t * 70) if t > T45 + .22 else 0
                y1 = top; y0 = y1 - extra + 4
                d.rounded_rectangle([XR - bw / 2 + sh, y0, XR + bw / 2 + sh, y1], 6, fill=ROJO + (255,))
                if extra > 30: texto_centro(capa, "ME RINDO", XR + sh, (y0 + y1) / 2, 25, (255, 255, 255), 1, fnt=F_BLACK, espaciado=2)
            else:
                u = (t - T45 - .45)
                cx = XR + 220 * u; cy = top - BH / 2 + 900 * u * u
                ang = 2.2 * u
                pts = [(-bw / 2, -BH / 2), (bw / 2, -BH / 2), (bw / 2, BH / 2), (-bw / 2, BH / 2)]
                pts = [(cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang)) for px, py in pts]
                d.polygon(pts, fill=ROJO + (int(255 * clamp(1.6 - u)),))
        yR = top - extra
        pose = dict(P_PIE)
        ib = max((k for k in range(len(TD)) if t >= TD[k]), default=0)
        bob = math.sin(math.pi * clamp((t - TD[ib]) / .3)) if t >= TD[0] else 0
        pose = mezcla_pose(P_PIE, P_AGACHA, .35 * bob)
        if T45 + .45 <= t < T60:
            u = clamp((t - T45 - .45) / .2) * (1 - clamp((t - (T60 - .35)) / .3))
            pose = mezcla_pose(P_PIE, P_AGACHA, u)
        if fin:
            u = (t - T365)
            pose = mezcla_pose(P_PIE, P_ARRIBA, ease_out(u / .35))
            yR -= 50 * math.sin(math.pi * clamp(u / .5)) if u < .5 else 0
        PR = muneco(d, XR, yR, ESC, pose, -1, ORO if fin else (236, 236, 236))
        if fin:
            muneco(dg, XR, yR, ESC, pose, -1, ORO + (160,))
        aR = 1 - clamp((t - (S1 - .3)) / .25)
        yl = min(900, PR["hd"][1] - 70)
        texto_centro(capa, "DISCIPLINA", XR, yl, 46, ORO, aR, fnt=F_BLACK, espaciado=4)

        # ---------- contador de días ----------
        aD = (1 - clamp((t - (S1 - .4)) / .3))
        if aD > 0:
            pop = 1 + .14 * (1 - ease_out((t - TD[i]) / .2)) if t >= TD[0] else 1
            col = ORO if fin else BLANCO
            texto_centro(capa, f"DÍA {dia}", W / 2, 300, 128, col, aD, escala=pop)
            if fin: texto_centro(glow, f"DÍA {dia}", W / 2, 300, 128, ORO, aD * .8, escala=pop)
        aH = ventana(t, -1, TD[3], .3)
        if aH > 0:
            texto_centro(capa, "¿QUIÉN GANA EN 1 AÑO?", W / 2, 420, 60, (210, 210, 210), aH, fnt=F_BOLD)

        # ---------- el dato ----------
        aS = 1 - clamp((t - (TQ - .35)) / .3)
        for (ts, txt, y, sz, col) in ((S1, "6 H DE MÓVIL AL DÍA", 190, 62, BLANCO), (S2, "× 365 DÍAS", 268, 62, BLANCO),
                                      (S3, "= 2.190 HORAS", 362, 96, ROJO), (S4, "(91 DÍAS ENTEROS)", 440, 46, (230, 230, 230))):
            if t >= ts and aS > 0:
                k = back_out((t - ts) / .3)
                texto_centro(capa, txt, W / 2, y, sz, col, aS * clamp((t - ts) / .1), escala=max(k, .01))
                if col == ROJO: texto_centro(glow, txt, W / 2, y, sz, ROJO, aS * .7, escala=max(k, .01))

        # ---------- pregunta final ----------
        if t >= TQ:
            k = back_out((t - TQ) / .35)
            texto_centro(capa, "¿CUÁL ERES TÚ?", W / 2, 300, 104, BLANCO, clamp((t - TQ) / .1), escala=max(k, .01))
            for (tt, num, x, col) in ((TQ + .6, "1", XL, ROJO), (TQ + .9, "2", XR, ORO)):
                if t >= tt:
                    kk = back_out((t - tt) / .3)
                    yy0 = 790 if num == "1" else 458
                    puls = 1 + .05 * math.sin((t - tt) * 6)
                    texto_centro(capa, num, x, yy0, 120 if num == "1" else 92, col, 1, escala=max(kk * puls, .01))
                    texto_centro(glow, num, x, yy0, 120 if num == "1" else 92, col, .8, escala=max(kk * puls, .01))
            if t >= TQ + 1.4:
                texto_centro(capa, "Comenta 1 o 2", W / 2, 388, 46, (200, 200, 200), clamp((t - TQ - 1.4) / .25), fnt=F_BOLD)

        g = glow.filter(ImageFilter.GaussianBlur(24))
        im.alpha_composite(g); im.alpha_composite(g)
        im.alpha_composite(capa)
        if t > DUR - .2:
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((DUR - t) / .2))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): hoja.paste(x, (360 * k, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88)
        print(P / "revision" / "prueba.jpg", "T365=%.2f DUR=%.2f" % (T365, DUR)); return

    # ---------- audio ----------
    sr = 48000
    N = int(DUR * sr) + sr
    tt = np.arange(N) / sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x

    # efectos
    fx = np.zeros(N, np.float32)
    tick = leer(SFX / "clock_tick_1.mp3"); pop = leer(SFX / "ui_pop_1.mp3"); pop2 = leer(SFX / "ui_pop_2.mp3")
    for k, td in enumerate(TD):
        poner(fx, tick, td, .45)
        poner(fx, pop, td + .02, .35)
    poner(fx, leer(SFX / "whoosh_fast_1.mp3"), T_INI, .3)
    poner(fx, leer(SFX / "impact_hit_2.mp3"), T45 + .42, .5)
    poner(fx, leer(SFX / "whoosh_deep_1.mp3"), T45 + .45, .5)
    rs = leer(SFX / "riser_1.mp3"); poner(fx, rs, T365 - len(rs) / sr, .5)
    poner(fx, leer(SFX / "impact_hit_1.mp3"), T365, .9)
    poner(fx, leer(SFX / "sub_drop_1.mp3"), T365, .8)
    for s in (S1, S2): poner(fx, pop2, s, .5)
    poner(fx, leer(SFX / "sub_drop_2.mp3"), S3, .6)
    poner(fx, pop2, S4, .4)
    poner(fx, leer(SFX / "whoosh_fast_2.mp3"), TQ - .05, .45)
    for s in (TQ + .6, TQ + .9): poner(fx, pop, s, .5)

    # música: piano oscuro La m – Fa – Do – Sol, 96 bpm, con batería que crece con los días
    mu = np.zeros(N, np.float32)
    beat = 60 / 96
    def nota(f, t0, durn, g):
        n = int(durn * sr); x = np.arange(n) / sr
        env = np.exp(-x * 3.2) * np.clip(x / .005, 0, 1)
        y = (np.sin(2 * np.pi * f * x) + .45 * np.sin(4 * np.pi * f * x) + .18 * np.sin(6 * np.pi * f * x)) * env
        poner(mu, y.astype(np.float32), t0, g)
    acordes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    bajos = [55.0, 43.65, 65.41, 49.0]
    silencio = (T365 + .05, S1 - .2)            # golpe y silencio tras el día 365
    compas = 0; tc = 0.
    while tc < DUR:
        a = acordes[compas % 4]
        for e in range(8):
            t0 = tc + e * beat / 2
            if silencio[0] <= t0 < silencio[1]: continue
            f = a[[0, 1, 2, 1, 0, 2, 1, 2][e]] * (2 if e in (2, 5) else 1)
            nota(f, t0, 1.2, .16)
        if not (silencio[0] <= tc < silencio[1]):
            nota(bajos[compas % 4], tc, 2.4, .5)
        tc += 4 * beat; compas += 1
    # batería
    def kick(t0, g):
        n = int(.35 * sr); x = np.arange(n) / sr
        f = 50 + 90 * np.exp(-x * 30)
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-x * 9)
        poner(mu, y.astype(np.float32), t0, g)
    def clap(t0, g):
        n = int(.2 * sr); x = np.arange(n) / sr
        y = rng.normal(0, 1, n) * np.exp(-x * 22)
        poner(mu, y.astype(np.float32), t0, g)
    def hat(t0, g):
        n = int(.05 * sr); x = np.arange(n) / sr
        y = np.diff(rng.normal(0, 1, n + 1)) * np.exp(-x * 80)
        poner(mu, y.astype(np.float32), t0, g)
    t0 = T_INI; k = 0
    while t0 < DUR:
        enS = silencio[0] <= t0 < silencio[1]
        prog = clamp((t0 - T_INI) / (T365 - T_INI))
        if not enS and not (S1 - .2 <= t0 < TQ - .1):
            kick(t0, .5 + .35 * prog if t0 < T365 else .75)
            if (prog > .35 or t0 > T365) and k % 2 == 1: clap(t0, .12)
            if prog > .55 or t0 > T365:
                hat(t0 + beat / 2, .05)
        t0 += beat; k += 1
    # colchón grave para el dato
    pad = np.zeros(N, np.float32)
    for f, g in ((55, .5), (110, .3), (130.81, .2), (164.81, .16)):
        pad += g * np.sin(2 * np.pi * f * tt + 2 * np.sin(2 * np.pi * .1 * tt))
    pad *= np.clip((tt - (T365 + .3)) / .8, 0, 1) * np.clip((TQ + .5 - tt) / .6, 0, 1) * .12
    mu += pad
    mu *= np.clip(tt / .3, 0, 1) * np.clip((DUR - tt) / .4, 0, 1)
    mu = mu / max(np.abs(mu).max(), 1e-6) * .55

    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]
        sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu + fx, "mezcla.wav")
    wav2 = escribir(fx, "mezcla-sin-musica.wav")

    mudo = P / "video-mudo.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", str(mudo)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(DUR * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
        if n % 90 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-sin-musica.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    mudo.unlink()


if __name__ == "__main__":
    main()
