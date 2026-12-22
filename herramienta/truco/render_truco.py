#!/usr/bin/env python3
"""Render de Shorts «truco mental» (escenario oscuro con focos, figura, números animados, subtítulos palabra a palabra).

  python herramienta/truco/render_truco.py proyectos/truco-once [--prueba 1,7,15]

Lee del proyecto: voz.wav (o voz-local.wav), palabras.json (o palabras-local.json: [{w,a,b}]) y escenas.json.
Escribe <proyecto>/video.mp4 (1080x1920, 30 fps). Con --prueba solo saca fotogramas a revision/.
"""
import json, math, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
RAIZ = Path(__file__).resolve().parents[2]
SFX = RAIZ / "sfx" / "biblioteca"
F_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_MED = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
if not Path(F_BLACK).exists(): F_BLACK = F_BOLD
ORO = (255, 201, 77)
GRIS = (120, 120, 120)
BLANCO = (245, 245, 245)
SUELO_Y = 1265
_fc = {}


def fuente(path, size):
    k = (path, max(1, int(size)))
    if k not in _fc: _fc[k] = ImageFont.truetype(path, int(size))
    return _fc[k]


def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back_out(x):
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ventana(t, a, b, fade=.18):
    """1 dentro de [a,b] con fundidos."""
    if b is None: b = 1e9
    return clamp((t - a) / fade) * clamp((b - t) / fade)


# ---------- fondo: focos ----------
def capa_foco(cx, ancho_top, ancho_bot, y0, y1):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    f = np.clip((yy - y0) / (y1 - y0), 0, 1)
    half = ancho_top / 2 + (ancho_bot - ancho_top) / 2 * f
    d = np.abs(xx - cx) / half
    cono = np.clip(1 - d, 0, 1) ** .9 * ((yy >= y0) & (yy <= y1))
    cono *= (.30 + .70 * f) * .30
    img = Image.fromarray((cono * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28))
    c = np.asarray(img, np.float32) / 255
    # charco de luz en el suelo
    pe = np.exp(-(((xx - cx) / (ancho_bot * .55)) ** 2 + ((yy - SUELO_Y) / 34) ** 2))
    pe2 = np.exp(-(((xx - cx) / (ancho_bot * .9)) ** 2 + ((yy - SUELO_Y) / 90) ** 2)) * .35
    return c + pe * .55 + pe2


def fondo_base():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b = np.full((H, W), .012, np.float32)
    suelo = (yy > SUELO_Y).astype(np.float32)
    b += suelo * .035 * np.exp(-(yy - SUELO_Y) / 260)
    b += np.exp(-((yy - SUELO_Y) / 3) ** 2) * .05          # línea del horizonte
    vig = 1 - .55 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - 900) / (H * .6)) ** 2)
    return b * np.clip(vig, .2, 1)


# ---------- figura ----------
def figura(d, x, y, esc, pose, t):
    """Maniquí blanco. pose: dict con brazo_izq/brazo_der en grados (0 = abajo, 90 = horizontal hacia fuera), salto px."""
    salto = pose.get("salto", 0)
    y = y - salto
    s = esc
    col = (236, 236, 236)
    # sombra
    sh = max(.3, 1 - salto / 120)
    d.ellipse([x - 38 * s * sh, SUELO_Y - 8 * s, x + 38 * s * sh, SUELO_Y + 8 * s], fill=(30, 30, 30))
    # piernas
    d.rounded_rectangle([x - 22 * s, y - 75 * s, x - 4 * s, y], 9 * s, fill=col)
    d.rounded_rectangle([x + 4 * s, y - 75 * s, x + 22 * s, y], 9 * s, fill=col)
    # torso
    d.rounded_rectangle([x - 30 * s, y - 165 * s, x + 30 * s, y - 62 * s], 26 * s, fill=col)
    # cabeza
    hy = y - 200 * s + pose.get("cabeceo", 0)
    d.ellipse([x - 26 * s, hy - 26 * s, x + 26 * s, hy + 26 * s], fill=col)
    # brazos
    for lado, ang in ((-1, pose.get("izq", 8)), (1, pose.get("der", 8))):
        hx, hy2 = x + lado * 30 * s, y - 150 * s
        a = math.radians(ang)
        L = 82 * s
        ex, ey = hx + lado * math.sin(a) * L, hy2 + math.cos(a) * L
        d.line([hx, hy2, ex, ey], fill=col, width=int(17 * s))
        d.ellipse([ex - 9 * s, ey - 9 * s, ex + 9 * s, ey + 9 * s], fill=col)
        d.ellipse([hx - 9 * s, hy2 - 9 * s, hx + 9 * s, hy2 + 9 * s], fill=col)


