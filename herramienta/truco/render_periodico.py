#!/usr/bin/env python3
"""Formato «frase subrayada en el periódico» (viral de diciembre): planos muy cerca de texto de periódico,
la misma frase resaltada en amarillo en todos, cortes rápidos. 9-10 s, sin voz.

  python herramienta/truco/render_periodico.py proyectos/empieza-hoy "Empieza hoy" [--prueba 0,3,8]
"""
import math, random, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, clamp, ease_out, ease_io

FUENTES = ["/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
           "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
           "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"]
RELLENO = ("Un vecino aseguró que el perro estaba perfectamente. Nadie pidió explicaciones. La reunión se aplazó tres veces "
           "y después se olvidó. El ayuntamiento confirmó que la farola seguía en su sitio. Varios testigos dijeron no haber visto nada "
           "y se marcharon a comer. Una furgoneta fue vista circulando a velocidad normal. El portavoz sonrió y no añadió nada más. "
           "La investigación continúa, aparentemente. Según fuentes cercanas, el martes fue bastante parecido al lunes. "
           "El autobús llegó con cuatro minutos de retraso y nadie se sorprendió. Un hombre del barrio afirma que siempre lo supo. "
           "Los expertos recomiendan mantener la calma y seguir con lo de siempre. La tienda abrió a su hora. "
           "Se espera que mañana ocurra algo similar. El tiempo será el habitual para la época del año. ").split(" ")
AMARILLO = (255, 222, 40)
PLANO = .82
NPLANOS = 11
DUR = PLANO * (NPLANOS - 1) + 1.6


def hoja(k, frase):
    rnd = random.Random(k * 7 + 1)
    fpath = FUENTES[k % len(FUENTES)]
    size = rnd.choice([78, 84, 90, 96])
    f = ImageFont.truetype(fpath, size)
    PW, PH = 2000, 2800
    papel = np.full((PH, PW, 3), (236, 231, 214), np.float32)
    papel += np.random.default_rng(k).normal(0, 4, (PH, PW, 1))
    im = Image.fromarray(np.clip(papel, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    x0, ancho = 120, 1760
    lh = int(size * 1.32)
    nlin = PH // lh - 2
    fila_frase = nlin // 2 + rnd.randint(-1, 1)
    i = rnd.randint(0, len(RELLENO) - 1)
    pos = None
    y = 80
    for ln in range(nlin):
        x = x0
        if ln == fila_frase:
            # la frase al principio de la línea, resaltada
            if k == 3 or k == 7: frase_t = "«" + frase + "»"
            else: frase_t = frase
            wv = d.textlength(frase_t, font=f)
            asc, desc = f.getmetrics()
            d.rectangle([x - 10, y + 4, x + wv + 10, y + asc + desc - 2], fill=AMARILLO)
            d.text((x, y), frase_t, font=f, fill=(25, 22, 18))
            pos = (x, y + (asc + desc) / 2, wv)
            x += wv + d.textlength(" ", font=f)
        while True:
            pal = RELLENO[i % len(RELLENO)]
            wv = d.textlength(pal + " ", font=f)
            if x + wv > x0 + ancho: break
            d.text((x, y), pal, font=f, fill=(32, 28, 24))
            x += wv; i += 1
        y += lh
        if rnd.random() < .08 and ln != fila_frase - 1 and ln != fila_frase:
            y += lh // 2
    return im, pos


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    frase = sys.argv[2]
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    hojas = [hoja(k, frase) for k in range(NPLANOS)]
    rng = np.random.default_rng(2)
    movs = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-2.5, 2.5)) for _ in range(NPLANOS)]
    yy = np.arange(H, dtype=np.float32)[:, None]
    mask_desenfoque = Image.fromarray((np.clip((np.abs(yy - H / 2) - 380) / 420, 0, 1) * 255).astype(np.uint8).repeat(W, 1))
    xx = np.arange(W, dtype=np.float32)[None, :]
    vig = np.clip(1 - .55 * (((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2), .25, 1)[..., None]

    def fotograma(t, n):
        k = min(int(t / PLANO), NPLANOS - 1)
        u = (t - k * PLANO) / (PLANO if k < NPLANOS - 1 else DUR - k * PLANO)
        im, (px, py, pw) = hojas[k]
        mx, my, rot = movs[k]
        ultimo = k == NPLANOS - 1
        zoom = 1.55 + .1 * u if not ultimo else 1.55 + .6 * ease_io(clamp(u * 1.4))
        # centro del encuadre: la frase un poco a la izquierda del centro, como en los virales
        ww, hh = W / zoom, H / zoom
        cx = px + ww / 2 - 80 + 30 * mx * u
        cy = py + 25 * my * u
        if ultimo:
            e = ease_io(clamp(u * 1.4)); cx = (px + ww / 2 - 80) * (1 - e) + (px + pw / 2) * e
        rec = im.rotate(rot * (1 - .5 * u) if not ultimo else 0, center=(px, py), resample=Image.BICUBIC)
        crop = rec.crop((int(cx - ww / 2), int(cy - hh / 2), int(cx + ww / 2), int(cy + hh / 2))).resize((W, H), Image.BICUBIC)
        borroso = crop.filter(ImageFilter.GaussianBlur(7))
        crop = Image.composite(borroso, crop, mask_desenfoque)
        arr = np.asarray(crop, np.float32) * vig
        arr += rng.normal(0, 5, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)
        # flash suave en cada corte
        if u < .08 and k > 0: arr += 40 * (1 - u / .08)
        if t > DUR - .25: arr *= clamp((DUR - t) / .25)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hj = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): hj.paste(x, (360 * k, 0))
        hj.save(P / "revision" / "prueba.jpg", quality=88)
        print(P / "revision" / "prueba.jpg", "DUR=%.2f" % DUR); return

    sr = 48000; N = int(DUR * sr) + sr; tt = np.arange(N) / sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N or i0 < 0: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x
    fx = np.zeros(N, np.float32)
    pap = [leer(SFX / "paper_turn_1.mp3"), leer(SFX / "paper_turn_2.mp3")]
    for k in range(1, NPLANOS): poner(fx, pap[k % 2], k * PLANO - .03, .5)
    poner(fx, leer(SFX / "whoosh_deep_1.mp3"), (NPLANOS - 1) * PLANO, .5)
    mu = np.zeros(N, np.float32)
    beat = PLANO / 2
    t0 = 0.; c = 0
    while t0 < DUR - .3:
        n_ = int(.3 * sr); x = np.arange(n_) / sr
        kick = np.sin(2 * np.pi * np.cumsum(48 + 80 * np.exp(-x * 30)) / sr) * np.exp(-x * 10)
        if c % 2 == 0: poner(mu, kick.astype(np.float32), t0, .6)
        n2 = int(.04 * sr); x2 = np.arange(n2) / sr
        poner(mu, (np.diff(rng.normal(0, 1, n2 + 1)) * np.exp(-x2 * 90)).astype(np.float32), t0 + beat / 2, .06)
        t0 += beat; c += 1
    pad = sum(g * np.sin(2 * np.pi * f * tt) for f, g in ((55, .35), (110, .2), (164.81, .12), (220, .06)))
    mu += (pad * .3).astype(np.float32)
    mu *= np.clip(tt / .2, 0, 1) * np.clip((DUR - tt) / .4, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu * .7 + fx, "mezcla.wav"); wav2 = escribir(fx, "mezcla-sin-musica.wav")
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
