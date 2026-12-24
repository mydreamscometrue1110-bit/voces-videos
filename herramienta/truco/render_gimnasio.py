#!/usr/bin/env python3
"""Short motivacional «¿Otra vez lo dejas para el lunes?» (estilo del canal: negro, focos, maniquí).

  python herramienta/truco/render_gimnasio.py proyectos/gimnasio [--prueba 1,5,9]

Necesita voz.wav + palabras.json (Liam). Anclas «linea:palabra», «linea:palabra#2», «linea:^», «linea:$».
"""
import json, math, re, subprocess, sys, unicodedata, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro, subtitulo)

ROJO = (235, 40, 45)
GRIS = (160, 160, 160)
PIEL = (236, 236, 236)
XL, XR = 330, 790


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    voz = P / "voz.wav"
    PAL = json.loads((P / "palabras.json").read_text(encoding="utf-8"))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + 1.4

    def A(ancla, extra=0.):
        n, p = ancla.split(":"); n = int(n)
        ws = [w for w in PAL if w["linea"] == n]
        if p == "^": return ws[0]["s"] + extra
        if p == "$": return ws[-1]["e"] + extra
        p, _, k = p.partition("#"); k = int(k or 1)
        for w in ws:
            if norm(w["w"]).startswith(norm(p)):
                k -= 1
                if k == 0: return w["s"] + extra
        raise SystemExit(f"ancla no encontrada: {ancla}")

    frases, cur = [], []
    for w in PAL:
        if cur and w["linea"] != cur[-1]["linea"]: frases.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!…»]$", w["w"]) or (w["w"].endswith(",") and len(cur) >= 5): frases.append(cur); cur = []
    if cur: frases.append(cur)
    ACENTO = {"lunes", "nada", "hoy", "rendirte", "rendirse", "nadie", "sudando", "levantate"}
    sub = [[(w["w"], w["s"], w["e"], norm(w["w"]) in ACENTO) for w in f] for f in frases]

    def frase_en(t):
        for k, ws in enumerate(sub):
            fin = sub[k + 1][0][1] - .05 if k + 1 < len(sub) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    L = {n: (A(f"{n}:^"), A(f"{n}:$")) for n in range(1, 10)}
    base = fondo_base()
    fL = capa_foco(XL, 70, 470, -40, SUELO_Y); fR = capa_foco(XR, 60, 420, -40, SUELO_Y)
    rng = np.random.default_rng(7)
    parp = rng.normal(0, 1, int(dur * FPS) + 10)
    gotas = [(rng.uniform(-40, 40), rng.uniform(0, 1), rng.uniform(.7, 1.2)) for _ in range(8)]

    t_lev, t_coge, t_vete, t_hoy = A("8:levantate"), A("8:coge"), A("8:vete"), A("8:hoy")
    t_ellos = A("4:otros")

    def flash_en(t):
        for t0 in (0.0, A("5:rendirse")):
            if t0 <= t < t0 + .75 and int((t - t0) / .15) % 2 == 0: return True
        return False

    # ---------- dibujos ----------
    def sofa(d, x, a):
        c = (58, 58, 62, int(255 * a)); c2 = (44, 44, 48, int(255 * a))
        d.rounded_rectangle([x - 190, SUELO_Y - 250, x + 190, SUELO_Y - 110], 40, fill=c2)       # respaldo
        d.rounded_rectangle([x - 200, SUELO_Y - 135, x + 200, SUELO_Y - 40], 30, fill=c)         # asiento
        for sx in (-205, 205): d.rounded_rectangle([x + sx - 34, SUELO_Y - 175, x + sx + 34, SUELO_Y - 40], 26, fill=c2)
        for sx in (-170, 170): d.rectangle([x + sx - 10, SUELO_Y - 40, x + sx + 10, SUELO_Y - 4], fill=c2)

    def sentado(d, dg, x, a, t, brillo_movil=1.):
        col = PIEL + (int(255 * a),); s = 1.0
        y = SUELO_Y - 135                                       # altura del asiento
        d.rounded_rectangle([x - 70, y - 150, x - 12, y - 10], 26, fill=col)                     # torso recostado
        d.ellipse([x - 70, y - 215, x - 14, y - 159], fill=col)                                  # cabeza (mirando abajo)
        d.rounded_rectangle([x - 60, y - 40, x + 80, y - 4], 16, fill=col)                       # muslos
        d.rounded_rectangle([x + 58, y - 30, x + 92, y + 120], 15, fill=col)                     # piernas
        d.line([x - 30, y - 125, x + 30, y - 85], fill=col, width=18)                            # brazo al móvil
        d.ellipse([x + 20, y - 95, x + 40, y - 75], fill=col)
        mx, my = x + 40, y - 110
        d.rounded_rectangle([mx - 14, my - 26, mx + 14, my + 26], 6, fill=(30, 30, 40, int(255 * a)))
        fl = .75 + .25 * math.sin(t * 9) * math.sin(t * 3.1)
        d.rounded_rectangle([mx - 10, my - 21, mx + 10, my + 21], 4, fill=(120, 170, 255, int(255 * a * fl)))
        dg.ellipse([mx - 90, my - 120, mx + 50, my + 40], fill=(90, 140, 255, int(140 * a * brillo_movil * fl)))

    def levantador(d, x, a, t, rep_t):
        """Maniquí con barra: press por encima de la cabeza."""
        u = .5 - .5 * math.cos(2 * math.pi * rep_t / 1.1)      # 0 abajo, 1 arriba
        ang = 120 + 58 * u
        pose = {"izq": ang, "der": ang}
        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0)); df = ImageDraw.Draw(fig)
        figura(df, x, SUELO_Y - 4, .95, pose, t)
        s = .95; hy = SUELO_Y - 4 - 150 * s; a_r = math.radians(ang); Lb = 82 * s
        ey = hy + math.cos(a_r) * Lb
        xl, xr = x - 30 * s - math.sin(a_r) * Lb, x + 30 * s + math.sin(a_r) * Lb
        bar = (200, 200, 205, int(255 * a))
        df.line([xl - 120, ey, xr + 120, ey], fill=bar, width=10)
        for px in (xl - 95, xr + 95):
            df.rounded_rectangle([px - 14, ey - 55, px + 14, ey + 55], 6, fill=(90, 90, 95, int(255 * a)))
            df.rounded_rectangle([px - 6 + (-26 if px < x else 26), ey - 40, px + 6 + (-26 if px < x else 26), ey + 40], 4, fill=(110, 110, 115, int(255 * a)))
        if a < 1:
            r, g, b, al = fig.split(); fig = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))
        return fig

    def calendario(d, cx, cy, s, a, txt="LUNES", tachado=0.):
        if a <= .01 or s <= .01: return
        al = int(255 * a)
        d.rounded_rectangle([cx - 170 * s, cy - 190 * s, cx + 170 * s, cy + 190 * s], int(26 * s), fill=(245, 245, 245, al))
        d.rounded_rectangle([cx - 170 * s, cy - 190 * s, cx + 170 * s, cy - 80 * s], int(26 * s), fill=ROJO + (al,))
        d.rectangle([cx - 170 * s, cy - 110 * s, cx + 170 * s, cy - 80 * s], fill=ROJO + (al,))
        for rx in (-90, 90): d.rounded_rectangle([cx + rx * s - 12 * s, cy - 215 * s, cx + rx * s + 12 * s, cy - 165 * s], int(8 * s), fill=(60, 60, 60, al))
        d.text((cx, cy - 135 * s), txt, font=fuente(F_BLACK, 62 * s), fill=(255, 255, 255, al), anchor="mm")
        d.text((cx, cy + 50 * s), "1", font=fuente(F_BLACK, 170 * s), fill=(30, 30, 30, al), anchor="mm")
        if tachado > 0:
            k = clamp(tachado)
            d.line([cx - 150 * s, cy - 170 * s, cx - 150 * s + 300 * s * k, cy - 170 * s + 340 * s * k], fill=ROJO + (al,), width=int(22 * s))
            k2 = clamp(tachado * 2 - 1)
            if k2 > 0: d.line([cx + 150 * s, cy - 170 * s, cx + 150 * s - 300 * s * k2, cy - 170 * s + 340 * s * k2], fill=ROJO + (al,), width=int(22 * s))

    def marcador(d, cx, cy, s, a):
        al = int(255 * a)
        d.polygon([(cx - 80 * s, cy - 110 * s), (cx + 80 * s, cy - 110 * s), (cx + 80 * s, cy + 110 * s), (cx, cy + 55 * s), (cx - 80 * s, cy + 110 * s)],
                  fill=ORO + (al,))

    # ---------- fotograma ----------
    def fotograma(t, n):
        fl = flash_en(t)
        on_r = ventana(t, t_ellos - .1, A("7:^"), .25) + ventana(t, t_vete, None, .3)
        on_l = 1 - .5 * ventana(t, t_ellos, L[5][0], .3)
        luz = base + fL * on_l * (1 + .02 * parp[n]) + fR * (.35 + .9 * clamp(on_r)) * (1 + .015 * parp[n - 1])
        rgb = np.repeat(np.clip(luz * 255, 0, 255)[..., None], 3, 2)
        if fl: rgb = rgb * .25 + np.array([160, 10, 16]) * .75
        if A("6:nada") <= t < A("6:nada") + .25 or t_hoy <= t < t_hoy + .25:
            rgb = rgb + 90 * (1 - (t - (A("6:nada") if t < t_hoy else t_hoy)) / .25)
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        def T(txt, x, y, size, col, a=1., k=None, fnt=F_BLACK, brillo=0.):
            esc = max(k, .01) if k is not None else 1.
            texto_centro(capa, txt, x, y, size, col, a, fnt=fnt, escala=esc)
            if brillo: texto_centro(glow, txt, x, y, size, col, a * brillo, fnt=fnt, escala=esc)

        temblor = 0.
        # ---- 1 · gancho ----
        if t < L[2][0] + .2:
            a = clamp((L[2][0] + .2 - t) / .2)
            k = 1 + .35 * (1 - ease_out(t / .3))                 # el calendario cae de golpe
            calendario(d, W / 2 + 60, 840, .8 * k, a, tachado=ease_out((t - A("1:lunes")) / .35))
            T("¿OTRA VEZ?", W / 2, 560, 112, BLANCO if fl else ROJO, a, 1 + .25 * (1 - ease_out(t / .3)), brillo=.8)
            temblor = 14 * clamp(1 - t / .35)
        # ---- 2 · «el lunes empiezo» … nada ----
        a = ventana(t, L[2][0], L[3][0], .2)
        if a > 0:
            tm = A("2:meses")
            for i in range(5):                                   # pila de lunes tachados
                ti = tm + i * .22
                if t >= ti:
                    k = back_out((t - ti) / .3)
                    calendario(d, W / 2 - 160 + i * 80, 820 - i * 12, .55 * max(k, .01), a * (.55 + .09 * i), tachado=ease_out((t - ti - .1) / .3))
            if t >= A("2:empiezo"):
                T("«EL LUNES EMPIEZO»", W / 2, 600, 68, GRIS, a, back_out((t - A("2:empiezo")) / .3), fnt=F_BOLD)
            if t >= A("2:nada"):
                T("NADA", XR, 1010, 150, BLANCO, a, back_out((t - A("2:nada")) / .3), brillo=.7)
                temblor = 12 * clamp(1 - (t - A("2:nada")) / .3)
        # ---- 3-4 · tú en el sofá / ellos entrenando ----
        a3 = ventana(t, L[3][0], L[5][0], .25)
        if a3 > 0:
            if t >= A("3:tu"): T("TÚ", XL, 640, 100, BLANCO, a3, back_out((t - A("3:tu")) / .3))
            if t >= A("3:movil"):
                T("sofá + móvil", XL, 735, 50, (120, 170, 255), a3 * clamp((t - A("3:movil")) / .2), fnt=F_BOLD)
            if t >= t_ellos:
                T("ELLOS", XR, 640, 100, ORO, a3, back_out((t - t_ellos) / .3), brillo=.7)
            if t >= A("4:sudando"):
                T("SUDANDO", XR, 735, 54, BLANCO, a3 * clamp((t - A("4:sudando")) / .2), fnt=F_BOLD)
            if t >= A("4:construyendo"):
                T("CONSTRUYENDO", XR, 810, 48, ORO, a3 * clamp((t - A("4:construyendo")) / .2), fnt=F_BOLD)
            if t >= A("4:videos") - .2:
                T("…y tú solo lo ves en vídeos", W / 2, 1000, 50, GRIS, a3 * clamp((t - A("4:videos") + .2) / .25), fnt=F_BOLD)
        # ---- 5 · ¿rendirte? ----
        a = ventana(t, L[5][0], L[6][0], .2)
        if a > 0:
            T("¿RENDIRTE?", W / 2, 700, 130, BLANCO, a, back_out((t - L[5][0]) / .3), brillo=.5)
            if t >= A("5:rendirse"):
                k = back_out((t - A("5:rendirse")) / .25)
                s = max(k, .01)
                d.rounded_rectangle([W / 2 - 330 * s, 820 - 70 * s, W / 2 + 330 * s, 820 + 70 * s], int(20 * s), outline=(BLANCO if fl else ROJO) + (int(255 * a),), width=max(1, int(12 * s)))
                T("NO ES UNA OPCIÓN", W / 2, 822, 76, BLANCO if fl else ROJO, a, k, brillo=.7)
                temblor = 16 * clamp(1 - (t - A("5:rendirse")) / .3)
        # ---- 6 · el esfuerzo de ayer ----
        a = ventana(t, L[6][0], L[7][0], .2)
        if a > 0:
            T("EL ESFUERZO DE AYER", W / 2, 600, 66, BLANCO, a, back_out((t - A("6:esfuerzo") + .1) / .3) if t >= A("6:esfuerzo") - .1 else .01)
            lleno = clamp((t - L[6][0]) / .6) * (1 - ease_io((t - A("6:servido")) / (A("6:nada") - A("6:servido") + .2)))
            x0, x1, y0 = 140, W - 140, 670
            d.rounded_rectangle([x0, y0, x1, y0 + 70], 35, outline=(110, 110, 110, int(255 * a)), width=5)
            if lleno > .01:
                d.rounded_rectangle([x0 + 10, y0 + 10, x0 + 10 + (x1 - x0 - 20) * lleno, y0 + 60], 25, fill=ORO + (int(255 * a),))
                dg.rounded_rectangle([x0 + 10, y0 + 10, x0 + 10 + (x1 - x0 - 20) * lleno, y0 + 60], 25, fill=ORO + (int(160 * a),))
            T(f"{int(round(100 * lleno))} %", W / 2, 800, 70, ORO if lleno > .5 else ROJO, a * clamp(1 - (t - A("6:nada")) / .15) if t >= A("6:nada") else a, fnt=F_BOLD)
            if A("6:dejas") <= t < A("6:nada"): T("si lo dejas HOY", W / 2, 875, 54, GRIS, a * clamp((t - A("6:dejas")) / .2), fnt=F_BOLD)
            if t >= A("6:nada"):
                T("PARA NADA", W / 2, 800, 110, ROJO, a, back_out((t - A("6:nada")) / .3), brillo=.6)
                temblor = 12 * clamp(1 - (t - A("6:nada")) / .3)
        # ---- 7 · nadie ----
        a = ventana(t, L[7][0], L[8][0], .2)
        if a > 0:
            T("NADIE", W / 2, 720, 190, BLANCO, a, back_out((t - L[7][0]) / .35), brillo=.4)
            if t >= A("7:levantarte"): T("va a venir a levantarte", W / 2, 850, 54, GRIS, a * clamp((t - A("7:levantarte")) / .2), fnt=F_BOLD)
            if t >= A("7:nadie#2"):
                u = t - A("7:nadie#2")
                for j in range(3):
                    T("NADIE", W / 2, 720, 190 * (1 + .18 * j * ease_out(u / .6)), BLANCO, a * .25 * clamp(1 - u / .8))
                temblor = 10 * clamp(1 - u / .3)
        # ---- 8 · levántate · hoy ----
        a = ventana(t, L[8][0], L[9][0], .2)
        if a > 0:
            if t >= t_lev: T("LEVÁNTATE", W / 2, 620, 112, BLANCO, a * clamp(1 - (t - t_hoy) / .2), back_out((t - t_lev) / .3), brillo=.5)
            if t >= t_hoy:
                T("HOY", W / 2, 670, 240, ORO, a, back_out((t - t_hoy) / .3), brillo=1.)
                temblor = 16 * clamp(1 - (t - t_hoy) / .3)
            if t >= A("8:no"):
                calendario(d, W / 2 + 120, 880, .4, a, tachado=ease_out((t - A("8:no")) / .3))
                T("NO EL LUNES", W / 2 - 150, 880, 56, ROJO, a, back_out((t - A("8:no")) / .3), fnt=F_BLACK)
        # ---- 9 · guarda el vídeo ----
        if t >= L[9][0]:
            a = clamp((t - L[9][0]) / .25)
            k = back_out((t - L[9][0]) / .35) * (1 + .05 * math.sin((t - L[9][0]) * 6))
            marcador(d, W / 2, 700, max(k, .01), a); marcador(dg, W / 2, 700, max(k, .01), a * .7)
            T("GUARDA ESTE VÍDEO", W / 2, 890, 82, BLANCO, a, back_out((t - L[9][0] - .1) / .3))
            if t >= A("9:dia"): T("para el día que no tengas ganas", W / 2, 980, 50, GRIS, a * clamp((t - A("9:dia")) / .2), fnt=F_BOLD)

        # ---- personajes ----
        figs = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dfg = ImageDraw.Draw(figs)
        en_sofa = t < t_lev + .15
        sofa(dfg, XL, 1.)
        if en_sofa:
            sentado(dfg, dg, XL - 10, 1., t, 1 - .6 * ventana(t, L[5][0], L[7][0], .3))
        else:
            u = t - t_lev
            x = XL
            if t >= t_vete: x = XL + (XR - 20 - XL) * ease_io((t - t_vete) / 1.0)
            pose = {"izq": 10, "der": 10}
            if u < .6: pose["salto"] = 70 * math.sin(math.pi * clamp(u / .6))
            if t >= t_vete and t < t_vete + 1.0:
                ph = (t - t_vete) * 9; pose["izq"] = 20 * math.sin(ph) + 15; pose["der"] = -20 * math.sin(ph) + 15
            if t >= t_hoy: pose["izq"] = pose["der"] = 160 * clamp((t - t_hoy) / .3) if t < L[9][0] else 30
            figura(dfg, x, SUELO_Y - 4, .95, pose, t)
            if t >= t_coge:                                        # mochila
                ka = back_out((t - t_coge) / .3)
                y = SUELO_Y - 4 - (pose.get("salto", 0))
                dfg.rounded_rectangle([x - 62 * ka, y - 150, x - 22, y - 70], 14, fill=(200, 60, 60, 255))
                dfg.line([x - 30, y - 150, x + 10, y - 150], fill=(160, 40, 40, 255), width=8)
        if t_ellos - .2 <= t < A("7:^") + .1:                       # ellos entrenando
            a_l = clamp((t - t_ellos + .2) / .3) * clamp((A("7:^") + .1 - t) / .3)
            figs.alpha_composite(levantador(dfg, XR, a_l, t, t - t_ellos))
            if t >= A("4:sudando"):
                for gx, ph, vel in gotas:
                    yy = (SUELO_Y - 250) + ((t * vel + ph) % 1) * 120
                    dfg.ellipse([XR + gx - 5, yy - 8, XR + gx + 5, yy + 8], fill=(130, 190, 255, int(220 * a_l)))

        ws = frase_en(t)
        if ws: subtitulo(capa, ws, t)
        g = glow.filter(ImageFilter.GaussianBlur(26))
        im.alpha_composite(g); im.alpha_composite(g); im.alpha_composite(figs); im.alpha_composite(capa)
        if temblor > .5:
            dx, dy = int(temblor * math.sin(t * 91)), int(temblor * math.cos(t * 77))
            im = Image.fromarray(np.roll(np.roll(np.asarray(im), dy, 0), dx, 1))
        if t > dur - .25: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((dur - t) / .25))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(parents=True, exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ---------- audio: voz + ritmo + golpes ----------
    sr = 48000; N = int(dur * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = max(int(t0 * sr), 0); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    v = leer(voz); poner(v / max(np.abs(v).max(), 1e-6), 0, 1.0)
    tt = np.arange(N) / sr
    # dron grave en Re menor con pulso
    pad = np.zeros(N, np.float32)
    for fr, g in ((36.71, .6), (73.42, .4), (87.31, .2), (110, .18), (146.83, .1)):
        pad += g * np.sin(2 * np.pi * fr * tt + 2 * np.sin(2 * np.pi * .05 * tt))
    pad *= 10 ** (-27 / 20) * np.clip(tt / .3, 0, 1) * np.clip((dur - tt) / .8, 0, 1)
    mix += pad
    kt = np.arange(int(.4 * sr)) / sr
    bombo = np.sin(2 * np.pi * (48 + 110 * np.exp(-kt * 28)) * kt) * np.exp(-kt * 8)
    b, paso = L[2][0], .5
    while b < dur - .6:
        if not (A("7:^") <= b < L[8][0]) and b < L[9][0] - .1:                       # silencio de bombo en «nadie»
            poner(bombo * (.13 if b >= L[8][0] else .10), b)
        b += .25 if b >= t_lev else paso
    S = lambda nm: leer(SFX / f"{nm}.mp3")
    for nm, an, g in [("impact_hit_1", A("1:^"), .5), ("sub_drop_1", A("1:^"), .4), ("impact_hit_2", A("1:lunes"), .35),
                      ("paper_turn_1", A("2:meses"), .35), ("impact_hit_1", A("2:nada"), .45), ("whoosh_deep_1", A("3:^"), .3),
                      ("whoosh_fast_1", t_ellos, .35), ("impact_hit_2", A("5:^"), .4), ("impact_hit_1", A("5:rendirse"), .5),
                      ("sub_drop_2", A("5:rendirse"), .35), ("riser_1", A("6:^"), .12), ("impact_hit_2", A("6:nada"), .45),
                      ("sub_drop_1", A("7:^"), .35), ("impact_hit_1", A("7:nadie#2"), .4), ("whoosh_fast_2", t_lev, .35),
                      ("ui_pop_1", t_coge, .35), ("whoosh_deep_2", t_vete, .3), ("impact_hit_1", t_hoy, .55), ("sub_drop_2", t_hoy, .4),
                      ("ui_pop_2", A("9:video") + .3, .3)]:
        poner(S(nm), an, g)
    mix = mix[:int(dur * sr)]; mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    out = P / "video.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
        if n % 150 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait(); print(out)


if __name__ == "__main__":
    main()
