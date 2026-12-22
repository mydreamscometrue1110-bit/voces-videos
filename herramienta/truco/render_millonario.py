#!/usr/bin/env python3
"""Short motivacional «20 años y millonario» (interés compuesto), sin voz: texto en pantalla + música + efectos, estilo del canal.

  python herramienta/truco/render_millonario.py proyectos/millonario-20 [--prueba 1,5,9]

Cálculo (comprobado): 264 €/mes al 7 % anual (capitalización mensual) de los 20 a los 65 → ≈ 1.000.000 €.
Desde los 30 hacen falta ≈ 555 €/mes. Aportado: 264 × 12 × 45 = 142.560 €.
Si existe <proyecto>/voz.wav, se mezcla encima (para una versión con voz).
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
CX = 340

# línea de tiempo (s): cada tarjeta dura lo justo para leerla
S = dict(g1=.15, g2=1.0, g3=2.0, plan=3.6, mes=4.3, pct=5.6, graf=7.2, millon=10.6, t30=13.2, n555=14.7, doble=15.9,
         pones=17.6, resto=19.4, moral=21.6, tiempo=22.9, hoy=24.9, cta=27.0, fin=31.0)
_tj = Path(sys.argv[1]) / "tiempos.json" if len(sys.argv) > 1 else None
if _tj and _tj.exists():
    import json; S.update(json.loads(_tj.read_text(encoding="utf-8")))
DUR = S["fin"]


def euros(v):
    return f"{int(round(v)):,}".replace(",", ".") + " €"


def fv(m, anios, r=.07 / 12):
    n = anios * 12
    return m * ((1 + r) ** n - 1) / r


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y); fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    rng = np.random.default_rng(11); parp = rng.normal(0, 1, int(DUR * FPS) + 10)
    monedas = [(rng.uniform(690, 1010), rng.uniform(0, .7), rng.uniform(.8, 1.3), rng.uniform(0, 6)) for _ in range(26)]

    def fotograma(t, n):
        gancho = t < S["plan"]
        luz = base + fL * (.3 + .7 * ease_out((t - S["plan"]) / .4)) * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        oro = ventana(t, S["millon"], S["t30"], .3)
        if t >= S["tiempo"]: luz = luz + (fL + fR) * .3 * ease_out((t - S["tiempo"]) / .5)
        rgb = np.repeat(np.clip(luz * 255, 0, 255).astype(np.uint8)[..., None], 3, 2)
        if oro > 0:
            rgb = np.clip(rgb * (np.array([1, .86, .55]) * oro + (1 - oro)), 0, 255).astype(np.uint8)
        flash = S["g1"] <= t < S["g3"] and int((t - S["g1"]) / .2) % 2 == 0
        if flash: rgb = (rgb * .25 + np.array([150, 8, 14]) * .75).astype(np.uint8)
        im = Image.fromarray(rgb, "RGB").convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        def T(txt, x, y, size, col, a=1., k=None, fnt=F_BLACK, brillo=0.):
            esc = max(k, .01) if k is not None else 1.
            texto_centro(capa, txt, x, y, size, col, a, fnt=fnt, escala=esc)
            if brillo: texto_centro(glow, txt, x, y, size, col, a * brillo, fnt=fnt, escala=esc)

        # ---------- GANCHO (0–3,6 s) ----------
        if gancho:
            a = clamp((S["plan"] - t) / .25)
            col = BLANCO if flash else ROJO
            T("TIENES", W / 2, 470, 150, col, a, back_out((t - S["g1"]) / .25), brillo=.8)
            T("20 AÑOS", W / 2, 640, 190, col, a, back_out((t - S["g1"] - .15) / .25), brillo=.8)
            if t >= S["g2"]:
                T("Y PUEDES SER", W / 2, 810, 88, BLANCO, a, back_out((t - S["g2"]) / .3), fnt=F_BOLD)
                T("MILLONARIO", W / 2, 930, 130, ORO, a, back_out((t - S["g2"] - .2) / .3), brillo=1.)
            if t >= S["g3"]:
                T("sin suerte · sin herencia", W / 2, 320, 58, GRIS_C, a * clamp((t - S["g3"]) / .25), fnt=F_BOLD)

        # ---------- 264 € al mes al 7 % ----------
        a = ventana(t, S["plan"], S["graf"], .25)
        if a > 0:
            T("SOLO NECESITAS", CX, 650, 62, GRIS_C, a, fnt=F_BOLD)
            if t >= S["mes"]:
                v = 264 * ease_out((t - S["mes"]) / .6)
                T(f"{int(v)} €", CX, 790, 170, ORO, a, back_out((t - S["mes"]) / .3), brillo=.9)
                T("AL MES", CX, 920, 80, BLANCO, a * clamp((t - S["mes"] - .3) / .2))
            if t >= S["pct"]:
                T("invertidos al 7 % anual", CX, 1040, 58, BLANCO, a, back_out((t - S["pct"]) / .3), fnt=F_BOLD)
                T("desde los 20 hasta los 65", CX, 1110, 50, GRIS_C, a * clamp((t - S["pct"] - .4) / .25), fnt=F_BOLD)

        # ---------- gráfico de los 20 a los 65 ----------
        a = ventana(t, S["graf"], S["t30"], .3)
        if a > 0:
            gx0, gx1, gy0, gy1 = 90, 640, 1190, 760
            ai = int(255 * a)
            d.line([gx0, gy1 - 20, gx0, gy0], fill=(90, 90, 90, ai), width=4)
            d.line([gx0, gy0, gx1 + 10, gy0], fill=(90, 90, 90, ai), width=4)
            for edad in (20, 30, 40, 50, 65):
                x = gx0 + (gx1 - gx0) * (edad - 20) / 45
                d.text((x, gy0 + 34), str(edad), font=fuente(F_BOLD, 32), fill=(130, 130, 130, ai), anchor="mm")
            p = ease_io((t - S["graf"]) / (S["millon"] - S["graf"]))
            if p > 0:
                pts = []
                for anios in np.linspace(0, 45 * p, 140):
                    pts.append((gx0 + (gx1 - gx0) * anios / 45, gy0 - (gy0 - gy1) * fv(264, anios) / 1e6))
                d.line(pts, fill=ORO + (ai,), width=10, joint="curve"); dg.line(pts, fill=ORO + (ai,), width=16)
                aport = [(gx0 + (gx1 - gx0) * an / 45, gy0 - (gy0 - gy1) * 264 * 12 * an / 1e6) for an in np.linspace(0, 45 * p, 40)]
                d.line(aport, fill=(150, 150, 150, ai), width=5)
                edad = 20 + 45 * p
                v = fv(264, 45 * p)
                T(f"{int(edad)} AÑOS", CX, 560, 64, GRIS_C, a * clamp((S["millon"] - t) / .2), fnt=F_BOLD)
                if t < S["millon"]:
                    T(euros(v), CX, 660, 104, BLANCO, a)
            if t >= S["millon"]:
                k = back_out((t - S["millon"]) / .4)
                T("1.000.000 €", CX, 660, 100, ORO, a, k, brillo=1.)
                T("A LOS 65", CX, 560, 60, ORO, a * clamp((t - S["millon"]) / .3), fnt=F_BOLD)
                for x0, dl, vel, ph in monedas:
                    tt = t - S["millon"] - dl
                    if tt > 0:
                        y = 320 + tt * 950 * vel
                        if y < SUELO_Y - 10:
                            w = 24 * abs(math.cos(tt * 6 + ph)) + 4
                            d.ellipse([x0 - w, y - 24, x0 + w, y + 24], fill=ORO + (ai,))

        # ---------- ¿y si empiezas a los 30? ----------
        a = ventana(t, S["t30"], S["pones"], .25)
        if a > 0:
            T("¿Y SI EMPIEZAS", CX, 650, 84, BLANCO, a, back_out((t - S["t30"]) / .3))
            T("A LOS 30?", CX, 760, 120, ROJO, a, back_out((t - S["t30"] - .2) / .3), brillo=.7)
            if t >= S["n555"]:
                T("necesitas", CX, 890, 58, GRIS_C, a, fnt=F_BOLD)
                v = 264 + (555 - 264) * ease_out((t - S["n555"]) / .7)
                T(f"{int(v)} € AL MES", CX, 990, 104, ROJO, a, back_out((t - S["n555"]) / .3))
            if t >= S["doble"]:
                T("MÁS DEL DOBLE", CX, 1110, 80, BLANCO, a, back_out((t - S["doble"]) / .3))

        # ---------- tú pones / el tiempo pone ----------
        a = ventana(t, S["pones"], S["moral"], .25)
        if a > 0:
            T("TÚ PONES", CX, 640, 70, GRIS_C, a, back_out((t - S["pones"]) / .3), fnt=F_BOLD)
            T(euros(142560), CX, 740, 108, BLANCO, a, back_out((t - S["pones"] - .15) / .3))
            if t >= S["resto"]:
                T("EL TIEMPO PONE", CX, 880, 70, ORO, a, back_out((t - S["resto"]) / .3), fnt=F_BOLD)
                v = 857440 * ease_out((t - S["resto"]) / 1.0)
                T(euros(v), CX, 985, 108, ORO, a, back_out((t - S["resto"]) / .3), brillo=.9)

        # ---------- moraleja ----------
        a = ventana(t, S["moral"], S["cta"], .25)
        if a > 0:
            atenua = 1 - .5 * clamp((t - S["hoy"]) / .3)
            T("EL DINERO", CX, 640, 104, BLANCO, a * atenua, back_out((t - S["moral"]) / .3))
            T("NO TE HACE RICO", CX, 750, 70, BLANCO, a * atenua, back_out((t - S["moral"] - .2) / .3))
            if t >= S["tiempo"]:
                T("EL TIEMPO SÍ", CX, 900, 102, ORO, a * atenua, back_out((t - S["tiempo"]) / .35), brillo=1.)
            if t >= S["hoy"]:
                T("EMPIEZA HOY", CX, 1050, 90, BLANCO, a, back_out((t - S["hoy"]) / .35), brillo=.6)
                T("aunque sea con poco", CX, 1140, 54, GRIS_C, a * clamp((t - S["hoy"] - .4) / .25), fnt=F_BOLD)

        # ---------- llamada a comentar ----------
        if t >= S["cta"]:
            a = clamp((t - S["cta"]) / .3)
            puls = 1 + .04 * math.sin((t - S["cta"]) * 6)
            T("¿CUÁNTOS AÑOS", CX, 690, 78, BLANCO, a, back_out((t - S["cta"]) / .35))
            T("TIENES TÚ?", CX, 800, 96, ORO, a, back_out((t - S["cta"] - .15) / .35) * puls, brillo=.8)
            if t >= S["cta"] + .8:
                kb = back_out((t - S["cta"] - .8) / .35); bx, by, s = CX, 950, max(kb, .01)
                d.rounded_rectangle([bx - 150 * s, by - 55 * s, bx + 150 * s, by + 55 * s], int(40 * s), fill=(245, 245, 245, int(255 * a)))
                d.polygon([(bx - 70 * s, by + 50 * s), (bx - 110 * s, by + 95 * s), (bx - 30 * s, by + 50 * s)], fill=(245, 245, 245, int(255 * a)))
                for i in (-1, 0, 1):
                    d.ellipse([bx + i * 70 * s - 16 * s, by - 16 * s, bx + i * 70 * s + 16 * s, by + 16 * s], fill=(15, 15, 15, int(255 * a)))
            if t >= S["cta"] + 1.6:
                T("Sígueme: cada día una lección", CX, 1100, 44, GRIS_C, clamp((t - S["cta"] - 1.6) / .3), fnt=F_BOLD)
                T("que el cole no te da", CX, 1155, 44, GRIS_C, clamp((t - S["cta"] - 1.6) / .3), fnt=F_BOLD)

        # aviso legal pequeño, siempre que salen cifras
        if S["plan"] <= t < S["moral"]:
            d.text((W / 2, 1400), "7 % anual medio, no garantizado · cifras nominales · no es consejo financiero",
                   font=fuente(F_BOLD, 26), fill=(120, 120, 120, 200), anchor="mm")

        # ---------- figura ----------
        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
        triste = ventana(t, S["t30"], S["pones"], .3)
        pose["cabeceo"] = 14 * triste
        senala = clamp(ventana(t, S["plan"], S["millon"], .25) + ventana(t, S["pones"], S["tiempo"], .25) + ventana(t, S["hoy"] + 1, None, .25)) * (1 - triste)
        pose["izq"] = pose["izq"] + (115 - pose["izq"]) * ease_io(senala)
        for clave in ("millon", "tiempo", "cta"):
            u = t - S[clave]
            if 0 <= u < 1.0:
                pose["salto"] = 80 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
                pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))
        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, pose, t)

        g = glow.filter(ImageFilter.GaussianBlur(26))
        im.alpha_composite(g); im.alpha_composite(g); im.alpha_composite(fig); im.alpha_composite(capa)
        if flash or (gancho and t >= S["g1"] and t < S["g3"]):
            z = 1 + .04 * math.exp(-((t - S["g1"]) % .4) * 8)
            w2, h2 = int(W * z), int(H * z)
            im = im.resize((w2, h2), Image.BICUBIC).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        if t < .12: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp(t / .12))
        if t > DUR - .3: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((DUR - t) / .3))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(parents=True, exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ---------- audio: música con ritmo + efectos ----------
    sr = 48000; N = int(DUR * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = max(int(t0 * sr), 0); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    tt = np.arange(N) / sr
    bpm = 120; paso = 60 / bpm
    # acordes Lam–Fa–Do–Sol, un compás (4 tiempos) cada uno
    acordes = [(220, 261.63, 329.63), (174.61, 220, 261.63), (261.63, 329.63, 392), (196, 246.94, 293.66)]
    musica = np.zeros(N, np.float32); comp = 4 * paso
    for j in range(int(DUR / comp) + 1):
        ac = acordes[j % 4]; i0 = int(j * comp * sr); i1 = min(int((j + 1) * comp * sr), N)
        if i0 >= N: break
        tl = tt[i0:i1] - j * comp; env = np.clip(tl / .05, 0, 1) * np.exp(-tl * .35)
        for f in ac:
            musica[i0:i1] += env * (np.sin(2 * np.pi * f * tt[i0:i1]) + .25 * np.sin(2 * np.pi * 2 * f * tt[i0:i1])) / 4
        musica[i0:i1] += env * .5 * np.sin(2 * np.pi * ac[0] / 2 * tt[i0:i1])
    kt = np.arange(int(.35 * sr)) / sr
    bombo = np.sin(2 * np.pi * (50 + 100 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
    ruido = np.random.default_rng(1).normal(0, 1, int(.12 * sr)) * np.exp(-np.arange(int(.12 * sr)) / sr * 40)
    hat = np.convolve(ruido, [1, -1], "same") * .25
    b = S["plan"]
    i = 0
    while b < DUR - .3:
        if not (S["t30"] <= b < S["pones"]):            # la parte triste va sin bombo
            poner(bombo * .55, b)
        poner(hat * (.6 if i % 2 else .3), b + paso / 2); b += paso; i += 1
    musica *= np.where((tt >= S["t30"]) & (tt < S["pones"]), .6, 1.)
    poner(musica * .22, 0)
    Sx = lambda n: leer(SFX / f"{n}.mp3")
    poner(Sx("impact_hit_1"), S["g1"], .7); poner(Sx("sub_drop_1"), S["g1"], .5); poner(Sx("impact_hit_2"), S["g2"] + .2, .5)
    poner(Sx("whoosh_fast_1"), S["g3"], .4); poner(Sx("swish_soft_1"), S["plan"], .5); poner(Sx("tick_roll_1"), S["mes"], .4)
    poner(Sx("ui_pop_1"), S["pct"], .4); poner(Sx("whoosh_deep_1"), S["graf"], .45); poner(Sx("riser_1"), S["millon"] - 2.0, .4)
    poner(Sx("impact_hit_1"), S["millon"], .7); poner(Sx("tick_roll_2"), S["millon"] + .1, .3)
    poner(Sx("sub_drop_2"), S["t30"], .5); poner(Sx("tick_roll_1"), S["n555"], .35); poner(Sx("impact_hit_2"), S["doble"], .45)
    poner(Sx("swish_soft_2"), S["pones"], .5); poner(Sx("tick_roll_2"), S["resto"], .4); poner(Sx("whoosh_fast_2"), S["moral"], .45)
    poner(Sx("riser_2"), S["tiempo"] - 2.0, .35); poner(Sx("impact_hit_1"), S["tiempo"], .6); poner(Sx("ui_pop_2"), S["hoy"], .45)
    poner(Sx("whoosh_deep_2"), S["cta"], .45); poner(Sx("ui_pop_1"), S["cta"] + .8, .45)
    if (P / "voz.wav").exists():
        v = leer(P / "voz.wav"); poner(v / max(np.abs(v).max(), 1e-6) * 1.6, 0)
        musica_baja = True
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
