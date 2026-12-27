#!/usr/bin/env python3
"""Formato viral «frase en el periódico» copiado del original (@wolf11bl1111, 1,3 M):
una página distinta cada 2 fotogramas (~15 por segundo), la frase resaltada SIEMPRE en el mismo
sitio de la pantalla, mezcla de primeros planos de texto, portadas con cabecera y citas en negrita.
Fundido a negro al final. ~9,4 s, sin voz.

  python herramienta/truco/render_flash_periodico.py proyectos/empieza-hoy "Empieza hoy" [--prueba 0,1,2]
"""
import random, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, clamp

FD = "/usr/share/fonts/truetype/"
SERIF = [FD + "liberation/LiberationSerif-Regular.ttf", FD + "dejavu/DejaVuSerif.ttf", FD + "freefont/FreeSerif.ttf"]
SERIF_B = [FD + "liberation/LiberationSerif-Bold.ttf", FD + "dejavu/DejaVuSerif-Bold.ttf", FD + "freefont/FreeSerifBold.ttf"]
SERIF_I = [FD + "liberation/LiberationSerif-Italic.ttf", FD + "freefont/FreeSerifItalic.ttf"]
SERIF_BI = [FD + "liberation/LiberationSerif-BoldItalic.ttf", FD + "freefont/FreeSerifBoldItalic.ttf"]
SANS_B = [FD + "dejavu/DejaVuSans-Bold.ttf", FD + "liberation/LiberationSans-Bold.ttf"]
RELLENO = ("Un vecino aseguró que el perro estaba bien. Nadie pidió explicaciones. La reunión se aplazó tres veces y "
           "después se olvidó. El ayuntamiento confirmó que la farola seguía en su sitio. Varios testigos no vieron nada "
           "y se fueron a comer. Una furgoneta circulaba a velocidad normal. El portavoz sonrió y no añadió nada. "
           "La investigación continúa, aparentemente. El martes fue bastante parecido al lunes. El autobús llegó "
           "con cuatro minutos de retraso. Un hombre del barrio afirma que siempre lo supo. Los expertos recomiendan "
           "mantener la calma. La tienda abrió a su hora. Se espera que mañana ocurra algo parecido. La estatua fue "
           "retirada y nadie la echó de menos. El informe tiene diecinueve páginas y no resuelve nada. Doce personas "
           "presentaron una queja. El permiso había caducado en 2019. La cámara lo grabó todo, pero no salía nada. ").split()
CABECERAS = ["EL VECINO ALARMADO", "DIARIO DE NADA", "LA GACETA INNECESARIA", "EL OBSERVADOR NERVIOSO",
             "NOTICIAS DE AYER", "EL HERALDO TRANQUILO", "LA VOZ DEL PORTAL", "EL ECO DEL BARRIO", "CRÓNICA LENTA"]
FIRMAS = ["Por la Redacción de Guardia", "Por Alguien Con Grabadora", "Desde un aparcamiento", "Por el Becario de Turno",
          "Anónimo (no es de los nuestros)", "Unidad de Fuentes Dudosas"]
TITULARES_ANTES = ["El alcalde lo niega:", "Fuentes confirman:", "Última hora:", "El vecino insiste:", "Lo dijo claro:", ""]
TITULARES_DESPUES = [", dice el informe", ". Nadie dimite", ", aseguran", " y se marcha", ", sin más detalles", ""]
AMARILLO = (255, 221, 30)
TINTA = (30, 27, 22)
FY = 960                 # altura fija de la frase en pantalla
FRAMES_POR_PAGINA = 2
WEB = "--web" in sys.argv    # estilo artículo web (viral «Nacido para ganar»): blanco, sin serifa, desenfoque
if WEB:
    SERIF = [FD + "dejavu/DejaVuSans.ttf", FD + "liberation/LiberationSans-Regular.ttf"]
    SERIF_I = SERIF
    SERIF_B = [FD + "dejavu/DejaVuSans-Bold.ttf", FD + "liberation/LiberationSans-Bold.ttf"]
    SERIF_BI = SERIF_B
    FRAMES_POR_PAGINA = 3
    AMARILLO = (255, 238, 90)
    TINTA = (22, 22, 24)
    RELLENO = ("Los atletas que llegan lejos no esperan al momento perfecto. La disciplina se construye con pequeñas "
               "decisiones diarias. Coaches de todo el mundo coinciden en lo mismo. El hábito empieza siendo incómodo "
               "y termina siendo parte de ti. Nadie ve las horas de entrenamiento en silencio. Un nuevo movimiento "
               "global de mentalidad crece cada día. La motivación se acaba; la constancia no. Los emprendedores de "
               "éxito repiten una idea sencilla. El progreso no es lineal, pero es acumulativo. La historia de quienes "
               "lo consiguieron empieza igual que la tuya. El miedo nunca desaparece del todo. Cada día cuenta. ").split()
    CABECERAS = ["Inicio / Mentalidad", "Inicio / Deporte", "Blog · Hábitos", "Artículo · Disciplina", "Inicio / Emprendimiento"]
    FIRMAS = ["Lectura de 4 minutos", "Actualizado hace 2 días", "Por el equipo editorial", "Artículo destacado"]
    TITULARES_ANTES = ["Lo que nadie te dice:", "Los atletas lo saben:", "Un hábito global:", "La regla de oro:", ""]
    TITULARES_DESPUES = [" y no mañana", ": la mentalidad", " lo cambia todo", ", dicen los expertos", ""]
