#!/usr/bin/env python3
"""«2027 llega.» — formato de los virales de diciembre: 9 s, plano de cine con bandas negras,
figura caminando hacia cámara y frases cortas en letra de máquina que aparecen una a una. Sin voz.

  python herramienta/truco/render_llega2027.py proyectos/llega-2027 [--prueba 0,3,8]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, clamp, ease_out, ease_io, fuente
from render_movil import P_PIE, muneco

MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf"
MONO_B = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
Y0, Y1 = 400, 1520                    # zona de imagen (bandas negras arriba y abajo)
HOR = 905                             # horizonte
DUR = 9.3
LINEAS = [  # (texto, instante, negrita, hueco antes)
    ("2027 llega.", 0.0, True, 0),
    ("Deja el móvil.", 1.3, False, 1),
    ("Olvida tu pasado.", 2.1, False, 0),
    ("Acepta tus errores.", 2.9, False, 0),
    ("Empieza de cero.", 3.7, False, 0),
    ("Tu yo del futuro te está mirando.", 5.0, True, 1),
    ("No pares.", 6.2, True, 0),
]


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # ---------- fondo fijo (carretera nocturna con farolas) ----------
    cielo = np.zeros((H, W, 3), np.float32)
    g = np.clip(1 - np.abs(yy - HOR) / 420, 0, 1) ** 2
    cielo += g[..., None] * np.array([.10, .07, .05], np.float32)            # neblina cálida en el horizonte
    bg = Image.fromarray((np.clip(cielo, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(bg)
    # carretera
    d.polygon([(W / 2 - 18, HOR), (W / 2 + 18, HOR), (W + 260, Y1), (-260, Y1)], fill=(22, 21, 20))
    # aceras/cunetas
    d.polygon([(W / 2 - 18, HOR), (W / 2 - 26, HOR), (-420, Y1), (-260, Y1)], fill=(34, 32, 30))
    d.polygon([(W / 2 + 18, HOR), (W / 2 + 26, HOR), (W + 420, Y1), (W + 260, Y1)], fill=(34, 32, 30))
    # línea discontinua
    for k in range(1, 40):
        z0, z1 = 1.0 + k * .9, 1.0 + k * .9 + .45
        ya, yb = HOR + 560 / z0, HOR + 560 / z1
        wa, wb = 9 / z0 * 1.4, 9 / z1 * 1.4
        if ya > Y1 + 50: continue
        d.polygon([(W / 2 - wa, ya), (W / 2 + wa, ya), (W / 2 + wb, yb), (W / 2 - wb, yb)], fill=(150, 140, 110))
    glow = Image.new("RGB", (W, H), (0, 0, 0)); dg = ImageDraw.Draw(glow)
    for k in range(10):
        z = 1.4 + k * 1.3
        for lado in (-1, 1):
            x = W / 2 + lado * 820 / z
            yb_ = HOR + 560 / z
            alto = 1350 / z
            d.line([x, yb_, x, yb_ - alto], fill=(45, 42, 38), width=max(1, int(14 / z)))
            d.line([x, yb_ - alto, x - lado * 90 / z, yb_ - alto], fill=(45, 42, 38), width=max(1, int(10 / z)))
            lx, ly = x - lado * 90 / z, yb_ - alto + 6 / z
            r = 160 / z
            dg.ellipse([lx - r, ly - r, lx + r, ly + r], fill=(255, 170, 80))
            r2 = 20 / z
            d.ellipse([lx - r2, ly - r2 * .6, lx + r2, ly + r2 * .6], fill=(255, 225, 170))
            # charco de luz en el suelo
            pr = 300 / z
            dg.ellipse([x - lado * 60 / z - pr, yb_ - pr * .18, x - lado * 60 / z + pr, yb_ + pr * .18], fill=(120, 80, 40))
    glow = glow.filter(ImageFilter.GaussianBlur(26))
    fondo = np.asarray(bg, np.float32) / 255 + np.asarray(glow, np.float32) / 255 * .55
    vig = np.clip(1 - .75 * (((xx - W / 2) / (W * .7)) ** 2 + ((yy - 960) / 760) ** 2), .15, 1)[..., None]
    fondo = fondo * vig
    fondo_img = Image.fromarray((np.clip(fondo, 0, 1) * 255).astype(np.uint8))

    niebla = [(rng.uniform(0, W), rng.uniform(HOR - 200, Y1), rng.uniform(80, 220), rng.uniform(-14, 14)) for _ in range(14)]
    granos = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

    fm = {True: fuente(MONO_B, 40), False: fuente(MONO, 38)}

    def fotograma(t, n):
        # empuje de cámara lento
        z = 1.0 + .07 * (t / DUR)
        im = fondo_img.copy().convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(capa)
        # figura caminando hacia cámara
        u = t / DUR
        s = .5 + .85 * ease_io(u * .9 + .05)
        yf = HOR + (s - .3) / 1.35 * 560
        fase = t * 2 * math.pi * .95
        pose = dict(P_PIE)
        a = math.sin(fase)
        pose["k1"] = (-11, -40 + 7 * max(a, 0)); pose["f1"] = (-12, -12 * max(a, 0))
        pose["k2"] = (11, -40 + 7 * max(-a, 0)); pose["f2"] = (12, -12 * max(-a, 0))
        pose["e1"] = (-36, -110 + 6 * a); pose["h1"] = (-40, -72 + 12 * a)
        pose["e2"] = (36, -110 - 6 * a); pose["h2"] = (40, -72 - 12 * a)
        bob = 5 * s * abs(math.cos(fase))
        # sombra
        dc.ellipse([W / 2 - 46 * s, yf - 8 * s, W / 2 + 46 * s, yf + 8 * s], fill=(0, 0, 0, 160))
        muneco(dc, W / 2, yf - bob, s, pose, 1, (214, 208, 198))
        # contraluz cálido en el borde
        borde = capa.filter(ImageFilter.GaussianBlur(10))
        im.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), (255, 170, 90)).split(), borde.getchannel("A").point(lambda v: int(v * .35)))))
        im.alpha_composite(capa)
        # niebla que se desplaza
        nb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dn = ImageDraw.Draw(nb)
        for (x, y, r, v) in niebla:
            x = (x + v * t * 6) % (W + 400) - 200
            dn.ellipse([x - r * 2, y - r * .5, x + r * 2, y + r * .5], fill=(140, 120, 100, 26))
        im.alpha_composite(nb.filter(ImageFilter.GaussianBlur(40)))
        if z > 1.0001:
            ww, hh = int(W / z), int(H / z)
            im = im.crop(((W - ww) // 2, (H - hh) // 2 + int(30 * (z - 1)), (W - ww) // 2 + ww, (H - hh) // 2 + hh + int(30 * (z - 1)))).resize((W, H), Image.BICUBIC)
        # grano y bandas negras
        arr = np.asarray(im.convert("RGB"), np.float32)
        gr = np.asarray(Image.fromarray(granos[n % 6]).resize((W, H)), np.float32) if False else np.repeat(np.repeat(granos[n % 6], 2, 0), 2, 1)
        arr = arr + gr[..., None] * 7
        arr[:Y0] = 0; arr[Y1:] = 0
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        # texto
        tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(tx)
        alto_l, hueco = 50, 34
        tot = sum(alto_l + (hueco if h else 0) for (_, _, _, h) in LINEAS)
        y = 965 - tot / 2
        for (txt, ti, neg, h) in LINEAS:
            y += hueco if h else 0
            if t >= ti:
                a = clamp((t - ti) / .12)
                dt.text((W / 2, y), txt, font=fm[neg], fill=(250, 250, 250, int(255 * a)), anchor="mm")
            y += alto_l
        sombra = tx.filter(ImageFilter.GaussianBlur(5))
        sh = Image.merge("RGBA", (*Image.new("RGB", (W, H), (0, 0, 0)).split(), sombra.getchannel("A").point(lambda v: int(v * .9))))
        im.alpha_composite(sh); im.alpha_composite(tx)
        if t > DUR - .25:
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((DUR - t) / .25))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): hoja.paste(x, (360 * k, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88)
        ims[-1] if False else None
        fotograma(prueba[-1], int(prueba[-1] * FPS)).save(P / "revision" / "grande.jpg", quality=90)
        print(P / "revision" / "prueba.jpg"); return

    # ---------- audio: piano lento + golpe suave en cada frase ----------
    sr = 48000; N = int(DUR * sr) + sr; tt = np.arange(N) / sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N or i0 < 0: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x
    fx = np.zeros(N, np.float32)
    tick = leer(SFX / "clock_tick_2.mp3")
    for (_, ti, _, _) in LINEAS: poner(fx, tick, ti, .35)
    mu = np.zeros(N, np.float32)
    def nota(f, t0, durn, gn):
        n_ = int(durn * sr); x = np.arange(n_) / sr
        y = (np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x) + .12 * np.sin(6 * np.pi * f * x)) * np.exp(-x * 1.6) * np.clip(x / .004, 0, 1)
        poner(mu, y.astype(np.float32), t0, gn)
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 261.63, 349.23)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 392.0))]
    for b in range(4):
        r, ac = prog[b]
        t0 = b * 2.4
        nota(r, t0, 3, .45)
        for e, f in enumerate(ac): nota(f * 2, t0 + .3 * e, 2.4, .18)
    pad = sum(gn * np.sin(2 * np.pi * f * tt) for f, gn in ((55, .3), (110, .15), (164.81, .08)))
    mu += (pad * np.clip(tt / 1.5, 0, 1) * .25).astype(np.float32)
    mu *= np.clip((DUR - tt) / .5, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu * .6 + fx, "mezcla.wav"); wav2 = escribir(fx + 1e-4 * np.sin(tt), "mezcla-sin-musica.wav")
    mudo = P / "video-mudo.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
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
