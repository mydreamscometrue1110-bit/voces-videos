#!/usr/bin/env python3
"""Short motivacional «Malas notas» con el mismo estilo del canal (focos, maniquí, números y subtítulos palabra a palabra).

  python herramienta/truco/render_malas_notas.py proyectos/malas-notas [--prueba 0.5,3,7]

Usa voz.wav + palabras.json si existen (ElevenLabs); si no, voz-local.wav + palabras-local.json.
Los instantes de cada escena salen de escenas.json → "k" (índice de palabra, o [índice, desfase]).
"""
import json, math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro, subtitulo, cargar)

ROJO = (235, 40, 45)
GRIS_C = (165, 165, 165)


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def examen(alfa, nota_k, t):
    """Hoja de examen con un 3/10 en rojo. Devuelve RGBA girada."""
    L = Image.new("RGBA", (460, 580), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    a = int(255 * alfa)
    rr(d, [10, 10, 450, 570], 14, fill=(240, 240, 236, a))
    d.text((40, 40), "EXAMEN", font=fuente(F_BOLD, 40), fill=(40, 40, 40, a))
    d.text((40, 92), "Nombre: ______________", font=fuente(F_BOLD, 24), fill=(120, 120, 120, a))
    for i in range(8):
        y = 160 + i * 46
        d.line([40, y, 420 - (i % 3) * 50, y], fill=(185, 185, 185, a), width=5)
        if i in (1, 4, 6):
            x0, y0 = 380 - (i % 3) * 50 + 12, y - 16
            d.line([x0, y0, x0 + 26, y0 + 26], fill=ROJO + (a,), width=6)
            d.line([x0 + 26, y0, x0, y0 + 26], fill=ROJO + (a,), width=6)
    if nota_k > 0:
        k = back_out(nota_k)
        cx, cy, r = 330, 470, 78 * k
        d.ellipse([cx - r, cy - r * .8, cx + r, cy + r * .8], outline=ROJO + (a,), width=9)
        d.text((cx, cy), "3/10", font=fuente(F_BLACK, max(1, 62 * k)), fill=ROJO + (a,), anchor="mm")
    return L.rotate(-7 + 1.5 * math.sin(t * 1.3), resample=Image.BICUBIC, expand=True)


def icono(d, tipo, cx, cy, s, a):
    col = (245, 245, 245, int(255 * a))
    if tipo == "disco":
        d.ellipse([cx - 70 * s, cy - 70 * s, cx + 70 * s, cy + 70 * s], outline=col, width=int(9 * s))
        d.ellipse([cx - 22 * s, cy - 22 * s, cx + 22 * s, cy + 22 * s], fill=col)
        d.arc([cx - 48 * s, cy - 48 * s, cx + 48 * s, cy + 48 * s], 200, 290, fill=col, width=int(5 * s))
    elif tipo == "avion":
        pts = [(0, -80), (12, -55), (12, -15), (75, 20), (75, 35), (12, 18), (10, 55), (30, 72), (30, 82), (0, 72),
               (-30, 82), (-30, 72), (-10, 55), (-12, 18), (-75, 35), (-75, 20), (-12, -15), (-12, -55)]
        d.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=col)
    elif tipo == "cohete":
        pts = [(0, -85), (22, -50), (22, 40), (45, 70), (22, 62), (10, 70), (-10, 70), (-22, 62), (-45, 70), (-22, 40), (-22, -50)]
        d.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=col)
        d.ellipse([cx - 10 * s, cy - 30 * s, cx + 10 * s, cy - 10 * s], fill=(10, 10, 10, int(255 * a)))
        d.polygon([(cx - 10 * s, cy + 72 * s), (cx + 10 * s, cy + 72 * s), (cx, cy + (100 + 12 * math.sin(cy)) * s)], fill=ORO + (int(255 * a),))
    elif tipo == "reloj":
        d.ellipse([cx - 80 * s, cy - 80 * s, cx + 80 * s, cy + 80 * s], outline=col, width=int(9 * s))
        for i in range(12):
            an = i * math.pi / 6
            d.line([cx + math.sin(an) * 62 * s, cy - math.cos(an) * 62 * s, cx + math.sin(an) * 70 * s, cy - math.cos(an) * 70 * s], fill=col, width=int(4 * s))


