#!/usr/bin/env python3
"""«La remontada» — versión en español del viral de @discplined.mind (428k likes, 137k guardados):
voz grave en off, iconos de líneas blancas sobre negro que se dibujan solos, subtítulos palabra a
palabra con las palabras clave subrayadas. ~35 s.

  python herramienta/truco/render_remontada.py proyectos/remontada [--prueba 0,5,10]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BOLD, F_BLACK, F_MED, fuente, clamp, ease_out, ease_io, back_out
from render_movil import muneco, P_PIE, P_ARRIBA

VOZ = Path("/tmp/claude-0/s/501284277646/scratchpad/piper/es_ES-davefx-medium.onnx")
B = (238, 238, 238)
CX, CY = 520, 800           # centro de los dibujos (algo a la izquierda: iconos de TikTok a la derecha)
GUION = [
    ("La remontada tiene que ser legendaria.", {"remontada", "legendaria."}, "titulo"),
    ("Ya has perdido suficiente tiempo.", {"perdido", "tiempo."}, "reloj"),
    ("Ya has roto suficientes promesas contigo mismo.", {"roto", "promesas"}, "promesas"),
    ("Estás a una sola victoria de cambiar tu vida.", {"una", "victoria", "cambiar"}, "casillas"),
    ("Identifica lo que tienes que hacer.", {"Identifica"}, "diana"),
    ("Ignora cómo te sientes.", {"Ignora"}, "diana2"),
    ("Has visto a gente que no valía ni la mitad que tú pasarte por delante.", {"mitad", "delante."}, "adelantan"),
    ("Pero da igual. No puedes cambiar el pasado.", {"igual.", "pasado."}, "camino"),
    ("Lo que sí puedes cambiar son tus próximos seis meses.", {"seis", "meses."}, "seis"),
    ("Desaparece. Disciplínate. Construye tu cuerpo. Construye tu negocio. Arregla tu mente.",
     {"Desaparece.", "Disciplínate.", "cuerpo.", "negocio.", "mente."}, "tarjetas"),
    ("Deja de anunciar lo que vas a hacer.", {"anunciar"}, "megafono"),
    ("Y empieza a ser la persona de la que tanto hablas.", {"empieza", "persona"}, "brilla"),
    ("Haz que este capítulo de tu vida sea tan bueno que todo lo que pasaste por fin tenga sentido.",
     {"capítulo", "bueno", "sentido."}, "libro"),
]
PAUSA = .3


# ---------------- voz ----------------
def voz(P):
    from piper import PiperVoice, SynthesisConfig
    v = PiperVoice.load(str(VOZ))
    cfg = SynthesisConfig(length_scale=1.0, noise_scale=.6, noise_w_scale=.7)
    sr = 44100; trozos = []; t = .45; esc = []
    for k, (txt, _, _) in enumerate(GUION):
        raw = P / f"voz_{k}.wav"
        with wave.open(str(raw), "wb") as w: v.synthesize_wav(txt, w, syn_config=cfg)
        grave = P / f"voz_{k}_g.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                        "asetrate=22050*0.87,aresample=44100,atempo=1.12,silenceremove=start_periods=1:start_threshold=-45dB,"
                        "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "equalizer=f=110:t=q:w=1:g=5,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
                        "-ar", str(sr), "-ac", "1", str(grave)], check=True)
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(grave), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        raw.unlink(); grave.unlink()
        esc.append((t, t + len(x) / sr)); trozos.append((t, x))
        t += len(x) / sr + PAUSA + (.25 if k in (0, 8, 9) else 0)
    return esc, trozos, t + 1.6


# ---------------- dibujo ----------------
def poli(d, pts, p, w=5, col=B):
    """Polilínea que se dibuja hasta la fracción p."""
    if p <= 0: return
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; tot = sum(seg) * clamp(p)
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if tot <= 0: break
        u = min(1, tot / s) if s else 1
        d.line([a, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)], fill=col, width=w); tot -= s
    for q in pts[:1]: d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col)


def rect(d, x0, y0, x1, y1, p, w=5, col=B):
    poli(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], p, w, col)


def circ(d, cx, cy, r, p, w=5, col=B, a0=-90):
    if p <= 0: return
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 360 * clamp(p), fill=col, width=w)


def gris(a): v = int(238 * clamp(a)); return (v, v, v)


def cruz(d, cx, cy, r, p, w=8):
    poli(d, [(cx - r, cy - r), (cx + r, cy + r)], p * 2, w)
    poli(d, [(cx + r, cy - r), (cx - r, cy + r)], p * 2 - 1, w)


def suelo(d, y, p=1, a=.5):
    poli(d, [(80, y), (960, y)], p, 3, gris(a))


def icono(d, k, cx, cy, s, p):
    """Iconos de las tarjetas: 0 silueta, 1 calendario, 2 mancuerna, 3 gráfica, 4 cabeza."""
    c = gris(p)
    if k == 0:
        d.ellipse([cx - 14 * s, cy - 40 * s, cx + 14 * s, cy - 12 * s], outline=c, width=4)
        d.rounded_rectangle([cx - 26 * s, cy - 6 * s, cx + 26 * s, cy + 40 * s], 14 * s, outline=c, width=4)
    elif k == 1:
        for i in range(4):
            for j in range(4):
                x, y = cx - 33 * s + i * 22 * s, cy - 33 * s + j * 22 * s
                (d.rectangle if (i + j) % 3 else d.ellipse)([x, y, x + 12 * s, y + 12 * s], outline=c, width=3)
    elif k == 2:
        d.line([cx - 34 * s, cy, cx + 34 * s, cy], fill=c, width=6)
        for sx in (-1, 1):
            d.rectangle([cx + sx * 34 * s - 7 * s, cy - 24 * s, cx + sx * 34 * s + 7 * s, cy + 24 * s], outline=c, width=4)
    elif k == 3:
        poli(d, [(cx - 36 * s, cy + 26 * s), (cx - 12 * s, cy), (cx + 6 * s, cy + 12 * s), (cx + 36 * s, cy - 28 * s)], p * 1.3, 5, c)
        poli(d, [(cx + 22 * s, cy - 28 * s), (cx + 36 * s, cy - 28 * s), (cx + 36 * s, cy - 14 * s)], p * 2 - 1, 5, c)
    elif k == 4:
        d.ellipse([cx - 30 * s, cy - 34 * s, cx + 30 * s, cy + 26 * s], outline=c, width=4)
        for a in range(0, 360, 60):
            x, y = cx + 14 * s * math.cos(math.radians(a)), cy - 4 * s + 14 * s * math.sin(math.radians(a))
            d.line([cx, cy - 4 * s, x, y], fill=c, width=3)
    elif k == 5:
        poli(d, [(cx - 26 * s, cy), (cx - 6 * s, cy + 22 * s), (cx + 30 * s, cy - 24 * s)], p, 7, c)


def escena(nombre, d, capa, u, tl, t, palabras_t):
    """u: progreso 0..1 de la escena; tl: segundos desde que empieza."""
    if nombre == "titulo":
        foco = Image.new("L", (W, H), 0); df = ImageDraw.Draw(foco)
        df.polygon([(CX - 90, 470), (CX + 90, 470), (CX + 260, CY + 200), (CX - 260, CY + 200)], fill=int(70 * ease_out(tl / .6)))
        capa.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), foco.filter(ImageFilter.GaussianBlur(14)))
        suelo(d, CY + 200, ease_out(tl / .5))
        pose = dict(P_ARRIBA) if tl > 1.0 else dict(P_PIE)
        muneco(d, CX, CY + 200 - 6 * back_out(clamp((tl - 1) / .3)), 1.15, pose, 1, B)
        if tl > .25:
            f = fuente(F_BLACK, 84); a = clamp((tl - .25) / .25)
            d.text((CX, 420), "LA REMONTADA.", font=f, fill=gris(a), anchor="mm")
    elif nombre == "reloj":
        reloj(d, CX, CY, 1.0, u, tl)
    elif nombre == "promesas":
        reloj(d, CX - 200, CY, .7, 1, 9)
        for i in range(4):
            a = clamp((tl - .2 - i * .25) / .25); y = CY - 120 + i * 80
            if a <= 0: continue
            rect(d, CX + 40, y - 28, CX + 300, y + 28, a, 4)
            poli(d, [(CX + 64, y - 6), (CX + 220, y - 6)], a, 3, gris(.6)); poli(d, [(CX + 64, y + 9), (CX + 170, y + 9)], a, 3, gris(.6))
            poli(d, [(CX + 30, y + 4), (CX + 310, y - 4)], clamp((tl - 1.3 - i * .18) / .2), 6)
    elif nombre == "casillas":
        n = 7; x0 = CX - 330; y = CY + 40
        suelo(d, y + 70, 1, .35)
        for i in range(n):
            a = clamp((tl - i * .08) / .25); x = x0 + 60 + i * 92
            rect(d, x - 34, y - 34, x + 34, y + 34, a, 4, gris(.55 if i < n - 1 else 1))
        xf = x0 + 60 + 6 * 92
        if tl > .9:
            g = .5 + .5 * math.sin(tl * 6)
            d.rectangle([xf - 30, y - 30, xf + 30, y + 30], fill=(int(60 + 60 * g),) * 3)
            d.text((xf, y), "1", font=fuente(F_BLACK, 44), fill=B, anchor="mm")
        muneco(d, x0 - 30 + 40 * ease_io(u), y + 70, .62, P_PIE, 1, B)
    elif nombre in ("diana", "diana2"):
        x = CX - 120
        circ(d, x, CY, 120, ease_out(tl / .5), 5); circ(d, x, CY, 62, ease_out((tl - .15) / .5), 4)
        for a in range(4):
            ang = math.radians(a * 90 + 20 * tl)
            poli(d, [(x + 95 * math.cos(ang), CY + 95 * math.sin(ang)), (x + 165 * math.cos(ang), CY + 165 * math.sin(ang))], ease_out((tl - .3) / .3), 5)
        d.ellipse([x - 9, CY - 9, x + 9, CY + 9], fill=B)
        bx = CX + 200
        a = ease_out((tl - .4) / .35)
        if a > 0:
            d.rounded_rectangle([bx - 150, CY - 60, bx + 150, CY + 60], 60, outline=gris(a), width=4)
            txt = "LO QUE TOCA" if nombre == "diana" else "CÓMO ME SIENTO"
            d.text((bx, CY), txt, font=fuente(F_BOLD, 30), fill=gris(a), anchor="mm")
            if nombre == "diana2": cruz(d, bx, CY, 70, clamp((tl - .9) / .4))
    elif nombre == "adelantan":
        y = CY + 160; suelo(d, y, 1, .4)
        muneco(d, CX + 60, y, .95, P_PIE, 1, B)
        for i in range(5):
            x = -120 + (tl * 230 - i * 70) % 1400
            if x < 1100: muneco(d, x, y, .55, P_PIE, 1, gris(.55))
        a = ease_out((tl - .1) / .4)
        rect(d, CX - 250, CY - 300, CX - 40, CY - 180, a, 4)
        for j in range(3): poli(d, [(CX - 225, CY - 270 + j * 32), (CX - 90 - 30 * j, CY - 270 + j * 32)], a, 4, gris(.6))
    elif nombre == "camino":
        y = CY + 80
        xs = list(range(100, CX + 260, 46))
        for i, x in enumerate(xs):
            a = clamp(.7 - (tl - .4) * .35 * (1 + (len(xs) - i) / len(xs)))
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=gris(a))
        d.text((240, y - 60), "EL PASADO", font=fuente(F_BOLD, 28), fill=gris(clamp(.6 - (tl - .4) * .3)), anchor="mm")
        poli(d, [(CX + 280, y), (CX + 420, y)], ease_out(tl / .5), 5)
        poli(d, [(CX + 395, y - 18), (CX + 420, y), (CX + 395, y + 18)], ease_out((tl - .4) / .3), 5)
        muneco(d, CX + 280, y, .7, P_PIE, 1, B)
    elif nombre in ("seis", "tarjetas"):
        n = 6; ww, gap = 118, 18; x0 = CX - (n * ww + (n - 1) * gap) / 2; y0 = CY - 80
        for i in range(n):
            a = 1 if nombre == "tarjetas" else clamp((tl - .3 - i * .12) / .3)
            x = x0 + i * (ww + gap)
            rect(d, x, y0, x + ww, y0 + 160, a, 4, gris(.75))
        if nombre == "seis":
            d.text((CX, y0 - 70), "LOS PRÓXIMOS 6 MESES", font=fuente(F_BOLD, 34), fill=gris(clamp((tl - 1) / .4)), anchor="mm")
        else:
            for i, tw in enumerate(palabras_t[:5]):
                p = clamp((t - tw) / .3)
                if p > 0:
                    x = x0 + i * (ww + gap) + ww / 2
                    icono(d, i, x, y0 + 75, 1.0, p)
            p = clamp((t - palabras_t[4] - .6) / .4)
            if p > 0: icono(d, 5, x0 + 5 * (ww + gap) + ww / 2, y0 + 80, 1.1, p)
    elif nombre == "megafono":
        x, y = CX - 180, CY
        poli(d, [(x - 60, y - 30), (x - 20, y - 30), (x + 60, y - 85), (x + 60, y + 85), (x - 20, y + 30), (x - 60, y + 30), (x - 60, y - 30)], ease_out(tl / .5), 5)
        for r in (40, 75):
            a = .5 + .5 * math.sin(tl * 8 - r)
            d.arc([x + 80 - r, y - r, x + 80 + r, y + r], -40, 40, fill=gris(a), width=4)
        cruz(d, x + 20, y, 120, clamp((tl - .9) / .5), 9)
        suelo(d, CY + 170, 1, .35)
        muneco(d, CX + 200, CY + 170, .85, P_PIE, 1, B)
    elif nombre == "brilla":
        suelo(d, CY + 170, 1, .35)
        g = ease_out(tl / 1.4)
        luz = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(luz)
        dl.ellipse([CX - 260, CY - 260, CX + 260, CY + 260], fill=int(90 * g))
        capa.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), luz.filter(ImageFilter.GaussianBlur(70)))
        for k in range(12):
            ang = math.radians(k * 30 + tl * 10)
            r0, r1 = 170, 170 + 110 * g
            d.line([CX + r0 * math.cos(ang), CY - 30 + r0 * math.sin(ang), CX + r1 * math.cos(ang), CY - 30 + r1 * math.sin(ang)], fill=gris(g * .8), width=4)
        muneco(d, CX, CY + 170, 1.1, P_ARRIBA if tl > .8 else P_PIE, 1, B)
    elif nombre == "libro":
        x0, y0, x1, y1 = CX - 300, CY - 180, CX + 300, CY + 160
        a = ease_out(tl / .6)
        rect(d, x0, y0, CX, y1, a, 5); rect(d, CX, y0, x1, y1, a, 5)
        d.text((CX + 150, y0 + 40), "NUEVO", font=fuente(F_BLACK, 30), fill=gris(clamp((tl - .5) / .3)), anchor="mm")
        d.text((CX + 150, y0 + 72), "CAPÍTULO", font=fuente(F_BOLD, 18), fill=gris(clamp((tl - .5) / .3) * .7), anchor="mm")
        for i in range(6):
            x = x0 + 40 + i * 40; y = y1 - 50 - (i * 7 % 23)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=gris(.45 * a))
        pts = [(CX + 30, y1 - 40), (CX + 90, y1 - 70), (CX + 130, y1 - 55), (CX + 190, y1 - 130), (CX + 230, y1 - 110), (CX + 275, y0 + 110)]
        poli(d, pts, clamp((tl - 1.0) / 2.2), 6)
        if tl > 4.6:
            f = fuente(F_BLACK, 80); a2 = clamp((tl - 4.6) / .3)
            d.text((CX, 420), "HAZLO LEGENDARIO.", font=f, fill=gris(a2), anchor="mm")


def reloj(d, cx, cy, s, u, tl):
    w, h = 110 * s, 160 * s
    a = ease_out(tl / .5)
    poli(d, [(cx - w, cy - h), (cx + w, cy - h), (cx + 12 * s, cy), (cx + w, cy + h), (cx - w, cy + h), (cx - 12 * s, cy), (cx - w, cy - h)], a, 5)
    poli(d, [(cx - w - 20 * s, cy - h), (cx + w + 20 * s, cy - h)], a, 7)
    poli(d, [(cx - w - 20 * s, cy + h), (cx + w + 20 * s, cy + h)], a, 7)
    q = clamp(.25 + .6 * u)                         # arena caída
    ht = (h - 14 * s) * (1 - q) ** .5
    if ht > 2:
        wt = ht / h * w
        d.polygon([(cx - wt, cy - ht), (cx + wt, cy - ht), (cx, cy - 6 * s)], fill=gris(.75))
    hb = (h - 14 * s) * q ** .5
    d.polygon([(cx - w * .95, cy + h - 6 * s), (cx + w * .95, cy + h - 6 * s), (cx, cy + h - 6 * s - hb)], fill=gris(.75))
    if u < .98: d.line([cx, cy, cx, cy + h - hb], fill=gris(.6), width=3)


# ---------------- subtítulos ----------------
def subtitulo(d, txt, clave, t0, t1, t):
    pal = txt.split(); f = fuente(F_BOLD, 56); fm = fuente(F_MED, 56)
    pesos = [len(p) + 2 for p in pal]; acc = np.cumsum([0] + pesos) / sum(pesos)
    tiempos = [t0 + (t1 - t0) * a for a in acc[:-1]]
    lineas, act = [], []
    for p in pal:
        prueba = " ".join(act + [p])
        if d.textlength(prueba, font=f) > 860 and act: lineas.append(act); act = [p]
        else: act.append(p)
    lineas.append(act)
    y = 1180 - (len(lineas) - 1) * 34; i = 0
    for ln in lineas:
        tw = sum(d.textlength(p + " ", font=f if p in clave else fm) for p in ln)
        x = CX + 20 - tw / 2
        for p in ln:
            ff = f if p in clave else fm
            a = clamp((t - tiempos[i]) / .12)
            if a > 0:
                d.text((x, y), p, font=ff, fill=gris(a) if p in clave else gris(a * .82), anchor="lm")
                if p in clave:
                    wv = d.textlength(p.strip(".,"), font=ff)
                    d.line([x, y + 34, x + wv * clamp((t - tiempos[i]) / .25), y + 31], fill=B, width=4)
            x += d.textlength(p + " ", font=ff); i += 1
        y += 74
    return tiempos


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    esc, trozos, DUR = voz(P)
    print("DUR", round(DUR, 2), [round(a, 2) for a, _ in esc])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - .5 * (((xx - W / 2) / W) ** 2 + ((yy - CY) / (H * .55)) ** 2), .45, 1)[..., None]

    def fotograma(t):
        k = max(i for i in range(len(esc)) if i == 0 or t >= esc[i][0] - .15)
        t0, t1 = esc[k]; fin = esc[k + 1][0] - .15 if k + 1 < len(esc) else DUR
        tl = t - (t0 - .15); u = clamp(tl / (fin - t0 + .15))
        capa = Image.new("RGB", (W, H), (6, 6, 7)); d = ImageDraw.Draw(capa)
        txt, clave, nombre = GUION[k]
        tiempos = subtitulo(d, txt, clave, t0, t1, t)
        claves_t = [tw for tw, p in zip(tiempos, txt.split()) if p in clave]
        dib = Image.new("RGB", (W, H), (0, 0, 0)); dd = ImageDraw.Draw(dib)
        escena(nombre, dd, dib, u, tl, t, claves_t)
        z = 1 + .03 * u
        if z > 1.001:
            ww, hh = W / z, H / z
            dib = dib.crop((CX - CX / z, CY - CY / z, CX - CX / z + ww, CY - CY / z + hh)).resize((W, H), Image.BICUBIC)
        brillo = dib.filter(ImageFilter.GaussianBlur(14))
        entra = 1 if k == 0 else clamp(tl / .15)
        arr = np.asarray(capa, np.float32) + (np.asarray(dib, np.float32) + np.asarray(brillo, np.float32) * .45) * entra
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
    golpe = leer(SFX / "sub_drop_1.mp3"); sw = leer(SFX / "whoosh_deep_1.mp3")
    poner(fx, golpe, .2, .5); poner(fx, golpe, esc[-1][0] + 4.4, .5)
    for t0, _ in esc[1:]: poner(fx, sw, t0 - .3, .12)
    # música: pad oscuro + piano lento en La menor
    mu = np.zeros(N, np.float32)
    def nota(f, t0, durn, gn):
        n_ = int(durn * sr); x = np.arange(n_) / sr
        y = (np.sin(2 * np.pi * f * x) + .35 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 1.3) * np.clip(x / .005, 0, 1)
        poner(mu, y.astype(np.float32), t0, gn)
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 220.0, 261.63)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 293.66))]
    b = 0; t0 = 0.
    while t0 < DUR:
        r, ac = prog[b % 4]; nota(r, t0, 3.2, .5)
        for e, f in enumerate(ac): nota(f * 2, t0 + .45 * e, 2.6, .16)
        t0 += 3.2; b += 1
    pad = sum(g * np.sin(2 * np.pi * f * tt + g) for f, g in ((55, .35), (82.4, .15), (110, .12)))
    mu += (pad * .3 * (1 + .3 * np.sin(tt * .7))).astype(np.float32)
    mu *= np.clip(tt / 1.0, 0, 1) * np.clip((DUR - tt) / 1.0, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(vz + mu * .18 + fx * .5, "mezcla.wav"); wav2 = escribir(vz + fx * .5, "mezcla-sin-musica.wav")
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
    fotograma(1.6).save(P / "portada.jpg", quality=92)
    mudo.unlink()


if __name__ == "__main__":
    main()
