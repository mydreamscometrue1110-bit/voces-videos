#!/usr/bin/env python3
"""«Se durmió a las 12» — adaptación del viral de @neuronvisuals del 31-12-2026
(«He slept through midnight. Nobody slept through 7 AM», 4,4 M vistas en un día, 13 s, sin voz):
noche de fuegos con todos en las azoteas y él durmiendo; a las 7:00 la ciudad duerme y él corre.
Para publicar el 1 de enero. Muñecos blancos sobre negro. Sin voz: poner en TikTok un sonido lento.

  python herramienta/truco/render_nochevieja.py proyectos/nochevieja [--prueba 1,4,7,11]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BLACK, F_BOLD, fuente, clamp, ease_out, ease_io, back_out
from render_movil import muneco, P_PIE, P_ARRIBA

DUR = 14.0
T_MANANA = 5.6
T_FINAL = 10.6
B = (238, 238, 238)
GOLD = (255, 214, 10)
TUMB = dict(hip=(0, -14), k1=(38, -12), f1=(78, -8), k2=(38, -20), f2=(80, -18), sh=(-62, -18),
            e1=(-40, -44), h1=(-10, -50), e2=(-70, -46), h2=(-50, -70), hd=(-112, -22))
SUELO = 1420
rng = np.random.default_rng(7)
# edificios: x0, ancho, alto
EDIF = [(-20, 190, 520), (180, 150, 700), (340, 200, 430), (550, 170, 620), (730, 180, 480), (920, 180, 660)]
VENT = [(x0 + 22 + i * 38, SUELO - h + 40 + j * 52) for x0, w, h in EDIF for i in range(int((w - 30) / 38)) for j in range(int((h - 60) / 52))]
VENT_ON = rng.random(len(VENT)) < .55
FUEGOS = [(rng.uniform(120, 960), rng.uniform(330, 700), rng.uniform(.3, 5.2), rng.choice([0, 1, 2])) for _ in range(16)]
COLF = [(255, 214, 10), (255, 255, 255), (255, 120, 60)]
CONF = [(rng.uniform(0, W), rng.uniform(SUELO - 20, SUELO + 40), rng.integers(0, 3)) for _ in range(60)]


def pose_correr(t, v=9):
    a = math.sin(t * v)
    return dict(P_PIE, hip=(0, -84), k1=(-4 + 26 * a, -44), f1=(-10 + 46 * a, -6 + 12 * max(0, -a)),
                k2=(4 - 26 * a, -44), f2=(10 - 46 * a, -6 + 12 * max(0, a)), sh=(14, -152), hd=(22, -198),
                e1=(-20 - 20 * a, -118), h1=(-6 - 36 * a, -92), e2=(34 + 20 * a, -118), h2=(50 + 36 * a, -98))


def ciudad(d, noche, t):
    for (x0, w, h) in EDIF:
        d.rectangle([x0, SUELO - h, x0 + w, SUELO], fill=(14, 14, 17), outline=(120, 120, 126) if noche else (170, 170, 176), width=4)
    for (x, y), on in zip(VENT, VENT_ON):
        luz = on and noche
        d.rectangle([x, y, x + 20, y + 28], fill=(200, 170, 90) if luz else (30, 30, 34))
    d.line([0, SUELO, W, SUELO], fill=B, width=5)


def dibujar(t):
    img = Image.new("RGB", (W, H), (6, 6, 7)); d = ImageDraw.Draw(img)
    if t < T_MANANA:
        # ---------------- NOCHE ----------------
        ciudad(d, True, t)
        for fx, fy, t0, c in FUEGOS:
            dt = t - t0 - (2.2 if t0 < 2.2 and t > 2.2 else 0)
            dt = t - t0
            if t0 < 2.3: dt = t - 2.3 - t0 * .3           # la mayoría explota a las 00:00
            if 0 <= dt < 1.3:
                k = ease_out(dt / 1.3); al = 1 - dt / 1.3
                col = tuple(int(v * al) for v in COLF[c])
                for i in range(16):
                    a = i / 16 * 2 * math.pi
                    r = 150 * k
                    x, y = fx + r * math.cos(a), fy + r * math.sin(a) + 40 * k * k
                    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col)
            elif -.5 <= dt < 0:
                y = fy + 700 * (-dt / .5)
                d.line([fx, y, fx, y + 40], fill=(150, 150, 150), width=3)
        # gente en las azoteas celebrando
        for i, (x0, w, h) in enumerate(EDIF):
            if i == 2: continue
            for j in range(2):
                x = x0 + w * (.3 + .4 * j)
                salta = max(0, math.sin(t * 8 + i + j)) * 14 if t > 2.3 else 0
                muneco(d, x, SUELO - h - salta, .42, P_ARRIBA if t > 2.3 else P_PIE, 1, (190, 190, 196))
        # él, durmiendo en su cuarto (edificio 2, ventana grande oscura)
        x0, w, h = EDIF[2]
        cx, cy = x0 + w / 2, SUELO - 150
        d.rectangle([x0 + 8, cy - 150, x0 + w - 8, cy + 46], fill=(4, 4, 6), outline=GOLD, width=6)
        d.rectangle([x0 + 30, cy, x0 + w - 30, cy + 18], fill=(80, 80, 86))
        muneco(d, cx + 40, cy, .72, TUMB, 1, B)
        for i, z in enumerate("zzZ"):
            k = (t * .7 + i * .33) % 1
            d.text((cx - 20 + 22 * i, cy - 60 - 60 * k), z, font=fuente(F_BLACK, 24 + 8 * i), fill=tuple(int(v * (1 - k)) for v in B), anchor="mm")
        reloj = "23:59" if t < 2.3 else "00:00"
        pop = back_out(clamp((t - 2.3) / .25)) if t >= 2.3 else 1
        d.text((W / 2, 300), reloj, font=fuente(F_BLACK, int(150 * (.85 + .15 * pop))), fill=GOLD if t >= 2.3 else B, anchor="mm")
        if t > 3.0:
            k = back_out(clamp((t - 3.0) / .3))
            d.text((W / 2, 450), "ÉL SE DURMIÓ A LAS 12.", font=fuente(F_BLACK, int(74 * (.8 + .2 * k))), fill=B, anchor="mm", stroke_width=6, stroke_fill=(6, 6, 7))
    elif t < T_FINAL:
        # ---------------- 7:00 ----------------
        u = t - T_MANANA
        sol = ease_out(clamp(u / 3))
        cy = SUELO - 300 - 520 * sol
        d.ellipse([W / 2 + 120 - 120, cy - 120, W / 2 + 120 + 120, cy + 120], outline=GOLD, width=6)
        for i in range(12):
            a = i / 12 * 2 * math.pi + u * .3
            d.line([W / 2 + 120 + 140 * math.cos(a), cy + 140 * math.sin(a), W / 2 + 120 + 175 * math.cos(a), cy + 175 * math.sin(a)], fill=GOLD, width=4)
        ciudad(d, False, t)
        for x, y, c in CONF:
            d.rectangle([x, y, x + 10, y + 5], fill=tuple(int(v * .6) for v in COLF[c]))
        for i, (x0, w, h) in enumerate(EDIF):
            if i == 2: continue
            for j in range(2):
                x = x0 + w * (.3 + .4 * j)
                muneco(d, x + 20, SUELO - h, .42, TUMB, 1 if j else -1, (120, 120, 126))
        for i in range(3):
            k = (u * .6 + i * .33) % 1
            d.text((EDIF[i * 2][0] + 90 + 18 * i, SUELO - EDIF[i * 2][2] - 50 - 50 * k), "z", font=fuente(F_BLACK, 30), fill=tuple(int(120 * (1 - k)) for _ in range(3)), anchor="mm")
        # él corre por la calle
        x = -80 + (W + 160) * clamp((u - .2) / 4.6)
        muneco(d, x, SUELO + 230, 1.2, pose_correr(t), 1, B)
        for i in range(3):
            k = (u * 2 + i * .33) % 1
            r = 10 + 20 * k
            d.ellipse([x - 40 - 60 * k - r, SUELO + 190 - 200 - 20 * k - r, x - 40 - 60 * k + r, SUELO + 190 - 200 - 20 * k + r], outline=tuple(int(150 * (1 - k)) for _ in range(3)), width=3)
        pop = back_out(clamp(u / .25))
        d.text((W / 2, 300), "07:00", font=fuente(F_BLACK, int(150 * (.85 + .15 * pop))), fill=B, anchor="mm")
        if u > .6:
            k = back_out(clamp((u - .6) / .3))
            f = fuente(F_BLACK, int(66 * (.8 + .2 * k)))
            d.text((W / 2, 450), "A LAS 7, ERA EL ÚNICO", font=f, fill=B, anchor="mm", stroke_width=6, stroke_fill=(6, 6, 7))
            d.text((W / 2, 530), "QUE YA ESTABA EN PIE.", font=f, fill=GOLD, anchor="mm", stroke_width=6, stroke_fill=(6, 6, 7))
    else:
        # ---------------- FINAL ----------------
        u = t - T_FINAL
        d.line([140, 1150, W - 140, 1150], fill=(90, 90, 96), width=4)
        muneco(d, W / 2, 1150, 2.2, P_PIE, 1, B)
        k1 = back_out(clamp(u / .3)); k2 = back_out(clamp((u - .9) / .3))
        d.text((W / 2, 330), "2027 NO EMPIEZA", font=fuente(F_BLACK, int(84 * (.8 + .2 * k1))), fill=B, anchor="mm")
        d.text((W / 2, 430), "EL LUNES.", font=fuente(F_BLACK, int(84 * (.8 + .2 * k1))), fill=B, anchor="mm")
        if u > .9:
            d.text((W / 2, 1330), "EMPIEZA HOY.", font=fuente(F_BLACK, int(110 * (.8 + .2 * k2))), fill=GOLD, anchor="mm")
    return img


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - .5 * (((xx - W / 2) / W) ** 2 + ((yy - 1000) / (H * .6)) ** 2), .5, 1)[..., None]

    def fotograma(t):
        img = dibujar(t)
        brillo = img.filter(ImageFilter.GaussianBlur(12))
        arr = np.asarray(img, np.float32) + np.asarray(brillo, np.float32) * .35
        for tc in (T_MANANA, T_FINAL):            # fundido a negro rápido entre partes
            dd = abs(t - tc)
            if dd < .18: arr *= dd / .18
        if 2.3 <= t < 2.42: arr = arr + (255 - arr) * (1 - (t - 2.3) / .12) * .6   # destello a las 00:00
        arr *= vig
        if t > DUR - .4: arr *= clamp((DUR - t) / .4)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    if "--prueba" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t).resize((360, 640)) for t in ts]
        hj = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): hj.paste(x, (360 * k, 0))
        hj.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    sr = 44100; N = int(DUR * sr) + sr; tt = np.arange(N) / sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N or i0 < 0: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x
    fx = np.zeros(N, np.float32)
    imp = leer(SFX / "impact_hit_1.mp3"); drop = leer(SFX / "sub_drop_1.mp3"); sw = leer(SFX / "whoosh_deep_1.mp3"); tick = leer(SFX / "clock_tick_1.mp3")
    for j in range(3): poner(fx, tick, .2 + j * .7, .4)
    poner(fx, imp, 2.3, .7)
    for fxx, fy, t0, c in FUEGOS:
        te = 2.3 + t0 * .3 if t0 < 2.3 else t0
        n = int(.6 * sr); ruido = np.random.default_rng(int(fxx)).normal(0, 1, n) * np.exp(-np.arange(n) / sr * 9)
        poner(fx, ruido.astype(np.float32), te, .12)
    poner(fx, sw, T_MANANA - .3, .4); poner(fx, drop, T_FINAL, .7); poner(fx, sw, T_FINAL - .3, .3)
    # música de relleno: piano lento y grave (en TikTok mejor un sonido «slowed»)
    mu = np.zeros(N, np.float32)
    def nota(f, t0, durn, gn):
        n_ = int(durn * sr); x = np.arange(n_) / sr
        y = (np.sin(2 * np.pi * f * x) + .3 * np.sin(4 * np.pi * f * x)) * np.exp(-x * .9) * np.clip(x / .01, 0, 1)
        poner(mu, y.astype(np.float32), t0, gn)
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 220.0, 261.63)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 293.66))]
    for b in range(5):
        r, ac = prog[b % 4]; t0 = b * 3.5
        nota(r, t0, 4, .5)
        for e, f in enumerate(ac): nota(f * 2, t0 + .45 * e, 3.2, .16)
    mu *= np.clip((DUR - tt) / 1.2, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu * .5 + fx, "mezcla.wav"); wav2 = escribir(fx, "mezcla-solo-efectos.wav")
    mudo = P / "video-mudo.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        pr.stdin.write(fotograma(n / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-solo-efectos.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    fotograma(3.5).save(P / "portada.jpg", quality=92)
    mudo.unlink()


if __name__ == "__main__":
    main()