# ---------- texto ----------
def texto_centro(capa, txt, cx, cy, size, color, alfa=1., fnt=F_BLACK, escala=1., espaciado=0):
    if alfa <= 0.01: return
    f = fuente(fnt, size * escala)
    d = ImageDraw.Draw(capa)
    if espaciado:
        anchos = [d.textlength(c, font=f) for c in txt]
        tot = sum(anchos) + espaciado * escala * (len(txt) - 1)
        x = cx - tot / 2
        for c, a in zip(txt, anchos):
            d.text((x, cy), c, font=f, fill=color + (int(255 * alfa),), anchor="lm")
            x += a + espaciado * escala
    else:
        d.text((cx, cy), txt, font=f, fill=color + (int(255 * alfa),), anchor="mm")


def subtitulo(capa, palabras, t, y=430, maxw=920, size=74):
    """palabras: lista (txt, a, b, acento) de la frase actual. Aparecen una a una; la actual en blanco, las dichas en gris claro."""
    d = ImageDraw.Draw(capa)
    f = fuente(F_BOLD, size)
    vis = [p for p in palabras if t >= p[1] - .05]
    if not vis: return
    lineas, cur, wcur = [], [], 0
    sp = d.textlength(" ", font=f)
    for p in palabras:                         # el ajuste se calcula con TODA la frase para que no salte
        w = d.textlength(p[0], font=f)
        if cur and wcur + sp + w > maxw:
            lineas.append(cur); cur, wcur = [], 0
        cur.append((p, w)); wcur += (sp if wcur else 0) + w
    if cur: lineas.append(cur)
    yy = y - (len(lineas) - 1) * size * .62
    for ln in lineas:
        tot = sum(w for _, w in ln) + sp * (len(ln) - 1)
        x = W / 2 - tot / 2
        for p, w in ln:
            if t >= p[1] - .05:
                k = ease_out((t - p[1] + .05) / .14)
                actual = p[1] - .05 <= t < p[2] + .12
                col = ORO if p[3] else (BLANCO if actual else (175, 175, 175))
                dy = (1 - k) * 18
                d.text((x, yy + dy), p[0], font=f, fill=col + (int(255 * k),), anchor="ls")
            x += w + sp
        yy += size * 1.24


def check(d, cx, cy, r, prog, alfa):
    if prog <= 0: return
    p1 = (cx - r * .55, cy + r * .02); p2 = (cx - r * .15, cy + r * .42); p3 = (cx + r * .62, cy - r * .45)
    col = (255, 255, 255, int(255 * alfa))
    a = clamp(prog / .4); b = clamp((prog - .4) / .6)
    m = (p1[0] + (p2[0] - p1[0]) * a, p1[1] + (p2[1] - p1[1]) * a)
    d.line([p1, m], fill=col, width=int(r * .16))
    if b > 0:
        n = (p2[0] + (p3[0] - p2[0]) * b, p2[1] + (p3[1] - p2[1]) * b)
        d.line([p2, n], fill=col, width=int(r * .16))
    d.ellipse([p2[0] - r * .08, p2[1] - r * .08, p2[0] + r * .08, p2[1] + r * .08], fill=col)


def cronometro(d, cx, cy, r, valor, alfa, hecho=False):
    if alfa <= .01: return
    a = int(255 * alfa)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(90, 90, 90, a), width=5)
    frac = clamp(valor / 2.0)
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=(ORO if hecho else BLANCO) + (a,), width=7)
    f = fuente(F_BOLD, r * .62)
    d.text((cx, cy), f"{valor:.2f}s", font=f, fill=(ORO if hecho else BLANCO) + (a,), anchor="mm")