DUR = 9.4
FUNDIDO = (7.6, 9.1)


def F(lista, size, rnd): return ImageFont.truetype(rnd.choice(lista), size)


def palabras(rnd, n):
    i = rnd.randint(0, len(RELLENO) - 1)
    return [RELLENO[(i + k) % len(RELLENO)] for k in range(n)]


def linea_libre(d, x, y, f, rnd, color=TINTA, xmax=W + 200):
    for p in palabras(rnd, 40):
        d.text((x, y), p, font=f, fill=color)
        x += d.textlength(p + " ", font=f)
        if x > xmax: break


def linea_frase(d, px, y, f, frase, rnd, antes="", despues=None, fill=TINTA):
    """Dibuja una línea con la frase resaltada empezando en px (texto antes y después)."""
    asc, desc = f.getmetrics()
    top = y - (asc + desc) / 2
    # texto antes, hacia la izquierda
    pref = antes if antes else " ".join(palabras(rnd, 8))
    w_pref = d.textlength(pref + " ", font=f)
    d.text((px - w_pref, top), pref, font=f, fill=fill)
    if WEB:
        f = ImageFont.truetype(SERIF_B[0], f.size); asc, desc = f.getmetrics(); top = y - (asc + desc) / 2
    wv = d.textlength(frase, font=f)
    d.rectangle([px - 8, top + asc * .12, px + wv + 8, top + asc + desc * .75], fill=AMARILLO)
    d.text((px, top), frase, font=f, fill=fill)
    suf = despues if despues is not None else " ".join(palabras(rnd, 10))
    sep = "" if suf[:1] in ",.:;”»" else " "
    suf = suf.lstrip() if sep == "" else suf
    d.text((px + wv + 8 + d.textlength(sep, font=f), top), suf, font=f, fill=fill)
    return top, asc + desc


def papel(rnd):
    if WEB:
        g = int(rnd.uniform(242, 250)); return Image.new("RGB", (W, H), (g, g, g))
    base = np.array([rnd.uniform(232, 242), rnd.uniform(228, 236), rnd.uniform(208, 220)], np.float32)
    return Image.new("RGB", (W, H), tuple(int(v) for v in base))


def pagina_cuerpo(k, frase, rnd):
    """Primer plano de texto: letra grande, líneas cortadas por los bordes."""
    im = papel(rnd); d = ImageDraw.Draw(im)
    size = rnd.choice([78, 84, 90, 96]); f = F(SERIF if rnd.random() < .8 else SERIF_I, size, rnd)
    lh = int(size * rnd.uniform(1.6, 1.8))
    px = rnd.choice([rnd.randint(30, 90), rnd.randint(150, 420)])
    x0 = -rnd.randint(0, 260)
    top, _ = linea_frase(d, px, FY, f, frase, rnd)
    for sgn in (-1, 1):
        y = top + sgn * lh; hueco = rnd.randint(2, 5)
        while -lh < y < H + lh:
            linea_libre(d, x0 + rnd.randint(-10, 10), y, f, rnd)
            y += sgn * lh
            hueco -= 1
            if hueco == 0 and rnd.random() < .5: y += sgn * lh // 2
    return im


