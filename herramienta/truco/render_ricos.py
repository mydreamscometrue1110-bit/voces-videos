#!/usr/bin/env python3
"""Short «Al que le da igual lo que piensen, probablemente será el más rico» (estilo del canal, versión mejorada).

  python herramienta/truco/render_ricos.py proyectos/le-da-igual [--prueba 1,5,9]

Voz: voz.wav + palabras.json (de nucleo/voz.py, voz Liam). Si no existen, usa voz-preview.wav + palabras-preview.json (solo para maquetar).
Anclas «linea:palabra» (p. ej. "3:ocho"), «linea:^» (inicio de la línea) y «linea:$» (fin de la línea).
"""
import json, math, re, subprocess, sys, unicodedata, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro, subtitulo)

ROJO = (235, 40, 45)
GRIS = (165, 165, 165)
CX = 340


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    final = (P / "voz.wav").exists() and (P / "palabras.json").exists()
    voz = P / ("voz.wav" if final else "voz-preview.wav")
    PAL = json.loads((P / ("palabras.json" if final else "palabras-preview.json")).read_text(encoding="utf-8"))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + 1.6

    def A(ancla, extra=0.):
        n, p = ancla.split(":"); n = int(n)
        ws = [w for w in PAL if w["linea"] == n]
        if p == "^": return ws[0]["s"] + extra
        if p == "$": return ws[-1]["e"] + extra
        for w in ws:
            if norm(w["w"]).startswith(norm(p)): return w["s"] + extra
        raise SystemExit(f"ancla no encontrada: {ancla}")

    # frases del subtítulo: se cortan en . ? : … y en comas si la frase es larga
    frases, cur = [], []
    for w in PAL:
        if cur and w["linea"] != cur[-1]["linea"]: frases.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!:…]$", w["w"]) or (w["w"].endswith(",") and len(cur) >= 4): frases.append(cur); cur = []
    if cur: frases.append(cur)
    sub = [[(w["w"], w["s"], w["e"], any(c.isdigit() for c in w["w"])) for w in f] for f in frases]

    def frase_en(t):
        for k, ws in enumerate(sub):
            fin = sub[k + 1][0][1] - .05 if k + 1 < len(sub) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    L = {n: (A(f"{n}:^"), A(f"{n}:$")) for n in range(1, 10)}
    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y); fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    rng = np.random.default_rng(21)
    parp = rng.normal(0, 1, int(dur * FPS) + 10)
    polvo = [(rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(1, 3.2), rng.uniform(0, 6.3), rng.choice([330, 790])) for _ in range(70)]
    grano = [np.clip(rng.normal(0, 5, (H // 2, W // 2)), -15, 15).astype(np.int16) for _ in range(6)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vigneta = np.clip(1 - .45 * (((xx - W / 2) / (W * .7)) ** 2 + ((yy - 950) / (H * .62)) ** 2), .35, 1)[..., None]
    monedas = [(rng.uniform(690, 1010), rng.uniform(0, .6), rng.uniform(.8, 1.3), rng.uniform(0, 6)) for _ in range(20)]

    def coche(d, x, y, s, viejo, a):
        col = (120, 120, 120, int(255 * a)) if viejo else (235, 40, 45, int(255 * a))
        if viejo:
            d.rounded_rectangle([x - 150 * s, y - 60 * s, x + 150 * s, y], int(14 * s), fill=col)
            d.rounded_rectangle([x - 85 * s, y - 115 * s, x + 75 * s, y - 50 * s], int(12 * s), fill=col)
            d.rectangle([x - 70 * s, y - 102 * s, x - 10 * s, y - 62 * s], fill=(25, 25, 25, int(255 * a)))
            d.rectangle([x + 2 * s, y - 102 * s, x + 60 * s, y - 62 * s], fill=(25, 25, 25, int(255 * a)))
        else:
            d.polygon([(x - 170 * s, y), (x - 170 * s, y - 40 * s), (x - 60 * s, y - 55 * s), (x - 10 * s, y - 95 * s),
                       (x + 80 * s, y - 95 * s), (x + 150 * s, y - 50 * s), (x + 175 * s, y - 40 * s), (x + 175 * s, y)], fill=col)
            d.polygon([(x - 30 * s, y - 60 * s), (x + 5 * s, y - 85 * s), (x + 70 * s, y - 85 * s), (x + 110 * s, y - 55 * s)], fill=(25, 25, 25, int(255 * a)))
        for wx in (-95, 95):
            d.ellipse([x + wx * s - 34 * s, y - 30 * s, x + wx * s + 34 * s, y + 38 * s], fill=(20, 20, 20, int(255 * a)))
            d.ellipse([x + wx * s - 15 * s, y - 11 * s, x + wx * s + 15 * s, y + 19 * s], fill=(200, 200, 200, int(255 * a)))

    def casa(d, x, y, s, a):
        c = (235, 235, 235, int(255 * a))
        d.polygon([(x - 170 * s, y - 150 * s), (x, y - 270 * s), (x + 170 * s, y - 150 * s)], fill=c)
        d.rectangle([x - 140 * s, y - 150 * s, x + 140 * s, y], fill=c)
        d.rectangle([x - 30 * s, y - 95 * s, x + 30 * s, y], fill=(30, 30, 30, int(255 * a)))
        for wx in (-90, 90):
            d.rectangle([x + wx * s - 30 * s, y - 120 * s, x + wx * s + 30 * s, y - 70 * s], fill=(255, 201, 77, int(255 * a)))

    def icono(d, tipo, x, y, s, a, tachado=0.):
        c = (240, 240, 240, int(255 * a))
        if tipo == "movil":
            d.rounded_rectangle([x - 45 * s, y - 85 * s, x + 45 * s, y + 85 * s], int(16 * s), fill=c)
            d.rounded_rectangle([x - 36 * s, y - 70 * s, x + 36 * s, y + 66 * s], int(8 * s), fill=(40, 40, 60, int(255 * a)))
        elif tipo == "ropa":
            d.polygon([(x - 50 * s, y - 80 * s), (x - 95 * s, y - 50 * s), (x - 75 * s, y - 15 * s), (x - 55 * s, y - 25 * s), (x - 55 * s, y + 85 * s),
                       (x + 55 * s, y + 85 * s), (x + 55 * s, y - 25 * s), (x + 75 * s, y - 15 * s), (x + 95 * s, y - 50 * s), (x + 50 * s, y - 80 * s),
                       (x + 20 * s, y - 80 * s), (x, y - 60 * s), (x - 20 * s, y - 80 * s)], fill=c)
            d.text((x, y + 15 * s), "$$$", font=fuente(F_BLACK, 34 * s), fill=(255, 201, 77, int(255 * a)), anchor="mm")
        elif tipo == "coche":
            coche(d, x, y + 40 * s, .55 * s, False, a)
        if tachado > 0:
            d.line([x - 100 * s, y - 100 * s, x - 100 * s + 200 * s * tachado, y - 100 * s + 200 * s * tachado], fill=ROJO + (int(255 * a),), width=int(14 * s))

    def mini(d, x, s, a, bocadillo=None, ka=0.):
        col = (95, 95, 95, int(255 * a)); y = SUELO_Y - 4
        d.rounded_rectangle([x - 16 * s, y - 60 * s, x + 16 * s, y], 8 * s, fill=col)
        d.rounded_rectangle([x - 24 * s, y - 130 * s, x + 24 * s, y - 50 * s], 20 * s, fill=col)
        d.ellipse([x - 20 * s, y - 175 * s, x + 20 * s, y - 135 * s], fill=col)
        if bocadillo and ka > 0:
            k = back_out(ka); bx, by = x, y - 240 * s
            d.ellipse([bx - 42 * k, by - 36 * k, bx + 42 * k, by + 36 * k], fill=(230, 230, 230, int(255 * a)))
            d.polygon([(bx - 8 * k, by + 30 * k), (bx + 4 * k, by + 55 * k), (bx + 14 * k, by + 28 * k)], fill=(230, 230, 230, int(255 * a)))
            d.text((bx, by), bocadillo, font=fuente(F_BLACK, max(1, 44 * k)), fill=(30, 30, 30, int(255 * a)), anchor="mm")

    def fotograma(t, n):
        t1 = L[1][0]
        gancho = t < L[2][0]
        luz = base + fL * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        oro = ventana(t, A("3:ocho"), L[4][0], .3) + ventana(t, A("8:dinero"), L[9][0], .4)
        rgb = np.clip(luz[..., None] * 255 * vigneta, 0, 255)
        rgb = np.repeat(rgb, 3, 2) if rgb.shape[2] == 1 else rgb
        if oro > 0: rgb = rgb * (np.array([1, .86, .55]) * clamp(oro) + (1 - clamp(oro)))
        flash = A("1:igual") <= t < A("1:igual") + .8 and int((t - A("1:igual")) / .2) % 2 == 0
        if flash: rgb = rgb * .3 + np.array([150, 8, 14]) * .7
        g = np.repeat(np.repeat(grano[n % 6], 2, 0), 2, 1)[..., None]
        im = Image.fromarray(np.clip(rgb + g, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)

        def T(txt, x, y, size, col, a=1., k=None, fnt=F_BLACK, brillo=0.):
            esc = max(k, .01) if k is not None else 1.
            texto_centro(capa, txt, x, y, size, col, a, fnt=fnt, escala=esc)
            if brillo: texto_centro(glow, txt, x, y, size, col, a * brillo, fnt=fnt, escala=esc)

        # polvo en los focos
        dp = ImageDraw.Draw(glow)
        for px, py, sz, ph, fx in polvo:
            y = (py * (SUELO_Y - 60) + t * 14 * sz) % (SUELO_Y - 60)
            half = 30 + (190 if fx == 330 else 150) * y / SUELO_Y
            x = fx + (px - .5) * 2 * half + 10 * math.sin(t * .6 + ph)
            al = int(110 * (.5 + .5 * math.sin(t * 1.3 + ph)))
            dp.ellipse([x - sz, y - sz, x + sz, y + sz], fill=(255, 255, 255, al))

        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}

        # ---------- 1 · GANCHO ----------
        if t < L[2][0] + .2:
            a = clamp((L[2][0] + .2 - t) / .25)
            T("AL QUE LE DA", CX, 560, 88, BLANCO, a, back_out((t - .1) / .3))
            if t >= A("1:igual") - .1:
                T("IGUAL", CX, 700, 170, BLANCO if flash else ROJO, a, back_out((t - A("1:igual") + .1) / .3), brillo=.8)
            if t >= A("1:piensen"):
                T("lo que piensen", CX, 820, 62, GRIS, a * clamp((t - A("1:piensen")) / .2), fnt=F_BOLD)
            if t >= A("1:rica"):
                T("SERÁ EL", CX, 930, 84, BLANCO, a, back_out((t - A("1:rica")) / .3))
                T("MÁS RICO", CX, 1050, 140, ORO, a, back_out((t - A("1:rica") - .1) / .3), brillo=1.)
            # los demás opinan; él pasa (encoge los hombros)
            for i, (x, b) in enumerate(((180, "?!"), (330, "¡JA!"), (480, "..."))):
                ka = clamp((t - .3 - i * .25) / .3)
                if t < A("1:rica"): mini(d, x, .8, a * .9 * clamp((A("1:rica") - t) / .2), b, ka)
            pose["izq"] = pose["der"] = 55 + 10 * math.sin(t * 5)

        # ---------- 2 · Ronald Read ----------
        a = ventana(t, L[2][0], L[3][0], .25)
        if a > 0:
            T("RONALD READ", CX, 640, 84, BLANCO, a, back_out((t - L[2][0]) / .35))
            kk = ease_out((t - A("2:conserje")) / .25)
            if kk > 0:
                f = fuente(F_BOLD, 50); w = d.textlength("CONSERJE", font=f)
                d.rounded_rectangle([CX - w / 2 - 24, 720, CX + w / 2 + 24, 790], 14, outline=GRIS + (int(255 * a * kk),), width=4)
                d.text((CX, 755), "CONSERJE", font=f, fill=GRIS + (int(255 * a * kk),), anchor="mm")
            if t >= A("2:coche") - .2:
                u = ease_out((t - A("2:coche") + .2) / .8)
                coche(d, -200 + (CX + 200) * u, 1150, 1.1, True, a)
                T("DE SEGUNDA MANO", CX, 940, 58, GRIS, a * clamp((t - A("2:segunda")) / .2), fnt=F_BOLD)

        # ---------- 3 · 8 millones ----------
        a = ventana(t, L[3][0], L[4][0], .25)
        if a > 0:
            T("AL MORIR · 2014", CX, 640, 56, GRIS, a, fnt=F_BOLD)
            if t >= A("3:ocho") - .3:
                v = 8_000_000 * ease_out((t - A("3:ocho") + .3) / 1.0)
                T(f"{int(v):,} $".replace(",", "."), CX, 770, 100, ORO, a, back_out((t - A("3:ocho") + .3) / .3), brillo=1.)
                for x0, dl, vel, ph in monedas:
                    tt = t - A("3:ocho") - dl
                    if 0 < tt:
                        y = 330 + tt * 900 * vel
                        if y < SUELO_Y - 10:
                            w = 22 * abs(math.cos(tt * 6 + ph)) + 4
                            d.ellipse([x0 - w, y - 22, x0 + w, y + 22], fill=ORO + (int(255 * a),))
            if t >= A("3:nadie"):
                T("NADIE LO SABÍA", CX, 930, 74, BLANCO, a, back_out((t - A("3:nadie")) / .3))
                T("shhh", CX, 1020, 54, GRIS, a * clamp((t - A("3:nadie") - .3) / .2), fnt=F_BOLD)
                pose["der"] = 165; pose["cabeceo"] = 4

        # ---------- 4 · Buffett ----------
        a = ventana(t, L[4][0], L[5][0], .25)
        if a > 0:
            T("WARREN BUFFETT", CX, 600, 70, BLANCO, a, back_out((t - L[4][0]) / .35))
            if t >= A("4:ricos"):
                T("uno de los más ricos del mundo", CX, 680, 46, GRIS, a * clamp((t - A("4:ricos")) / .2), fnt=F_BOLD)
            if t >= A("4:casa") - .2:
                k = back_out((t - A("4:casa") + .2) / .4)
                casa(d, CX, 1180, max(k, .01) * 1.05, a)
            if t >= A("4:mil"):
                k = back_out((t - A("4:mil")) / .35)
                d.rounded_rectangle([CX - 120, 718, CX + 120, 806], 16, fill=(20, 20, 20, int(230 * a)), outline=ORO + (int(255 * a),), width=4)
                T("1958", CX, 762, 72, ORO, a, k, brillo=.7)
                T("31.500 $", CX, 852, 48, GRIS, a * clamp((t - A("4:mil") - .4) / .25), fnt=F_BOLD)

        # ---------- 5 · no gastaban para impresionar ----------
        a = ventana(t, L[5][0], L[6][0], .2)
        if a > 0:
            T("NO GASTABAN", CX, 720, 90, BLANCO, a, back_out((t - L[5][0]) / .3))
            T("PARA IMPRESIONAR", CX, 840, 72, ORO, a, back_out((t - A("5:impresionar")) / .3), brillo=.7)
            T("A NADIE", CX, 940, 104, BLANCO, a, back_out((t - A("5:nadie")) / .3))

        # ---------- 6 · parecer rico ----------
        a = ventana(t, L[6][0], L[7][0], .25)
        if a > 0:
            tach = ease_out((t - A("6:no")) / .35)
            for i, (clave, tipo) in enumerate((("6:movil", "movil"), ("6:ropa", "ropa"), ("6:coche", "coche"))):
                if t >= A(clave) - .1:
                    k = back_out((t - A(clave) + .1) / .3)
                    icono(d, tipo, CX - 200 + i * 200, 780, max(k, .01), a, tach)
            if t >= A("6:no"):
                T("NO ES SER RICO", CX, 1000, 80, BLANCO, a, back_out((t - A("6:no")) / .3))
            if t >= A("6:parecerlo"):
                T("ES PARECERLO", CX, 1110, 80, ROJO, a, back_out((t - A("6:parecerlo")) / .3), brillo=.7)
                pose["cabeceo"] = 12

        # ---------- 7 · la cita ----------
        a = ventana(t, L[7][0], L[8][0], .3)
        if a > 0:
            k = ease_out((t - L[7][0]) / .4)
            d.rounded_rectangle([50, 560 + (1 - k) * 40, 640, 1150 + (1 - k) * 40], 30, fill=(18, 18, 18, int(225 * a)), outline=(70, 70, 70, int(255 * a)), width=3)
            d.text((90, 600), "«", font=fuente(F_BLACK, 150), fill=ORO + (int(255 * a),), anchor="lt")
            lineas = [("Gastar dinero", "7:gastar"), ("para enseñar que", "7:para"), ("tienes dinero", "7:tienes"), ("es la forma más", "7:es"),
                      ("rápida de tener", "7:rapida"), ("MENOS DINERO.", "7:menos")]
            for j, (txt, an) in enumerate(lineas):
                if t >= A(an) - .05:
                    kk = ease_out((t - A(an) + .05) / .2)
                    col = ROJO if j == 5 else BLANCO
                    d.text((95, 770 + j * 62 + (1 - kk) * 12), txt, font=fuente(F_BLACK if j == 5 else F_BOLD, 52), fill=col + (int(255 * a * kk),), anchor="lm")
            d.text((95, 1110), "— Morgan Housel", font=fuente(F_BOLD, 38), fill=GRIS + (int(255 * a),), anchor="lm")
            pose["der"] = 150 * ventana(t, L[7][0], L[7][0] + 1.6, .25)

        # ---------- 8 · que te dé igual ----------
        a = ventana(t, L[8][0], L[9][0], .3)
        if a > 0:
            T("QUE TE DÉ IGUAL", CX, 640, 84, BLANCO, a, back_out((t - L[8][0]) / .3))
            T("lo que piensen", CX, 730, 58, GRIS, a * clamp((t - A("8:piensen")) / .2), fnt=F_BOLD)
            if t >= A("8:deja"):
                T("TU DINERO", CX, 860, 96, ORO, a, back_out((t - A("8:deja")) / .3), brillo=.8)
                T("CRECE EN SILENCIO", CX, 960, 70, ORO, a, back_out((t - A("8:silencio")) / .3), brillo=.6)
                # pila de monedas que sube sin ruido
                h = int(14 * ease_out((t - A("8:deja")) / 2.2))
                for i in range(h):
                    y = SUELO_Y - 20 - i * 16
                    d.ellipse([930, y - 12, 1030, y + 12], fill=(200, 150, 40, int(255 * a)))
                    d.ellipse([930, y - 16, 1030, y + 8], fill=ORO + (int(255 * a),))
            u = t - A("8:deja")
            if 0 <= u < 1.0:
                pose["salto"] = 70 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
                pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))

        # ---------- 9 · llamada a comentar ----------
        if t >= L[9][0]:
            a = clamp((t - L[9][0]) / .3)
            T("¿QUÉ PREFIERES?", W / 2 - 60, 560, 80, BLANCO, a, back_out((t - L[9][0]) / .3))
            if t >= A("9:parecer"):
                k = back_out((t - A("9:parecer")) / .3)
                d.rounded_rectangle([60, 650, 470, 800], 26, outline=ROJO + (int(255 * a),), width=6)
                T("PARECER", 265, 705, 60, ROJO, a, k); T("RICO", 265, 763, 48, ROJO, a, k, fnt=F_BOLD)
            if t >= A("9:serlo"):
                k = back_out((t - A("9:serlo")) / .3) * (1 + .04 * math.sin((t - A("9:serlo")) * 6))
                d.rounded_rectangle([510, 650, 920, 800], 26, outline=ORO + (int(255 * a),), width=6)
                T("SERLO", 715, 725, 92, ORO, a, k, brillo=.9)
            if t >= A("9:te"):
                kb = back_out((t - A("9:te")) / .35); bx, by, s = 330, 940, max(kb, .01)
                d.rounded_rectangle([bx - 150 * s, by - 55 * s, bx + 150 * s, by + 55 * s], int(40 * s), fill=(245, 245, 245, int(255 * a)))
                d.polygon([(bx - 70 * s, by + 50 * s), (bx - 110 * s, by + 95 * s), (bx - 30 * s, by + 50 * s)], fill=(245, 245, 245, int(255 * a)))
                for i in (-1, 0, 1):
                    d.ellipse([bx + i * 70 * s - 16 * s, by - 16 * s, bx + i * 70 * s + 16 * s, by + 16 * s], fill=(15, 15, 15, int(255 * a)))
            pose["izq"] = 115

        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, pose, t)
        if not gancho:
            ws = frase_en(t)
            if ws: subtitulo(capa, ws, t, y=330, size=66)
        gl = glow.filter(ImageFilter.GaussianBlur(22))
        im.alpha_composite(gl); im.alpha_composite(gl); im.alpha_composite(fig); im.alpha_composite(capa)
        # cámara: empuje lento en cada línea + golpe en el gancho
        lin = max([n for n in L if L[n][0] <= t] or [1])
        z = 1 + .018 * clamp((t - L[lin][0]) / max(L[lin][1] - L[lin][0] + .6, .5))
        if flash: z += .03
        if z > 1.001:
            w2, h2 = int(W * z), int(H * z)
            im = im.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        if t < .12: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp(t / .12))
        if t > dur - .3: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((dur - t) / .3))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(parents=True, exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ---------- audio ----------
    sr = 48000; N = int(dur * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = max(int(t0 * sr), 0); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    v = leer(voz); poner(v / max(np.abs(v).max(), 1e-6) * (1.0 if final else 0.0), 0)   # la voz de prueba no se oye
    tt = np.arange(N) / sr
    acordes = [(110, 130.81, 164.81), (87.31, 110, 130.81), (130.81, 164.81, 196), (98, 123.47, 146.83)]
    pad = np.zeros(N, np.float32); seg = 2.4
    for j in range(int(dur / seg) + 2):
        ac = acordes[j % 4]; i0 = int(j * seg * sr); i1 = min(int((j + 1) * seg * sr), N)
        if i0 >= N: break
        tl = tt[i0:i1] - j * seg; env = np.clip(tl / .4, 0, 1) * np.clip((seg - tl) / .4, 0, 1)
        for f in ac: pad[i0:i1] += env * (np.sin(2 * np.pi * f * tt[i0:i1]) + .3 * np.sin(2 * np.pi * 2 * f * tt[i0:i1])) / 3
    poner(pad * 10 ** (-27 / 20), 0)
    kt = np.arange(int(.35 * sr)) / sr
    bombo = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
    b = L[2][0]
    while b < dur - .4:
        if not (L[3][0] + 1.5 <= b < L[4][0]): poner(bombo * .09, b)
        b += .6
    S = lambda n: leer(SFX / f"{n}.mp3")
    for nombre, cuando, gan in [("impact_hit_1", "1:igual", .35), ("sub_drop_1", "1:igual", .25), ("impact_hit_2", "1:rica", .3),
                               ("whoosh_fast_1", "2:^", .25), ("ui_pop_1", "2:conserje", .25), ("whoosh_deep_1", "2:coche", .3),
                               ("tick_roll_1", "3:ocho", .25), ("impact_hit_1", "3:ocho", .3), ("swish_soft_1", "3:nadie", .25),
                               ("whoosh_fast_2", "4:^", .25), ("ui_pop_2", "4:casa", .25), ("ui_pop_1", "4:mil", .25),
                               ("whoosh_deep_2", "5:^", .25), ("ui_pop_1", "6:movil", .22), ("ui_pop_2", "6:ropa", .22), ("ui_pop_1", "6:coche", .22),
                               ("sub_drop_2", "6:parecerlo", .3), ("paper_turn_1", "7:^", .3), ("impact_hit_2", "7:menos", .3),
                               ("riser_1", "8:deja", .12), ("whoosh_deep_1", "9:^", .25), ("ui_pop_2", "9:te", .25)]:
        poner(S(nombre), A(cuando), gan)
    mix = mix[:int(dur * sr)] * np.clip((dur - tt[:int(dur * sr)]) / .5, 0, 1)
    mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    out = P / ("video.mp4" if final else "video-preview.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
        if n % 150 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait(); print(out)


if __name__ == "__main__":
    main()