def main():
    proj = sys.argv[1]
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    P, voz, E, PAL = cargar(proj)
    off = E.get("desfase", 0.0)
    for i, txt in E.get("arreglos", {}).items(): PAL[int(i)]["w"] = txt
    if "inicio_gancho" in E: PAL[0]["a"] = E["inicio_gancho"]
    T = lambda i: PAL[i]["a"] + off
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + E.get("cola", 1.0)
    tk = {n: (T(i[0]) + i[1] if isinstance(i, list) else T(i)) for n, i in E["k"].items()}

    frases = []
    for a, b in E["frases"]:
        ws = [(PAL[i]["w"], T(i), PAL[i]["b"] + off, any(c.isdigit() for c in PAL[i]["w"]) or i in E.get("acentos", []))
              for i in range(a, b + 1) if PAL[i]["w"]]
        frases.append(ws)

    def frase_en(t):
        for k, ws in enumerate(frases):
            fin = frases[k + 1][0][1] - .05 if k + 1 < len(frases) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y)
    fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    rng = np.random.default_rng(5)
    parp = rng.normal(0, 1, int(dur * FPS) + 10)
    monedas = [(rng.uniform(700, 990), rng.uniform(0, .5), rng.uniform(.8, 1.2), rng.uniform(0, 6)) for _ in range(14)]
    CX, CY = 330, 900

    def fotograma(t, n):
        tg0, tg1 = tk["gancho"], tk["crees"]
        gancho = t < tg1
        # ------- luces -------
        on_l = .25 + .75 * ease_out((t - tk["crees"]) / .4)
        luz = base + fL * on_l * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        if tk["millonario"] <= t < tk["fundo"]:
            luz = luz + fR * .6 * ease_out((t - tk["millonario"]) / .3)
        if t >= tk["manana"]:
            luz = luz + (fL + fR) * .35 * ease_out((t - tk["manana"]) / .5)
        rgb = np.repeat(np.clip(luz * 255, 0, 255).astype(np.uint8)[..., None], 3, 2)
        # tinte dorado en el foco derecho con «millonario»
        if tk["millonario"] <= t < tk["fundo"] + .3:
            g = clamp((t - tk["millonario"]) / .3) * clamp((tk["fundo"] + .3 - t) / .3)
            tint = np.array([1.0, .86, .55]) * g + np.array([1, 1, 1]) * (1 - g)
            rgb = np.clip(rgb * tint, 0, 255).astype(np.uint8)
        # gancho: destellos rojo/blanco (≤ 2,5 destellos por segundo)
        fase_roja = False
        if gancho:
            fase_roja = int((t - tg0) / .2) % 2 == 0 and t >= tg0
            if fase_roja:
                rgb = (rgb * .25 + np.array([150, 8, 14]) * .75).astype(np.uint8)
        im = Image.fromarray(rgb, "RGB").convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        # ------- A · GANCHO: MALAS NOTAS -------
        if t < tg1 + .25:
            al = clamp(1 - (t - tg1) / .25)
            k = back_out((t - tg0 + .05) / .3) if t >= tg0 - .05 else 0
            punch = 1 + .05 * math.exp(-((t - tg0) % .4) * 9)
            col = BLANCO if fase_roja else ROJO
            for txt, y in (("MALAS", 640), ("NOTAS", 870)):
                if k > 0:
                    texto_centro(capa, txt, W / 2, y, 238, col, al, escala=k * punch)
                    texto_centro(glow, txt, W / 2, y, 238, col, al * (.6 if fase_roja else 1), escala=k * punch)

        # ------- B · examen -------
        a = ventana(t, tk["crees"], tk["richard"], .3)
        if a > 0:
            L = examen(a, clamp((t - tk["malas2"]) / .35), t)
            sc = .9 + .1 * ease_out((t - tk["crees"]) / .4)
            L = L.resize((int(L.width * sc), int(L.height * sc)), Image.BICUBIC)
            y = CY - L.height // 2 + int((1 - ease_out((t - tk["crees"]) / .45)) * 120)
            im.alpha_composite(L, (CX - L.width // 2, y))

        # ------- C · Branson -------
        a = ventana(t, tk["richard"], tk["segun"], .25)
        if a > 0:
            k = back_out((t - tk["richard"]) / .4)
            texto_centro(capa, "RICHARD", CX + 20, 760, 108, BLANCO, a, escala=max(k, .01))
            texto_centro(capa, "BRANSON", CX + 20, 870, 108, BLANCO, a, escala=max(k, .01))
            for j, (clave, txt) in enumerate((("dislexia", "DISLEXIA"), ("dejo", "DEJÓ EL COLEGIO"), ("dieciseis", "A LOS 16"))):
                kk = ease_out((t - tk[clave]) / .25)
                if kk > 0:
                    f = fuente(F_BOLD, 50); w = d.textlength(txt, font=f)
                    y = 990 + j * 88 + (1 - kk) * 20
                    colr = ORO if j == 2 else GRIS_C
                    rr(d, [CX + 20 - w / 2 - 22, y - 36, CX + 20 + w / 2 + 22, y + 36], 14, outline=colr + (int(255 * a * kk),), width=4)
                    d.text((CX + 20, y), txt, font=f, fill=colr + (int(255 * a * kk),), anchor="mm")

        # ------- D · cárcel o millonario -------
        a = ventana(t, tk["segun"], tk["fundo"], .25)
        if a > 0:
            texto_centro(capa, "SU DIRECTOR:", CX + 30, 690, 52, GRIS_C, a, fnt=F_BOLD)
            kc = back_out((t - tk["carcel"]) / .3)
            if t >= tk["o1"]:
                texto_centro(capa, "«O ACABAS", CX + 30, 800, 78, BLANCO, a * clamp((t - tk["o1"]) / .2), fnt=F_BLACK)
            if t >= tk["carcel"]:
                tach = clamp((t - tk["millonario"]) / .25)
                texto_centro(capa, "EN LA CÁRCEL", CX + 30, 905, 76, ROJO, a * (1 - .5 * tach), escala=max(kc, .01))
                if tach > 0:
                    d.line([CX + 30 - 280, 905, CX + 30 - 280 + 560 * tach, 905], fill=BLANCO + (int(255 * a),), width=10)
            if t >= tk["millonario"]:
                km = back_out((t - tk["millonario"]) / .35)
                texto_centro(capa, "O MILLONARIO»", CX + 30, 1040, 78, ORO, a, escala=max(km, .01))
                texto_centro(glow, "O MILLONARIO»", CX + 30, 1040, 78, ORO, a, escala=max(km, .01))
                for x0, dl, vel, ph in monedas:
                    tt = t - tk["millonario"] - dl
                    if tt > 0:
                        y = 420 + tt * 900 * vel
                        if y < SUELO_Y - 10:
                            w = 26 * abs(math.cos(tt * 6 + ph)) + 4
                            d.ellipse([x0 - w, y - 26, x0 + w, y + 26], fill=ORO + (int(255 * a),))
            # barrotes sobre la figura
            if t >= tk["carcel"]:
                sube = ease_io((t - tk["millonario"]) / .45) if t >= tk["millonario"] else 0
                ab = ease_out((t - tk["carcel"]) / .25)
                y0 = 960 - (1 - ab) * 500 - sube * 900
                for i in range(6):
                    x = 690 + i * 44
                    rr(d, [x - 7, y0, x + 7, y0 + 330], 7, fill=(150, 150, 150, int(255 * a * (1 - sube))))
                rr(d, [672, y0, 932, y0 + 18], 8, fill=(150, 150, 150, int(255 * a * (1 - sube))))

        # ------- E · Virgin: discos, aviones, cohetes -------
        a = ventana(t, tk["fundo"], tk["las"], .25)
        if a > 0:
            k = back_out((t - tk["fundo"]) / .35)
            texto_centro(capa, "VIRGIN", CX + 20, 730, 150, BLANCO, a, escala=max(k, .01))
            for j, (clave, tipo) in enumerate((("discos", "disco"), ("aviones", "avion"), ("cohetes", "cohete"))):
                kk = back_out((t - tk[clave]) / .3)
                if t >= tk[clave]:
                    icono(d, tipo, CX - 170 + j * 190, 960 - (18 * ease_out((t - tk[clave]) / 2) if tipo == "cohete" else 0), .95 * max(kk, .01), a)

        # ------- F · las notas miden un examen -------
        a = ventana(t, tk["las"], tk["mira"], .25)
        if a > 0:
            texto_centro(capa, "LAS NOTAS MIDEN", CX + 20, 690, 56, GRIS_C, a, fnt=F_BOLD)
            k = back_out((t - tk["examen"]) / .3)
            if t >= tk["examen"]:
                texto_centro(capa, "1 EXAMEN", CX + 20, 790, 120, BLANCO, a, escala=max(k, .01))
            if t >= tk["no"]:
                kk = ease_out((t - tk["no"]) / .25)
                texto_centro(capa, "NO MIDEN", CX + 20, 940, 56, ROJO, a * kk, fnt=F_BOLD)
            if t >= tk["aprender"] - .35:
                k2 = back_out((t - tk["aprender"] + .35) / .35)
                texto_centro(capa, "LO QUE PUEDES", CX + 20, 1040, 84, ORO, a, escala=max(k2, .01))
                texto_centro(capa, "APRENDER", CX + 20, 1135, 110, ORO, a, escala=max(k2, .01))
                texto_centro(glow, "APRENDER", CX + 20, 1135, 110, ORO, a * .8, escala=max(k2, .01))

        # ------- G/H · 1,01^365 y 0,99^365 -------
        a = ventana(t, tk["mira"], tk["una"], .3)
        if a > 0:
            gx0, gx1, gy0, gy1 = 110, 600, 1180, 860
            d.line([gx0, gy1 - 30, gx0, gy0], fill=(90, 90, 90, int(255 * a)), width=4)
            d.line([gx0, gy0, gx1 + 20, gy0], fill=(90, 90, 90, int(255 * a)), width=4)
            d.text((gx1 + 20, gy0 + 34), "365 días", font=fuente(F_BOLD, 34), fill=(120, 120, 120, int(255 * a)), anchor="rm")

            def curva(base_, t_ini, t_fin, col, al):
                p = ease_io((t - t_ini) / (t_fin - t_ini))
                if p <= 0: return None
                pts = []
                for dd in np.linspace(0, 365 * p, 120):
                    v = base_ ** dd
                    yv = gy0 - (v / 37.8) * (gy0 - gy1) if base_ > 1 else gy0 - (gy0 - gy1) * .5 * v
                    pts.append((gx0 + (gx1 - gx0) * dd / 365, yv))
                d.line(pts, fill=col + (int(255 * al),), width=9, joint="curve")
                dg.line(pts, fill=col + (int(200 * al),), width=14)
                return base_ ** (365 * p), pts[-1]

            # sube
            if t >= tk["mejora"]:
                fuerte = clamp(1 - (t - tk["empeora"]) / .3) * .7 + .3 if t >= tk["empeora"] else 1
                texto_centro(capa, "1,01", CX + 20, 700, 110, ORO, a * fuerte, escala=max(back_out((t - tk["mejora"]) / .3), .01))
                if t >= tk["dia1"]:
                    d.text((CX + 140, 640), "365", font=fuente(F_BLACK, 58), fill=ORO + (int(255 * a * fuerte * clamp((t - tk["dia1"]) / .2)),), anchor="lm")
                r = curva(1.01, tk["en_un_ano"], tk["treinta"] + .9, ORO, a * fuerte)
                if r:
                    v, (px, py) = r
                    if t < tk["empeora"]:
                        texto_centro(capa, f"×{v:.1f}".replace(".", ","), min(px + 10, 520), py - 70, 84, ORO, a)
            # baja
            if t >= tk["empeora"]:
                ka = ventana(t, tk["empeora"], None, .25)
                d.rectangle([0, 600, 760, 760], fill=(0, 0, 0, 0))
                texto_centro(capa, "0,99", CX + 20, 790, 110, ROJO, a * ka, escala=max(back_out((t - tk["empeora"]) / .3), .01))
                d.text((CX + 140, 730), "365", font=fuente(F_BLACK, 58), fill=ROJO + (int(255 * a * clamp((t - tk["dia2"]) / .2)),), anchor="lm")
                r = curva(.99, tk["dia2"], tk["cero"] + .4, ROJO, a)
                if r:
                    v, (px, py) = r
                    texto_centro(capa, f"×{v:.2f}".replace(".", ","), min(px + 10, 540), py - 60, 70, ROJO, a)

        # ------- I · 365 horas -------
        a = ventana(t, tk["una"], tk["editar"], .25)
        if a > 0:
            k = back_out((t - tk["una"]) / .35)
            icono(d, "reloj", CX + 20, 760, 1.0 * max(k, .01), a)
            gira = (t - tk["una"]) * (1 + 20 * clamp((t - tk["365"]) / 1.0))
            for ln, rad, w in ((.55, 50, 8), (1, 62, 6)):
                an = gira * ln * 2
                d.line([CX + 20, 760, CX + 20 + math.sin(an) * rad, 760 - math.cos(an) * rad], fill=(245, 245, 245, int(255 * a)), width=w)
            texto_centro(capa, "1 HORA AL DÍA", CX + 30, 920, 70, BLANCO, a * clamp((t - tk["hora"]) / .2), fnt=F_BLACK)
            if t >= tk["365"] - .1:
                v = int(365 * ease_out((t - tk["365"] + .1) / .9))
                texto_centro(capa, f"{v} HORAS", CX + 10, 1050, 100, ORO, a)
                texto_centro(glow, f"{v} HORAS", CX + 10, 1050, 100, ORO, a * .8)
                texto_centro(capa, "AL AÑO", CX + 20, 1150, 60, GRIS_C, a * clamp((t - tk["ano"]) / .2), fnt=F_BOLD)

        # ------- J · habilidades -------
        hab = [("editar", "EDITAR", "VÍDEOS"), ("programar", "PROGRAMAR", ""), ("vender", "VENDER", ""), ("idioma", "UN", "IDIOMA")]
        for j, (clave, l1, l2) in enumerate(hab):
            t0 = tk[clave]; t1 = tk[hab[j + 1][0]] if j + 1 < len(hab) else tk["mala"]
            a = ventana(t, t0, t1, .1)
            if a > 0:
                k = back_out((t - t0) / .25)
                y = 870 if l2 else 920
                texto_centro(capa, l1, CX + 20, y, 120 if len(l1) < 9 else 104, BLANCO if j % 2 == 0 else ORO, a, escala=max(k, .01))
                if l2: texto_centro(capa, l2, CX + 20, y + 125, 120, BLANCO if j % 2 == 0 else ORO, a, escala=max(k, .01))

        # ------- K · una mala nota es un día -------
        a = ventana(t, tk["mala"], tk["que"], .25)
        if a > 0:
            k = back_out((t - tk["mala"]) / .3)
            texto_centro(capa, "1 MALA NOTA", CX + 20, 760, 92, ROJO, a * (1 - .45 * clamp((t - tk["lo"]) / .3)), escala=max(k, .01))
            if t >= tk["un_dia"]:
                texto_centro(capa, "= 1 DÍA", CX + 20, 860, 92, BLANCO, a * (1 - .45 * clamp((t - tk["lo"]) / .3)), escala=max(back_out((t - tk["un_dia"]) / .3), .01))
            if t >= tk["manana"]:
                k2 = back_out((t - tk["manana"]) / .35)
                texto_centro(capa, "MAÑANA", CX + 20, 1010, 130, ORO, a, escala=max(k2, .01))
                texto_centro(glow, "MAÑANA", CX + 20, 1010, 130, ORO, a, escala=max(k2, .01))
            if t >= tk["futuro"]:
                k3 = back_out((t - tk["futuro"]) / .35)
                texto_centro(capa, "= TU FUTURO", CX + 20, 1130, 92, BLANCO, a, escala=max(k3, .01))

        # ------- L · llamada a comentar -------
        if t >= tk["que"]:
            a = clamp((t - tk["que"]) / .3)
            k = back_out((t - tk["que"]) / .4)
            puls = 1 + .04 * math.sin((t - tk["que"]) * 6)
            texto_centro(capa, "¿QUÉ HABILIDAD", CX + 40, 790, 80, BLANCO, a, escala=max(k, .01))
            texto_centro(capa, "EMPIEZAS HOY?", CX + 40, 895, 82, ORO, a, escala=max(k * puls, .01))
            texto_centro(glow, "EMPIEZAS HOY?", CX + 40, 895, 82, ORO, a * .8, escala=max(k * puls, .01))
            if t >= tk["te"]:
                kb = back_out((t - tk["te"]) / .35)
                bx, by, s = CX + 40, 1050, max(kb, .01)
                rr(d, [bx - 150 * s, by - 55 * s, bx + 150 * s, by + 55 * s], int(40 * s), fill=(245, 245, 245, int(255 * a)))
                d.polygon([(bx - 70 * s, by + 50 * s), (bx - 110 * s, by + 95 * s), (bx - 30 * s, by + 50 * s)], fill=(245, 245, 245, int(255 * a)))
                for i in (-1, 0, 1):
                    d.ellipse([bx + i * 70 * s - 16 * s, by - 16 * s, bx + i * 70 * s + 16 * s, by + 16 * s], fill=(15, 15, 15, int(255 * a)))

        # ------- figura -------
        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
        triste = clamp(ventana(t, 0, tk["richard"], .3) + ventana(t, tk["carcel"], tk["millonario"], .15) + ventana(t, tk["empeora"], tk["una"], .3))
        pose["cabeceo"] = 16 * triste
        pose["izq"] *= 1 - .7 * triste; pose["der"] *= 1 - .7 * triste
        senala = clamp(ventana(t, tk["richard"], tk["carcel"], .25) + ventana(t, tk["fundo"], tk["empeora"], .25)
                       + ventana(t, tk["una"], tk["manana"], .25) + ventana(t, tk["que"], None, .25))
        senala *= 1 - triste
        pose["izq"] = pose["izq"] + (115 - pose["izq"]) * ease_io(senala)
        for clave in ("millonario", "treinta", "manana"):
            u = t - tk[clave]
            if 0 <= u < 1.0:
                pose["salto"] = 80 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
                pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))
        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, pose, t)

        # ------- subtítulos (no en el gancho) -------
        if not gancho:
            ws = frase_en(t)
            if ws: subtitulo(capa, ws, t)

        g = glow.filter(ImageFilter.GaussianBlur(26))
        im.alpha_composite(g); im.alpha_composite(g)
        im.alpha_composite(fig); im.alpha_composite(capa)
        if gancho:                              # golpe de cámara en el gancho
            z = 1 + .04 * math.exp(-((t - tg0) % .4) * 8) if t >= tg0 else 1
            if z > 1.001:
                w2, h2 = int(W * z), int(H * z)
                im = im.resize((w2, h2), Image.BICUBIC).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        if t > dur - .3:
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((dur - t) / .3))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ------- audio -------
    sr = 48000
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    N = int(dur * sr) + sr
    mix = np.zeros(N, np.float32)
    v = leer(voz); mix[:len(v)] += v
    for nombre, cuando, gan in E.get("sfx", []):
        tt = tk[cuando] if isinstance(cuando, str) else (tk[cuando[0]] + cuando[1] if isinstance(cuando, list) else cuando)
        x = leer(SFX / f"{nombre}.mp3") * gan
        i0 = max(int(tt * sr), 0); x = x[:N - i0]; mix[i0:i0 + len(x)] += x
    tt = np.arange(N) / sr
    # colchón: acordes (Lam → Fa → Do → Sol) y pulso de bombo que entra con «Mira»
    acordes = [(110, 130.81, 164.81), (87.31, 110, 130.81), (130.81, 164.81, 196), (98, 123.47, 146.83)]
    pad = np.zeros(N, np.float32)
    seg = 2.4
    for j, ac in enumerate(acordes * int(dur / seg / 4 + 2)):
        i0, i1 = int(j * seg * sr), int((j + 1) * seg * sr)
        if i0 >= N: break
        i1 = min(i1, N); tl = tt[i0:i1] - j * seg
        env = np.clip(tl / .4, 0, 1) * np.clip((seg - tl) / .4, 0, 1)
        for f in ac:
            pad[i0:i1] += env * (np.sin(2 * np.pi * f * tt[i0:i1]) + .3 * np.sin(2 * np.pi * 2 * f * tt[i0:i1])) / 3
    sube = np.clip((tt - tk["mira"]) / 15, 0, 1)
    pad *= 10 ** (-29 / 20) * (1 + .6 * sube)
    bpm = 100; paso = 60 / bpm; bombo = np.zeros(N, np.float32)
    kt = np.arange(int(.35 * sr)) / sr
    golpe = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
    b = tk["mira"]
    while b < dur - .4:
        i0 = int(b * sr); g = golpe[:N - i0]; bombo[i0:i0 + len(g)] += g; b += paso
    mix += pad + bombo * 10 ** (-24 / 20)
    mix *= np.clip((dur - tt) / .5, 0, 1).astype(np.float32)
    mix = mix[:int(dur * sr)]; mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    out = P / "video.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
        if n % 150 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait(); print(out)


if __name__ == "__main__":
    main()