def pagina_portada(k, frase, rnd):
    """Página de lejos: cabecera, fecha, titular con la frase, firma y columnas pequeñas."""
    im = papel(rnd); d = ImageDraw.Draw(im)
    hs = rnd.choice([100, 110, 120]); fh = F(SERIF_B, hs, rnd)
    px = rnd.randint(40, 120)
    antes = rnd.choice(TITULARES_ANTES)
    if antes:
        top, alto = linea_frase(d, px, FY, fh, frase, rnd, antes="", despues=rnd.choice(TITULARES_DESPUES))
        d.rectangle([0, top - alto - 10, W, top - 2], fill=im.getpixel((5, 5)))
        d.text((px, top - alto * 1.05), antes, font=fh, fill=TINTA)
        y_tit = top - alto * 1.05
    else:
        top, alto = linea_frase(d, px, FY, fh, frase, rnd, antes="", despues=rnd.choice(TITULARES_DESPUES))
        y_tit = top
    # tapa el texto previo a la izquierda de la frase (titular empieza en la frase)
    d.rectangle([0, top - 4, px - 12, top + alto + 4], fill=im.getpixel((5, 5)))
    # cabecera encima
    fm = F(SANS_B, rnd.choice([44, 50]), rnd); fs = F(SERIF, 30, rnd)
    yc = y_tit - rnd.randint(120, 260)
    d.line([0, y_tit - 30, W, y_tit - 30], fill=TINTA, width=3)
    d.text((px, yc), rnd.choice(CABECERAS), font=fm, fill=TINTA)
    d.text((px, yc + 50), f"{rnd.choice(['LUN', 'MAR', 'MIÉ', 'JUE', 'VIE', 'SÁB'])} · {rnd.randint(1, 28)} "
           f"{rnd.choice(['ENE', 'MAR', 'JUN', 'OCT', 'NOV', 'DIC'])} {rnd.randint(1994, 2019)} · VOL. {rnd.randint(100, 900)} Nº {rnd.randint(1, 400)}",
           font=fs, fill=(90, 85, 75))
    fb = F(SERIF, 40, rnd); lh = 60
    y = yc - lh * 1.4
    while y > -lh:
        linea_libre(d, px, y, fb, rnd, xmax=W + 100); y -= lh
    # firma y cuerpo debajo
    fi = F(SERIF_I, 38, rnd)
    yb = top + alto + 30
    d.text((px, yb), rnd.choice(FIRMAS), font=fi, fill=(70, 65, 58))
    y = yb + 80
    while y < H + lh:
        linea_libre(d, px, y, fb, rnd, xmax=W + 100); y += lh
        if rnd.random() < .07: y += lh
    return im


def pagina_cita(k, frase, rnd):
    """Cita en negrita o cursiva negrita, varias líneas, la frase en una de ellas."""
    im = papel(rnd); d = ImageDraw.Draw(im)
    size = rnd.choice([96, 104, 112]); f = F(SERIF_B if rnd.random() < .5 else SERIF_BI, size, rnd)
    lh = int(size * 1.28)
    px = rnd.randint(40, 110)
    abre = rnd.random() < .5
    top, alto = linea_frase(d, px + (d.textlength("“", font=f) if abre else 0), FY, f, frase, rnd, antes="“" if abre else "",
                            despues=rnd.choice([" lo dijo", "”, insisten", " y punto”", " o nunca”", "”"]))
    d.rectangle([0, top - 4, px - 6, top + alto + 4], fill=im.getpixel((5, 5)))
    if abre:
        d.text((px, top), "“", font=f, fill=TINTA)
    pal = palabras(rnd, 40)
    n_ant = rnd.randint(0, 2)
    for j in range(n_ant):
        y = top - (n_ant - j) * lh
        t = ("“" if j == 0 else "") + " ".join(pal[j * 3:j * 3 + 3])
        d.text((px, y), t, font=f, fill=TINTA)
    for j in range(rnd.randint(1, 2)):
        d.text((px, top + (j + 1) * lh), " ".join(pal[10 + j * 3:13 + j * 3]) + ("”" if j else ""), font=f, fill=TINTA)
    fb = F(SERIF, rnd.choice([38, 42]), rnd)
    for y in list(range(int(top - (n_ant + 1) * lh - 50), -70, -60)) + list(range(int(top + 4 * lh), H + 70, 60)):
        linea_libre(d, px, y, fb, rnd, xmax=W + 100)
    return im


