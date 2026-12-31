#!/usr/bin/env python3
"""«El truco del móvil en gris» — adaptación al español de la idea viral en inglés
«STOP your phone addiction in 10 seconds: the grayscale hack» (≈226 k vistas, 1,6 k guardados).
Formato del único vídeo que funcionó en la cuenta (×11): truco útil que el espectador prueba YA.
Muñeco blanco sobre negro; el color de las apps se apaga a gris como golpe visual. Voz Brian.

  python herramienta/truco/render_gris.py proyectos/movil-gris [--prueba 1,5,9]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BLACK, F_BOLD, F_MED, fuente, clamp, ease_out, back_out
from render_movil import muneco, P_PIE, P_MOVIL
from render_remontada import B, gris

CX, CY = 540, 770
GUION = [
    ("Haz esto ahora y vas a soltar el móvil sin esfuerzo.", "gancho"),
    ("Las apps usan colores brillantes a propósito.", "colores"),
    ("Tu cerebro los ve, y pide más.", "cerebro"),
    ("Así que quítale el color.", "apaga"),
    ("En iPhone: Ajustes, Accesibilidad, Pantalla y tamaño del texto, Filtros de color, Escala de grises.", "iphone"),
    ("En Android, busca «escala de grises» en Ajustes.", "android"),
    ("De repente, Instagram y TikTok se vuelven aburridos.", "aburre"),
    ("Y lo sueltas solo.", "suelta"),
    ("Pruébalo un día entero, y comenta cuántas horas aguantas.", "reto"),
]
PAUSA = .1
COLORES = [(255, 59, 92), (255, 149, 0), (52, 199, 89), (0, 122, 255), (175, 82, 222), (255, 45, 85),
           (255, 204, 0), (90, 200, 250), (255, 59, 48), (88, 86, 214), (255, 100, 160), (48, 209, 88)]


def voz(P):
    from voz_edge import sintetizar
    sr = 44100; trozos = []; t = .35; esc = []
    for k, (txt, _) in enumerate(GUION):
        raw = P / f"voz_{k}.mp3"
        sintetizar(txt, raw)
        grave = P / f"voz_{k}_g.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                        "aresample=44100,silenceremove=start_periods=1:start_threshold=-45dB,"
                        "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "equalizer=f=120:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
                        "-ar", str(sr), "-ac", "1", str(grave)], check=True)
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(grave), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        raw.unlink(); grave.unlink()
        esc.append((t, t + len(x) / sr)); trozos.append((t, x))
        t += len(x) / sr + PAUSA + (.25 if GUION[k][1] in ("apaga", "suelta") else 0)
    return esc, trozos, t + 1.2


def desat(c, s):
    g = .3 * c[0] + .59 * c[1] + .11 * c[2]
    return tuple(int(g + (v - g) * s) for v in c)


def movil(d, cx, cy, w, h, sat=1., iconos=True, brillo=1., badges=1., t=0.):
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(w * .13), fill=(14, 14, 16), outline=B, width=6)
    d.rounded_rectangle([cx - 50, cy - h / 2 + 18, cx + 50, cy - h / 2 + 40], radius=11, fill=(0, 0, 0))
    if not iconos: return
    lado = w * .2; hueco = (w - 3 * lado) / 4
    for i in range(12):
        fx, fy = i % 3, i // 3
        x0 = cx - w / 2 + hueco + fx * (lado + hueco); y0 = cy - h / 2 + 90 + fy * (lado + hueco * 1.25)
        c = desat(COLORES[i], sat); c = tuple(int(v * brillo) for v in c)
        d.rounded_rectangle([x0, y0, x0 + lado, y0 + lado], radius=int(lado * .24), fill=c)
        if i in (0, 4, 5, 9) and badges > 0:
            r = lado * .2 * badges * (1 + .12 * math.sin(t * 9 + i))
            rc = desat((255, 40, 40), sat)
            d.ellipse([x0 + lado - r, y0 - r, x0 + lado + r, y0 + r], fill=rc)


def escena(nombre, d, u, tl, t, pal_i):
    if nombre == "gancho":
        movil(d, CX, CY, 400, 760, 1, True, 1, ease_out(clamp(tl / .4)), t)
        d.text((CX, 255), "SUELTA EL MÓVIL", font=fuente(F_BLACK, 84), fill=B, anchor="mm")
        d.text((CX, 345), "EN 10 SEGUNDOS", font=fuente(F_BLACK, 84), fill=(255, 214, 10), anchor="mm")
    elif nombre == "colores":
        s = 1 + .06 * math.sin(tl * 6)
        movil(d, CX, CY, 400 * s, 760 * s, 1, True, 1, 1.3, t)
        for i in range(10):
            a = i * .63 + tl * 1.3; r = 330 + 40 * math.sin(tl * 3 + i)
            x, y = CX + r * math.cos(a) * 1.1, CY + r * math.sin(a) * 1.2
            rr = 16 + 6 * math.sin(tl * 7 + i)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=COLORES[i])
    elif nombre == "cerebro":
        fx, fy = CX - 40, CY + 330
        P = muneco(d, fx, fy, 2.3, P_MOVIL, 1, B)
        hx, hy = P["h1"]
        movil(d, hx + 40, hy - 40, 90, 170, 1, False)
        d.rounded_rectangle([hx + 2, hy - 118, hx + 78, hy + 38], radius=10, fill=(255, 59, 92))
        hd = P["hd"]
        for i in range(14):
            f = (tl * 1.4 + i / 14) % 1
            x = hx + 40 + (hd[0] - hx - 40) * f; y = hy - 40 + (hd[1] - hy + 40) * f - 160 * math.sin(math.pi * f)
            rr = 13
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=COLORES[i % 12])
        d.text((CX, 300), "+ DOPAMINA", font=fuente(F_BLACK, 90), fill=(255, 59, 92), anchor="mm")
    elif nombre == "apaga":
        sat = 1 - ease_out(clamp((tl - .25) / .9))
        movil(d, CX, CY, 400, 760, sat, True, 1, 1, t)
    elif nombre == "iphone":
        movil(d, CX, CY, 470, 820, 0, False)
        filas = ["Ajustes", "Accesibilidad", "Pantalla y tamaño del texto", "Filtros de color", "Escala de grises"]
        # resalta la fila que la voz está diciendo
        cortes = [2, 3, 4, 9, 12]
        act = max([-1] + [j for j in range(5) if pal_i >= cortes[j]]) if pal_i >= 0 else -1
        f = fuente(F_BOLD, 27)
        for j, txt in enumerate(filas):
            y = CY - 300 + j * 118
            on = j <= act
            col = B if j == act else (gris(.55) if on else gris(.25))
            if j == act:
                d.rounded_rectangle([CX - 210, y - 44, CX + 210, y + 44], radius=18, fill=(40, 40, 44))
            d.text((CX - 185, y), txt, font=f, fill=col, anchor="lm")
            if j < 4:
                d.text((CX + 185, y), "›", font=fuente(F_BOLD, 44), fill=col, anchor="rm")
            elif j == 4:
                k = clamp((pal_i - 12) / 2) if pal_i >= 12 else 0
                k = 1 if pal_i < 0 else k
                d.rounded_rectangle([CX + 95, y - 28, CX + 185, y + 28], radius=28, fill=(52, 199, 89) if k > .5 else (70, 70, 74))
                xk = CX + 123 + 34 * ease_out(k)
                d.ellipse([xk - 23, y - 23, xk + 23, y + 23], fill=B)
                if k > .5: d.rounded_rectangle([CX + 95, y - 28, CX + 185, y + 28], radius=28, fill=gris(.6))
                if k > .5: d.ellipse([xk - 23, y - 23, xk + 23, y + 23], fill=B)
        d.text((CX, 260), "iPHONE", font=fuente(F_BLACK, 84), fill=B, anchor="mm")
    elif nombre == "android":
        movil(d, CX, CY, 470, 820, 0, False)
        d.text((CX, 260), "ANDROID", font=fuente(F_BLACK, 84), fill=B, anchor="mm")
        y = CY - 250
        d.rounded_rectangle([CX - 205, y - 45, CX + 205, y + 45], radius=45, outline=B, width=4, fill=(30, 30, 34))
        d.ellipse([CX - 180, y - 17, CX - 152, y + 11], outline=B, width=4); d.line([CX - 156, y + 7, CX - 143, y + 20], fill=B, width=5)
        q = "escala de grises"; n = int(len(q) * clamp((tl - .3) / 1.4))
        d.text((CX - 125, y), q[:n] + ("|" if (t * 2) % 1 < .5 else ""), font=fuente(F_BOLD, 34), fill=B, anchor="lm")
        if n == len(q):
            for j, txt in enumerate(["Escala de grises", "Bienestar digital", "Accesibilidad"]):
                yy = y + 130 + j * 100
                d.text((CX - 185, yy), txt, font=fuente(F_BOLD, 31), fill=B if j == 0 else gris(.4), anchor="lm")
    elif nombre == "aburre":
        movil(d, CX, CY - 60, 400, 760, 0, True, .55, 0, t)
        for i, txt in enumerate(["z", "z", "Z"]):
            k = (tl * .8 + i * .33) % 1
            d.text((CX + 230 + 40 * i + 20 * k, CY - 380 - 120 * k), txt, font=fuente(F_BLACK, 50 + 20 * i), fill=gris(1 - k), anchor="mm")
    elif nombre == "suelta":
        k = ease_out(clamp(tl / .5))
        d.line([60, CY + 330, W - 60, CY + 330], fill=gris(.35), width=4)
        d.polygon([(CX - 260, CY + 330), (CX - 60, CY + 330), (CX - 70, CY + 315), (CX - 250, CY + 315)], fill=gris(.6))
        x = CX + 40 + 330 * ease_out(clamp((tl - .4) / 1.4))
        paso = math.sin(tl * 10) * clamp((tl - .4) * 3)
        pose = dict(P_PIE, k1=(-11 + 14 * paso, -40), f1=(-12 + 30 * paso, 0), k2=(11 - 14 * paso, -40), f2=(12 - 30 * paso, 0),
                    h1=(-38 - 20 * paso, -72), h2=(38 + 20 * paso, -72))
        muneco(d, x, CY + 330, 1.7, pose, 1, B)
        d.text((CX, 300), "LIBRE.", font=fuente(F_BLACK, 110), fill=B, anchor="mm") if tl > .6 else None
    elif nombre == "reto":
        movil(d, CX, CY, 400, 760, 0, True, .7, 0, t)
        d.text((CX, 240), "¿CUÁNTAS HORAS", font=fuente(F_BLACK, 80), fill=B, anchor="mm")
        d.text((CX, 330), "AGUANTAS?", font=fuente(F_BLACK, 80), fill=(255, 214, 10), anchor="mm")
        d.rounded_rectangle([CX - 170, CY - 100, CX + 170, CY + 100], radius=30, fill=(6, 6, 7), outline=(255, 214, 10), width=6)
        d.text((CX, CY), "24h", font=fuente(F_BLACK, 150), fill=B, anchor="mm")


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    esc, trozos, DUR = voz(P)
    print("DUR", round(DUR, 2), [round(a, 2) for a, _ in esc])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - .5 * (((xx - W / 2) / W) ** 2 + ((yy - CY) / (H * .55)) ** 2), .5, 1)[..., None]
    YP = 1330

    def fotograma(t):
        k = max(i for i in range(len(esc)) if i == 0 or t >= esc[i][0] - .12)
        t0, t1 = esc[k]; fin = esc[k + 1][0] - .12 if k + 1 < len(esc) else DUR
        tl = t - (t0 - .12) if k else t; u = clamp(tl / (fin - t0 + .12))
        txt, nombre = GUION[k]
        pal = txt.split(); pesos = [len(p) + 2 for p in pal]; acc = np.cumsum([0] + pesos) / sum(pesos)
        i = int(np.searchsorted(acc, clamp((t - t0) / (t1 - t0)), side="right") - 1) if t >= t0 else -1
        i = min(i, len(pal) - 1) if t <= t1 + .3 else -1
        img = Image.new("RGB", (W, H), (6, 6, 7)); d = ImageDraw.Draw(img)
        escena(nombre, d, u, tl, t, i if t <= t1 else 99)
        z = 1 + .035 * u
        img = img.crop((CX - CX / z, CY - CY / z, CX - CX / z + W / z, CY - CY / z + H / z)).resize((W, H), Image.BICUBIC)
        brillo = img.filter(ImageFilter.GaussianBlur(14))
        arr = np.asarray(img, np.float32) + np.asarray(brillo, np.float32) * .3
        if k == 0 and t < .12: arr = arr * 0 + 255 * (1 - t / .12) + arr * (t / .12)   # destello inicial
        if i >= 0:
            w_ = pal[i].strip("…«».,:¿?¡!")
            pop = back_out(clamp((t - (t0 + (t1 - t0) * acc[i])) / .12))
            f = fuente(F_BLACK, int(84 * (.85 + .15 * pop)))
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((CX, YP), w_.upper(), font=f, fill=255, anchor="mm")
            sombra = np.asarray(m.filter(ImageFilter.GaussianBlur(9)), np.float32)[..., None] / 255
            arr = arr * (1 - .85 * sombra)
            col = np.array((255, 214, 10) if w_.lower() in ("gris", "grises", "color", "soltar", "sueltas", "aburridos", "horas", "más") else (245, 245, 245), np.float32)
            arr = np.maximum(arr, np.asarray(m, np.float32)[..., None] / 255 * col)
        arr = arr * vig
        if t > DUR - .5: arr *= clamp((DUR - t) / .5)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t).resize((360, 640)) for t in prueba]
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
    vz = np.zeros(N, np.float32)
    for t0, x in trozos: poner(vz, x / max(np.abs(x).max(), 1e-6), t0, .9)
    fx = np.zeros(N, np.float32)
    golpe = leer(SFX / "sub_drop_1.mp3"); imp = leer(SFX / "impact_hit_1.mp3"); sw = leer(SFX / "whoosh_fast_1.mp3"); pop = leer(SFX / "ui_pop_1.mp3")
    poner(fx, imp, 0, .5)
    for k, (_, nm) in enumerate(GUION):
        t0 = esc[k][0]
        if nm == "apaga": poner(fx, golpe, t0 + .2, .7)
        elif nm == "iphone":
            for j in range(5): poner(fx, pop, t0 + (esc[k][1] - t0) * j / 5, .35)
        elif nm == "suelta": poner(fx, imp, t0 + .1, .45)
        elif k: poner(fx, sw, t0 - .2, .15)
    mu = np.zeros(N, np.float32)
    def nota(f, t0, durn, gn):
        n_ = int(durn * sr); x = np.arange(n_) / sr
        y = (np.sin(2 * np.pi * f * x) + .35 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 1.4) * np.clip(x / .005, 0, 1)
        poner(mu, y.astype(np.float32), t0, gn)
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 220.0, 261.63)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 293.66))]
    b = 0; t0 = 0.
    while t0 < DUR:
        r, ac = prog[b % 4]; nota(r, t0, 2.4, .5)
        for e, f in enumerate(ac): nota(f * 2, t0 + .3 * e, 2, .15)
        t0 += 2.4; b += 1
    kick = np.exp(-np.arange(int(.25 * sr)) / sr * 18) * np.sin(2 * np.pi * 52 * np.arange(int(.25 * sr)) / sr)
    for j in range(int(DUR / .6)): poner(mu, kick.astype(np.float32), j * .6, .5)
    mu *= np.clip(tt / .3, 0, 1) * np.clip((DUR - tt) / 1.0, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(vz + mu * .16 + fx * .5, "mezcla.wav"); wav2 = escribir(vz + fx * .5, "mezcla-sin-musica.wav")
    mudo = P / "video-mudo.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        pr.stdin.write(fotograma(n / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-sin-musica.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    fotograma(1.0).save(P / "portada.jpg", quality=92)
    mudo.unlink()


if __name__ == "__main__":
    main()
