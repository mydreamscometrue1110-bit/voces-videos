#!/usr/bin/env python3
"""Short «ilusión de la imagen persistente»: mirar 15 s una bandera de colores invertidos y luego blanco → el cerebro pinta los colores reales.
Mismo estilo del canal (focos, maniquí) en el gancho y el cierre. Voz solo en dos frases (audio/gancho.mp3, audio/visto.mp3).

  python herramienta/truco/render_ilusion.py proyectos/ilusion-bandera [--prueba 1,6,20]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro)

ROJO = (235, 40, 45)
GRIS_C = (165, 165, 165)
BANDERA = [((198, 11, 30), .25), ((255, 196, 0), .5), ((198, 11, 30), .25)]     # España (franjas 1:2:1)

# línea de tiempo (s)
T_GANCHO, T_VISTO = .25, 20.4
T_MIRA, T_FIJA, T_BLANCO, T_REAL, T_POR, T_CTA, DUR = 2.3, 4.4, 19.4, 23.6, 25.4, 29.0, 33.0


def bandera(invertida):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im); y = 0
    for col, f in BANDERA:
        c = tuple(255 - v for v in col) if invertida else col
        h = int(round(H * f)); d.rectangle([0, y, W, y + h], fill=c); y += h
    return im


def punto(d, a=1.):
    cx, cy = W / 2, H / 2
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(255, 255, 255, int(255 * a)))
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(0, 0, 0, int(255 * a)))


def sombra_texto(capa, txt, cx, cy, size, col, a, fnt=F_BOLD, escala=1.):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    texto_centro(sh, txt, cx, cy + 4, size, (0, 0, 0), a * .8, fnt=fnt, escala=escala)
    capa.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    texto_centro(capa, txt, cx, cy, size, col, a, fnt=fnt, escala=escala)


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y); fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    inv, real = bandera(True).convert("RGBA"), bandera(False).convert("RGBA")
    rng = np.random.default_rng(7); parp = rng.normal(0, 1, int(DUR * FPS) + 10)

    def escenario(t, n, on_l=1.):
        luz = base + fL * on_l * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        return Image.fromarray(np.clip(luz * 255, 0, 255).astype(np.uint8)).convert("RGBA")

    def fotograma(t, n):
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fig_pose = None
        if t < T_FIJA:
            # ---- gancho en el escenario ----
            flash = T_GANCHO <= t < 1.85 and int((t - T_GANCHO) / .2) % 2 == 0
            im = escenario(t, n, .35 + .65 * ease_out((t - T_MIRA) / .4))
            if flash:
                im = Image.blend(im, Image.new("RGBA", (W, H), (150, 8, 14, 255)), .75)
            if t < T_MIRA + .2:
                a = clamp(1 - (t - T_MIRA) / .2)
                k = back_out((t - T_GANCHO) / .3)
                col = BLANCO if flash else ROJO
                for txt, y in (("NO", 640), ("PARPADEES", 860)):
                    texto_centro(capa, txt, W / 2, y, 200 if txt == "NO" else 138, col, a, escala=max(k, .01))
                    texto_centro(glow, txt, W / 2, y, 200 if txt == "NO" else 138, col, a * .8, escala=max(k, .01))
                if t >= 1.0:
                    kk = ease_out((t - 1.0) / .3)
                    texto_centro(capa, "Tu cerebro va a ver algo", W / 2, 400, 62, BLANCO, a * kk, fnt=F_BOLD)
                    texto_centro(capa, "que NO está en la pantalla", W / 2, 480, 62, ORO, a * kk, fnt=F_BOLD)
            if t >= T_MIRA:
                a = clamp((t - T_MIRA) / .25)
                k = back_out((t - T_MIRA) / .35)
                texto_centro(capa, "MIRA SOLO", 330, 640, 92, BLANCO, a, escala=max(k, .01))
                texto_centro(capa, "EL PUNTO", 330, 740, 92, BLANCO, a, escala=max(k, .01))
                if t >= T_MIRA + .6:
                    k2 = back_out((t - T_MIRA - .6) / .35)
                    texto_centro(capa, "15 SEGUNDOS", 330, 880, 84, ORO, a, escala=max(k2, .01))
                    texto_centro(glow, "15 SEGUNDOS", 330, 880, 84, ORO, a * .8, escala=max(k2, .01))
                if t >= T_MIRA + 1.2:
                    texto_centro(capa, "sin mover los ojos", 330, 980, 54, GRIS_C, clamp((t - T_MIRA - 1.2) / .25), fnt=F_BOLD)
                cx = 330; cy = 1110; pr = back_out((t - T_MIRA - .3) / .3)
                if pr > 0:
                    d.ellipse([cx - 22 * pr, cy - 22 * pr, cx + 22 * pr, cy + 22 * pr], fill=(255, 255, 255, 255))
                    d.ellipse([cx - 14 * pr, cy - 14 * pr, cx + 14 * pr, cy + 14 * pr], fill=(0, 0, 0, 255))
            fig_pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
            if t >= T_MIRA: fig_pose["izq"] = 8 + (115 - 8) * ease_io((t - T_MIRA) / .3)
            else: fig_pose["cabeceo"] = 0
        elif t < T_BLANCO:
            # ---- 15 s mirando la bandera invertida ----
            im = inv.copy()
            punto(d)
            a = clamp(1 - (t - T_FIJA - 2.2) / .4)
            if a > 0: sombra_texto(capa, "NO MUEVAS LOS OJOS", W / 2, 300, 66, BLANCO, a)
            p = (t - T_FIJA) / (T_BLANCO - T_FIJA)
            d.rectangle([0, H - 14, W * p, H], fill=(255, 255, 255, 200))         # barra de progreso en el borde (visión periférica)
        elif t < T_REAL:
            # ---- blanco: aparece la imagen persistente ----
            im = Image.new("RGBA", (W, H), (244, 244, 244, 255))
            punto(d, 1.0)
            if t >= T_VISTO + .2:
                a = clamp((t - T_VISTO - .2) / .3)
                texto_centro(capa, "¿LO HAS VISTO?", W / 2, 330, 80, (40, 40, 40), a, fnt=F_BLACK)
        elif t < T_POR:
            # ---- la bandera real: esto es lo que pintó tu cerebro ----
            im = Image.blend(Image.new("RGBA", (W, H), (244, 244, 244, 255)), real, clamp((t - T_REAL) / .5))
            a = clamp((t - T_REAL - .3) / .3)
            sombra_texto(capa, "ESTO LO HA PINTADO", W / 2, 330, 72, BLANCO, a, fnt=F_BLACK)
            sombra_texto(capa, "TU CEREBRO", W / 2, 420, 92, BLANCO, a, fnt=F_BLACK)
        else:
            # ---- explicación y cierre en el escenario ----
            im = escenario(t, n)
            if t < T_CTA:
                a = clamp((t - T_POR) / .3) * clamp((T_CTA - t) / .25)
                k = back_out((t - T_POR) / .35)
                texto_centro(capa, "TU OJO SE", 340, 660, 74, BLANCO, a, escala=max(k, .01))
                texto_centro(capa, "«CANSA» DE UN", 340, 760, 74, BLANCO, a, escala=max(k, .01))
                texto_centro(capa, "COLOR", 340, 860, 74, BLANCO, a, escala=max(k, .01))
                if t >= T_POR + 1.4:
                    k2 = back_out((t - T_POR - 1.4) / .35)
                    texto_centro(capa, "y en el blanco ves", 330, 990, 60, GRIS_C, a, fnt=F_BOLD, escala=max(k2, .01))
                    texto_centro(capa, "SU OPUESTO", 330, 1090, 100, ORO, a, escala=max(k2, .01))
                    texto_centro(glow, "SU OPUESTO", 330, 1090, 100, ORO, a * .8, escala=max(k2, .01))
                fig_pose = {"izq": 8, "der": 150 * ventana(t, T_POR, T_POR + 1.4, .25), "cabeceo": 5 * math.sin(t * 6) * ventana(t, T_POR, T_POR + 1.4, .25)}
            else:
                a = clamp((t - T_CTA) / .3)
                k = back_out((t - T_CTA) / .4); puls = 1 + .04 * math.sin((t - T_CTA) * 6)
                texto_centro(capa, "¿QUÉ COLORES", 340, 680, 84, BLANCO, a, escala=max(k, .01))
                texto_centro(capa, "HAS VISTO?", 340, 780, 84, ORO, a, escala=max(k * puls, .01))
                texto_centro(glow, "HAS VISTO?", 340, 780, 84, ORO, a * .8, escala=max(k * puls, .01))
                if t >= T_CTA + .8:
                    kb = back_out((t - T_CTA - .8) / .35); bx, by, s = 340, 930, max(kb, .01)
                    d.rounded_rectangle([bx - 150 * s, by - 55 * s, bx + 150 * s, by + 55 * s], int(40 * s), fill=(245, 245, 245, int(255 * a)))
                    d.polygon([(bx - 70 * s, by + 50 * s), (bx - 110 * s, by + 95 * s), (bx - 30 * s, by + 50 * s)], fill=(245, 245, 245, int(255 * a)))
                    for i in (-1, 0, 1):
                        d.ellipse([bx + i * 70 * s - 16 * s, by - 16 * s, bx + i * 70 * s + 16 * s, by + 16 * s], fill=(15, 15, 15, int(255 * a)))
                if t >= T_CTA + 1.6:
                    k3 = ease_out((t - T_CTA - 1.6) / .3)
                    texto_centro(capa, "Mañana, otra ilusión", 340, 1080, 58, GRIS_C, k3, fnt=F_BOLD)
                u = t - T_CTA
                fig_pose = {"izq": 115, "der": 8}
                if 0 <= u < 1.0:
                    fig_pose = {"salto": 80 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0, "izq": 160 * math.sin(math.pi * clamp(u)), "der": 160 * math.sin(math.pi * clamp(u))}
        g = glow.filter(ImageFilter.GaussianBlur(26))
        im.alpha_composite(g); im.alpha_composite(g)
        if fig_pose is not None:
            fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, fig_pose, t)
            im.alpha_composite(fig)
        im.alpha_composite(capa)
        if t < T_FIJA and T_GANCHO <= t < 1.85:
            z = 1 + .04 * math.exp(-((t - T_GANCHO) % .4) * 8)
            w2, h2 = int(W * z), int(H * z)
            im = im.resize((w2, h2), Image.BICUBIC).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        if t < .2: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp(t / .2))
        if t > DUR - .3: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((DUR - t) / .3))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ---- audio ----
    sr = 48000; N = int(DUR * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = int(t0 * sr); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    v1 = leer(P / "audio" / "gancho.mp3"); v2 = leer(P / "audio" / "visto.mp3")
    pk = max(np.abs(v1).max(), np.abs(v2).max())
    poner(v1 / pk * .9, T_GANCHO); poner(v2 / pk * .9, T_VISTO)
    S = lambda n: leer(SFX / f"{n}.mp3")
    poner(S("impact_hit_1"), T_GANCHO, .55); poner(S("sub_drop_1"), T_GANCHO, .4)
    poner(S("whoosh_fast_1"), T_MIRA, .4); poner(S("ui_pop_1"), T_MIRA + .6, .4); poner(S("ui_pop_2"), T_MIRA + .3, .35)
    poner(S("whoosh_deep_1"), T_FIJA - .3, .4)
    tick = S("clock_tick_1")
    t0 = T_FIJA + .2
    while t0 < T_BLANCO - 2.3:
        poner(tick, t0, .22); t0 += 2.246
    poner(S("riser_1"), T_BLANCO - 2.0, .35); poner(S("sub_drop_2"), T_BLANCO, .4)
    poner(S("impact_hit_2"), T_REAL, .45); poner(S("swish_soft_1"), T_POR, .45); poner(S("ui_pop_1"), T_POR + 1.4, .4)
    poner(S("whoosh_deep_2"), T_CTA, .4); poner(S("ui_pop_2"), T_CTA + .8, .4)
    tt = np.arange(N) / sr
    pad = np.zeros(N, np.float32)
    for fr, g in ((55, .5), (110, .35), (130.81, .2), (164.81, .2), (220, .08)):
        pad += g * np.sin(2 * np.pi * fr * tt + 2 * np.sin(2 * np.pi * .09 * tt))
    tension = 1 + .8 * np.clip((tt - T_FIJA) / (T_BLANCO - T_FIJA), 0, 1) * (tt < T_BLANCO)
    pad *= 10 ** (-30 / 20) * tension * np.clip(tt / 1, 0, 1)
    mix += pad
    mix = mix[:int(DUR * sr)] * np.clip((DUR - tt[:int(DUR * sr)]) / .5, 0, 1)
    mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    out = P / "video.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(DUR * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
        if n % 150 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait(); print(out)


if __name__ == "__main__":
    main()
