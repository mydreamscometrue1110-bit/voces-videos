#!/usr/bin/env python3
"""MOTIVACIÓN vs DISCIPLINA vs OBSESIÓN en la barra de dominadas. Sin voz, muñecos blancos sobre negro.

  python herramienta/truco/render_barras.py proyectos/barras [--prueba 0,3,8]

Escribe video.mp4 (música propia) y video-sin-musica.mp4 (solo efectos, para un sonido en tendencia).
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, clamp, ease_out, ease_io, back_out, ventana, capa_foco, texto_centro
import render_truco
from render_movil import P_PIE, P_MOVIL, muneco, mezcla_pose, corazon, ROJO, AZUL

SUELO = 1320
render_truco.SUELO_Y = SUELO
BARRA = 760
XS = [205, 540, 875]
S = 1.15
COL = (236, 236, 236)
NOMBRES = ["MOTIVACIÓN", "DISCIPLINA", "OBSESIÓN"]
COLS = [(200, 200, 200), BLANCO, ORO]

T0 = .8
# repeticiones: lista de (inicio, duración, completa)
def plan(durs, t0=T0, falla=None):
    out = []; t = t0
    for dd in durs:
        out.append((t, dd, True)); t += dd
    if falla: out.append((t, falla, False)); t += falla
    return out, t
REP_M, SUELTA_M = plan([.42, .42, .46, .52, .75, 1.15], falla=1.1)
REP_D, FIN_D = plan([.86] * 14)
DUR = 15.6
REP_O, _ = plan([.72] * 30)
REP_O = [r for r in REP_O if r[0] + r[1] <= DUR + 1]
SUELTA_D = FIN_D + .25
TQ = 13.4                       # ¿cuál eres tú?


def altura(reps, t):
    """0 = colgado, 1 = barbilla sobre la barra."""
    for (a, dd, ok) in reps:
        if a <= t < a + dd:
            u = (t - a) / dd
            if ok:
                if u < .45: return ease_io(u / .45)
                if u < .55: return 1.
                return 1 - ease_io((u - .55) / .45)
            # repetición fallida: sube a medias, tiembla y baja
            if u < .5: return .55 * ease_out(u / .5)
            if u < .8: return .55 + .03 * math.sin(u * 90)
            return .55 * (1 - ease_io((u - .8) / .2))
    return 0.


def cuenta(reps, t):
    return sum(1 for (a, dd, ok) in reps if ok and t >= a + dd * .45)


def colgado(d, x, h, t, fase, cansado=0., col=COL, sway=1.):
    """muñeco colgado con manos fijas en la barra; brazos por cinemática inversa."""
    s = S
    sw = sway * 6 * math.sin(t * 2.3 + fase)
    sy = BARRA + 132 * s - 108 * s * h            # centro de hombros
    sx = x + sw * (1 - h)
    hx = sx + 2 * math.sin(t * 1.7 + fase); hy = sy - 50 * s - 6 * h * 0
    hip = (sx - sw * .4, sy + 72 * s)
    L1 = L2 = 72 * s
    def brazo(lado):
        hand = (x + lado * 46 * s, BARRA)
        sh = (sx + lado * 16 * s, sy - 4 * s)
        dx, dy = hand[0] - sh[0], hand[1] - sh[1]
        dist = min(math.hypot(dx, dy), L1 + L2 - .1)
        mx, my = sh[0] + dx / 2, sh[1] + dy / 2
        k = math.sqrt(max(L1 ** 2 - (dist / 2) ** 2, 0))
        nx, ny = -dy / max(math.hypot(dx, dy), 1e-3), dx / max(math.hypot(dx, dy), 1e-3)
        if nx * lado < 0: nx, ny = -nx, -ny
        el = (mx + nx * k, my + ny * k)
        return sh, el, hand
    def L(a, b, w):
        d.line([a, b], fill=col, width=int(w * s))
        r = w * s / 2
        for p in (a, b): d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)
    # piernas: rodillas dobladas arriba y con cansancio
    flex = .25 + .5 * h + .3 * cansado
    for lado in (-1, 1):
        kn = (hip[0] + lado * 10 * s + 18 * s * flex, hip[1] + 72 * s - 12 * s * flex)
        ft = (kn[0] - 30 * s * flex + lado * 2, kn[1] + 72 * s - 14 * s * flex)
        L(hip, kn, 19); L(kn, ft, 19)
    L(hip, (sx, sy), 52)
    for lado in (-1, 1):
        sh, el, hand = brazo(lado)
        L(sh, el, 16); L(el, hand, 16)
    r = 27 * s
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    return (sx, sy + 72 * s + 150 * s)           # pies aprox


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
    focos = [capa_foco(x, 50, 330, -40, SUELO) for x in XS]
    rng = np.random.default_rng(11)
    flick = rng.normal(0, 1, (int(DUR * FPS) + 10, 3))
    corazones = [(SUELTA_M + 1.0 + k * .33 + rng.uniform(0, .1), rng.uniform(-30, 40), rng.uniform(.8, 1.2)) for k in range(40)]
    gotas = [(T0 + 2.6 + k * .23, rng.uniform(-1, 1)) for k in range(10)]

    def fotograma(t, n):
        aM = 1 - .55 * ease_out((t - SUELTA_M - .3) / .8)            # el foco de motivación se apaga
        aO = 1 + .6 * ease_out((t - FIN_D) / 1.0)                     # el de obsesión crece
        lum = base[..., None].repeat(3, 2)
        for k, f in enumerate(focos):
            g = (aM, 1., aO)[k] * (1 + .02 * flick[n, k])
            tinte = np.array([1, .78, .35], np.float32) if k == 2 and t > FIN_D else np.ones(3, np.float32)
            mezcla = clamp((t - FIN_D) / 1.0) if k == 2 else 0
            lum += f[..., None] * g * (np.ones(3, np.float32) * (1 - mezcla) + tinte * mezcla)
        im = Image.fromarray(np.clip(lum * 255, 0, 255).astype(np.uint8)).convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        # estructuras
        for x in XS:
            for px in (x - 88, x + 88):
                d.rectangle([px - 5, BARRA - 6, px + 5, SUELO], fill=(95, 95, 95, 255))
            d.rounded_rectangle([x - 100, BARRA - 7, x + 100, BARRA + 7], 7, fill=(185, 185, 185, 255))

        # ---- MOTIVACIÓN ----
        x = XS[0]
        if t < SUELTA_M:
            cans = clamp((t - (T0 + 1.8)) / 1.5)
            colgado(d, x, altura(REP_M, t), t, 0, cans)
            for (tg, dx) in gotas:
                if tg <= t < tg + .5 and t < SUELTA_M:
                    u = (t - tg) / .5
                    gx = x + 30 * dx; gy = BARRA + 40 + 160 * u * u
                    d.ellipse([gx - 5, gy - 7, gx + 5, gy + 7], fill=(120, 180, 255, int(220 * (1 - u))))
        else:
            dt = t - SUELTA_M
            pie0 = BARRA + (132 + 72 + 150) * S
            caida = min(pie0 + .5 * 4200 * dt * dt, SUELO)
            if caida < SUELO:
                pose = dict(P_PIE, e1=(-30, -200), h1=(-44, -250), e2=(30, -200), h2=(44, -250))
                muneco(d, x, caida, S, pose, 1)
            else:
                tl = math.sqrt(2 * (SUELO - pie0) / 4200)
                u = ease_io((dt - tl - .35) / .45)
                bote = 10 * math.sin(math.pi * clamp((dt - tl) / .2))
                pose = mezcla_pose(P_PIE, P_MOVIL, u)
                PL = muneco(d, x - 20 * u, SUELO + bote * (1 - u), S, pose, 1)
                if u > .5:
                    a = clamp((u - .5) * 2)
                    hx, hy = PL["h1"]
                    d.rounded_rectangle([hx - 4, hy - 30, hx + 14, hy + 4], 4, fill=(20, 20, 30, int(255 * a)), outline=AZUL + (int(255 * a),), width=3)
                    dg.ellipse([hx - 70, hy - 110, hx + 60, hy + 30], fill=AZUL + (int(120 * a),))
                    for (tc, dx, sc) in corazones:
                        if tc <= t < tc + 1.1:
                            uu = (t - tc) / 1.1
                            corazon(d, hx + dx + 10 * math.sin(uu * 6), hy - 40 - 140 * uu, 12 * sc, (255, 70, 110, int(255 * (1 - uu) * a)))
        # ---- DISCIPLINA ----
        x = XS[1]
        if t < SUELTA_D:
            colgado(d, x, altura(REP_D, t), t, 1.3)
        else:
            dt = t - SUELTA_D
            pie0 = BARRA + (132 + 72 + 150) * S
            caida = min(pie0 + .5 * 4200 * dt * dt, SUELO)
            pose = dict(P_PIE)
            if caida >= SUELO:
                tl = math.sqrt(2 * (SUELO - pie0) / 4200)
                pose = mezcla_pose(P_PIE, dict(P_PIE, e1=(-40, -105), h1=(-30, -88), e2=(40, -105), h2=(30, -88)), ease_out((dt - tl) / .3))
            muneco(d, x, caida, S, pose, 1)
        # ---- OBSESIÓN ----
        x = XS[2]
        cO = ORO if t > FIN_D + .3 else COL
        colgado(d, x, altura(REP_O, t), t, 2.1, col=cO)
        if t > FIN_D + .3:
            colgado(dg, x, altura(REP_O, t), t, 2.1, col=ORO + (150,))

        # ---- etiquetas y contadores ----
        reps = (REP_M, REP_D, REP_O)
        for k, x in enumerate(XS):
            c = cuenta(reps[k], t)
            col = COLS[k]
            if k == 0 and t > SUELTA_M: col = ROJO
            if k == 2 and t > FIN_D + .3: col = ORO
            ult = max([a + dd * .45 for (a, dd, ok) in reps[k] if ok and t >= a + dd * .45], default=-9)
            pop = 1 + .22 * (1 - ease_out((t - ult) / .22))
            texto_centro(capa, str(c), x, 530, 112, col, 1, escala=pop)
            if k == 2 and t > FIN_D + .3: texto_centro(glow, str(c), x, 530, 112, ORO, .8, escala=pop)
            texto_centro(capa, NOMBRES[k], x, 628, 36, col, 1, fnt=F_BLACK, espaciado=2)
            if k == 0 and t > SUELTA_M + .2:
                texto_centro(capa, "SE RINDIÓ", x, 1390, 34, ROJO, clamp((t - SUELTA_M - .2) / .2), fnt=F_BLACK, espaciado=2)
            if k == 1 and t > SUELTA_D + .5:
                texto_centro(capa, "CUMPLIÓ", x, 1390, 34, BLANCO, clamp((t - SUELTA_D - .5) / .2), fnt=F_BLACK, espaciado=2)
            if k == 2 and t > FIN_D + .6:
                texto_centro(capa, "NO PARA", x, 1390, 34, ORO, clamp((t - FIN_D - .6) / .2), fnt=F_BLACK, espaciado=2)

        # ---- textos arriba ----
        aH = 1 - clamp((t - 3.2) / .3)
        if aH > 0:
            texto_centro(capa, "3 PERSONAS.", W / 2, 300, 92, BLANCO, aH)
            texto_centro(capa, "1 BARRA.", W / 2, 400, 92, ORO, aH)
        if t >= TQ:
            k = back_out((t - TQ) / .35)
            texto_centro(capa, "¿CUÁL ERES TÚ?", W / 2, 320, 104, BLANCO, clamp((t - TQ) / .1), escala=max(k, .01))
            if t >= TQ + .5:
                texto_centro(capa, "Comenta 1, 2 o 3", W / 2, 420, 50, (210, 210, 210), clamp((t - TQ - .5) / .25), fnt=F_BOLD)

        g = glow.filter(ImageFilter.GaussianBlur(24))
        im.alpha_composite(g); im.alpha_composite(g)
        im.alpha_composite(capa)
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): hoja.paste(x, (360 * k, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88)
        print(P / "revision" / "prueba.jpg", "SUELTA_M=%.2f FIN_D=%.2f" % (SUELTA_M, FIN_D)); return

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
    def tono(x, f):                         # cambia el tono remuestreando
        idx = np.arange(0, len(x) - 1, f); return np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    fx = np.zeros(N, np.float32)
    pop = leer(SFX / "ui_pop_1.mp3")
    for k, (reps, f, g) in enumerate(((REP_M, .9, .22), (REP_D, 1.0, .22), (REP_O, 1.25, .2))):
        for (a, dd, ok) in reps:
            if ok and a + dd * .45 < DUR: poner(fx, tono(pop, f), a + dd * .45, g)
    poner(fx, leer(SFX / "whoosh_fast_1.mp3"), SUELTA_M, .4)
    poner(fx, leer(SFX / "impact_hit_2.mp3"), SUELTA_M + .3, .6)
    poner(fx, leer(SFX / "whoosh_fast_2.mp3"), SUELTA_D, .3)
    poner(fx, leer(SFX / "impact_hit_2.mp3"), SUELTA_D + .3, .45)
    rs = leer(SFX / "riser_1.mp3"); poner(fx, rs, FIN_D + .3 - len(rs) / sr, .35)
    poner(fx, leer(SFX / "impact_hit_1.mp3"), FIN_D + .3, .8)
    poner(fx, leer(SFX / "sub_drop_1.mp3"), FIN_D + .3, .6)
    poner(fx, leer(SFX / "whoosh_fast_2.mp3"), TQ - .05, .4)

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
    t0 = T0; k = 0
    while t0 < DUR:
        n = int(.35 * sr); x = np.arange(n) / sr
        y = np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-x * 30)) / sr) * np.exp(-x * 9)
        prog = clamp(t0 / FIN_D)
        poner(mu, y.astype(np.float32), t0, .5 + .3 * prog if t0 < FIN_D else .8)
        if k % 2 == 1 and t0 > 4:
            n2 = int(.2 * sr); x2 = np.arange(n2) / sr
            poner(mu, (rng.normal(0, 1, n2) * np.exp(-x2 * 22)).astype(np.float32), t0, .12)
        if t0 > 7:
            n3 = int(.05 * sr); x3 = np.arange(n3) / sr
            poner(mu, (np.diff(rng.normal(0, 1, n3 + 1)) * np.exp(-x3 * 80)).astype(np.float32), t0 + beat / 2, .05)
        t0 += beat; k += 1
    mu *= np.clip(tt / .3, 0, 1) * np.clip((DUR - tt) / .3, 0, 1)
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
    nf = int(DUR * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-sin-musica.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    mudo.unlink()


if __name__ == "__main__":
    main()