# ---------- vídeo ----------
def cargar(proj):
    P = Path(proj)
    voz = P / "voz.wav" if (P / "voz.wav").exists() else P / "voz-local.wav"
    pal = P / "palabras.json" if (P / "palabras.json").exists() else P / "palabras-local.json"
    esc = json.loads((P / "escenas.json").read_text(encoding="utf-8"))
    W_ = json.loads(pal.read_text(encoding="utf-8"))
    if W_ and "w" not in W_[0]:                               # formato del motor de voz (palabra/ini/fin)
        W_ = [{"w": x.get("palabra", x.get("texto")), "a": x["ini"], "b": x["fin"]} for x in W_]
    return P, voz, esc, W_


def main():
    proj = sys.argv[1]
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    P, voz, E, PAL = cargar(proj)
    off = E.get("desfase", 0.0)
    T = lambda i: PAL[i]["a"] + off
    for i, txt in E.get("arreglos", {}).items(): PAL[int(i)]["w"] = txt
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + E.get("cola", .8)

    # frases del subtítulo
    frases = []
    for a, b in E["frases"]:
        ws = []
        for i in range(a, b + 1):
            w = PAL[i]["w"]
            if not w: continue
            ac = any(ch.isdigit() for ch in w) or i in E.get("acentos", [])
            ws.append((w, T(i), PAL[i]["b"] + off, ac))
        frases.append(ws)

    def frase_en(t):
        for k, ws in enumerate(frases):
            fin = frases[k + 1][0][1] - .05 if k + 1 < len(frases) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y)
    fR = capa_foco(790, 60, 380, -40, SUELO_Y)

    k = E["k"]                       # instantes clave (índices de palabra)
    tk = {n: (T(i[0]) + i[1] if isinstance(i, list) else T(i)) for n, i in k.items()}
    rng = np.random.default_rng(3)
    parpadeo = rng.normal(0, 1, int(dur * FPS) + 10)

    def fotograma(t, n):
        # --- luces ---
        on_l = ease_out((t - tk["num"] + .15) / .35) * .95 + .05
        flick = 1 + .02 * parpadeo[n]
        luz = base + fL * on_l * flick + fR * (1 + .015 * parpadeo[n - 1])
        if tk["listo"] <= t < tk["listo"] + .5:
            luz = luz + fL * .5 * (1 - (t - tk["listo"]) / .5)
        img = np.clip(luz * 255, 0, 255).astype(np.uint8)
        im = Image.fromarray(img).convert("RGB")

        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)
        CX, CY = 330, 920                 # centro bajo el foco izquierdo

        # --- gancho: «×11» en el foco derecho ---
        a = ventana(t, .15, tk["num"], .25)
        if a > 0:
            sc = back_out((t - .15) / .45)
            for c in (capa, glow): texto_centro(c, "×11", 790, 870 + 6 * math.sin(t * 2.2), 120, BLANCO, a, escala=max(sc, .01))
            a2 = ventana(t, tk["dos"], tk["num"], .2)
            if a2 > 0:
                sc2 = back_out((t - tk["dos"]) / .35)
                texto_centro(capa, "2s", 330, 960, 150, ORO, a2, escala=max(sc2, .01))
                texto_centro(glow, "2s", 330, 960, 150, ORO, a2 * .8, escala=max(sc2, .01))

        # --- 53 × 11 → separa → suma → mete el 8 → 583 ---
        t_num, t_sep, t_suma, t_pon, t_583, t_listo, t_por = (tk[x] for x in ("num", "separa", "suma", "pon", "r583", "listo", "porque"))
        if tk["num"] - .1 <= t < t_por + .4:
            sal = 1 - ease_io((t - t_por) / .4)           # salida
            ent = back_out((t - t_num) / .4)
            sep = ease_io((t - t_sep) / .5)
            # «× 11» se va al separar
            a_x = clamp(1 - (t - t_sep) / .3) * clamp((t - t_num) / .25)
            gx = 180 * sep                                 # medio hueco
            pre = (1 - sep) * 70                           # antes de separar, «53 × 11» va centrado
            x5 = CX - 72 - gx + pre
            x3 = CX + 72 + gx + pre
            mete = ease_io((t - tk["ocho_baja"]) / .45)
            junta = ease_io((t - t_583 + .25) / .4)        # al final se juntan en «583»
            x5 = x5 + (CX - 150 - x5) * junta
            x3 = x3 + (CX + 150 - x3) * junta
            size = 230 * max(ent, .01)
            al = sal
            # resalte por turno
            h5 = ventana(t, tk["c5"], tk["c3"], .1) + ventana(t, tk["s5"], tk["s3"], .1)
            h3 = ventana(t, tk["c3"], tk["suma"], .1) + ventana(t, tk["s3"], tk["ocho"], .1)
            for c, f in ((capa, 1), (glow, .9)):
                texto_centro(c, "5", x5, CY, size / 1 if True else 0, ORO if h5 > .5 else BLANCO, al * f)
                texto_centro(c, "3", x3, CY, size, ORO if h3 > .5 else BLANCO, al * f)
            if a_x > 0:
                texto_centro(capa, "× 11", CX + 395 - 40 * (1 - ent), CY, 125, (200, 200, 200), a_x * al)
            # suma pequeña
            a_s = ventana(t, tk["s5"] - .1, t_pon + .3, .2) * al
            if a_s > 0:
                f = fuente(F_BOLD, 80)
                piezas = [("5", tk["s5"]), (" + ", tk["mas"]), ("3", tk["s3"]), (" = ", tk["ocho"]), ("8", tk["ocho"])]
                anchos = [d.textlength(p, font=f) for p, _ in piezas]
                x = CX - sum(anchos) / 2
                for (p, tt), w in zip(piezas, anchos):
                    kk = ease_out((t - tt + .05) / .15)
                    if kk > 0:
                        d.text((x, 700 - (1 - kk) * 15), p, font=f, fill=(ORO if p == "8" else (200, 200, 200)) + (int(255 * kk * a_s),), anchor="lm")
                    x += w
            # el 8 cae al hueco
            if t >= tk["ocho"]:
                y8 = 700 + (CY - 700) * mete
                s8 = 80 + (230 - 80) * mete
                a8 = clamp((t - tk["ocho"]) / .15) * al
                if mete > 0:
                    for c, f in ((capa, 1), (glow, 1)):
                        texto_centro(c, "8", CX, y8, s8, ORO, a8 * f)
            # 583: subrayado + destello
            if t >= t_583:
                u = ease_out((t - t_583) / .35)
                d.rounded_rectangle([CX - 230 * u, CY + 140, CX + 230 * u, CY + 152], 6, fill=ORO + (int(255 * al),))
                fl = clamp(1 - (t - t_583) / .4)
                if fl > 0:
                    dg.ellipse([CX - 300, CY - 200, CX + 300, CY + 200], fill=(255, 220, 150, int(90 * fl)))

        # cronómetro (como el del original, en el foco derecho)
        a_c = ventana(t, t_sep, t_por + .2, .2)
        if a_c > 0:
            v = 2.0 * clamp((t - t_sep) / (t_listo - t_sep))
            cronometro(d, 790, 760, 78, v, a_c, hecho=t >= t_listo)
        # check
        if tk["listo"] <= t < t_por + .3:
            pr = clamp((t - tk["listo"]) / .35)
            al = clamp(1 - (t - t_por) / .3)
            check(d, 790, 560, 70, pr, al)

        # --- ¿por qué? ---
        t_ch = tk["ahora"]
        if t_por <= t < t_ch + .4:
            al = clamp((t - t_por) / .3) * clamp(1 - (t - t_ch) / .4)
            texto_centro(capa, "¿POR QUÉ?", CX, 650, 70, (160, 160, 160), al * clamp(1 - (t - tk["r11"]) / .3) if t > tk["r11"] else al, fnt=F_BOLD)
            filas = [
                (tk["r11"], "11 = 10 + 1", 760, 96),
                (tk["r530"], "53 × 10 = 530", 900, 84),
                (tk["r53"], "53 × 1 =   53", 1010, 84),
            ]
            for tt, txt, yy, sz in filas:
                kk = ease_out((t - tt) / .3)
                if kk > 0:
                    texto_centro(capa, txt, CX + 20 + (1 - kk) * -40, yy, sz, BLANCO, al * kk, fnt=F_BOLD)
            kk = ease_out((t - tk["r53"] - .5) / .3)
            if kk > 0:
                d.rounded_rectangle([CX - 220, 1068, CX + 240, 1074], 3, fill=(130, 130, 130, int(255 * al * kk)))
                texto_centro(capa, "583", CX + 20, 1150, 120, ORO, al * kk)
                texto_centro(glow, "583", CX + 20, 1150, 120, ORO, al * kk)

        # --- reto ---
        if t >= t_ch:
            al = clamp((t - t_ch) / .3)
            kk = back_out((t - t_ch) / .4)
            texto_centro(capa, "72 × 11", CX, 880, 150, BLANCO, al, escala=max(kk, .01))
            texto_centro(glow, "72 × 11", CX, 880, 150, BLANCO, al * .7, escala=max(kk, .01))
            k2 = back_out((t - tk["cuanto"]) / .35)
            puls = 1 + .06 * math.sin((t - tk["cuanto"]) * 7)
            if t >= tk["cuanto"]:
                texto_centro(capa, "= ?", CX, 1050, 150, ORO, al, escala=max(k2 * puls, .01))
                texto_centro(glow, "= ?", CX, 1050, 150, ORO, al, escala=max(k2 * puls, .01))

        # --- figura (foco derecho) ---
        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
        señala = ventana(t, tk["num"], t_listo, .25) + ventana(t, t_por + .3, t_ch, .25) + ventana(t, t_ch + .3, None, .25)
        señala = clamp(señala)
        pose["izq"] = pose["izq"] + (115 - pose["izq"]) * ease_io(señala)
        if t_listo <= t < t_listo + 1.0:
            u = (t - t_listo) / 1.0
            pose["salto"] = 90 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
            pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))
        if t_por <= t < t_por + 1.2 and not (t_listo <= t < t_listo + 1.0):
            pose["der"] = 150 * ventana(t, t_por, t_por + 1.2, .25)   # mano a la cabeza
            pose["cabeceo"] = 6 * math.sin(t * 6)
        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, pose, t)

        # --- subtítulos ---
        ws = frase_en(t)
        if ws: subtitulo(capa, ws, t)

        # --- componer ---
        g = glow.filter(ImageFilter.GaussianBlur(26))
        im = im.convert("RGBA")
        im.alpha_composite(g); im.alpha_composite(g)
        im.alpha_composite(fig)
        im.alpha_composite(capa)
        # entrada/salida en negro
        if t < .2 or t > dur - .25:
            f = clamp(t / .2) if t < .2 else clamp((dur - t) / .25)
            im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, f)
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88)
        print(P / "revision" / "prueba.jpg"); return

    # --- audio: voz + efectos + colchón ---
    sr = 48000
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    N = int(dur * sr) + sr
    mix = np.zeros(N, np.float32)
    v = leer(voz); mix[:len(v)] += v
    for nombre, cuando, gan in E.get("sfx", []):
        tt = tk[cuando] if isinstance(cuando, str) else cuando
        x = leer(SFX / f"{nombre}.mp3") * gan
        i0 = max(int((tt) * sr), 0); x = x[:N - i0]; mix[i0:i0 + len(x)] += x
    # colchón sintético suave (La menor), muy por debajo de la voz
    tt = np.arange(N) / sr
    pad = np.zeros(N, np.float32)
    for fr, g in ((55, .5), (110, .35), (130.81, .22), (164.81, .2), (220, .1)):
        pad += g * np.sin(2 * np.pi * fr * tt + 3 * np.sin(2 * np.pi * .07 * tt))
    pad *= (.55 + .45 * np.sin(2 * np.pi * .125 * tt)) * 10 ** (-30 / 20)
    pad *= np.clip(tt / 1.0, 0, 1) * np.clip((dur - tt) / .8, 0, 1)
    mix += pad
    mix = mix[:int(dur * sr)]
    mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    import wave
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
        if n % 60 == 0: print(f"{n}/{nf}", flush=True)
    pr.stdin.close(); pr.wait()
    print(out)


if __name__ == "__main__":
    main()
