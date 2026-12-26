#!/usr/bin/env python3
"""«EMPIEZO EN 2027»: la gente espera a Año Nuevo, uno empieza hoy. Sin voz, muñecos sobre negro.

  python herramienta/truco/render_2027.py proyectos/empiezo-2027 [--prueba 0,3,8]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, clamp, ease_out, ease_io, back_out, capa_foco, texto_centro, fuente
import render_truco
from render_movil import P_PIE, P_MOVIL, P_ARRIBA, muneco, mezcla_pose, corazon, ROJO, AZUL

SUELO = 1350
render_truco.SUELO_Y = SUELO
FILA = SUELO                      # fila del público (delante)
SH, SC = .85, .85                # escala héroe / público
GRIS = (165, 165, 165)
AZUL_T = (40, 120, 235)

FECHAS = [("DIC", 27, 0.0), ("DIC", 28, 2.2), ("DIC", 29, 3.0), ("DIC", 30, 3.7), ("DIC", 31, 4.4),
          ("ENE", 1, 5.4), ("ENE", 2, 7.6), ("ENE", 3, 8.2), ("ENE", 5, 8.8), ("ENE", 8, 9.4),
          ("ENE", 12, 10.0), ("ENE", 15, 10.6), ("ENE", 21, 11.2)]
T_ENE = 5.4
PASOS = [1.0] + [f[2] for f in FECHAS[1:]]          # el héroe sube un escalón por fecha (empieza HOY)
NPASO = len(PASOS)
SW, SRISE, SX0 = 42, 52, 330
XC = [72, 172, 272]                  # público
CAE = [8.2, 8.8, 9.6]
ORDEN = [1, 0, 2]                          # quién cae en cada fecha
T_TXT1, T_TXT2, T_TXT3 = 12.1, 12.8, 13.6
DUR = 15.6


def paso_xy(k):
    if k <= 0: return SX0 - 20, SUELO
    return SX0 + (k - 1) * SW + SW / 2, SUELO - k * SRISE


def fecha_en(t):
    return max(i for i, f in enumerate(FECHAS) if t >= f[2])


def etiqueta(capa, x, y, txt, fondo, alfa=1., esc=1.):
    if alfa <= 0: return
    d = ImageDraw.Draw(capa)
    f = fuente(F_BLACK, 30 * esc)
    w = d.textlength(txt, font=f) + 26 * esc
    h = 44 * esc
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], h / 2, fill=fondo + (int(255 * alfa),))
    d.text((x, y + 1), txt, font=f, fill=(255, 255, 255, int(255 * alfa)), anchor="mm")


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.full((H, W), .012, np.float32)
    base += (yy > SUELO) * .03 * np.exp(-(yy - SUELO) / 300)
    base += np.exp(-((yy - SUELO) / 3) ** 2) * .05
    base *= np.clip(1 - .55 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - 900) / (H * .6)) ** 2), .2, 1)
    foco = capa_foco(560, 80, 900, -40, SUELO)
    fila = 0
    rng = np.random.default_rng(5)
    fuegos = [(T_ENE + rng.uniform(0, 1.6), rng.uniform(140, 940), rng.uniform(560, 900),
               [(255, 201, 77), (255, 90, 90), (110, 170, 255), (255, 255, 255)][k % 4]) for k in range(9)]
    corazones = [(rng.uniform(0, DUR), rng.integers(0, 6), rng.uniform(-20, 20)) for _ in range(70)]

    def heroe_pos(t):
        k = sum(1 for p in PASOS if t >= p + .45)
        x, y = paso_xy(k); salto = 0.
        for j, p in enumerate(PASOS):
            if p + .12 <= t < p + .45:
                u = (t - p - .12) / .33
                x0, y0 = paso_xy(j); x1, y1 = paso_xy(j + 1)
                x = x0 + (x1 - x0) * ease_io(u); y = y0 + (y1 - y0) * ease_io(u) - 46 * math.sin(math.pi * u)
                salto = math.sin(math.pi * u)
        return x, y, salto

    def fotograma(t, n):
        fin = t >= T_TXT1 - .3
        lum = base + foco * (1 + .02 * math.sin(t * 9)) + fila
        img = np.repeat(lum[..., None], 3, 2)
        if fin:
            img += foco[..., None] * .5 * ease_out((t - T_TXT1 + .3) / .6) * np.array([1, .75, .3], np.float32)
        if T_ENE <= t < T_ENE + .3:
            img += .18 * (1 - (t - T_ENE) / .3)
        im = Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8)).convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)
        i = fecha_en(t)

        # ---- escalera ----
        for k in range(1, NPASO + 1):
            tp = PASOS[k - 1]
            if t < tp - .02: break
            u = back_out((t - tp) / .22)
            x0 = SX0 + (k - 1) * SW
            top = SUELO - k * SRISE * u
            c = ORO if (fin and k == NPASO) else (205, 205, 205)
            d.rectangle([x0, top, x0 + SW - 3, SUELO], fill=c + (255,))
            d.line([x0, top, x0 + SW - 3, top], fill=(255, 255, 255, 255), width=3)

        # ---- héroe ----
        hx, hy, salto = heroe_pos(t)
        pose = mezcla_pose(P_PIE, P_ARRIBA, .5 * salto)
        if fin: pose = mezcla_pose(P_PIE, P_ARRIBA, ease_out((t - T_TXT1 + .3) / .35))
        col = ORO if fin else (245, 245, 245)
        muneco(d, hx, hy, SH, pose, -1, col)
        if fin: muneco(dg, hx, hy, SH, pose, -1, ORO + (160,))
        ndia = (FECHAS[i][1] - 27 + 1) if FECHAS[i][0] == "DIC" else (FECHAS[i][1] + 5)
        if t >= 1.0:
            etiqueta(capa, hx, hy - 175 * SH - 38, f"DÍA {ndia}", (210, 150, 20) if not fin else (220, 160, 20), clamp((t - 1.0) / .2))

        # ---- público ----
        for j, x in enumerate(XC):
            jcae = CAE[ORDEN.index(j)]
            sentado = 0.; px, py = x, FILA; pose = dict(P_PIE); dire = 1 if x < 540 else -1
            tag, tcol = "2027", AZUL_T
            if t < T_ENE:
                sentado = ease_io((t - 1.6 - j * .1) / .45)
            elif t < jcae:
                # Año Nuevo: saltan, van a la escalera y suben 1-2 escalones
                u = t - T_ENE
                tag, tcol = "¡2027!", (215, 150, 20)
                if u < .7:
                    sentado = 1 - ease_io(u / .3)
                    py = FILA - 40 * abs(math.sin(math.pi * clamp((u - .25) / .45) * 2)) if u > .25 else FILA
                    pose = mezcla_pose(P_PIE, P_ARRIBA, clamp((u - .25) / .2))
                else:
                    k = 1 + j % 2
                    tx, ty = paso_xy(k); tx += (j - 1) * 10
                    v = ease_io((u - .7) / 1.0)
                    px = x + (tx - x) * v; py = FILA + (ty - FILA) * v - 22 * abs(math.sin(v * math.pi * 3))
            else:
                # se cae de la escalera y vuelve al móvil: ahora «2028»
                u = t - jcae
                k = 1 + j % 2
                tx, ty = paso_xy(k); tx += (j - 1) * 10
                if u < .55:
                    v = u / .55
                    px = tx + (x - tx) * v; py = ty + (FILA - ty) * v - 90 * math.sin(math.pi * v)
                    pose = dict(P_PIE, e1=(-40, -195), h1=(-55, -240), e2=(40, -195), h2=(55, -240))
                    tag, tcol = "¡2027!", (215, 150, 20)
                else:
                    sentado = ease_io((u - .55) / .4)
                    tag, tcol = "2028", ROJO
            if sentado > 0: pose = mezcla_pose(pose, P_MOVIL, sentado)
            PC = muneco(d, px - dire * 18 * sentado, py, SC, pose, dire, GRIS)
            if sentado > .5:
                a = clamp((sentado - .5) * 2)
                fx, fy = PC["h1"]
                d.rounded_rectangle([fx - 3, fy - 20, fx + 9, fy + 3], 3, fill=(20, 20, 30, int(255 * a)), outline=AZUL + (int(255 * a),), width=2)
                dg.ellipse([fx - 45, fy - 75, fx + 40, fy + 20], fill=AZUL + (int(110 * a),))
                for (tc, jj, dx) in corazones:
                    if jj == j and tc <= t < tc + .9:
                        uu = (t - tc) / .9
                        corazon(d, fx + dx, fy - 25 - 90 * uu, 8, (255, 70, 110, int(230 * (1 - uu) * a)))
            ty_tag = PC["hd"][1] - 50
            pop = 1 + .25 * (1 - ease_out((t - jcae - .55) / .25)) if tag == "2028" else 1
            if tag == "¡2027!": pop = 1 + .2 * (1 - ease_out((t - T_ENE) / .25))
            etiqueta(capa, PC["hd"][0], ty_tag, tag, tcol, 1, 1.15 * pop)

        # ---- fuegos artificiales ----
        for (tf, fx, fy, fc) in fuegos:
            if tf <= t < tf + 1.0:
                u = (t - tf) / 1.0
                for a in range(14):
                    ang = a / 14 * 2 * math.pi
                    r = 120 * ease_out(u)
                    px, py = fx + r * math.cos(ang), fy + r * math.sin(ang) + 60 * u * u
                    al = int(255 * (1 - u))
                    for c in (d, dg):
                        c.ellipse([px - 5, py - 5, px + 5, py + 5], fill=fc + (al,))

        # ---- calendario ----
        aC = 1 - clamp((t - (T_TXT1 - .4)) / .3)
        if aC > 0:
            def hoja(c, mes, dia, cx, cy, ang=0., alfa=1.):
                hj = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); dh = ImageDraw.Draw(hj)
                dh.rounded_rectangle([0, 0, 299, 299], 26, fill=(245, 245, 245, 255))
                dh.rounded_rectangle([0, 0, 299, 90], 26, fill=(225, 55, 55, 255)); dh.rectangle([0, 60, 299, 90], fill=(225, 55, 55, 255))
                dh.text((150, 47), mes, font=fuente(F_BLACK, 54), fill=(255, 255, 255, 255), anchor="mm")
                dh.text((150, 198), str(dia), font=fuente(F_BLACK, 150), fill=(25, 25, 25, 255), anchor="mm")
                if ang: hj = hj.rotate(ang, expand=True, resample=Image.BICUBIC)
                if alfa < 1:
                    al = hj.getchannel("A").point(lambda v: int(v * alfa)); hj.putalpha(al)
                c.alpha_composite(hj, (int(cx - hj.width / 2), int(cy - hj.height / 2)))
            mes, dia, tf = FECHAS[i]
            cx, cy = W / 2, 340
            anio = "2027" if mes == "ENE" else "2026"
            hoja(capa, mes, dia, cx, cy, alfa=aC)
            texto_centro(capa, anio, cx, 158, 40, (210, 210, 210) if anio == "2026" else ORO, aC, fnt=F_BLACK, espaciado=6)
            if i > 0 and t < tf + .35:
                u = (t - tf) / .35
                m0, d0, _ = FECHAS[i - 1]
                hoja(capa, m0, d0, cx - 260 * u, cy - 120 * u + 300 * u * u, ang=35 * u, alfa=aC * (1 - u))
            if False:
                texto_centro(capa, "HOY", cx + 190, 230, 44, ORO, clamp((t - .15) / .2) * (1 - clamp((t - 2.0) / .2)), fnt=F_BLACK)

        # ---- remate: bocadillo «EMPIEZO EN 2028» sobre el público ----
        TB = CAE[-1] + .5
        if t >= TB:
            k = back_out((t - TB) / .3)
            bx, by = 165, 985
            bw, bh = 300 * k, 150 * k
            if k > .05:
                d.rounded_rectangle([bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2], 28 * k, fill=(250, 250, 250, 255))
                d.polygon([(bx - 20 * k, by + bh / 2 - 2), (bx + 25 * k, by + bh / 2 - 2), (bx - 35 * k, by + bh / 2 + 45 * k)], fill=(250, 250, 250, 255))
                texto_centro(capa, "«EMPIEZO", bx, by - 30 * k, 48, (30, 30, 30), 1, escala=max(k, .01))
                texto_centro(capa, "EN 2028»", bx, by + 30 * k, 52, ROJO, 1, escala=max(k, .01))
        # ---- textos ----
        aT = (1 - clamp((t - 2.6) / .3))
        if aT > 0:
            texto_centro(capa, "«EMPIEZO EN 2027»", W / 2, 580, 74, BLANCO, aT)
        for (ts, txt, y, sz, c) in ((T_TXT1, "NO ESPERES A 2027.", 280, 82, BLANCO), (T_TXT2, "EMPIEZA HOY.", 390, 110, ORO)):
            if t >= ts:
                k = back_out((t - ts) / .35)
                texto_centro(capa, txt, W / 2, y, sz, c, clamp((t - ts) / .1), escala=max(k, .01))
                if c == ORO: texto_centro(glow, txt, W / 2, y, sz, ORO, .7, escala=max(k, .01))
        if t >= T_TXT3:
            texto_centro(capa, "Comenta HOY si empiezas", 420, 490, 46, (210, 210, 210), clamp((t - T_TXT3) / .25), fnt=F_BOLD)

        g = glow.filter(ImageFilter.GaussianBlur(20))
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
        print(P / "revision" / "prueba.jpg"); return

    # ---------- audio ----------
    sr = 48000
    N = int(DUR * sr) + sr
    tt = np.arange(N) / sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N or i0 < 0: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x
    def tono(x, f):
        idx = np.arange(0, len(x) - 1, f); return np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    fx = np.zeros(N, np.float32)
    pop, pop2, swish = leer(SFX / "ui_pop_1.mp3"), leer(SFX / "ui_pop_2.mp3"), leer(SFX / "swish_soft_1.mp3")
    paper = leer(SFX / "paper_turn_1.mp3")
    for (_, _, tf) in FECHAS[1:]: poner(fx, paper, tf - .02, .5)
    for k, p in enumerate(PASOS): poner(fx, tono(pop, 1 + .04 * k), p + .42, .3)
    poner(fx, leer(SFX / "riser_2.mp3"), T_ENE - 1.6, .35)
    poner(fx, leer(SFX / "impact_hit_1.mp3"), T_ENE, .7)
    for (tf, *_r) in fuegos: poner(fx, tono(pop2, rng.uniform(.7, 1.3)), tf, .35)
    for c in CAE:
        poner(fx, leer(SFX / "whoosh_fast_1.mp3"), c, .3)
        poner(fx, tono(pop, .7), c + .55, .45)
    poner(fx, leer(SFX / "impact_hit_2.mp3"), T_TXT1, .6)
    poner(fx, leer(SFX / "sub_drop_1.mp3"), T_TXT2, .6)

    mu = np.zeros(N, np.float32)
    beat = 60 / 100
    def nota(f, t0, durn, g):
        n = int(durn * sr); x = np.arange(n) / sr
        y = (np.sin(2 * np.pi * f * x) + .45 * np.sin(4 * np.pi * f * x) + .18 * np.sin(6 * np.pi * f * x)) * np.exp(-x * 3.2) * np.clip(x / .005, 0, 1)
        poner(mu, y.astype(np.float32), t0, g)
    acordes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    bajos = [55.0, 43.65, 65.41, 49.0]
    tc = 0.; c = 0
    while tc < DUR:
        a = acordes[c % 4]
        for e in range(8):
            nota(a[[0, 1, 2, 1, 0, 2, 1, 2][e]] * (2 if e in (2, 5) else 1), tc + e * beat / 2, 1.1, .15)
        nota(bajos[c % 4], tc, 2.4, .5)
        tc += 4 * beat; c += 1
    t0 = 0.; k = 0
    while t0 < DUR:
        n = int(.35 * sr); x = np.arange(n) / sr
        y = np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-x * 30)) / sr) * np.exp(-x * 9)
        if t0 >= 1.0: poner(mu, y.astype(np.float32), t0, .45 if t0 < T_ENE else .7)
        if k % 2 == 1 and t0 > T_ENE:
            n2 = int(.2 * sr); x2 = np.arange(n2) / sr
            poner(mu, (rng.normal(0, 1, n2) * np.exp(-x2 * 22)).astype(np.float32), t0, .12)
        if t0 > T_ENE:
            n3 = int(.05 * sr); x3 = np.arange(n3) / sr
            poner(mu, (np.diff(rng.normal(0, 1, n3 + 1)) * np.exp(-x3 * 80)).astype(np.float32), t0 + beat / 2, .05)
        t0 += beat; k += 1
    mu *= np.clip(tt / .3, 0, 1) * np.clip((DUR - tt) / .4, 0, 1)
    mu = mu / max(np.abs(mu).max(), 1e-6) * .55

    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu + fx, "mezcla.wav"); wav2 = escribir(fx, "mezcla-sin-musica.wav")
    mudo = P / "video-mudo.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-sin-musica.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    mudo.unlink()


if __name__ == "__main__":
    main()