def acabado(im, rnd, yy, xx):
    if WEB:
        borr = im.filter(ImageFilter.GaussianBlur(rnd.uniform(7, 11)))
        banda = rnd.uniform(90, 150)
        m = Image.fromarray((np.clip((np.abs(yy[:, :1] - FY) - banda) / 160, 0, 1) * 255).astype(np.uint8).repeat(W, 1))
        im = Image.composite(borr, im, m)
        arr = np.asarray(im, np.float32)
        return arr * np.clip(1 - .18 * (((xx - W / 2) / W) ** 2 + ((yy - FY) / H) ** 2), .8, 1)[..., None]
    if rnd.random() < .35:
        im = im.filter(ImageFilter.GaussianBlur(rnd.uniform(.4, 1.0)))
    arr = np.asarray(im, np.float32)
    cx, cy = W / 2 + rnd.uniform(-120, 120), H / 2 + rnd.uniform(-200, 200)
    vig = np.clip(1 - rnd.uniform(.35, .55) * (((xx - cx) / (W * .75)) ** 2 + ((yy - cy) / (H * .6)) ** 2), .3, 1)[..., None]
    arr = arr * vig * np.array([1.0, .985, .94], np.float32)
    return arr


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    frase = sys.argv[2]
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tipos = [pagina_cuerpo] * 5 + [pagina_portada] * 3 + [pagina_cita] * 2
    n_pag = int(DUR * FPS / FRAMES_POR_PAGINA) + 1
    paginas = []
    for k in range(min(n_pag, 80)):
        rnd = random.Random(1000 + k)
        paginas.append(acabado(rnd.choice(tipos)(k, frase, rnd), rnd, yy, xx))
    orden = [k % len(paginas) for k in range(n_pag)]
    grano = np.random.default_rng(5)

    def fotograma(t, n):
        arr = paginas[orden[n // FRAMES_POR_PAGINA]].copy()
        arr += grano.normal(0, 4, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)
        if t > FUNDIDO[0]:
            arr *= .08 + .92 * (1 - clamp((t - FUNDIDO[0]) / (FUNDIDO[1] - FUNDIDO[0]))) ** 1.5
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    if prueba:
        (P / "revision").mkdir(exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((270, 480)) for t in prueba]
        hj = Image.new("RGB", (270 * len(ims), 480))
        for k, x in enumerate(ims): hj.paste(x, (270 * k, 0))
        hj.save(P / "revision" / "prueba.jpg", quality=88)
        print(P / "revision" / "prueba.jpg"); return

    # ---------- audio: entrada tensa y golpe (drop) a mitad, como el sonido del original ----------
    sr = 48000; N = int(DUR * sr) + sr; tt = np.arange(N) / sr
    rng = np.random.default_rng(2)
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    def poner(buf, x, t0, g):
        i0 = int(t0 * sr)
        if i0 >= N or i0 < 0: return
        x = x[:N - i0] * g; buf[i0:i0 + len(x)] += x
    DROP = 4.8
    fx = np.zeros(N, np.float32)
    poner(fx, leer(SFX / "whoosh_fast_1.mp3"), 0, .4)
    poner(fx, leer(SFX / "riser_1.mp3")[: int(2.5 * sr)], DROP - 2.5, .35)
    poner(fx, leer(SFX / "sub_drop_1.mp3"), DROP, .8)
    poner(fx, leer(SFX / "impact_hit_1.mp3"), DROP, .5)
    mu = np.zeros(N, np.float32)
    bpm = 140; beat = 60 / bpm
    t0 = 0.; c = 0
    while t0 < DUR:
        n_ = int(.4 * sr); x = np.arange(n_) / sr
        if t0 >= DROP - .01:
            kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-x * 25)) / sr) * np.exp(-x * 6)
            if c % 2 == 0: poner(mu, kick.astype(np.float32), t0, .9)
            if c % 4 == 2:
                n2 = int(.15 * sr); poner(mu, (rng.normal(0, 1, n2) * np.exp(-np.arange(n2) / sr * 30)).astype(np.float32), t0, .35)
        n3 = int(.03 * sr)
        poner(mu, (np.diff(rng.normal(0, 1, n3 + 1)) * np.exp(-np.arange(n3) / sr * 120)).astype(np.float32), t0 + beat / 2, .08)
        t0 += beat; c += 1
    bajo = np.zeros(N, np.float32)
    for i, (f0, t1) in enumerate(((55, 0), (49, 2 * 8 * beat), (55, 4 * 8 * beat), (41.2, 6 * 8 * beat))):
        m = (tt >= t1)
        bajo[m] = np.sin(2 * np.pi * f0 * tt[m]) * .5 + np.sin(4 * np.pi * f0 * tt[m]) * .2
    env = np.where(tt < DROP, .25, .6)
    mu += (bajo * env).astype(np.float32)
    campana = np.sin(2 * np.pi * 880 * tt) * np.exp(-((tt % (4 * beat)) * 4))
    mu += (campana * .06).astype(np.float32)
    fade = np.clip(1 - (tt - FUNDIDO[0]) / (FUNDIDO[1] - FUNDIDO[0] + .3), 0, 1)
    mu *= fade; fx *= np.clip(fade + .2, 0, 1)
    def escribir(sig, nombre):
        sig = sig[:int(DUR * sr)]; sig = sig / max(np.abs(sig).max(), 1e-6) * .93
        wav = P / nombre
        with wave.open(str(wav), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes((sig * 32767).astype(np.int16).tobytes())
        return wav
    wav1 = escribir(mu * .7 + fx * .6, "mezcla.wav"); wav2 = escribir(fx * .6 + 1e-4 * np.sin(tt), "mezcla-sin-musica.wav")
    mudo = P / "video-mudo.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
    pr.stdin.close(); pr.wait()
    for wav, out in ((wav1, "video.mp4"), (wav2, "video-sin-musica.mp4")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(P / out)], check=True)
        print(P / out)
    fotograma(1.0, 30).save(P / "portada.jpg", quality=92)
    mudo.unlink()


if __name__ == "__main__":
    main()
