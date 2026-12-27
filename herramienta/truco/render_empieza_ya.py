#!/usr/bin/env python3
"""«Empieza ya» — versión en español del viral de Money Scaled (173k likes): voz grave en off,
dibujos de líneas blancas en perspectiva (escalera, reloj, calendario, muro, caída, cima) y
UNA palabra cada vez en el centro. ~45 s.

  python herramienta/truco/render_empieza_ya.py proyectos/empieza-ya [--prueba 0,5,10]
"""
import math, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from render_truco import W, H, FPS, SFX, F_BLACK, fuente, clamp, ease_out, ease_io, back_out
from render_movil import muneco, P_PIE, P_ARRIBA, P_AGACHA, mezcla_pose
from render_remontada import VOZ, B, poli, rect, circ, gris, cruz

CX, CY = 520, 780
GUION = [
    ("Podemos quedarnos aquí… o podemos subir.", "escalera"),
    ("¿Es que no lo entiendes?", "escalera2"),
    ("¿No estás cansado de vivir la misma vida de siempre que vive todo el mundo?", "rueda"),
    ("¿Y no te da miedo vivir así el resto de tu vida?", "reloj"),
    ("Así que más vale que empieces ya.", "reloj2"),
    ("Y no es «empiezo mañana».", "cal1"),
    ("No es «empiezo la semana que viene».", "cal2"),
    ("No es «empiezo el mes que viene».", "cal3"),
    ("Tienes que empezar ya. ¿Por qué?", "rompe"),
    ("Porque siempre va a haber problemas.", "muro1"),
    ("Siempre va a haber obstáculos.", "muro2"),
    ("Siempre va a haber algo en medio.", "muro3"),
    ("Así que más vale que empieces ya.", "muro4"),
    ("¿Sabes qué está bien? Fallar.", "cae"),
    ("Fallar está bien. Deberías fallar.", "cae2"),
    ("Tu objetivo debería ser fallar todo lo posible…", "salta"),
    ("para que al final tengas éxito.", "salta2"),
    ("Pero ¿sabes qué no está bien?", "cima0"),
    ("No intentarlo.", "cima"),
]
PAUSA = .3
ZS = 62


def voz(P):
    from piper import PiperVoice, SynthesisConfig
    v = PiperVoice.load(str(VOZ))
    cfg = SynthesisConfig(length_scale=1.0, noise_scale=.6, noise_w_scale=.7)
    sr = 44100; trozos = []; t = .5; esc = []
    for k, (txt, _) in enumerate(GUION):
        raw = P / f"voz_{k}.wav"
        with wave.open(str(raw), "wb") as w: v.synthesize_wav(txt.replace("«", "").replace("»", ""), w, syn_config=cfg)
        grave = P / f"voz_{k}_g.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                        "asetrate=22050*0.87,aresample=44100,atempo=1.1,silenceremove=start_periods=1:start_threshold=-45dB,"
                        "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "equalizer=f=110:t=q:w=1:g=5,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80",
                        "-ar", str(sr), "-ac", "1", str(grave)], check=True)
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(grave), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        raw.unlink(); grave.unlink()
        esc.append((t, t + len(x) / sr)); trozos.append((t, x))
        t += len(x) / sr + PAUSA + (.5 if k in (0, 4, 8, 12, 17) else 0)
    return esc, trozos, t + 1.8


# --------- perspectiva isométrica ---------
def iso(x, y, z, s=1.0, ox=CX, oy=CY):
    return (ox + (x - y) * .866 * s, oy + (x + y) * .5 * s - z * s)


def caja(d, x, y, z, a, b, c, p=1, w=4, col=B, s=1., ox=CX, oy=CY):
    P = lambda X, Y, Z: iso(X, Y, Z, s, ox, oy)
    caras = [[P(x, y + b, z), P(x + a, y + b, z), P(x + a, y + b, z + c), P(x, y + b, z + c), P(x, y + b, z)],
             [P(x + a, y, z), P(x + a, y + b, z), P(x + a, y + b, z + c), P(x + a, y, z + c), P(x + a, y, z)],
             [P(x, y, z + c), P(x + a, y, z + c), P(x + a, y + b, z + c), P(x, y + b, z + c), P(x, y, z + c)]]
    for cara in caras:
        d.polygon(cara[:4], fill=(6, 6, 7))
        poli(d, cara, p, w, col)


def escalera(d, p, n=9, ox=CX - 60, oy=CY + 260, s=1.0):
    for i in range(n):
        if p * n < i: break
        caja(d, i * 46, 0, 0, 46, 150, (i + 1) * ZS, clamp(p * n - i), 3, B, s, ox, oy)


def escena(nombre, d, capa, u, tl):
    if nombre in ("escalera", "escalera2"):
        escalera(d, 1 if nombre == "escalera2" else ease_out(tl / 1.4), 9, CX - 150, CY + 150)
        base = iso(-40, 75, 0, 1, CX - 150, CY + 150)
        for i in range(4):
            muneco(d, base[0] - 60 - i * 55, base[1] + 30 + (i % 2) * 22, .5, P_PIE, 1, gris(.5))
        k = clamp((tl - .6) / 2.5) if nombre == "escalera" else 1
        k = k if nombre == "escalera" else clamp(.4 + .6 * u)
        paso = k * 8
        pos = iso(paso * 46 + 23, 75, (int(paso) + 1) * ZS, 1, CX - 150, CY + 150)
        muneco(d, pos[0], pos[1], .5, P_PIE, 1, B)
    elif nombre == "rueda":
        r = 180
        circ(d, CX, CY, r, ease_out(tl / .6), 5)
        for i in range(8):
            ang = math.radians(i * 45 + tl * 60)
            d.line([CX, CY, CX + r * math.cos(ang), CY + r * math.sin(ang)], fill=gris(.5), width=3)
        ang = math.radians(-90)
        muneco(d, CX, CY - r, .55, mezcla_pose(P_PIE, P_AGACHA, .5 + .5 * math.sin(tl * 9)), 1, B)
        for i in range(4):
            x = 140 + i * 230
            muneco(d, x, CY + 340, .4, mezcla_pose(P_PIE, P_AGACHA, .5 + .5 * math.sin(tl * 9 + i)), 1, gris(.4))
    elif nombre in ("reloj", "reloj2"):
        r = 230 if nombre == "reloj" else 300
        circ(d, CX, CY, r, ease_out(tl / .5) if nombre == "reloj" else 1, 9)
        for i in range(12):
            a = math.radians(i * 30)
            d.line([CX + (r - 30) * math.cos(a), CY + (r - 30) * math.sin(a), CX + (r - 8) * math.cos(a), CY + (r - 8) * math.sin(a)], fill=B, width=6 if i % 3 == 0 else 3)
        vel = 2.0 if nombre == "reloj" else 6.0
        am = math.radians(-90 + 360 * (tl * vel / 6)); ah = math.radians(-90 + 30 * tl * vel / 6)
        d.line([CX, CY, CX + (r * .8) * math.cos(am), CY + (r * .8) * math.sin(am)], fill=B, width=7)
        d.line([CX, CY, CX + (r * .5) * math.cos(ah), CY + (r * .5) * math.sin(ah)], fill=B, width=11)
        d.ellipse([CX - 14, CY - 14, CX + 14, CY + 14], fill=B)
        if nombre == "reloj":
            muneco(d, CX, CY + r + 200, .6, P_PIE, 1, B)
    elif nombre in ("cal1", "cal2", "cal3"):
        n = {"cal1": 1, "cal2": 7, "cal3": 30}[nombre]
        x0, y0 = CX - 240, CY - 220
        rect(d, x0, y0, x0 + 480, y0 + 420, 1, 6)
        d.rectangle([x0, y0, x0 + 480, y0 + 70], fill=(40, 40, 42)); rect(d, x0, y0, x0 + 480, y0 + 70, 1, 6)
        for k in (120, 360): d.rounded_rectangle([x0 + k - 10, y0 - 30, x0 + k + 10, y0 + 20], 8, outline=B, width=5)
        for i in range(35):
            cx_, cy_ = x0 + 40 + (i % 7) * 66, y0 + 110 + (i // 7) * 66
            d.rectangle([cx_ - 22, cy_ - 22, cx_ + 22, cy_ + 22], outline=gris(.4), width=2)
            if i < n:
                pp = clamp((tl * (1 if n == 1 else 6 if n == 7 else 18) - i) / 1.0) if n > 1 else clamp((tl - .3) / .4)
                cruz(d, cx_, cy_, 18, pp, 4)
        lab = {"cal1": "MAÑANA", "cal2": "LA SEMANA QUE VIENE", "cal3": "EL MES QUE VIENE"}[nombre]
        d.text((CX, y0 + 35), lab, font=fuente(F_BLACK, 30), fill=B, anchor="mm")
    elif nombre == "rompe":
        r = 300
        rng = np.random.default_rng(4)
        k = ease_out(clamp((tl - .5) / 1.2))
        for i in range(90):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, r)
            x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
            dx, dy = math.cos(a) * (200 + rr) * k, math.sin(a) * (200 + rr) * k
            l = rng.uniform(10, 34); b2 = rng.uniform(0, math.pi) + k * rng.uniform(-3, 3)
            d.line([x + dx, y + dy, x + dx + l * math.cos(b2), y + dy + l * math.sin(b2)], fill=gris(1 - .5 * k), width=3)
        if k < .05:
            circ(d, CX, CY, r, 1, 9)
    elif nombre.startswith("muro"):
        n = int(nombre[-1])
        y = CY + 230
        d.line([60, y, 980, y], fill=gris(.4), width=3)
        if n < 4:
            for i in range(n):
                x = 300 + i * 220
                h = 260 + i * 70
                rect(d, x, y - h, x + 70, y, ease_out(tl / .4) if i == n - 1 else 1, 5)
                d.rectangle([x + 3, y - h + 3, x + 67, y - 3], fill=(20, 20, 22))
            muneco(d, 160 + 30 * ease_io(u), y, .62, P_PIE, 1, B)
        else:
            x = CX + 60; h = 520
            k = clamp((tl - .4) / 1.4)
            d.rectangle([x, y - h, x + 120, y], fill=(20, 20, 22)); rect(d, x, y - h, x + 120, y, 1, 6)
            rng = np.random.default_rng(1)
            for i in range(int(14 * k)):
                pts = [(x + 4, y - 300 + rng.uniform(-40, 40))]
                for j in range(4): pts.append((pts[-1][0] + rng.uniform(20, 40), pts[-1][1] + rng.uniform(-70, 70)))
                poli(d, pts, 1, 3)
            muneco(d, x - 70, y, .9, dict(P_PIE, e1=(36, -150), h1=(78, -150), e2=(36, -120), h2=(78, -126)), 1, B)
    elif nombre in ("cae", "cae2"):
        y = CY + 230
        d.line([60, y, 980, y], fill=gris(.4), width=3)
        if nombre == "cae":
            caida = ease_io(clamp((tl - .6) / .6))
            muneco(d, CX, y, .9, mezcla_pose(P_PIE, P_AGACHA, caida), 1, B)
        else:
            k = clamp((tl - .3) / 1.4)
            muneco(d, CX, y, .9, mezcla_pose(P_AGACHA, P_PIE, ease_io(k)), 1, B)
            for i in range(3):
                x = 180 + i * 120
                muneco(d, x, y, .5, P_AGACHA, 1, gris(.35))
    elif nombre in ("salta", "salta2"):
        escalera(d, 1, 7, CX - 190, CY + 190, 1.15)
        k = (tl if nombre == "salta" else tl + 3) * .9
        i = min(int(k), 6); f = k - int(k)
        if i < 6:
            a = iso(i * 46 + 23, 75, (i + 1) * ZS, 1.15, CX - 190, CY + 190); b = iso((i + 1) * 46 + 23, 75, (i + 2) * ZS, 1.15, CX - 190, CY + 190)
            x = a[0] + (b[0] - a[0]) * f; yy = a[1] + (b[1] - a[1]) * f - 90 * math.sin(math.pi * f)
            for j in range(1, 5):
                fj = max(0, f - j * .06)
                d.ellipse([a[0] + (b[0] - a[0]) * fj - 3, a[1] + (b[1] - a[1]) * fj - 90 * math.sin(math.pi * fj) - 60 - 3,
                           a[0] + (b[0] - a[0]) * fj + 3, a[1] + (b[1] - a[1]) * fj - 90 * math.sin(math.pi * fj) - 60 + 3], fill=gris(.5 - j * .1))
        else:
            x, yy = iso(6 * 46 + 23, 75, 7 * ZS, 1.15, CX - 190, CY + 190)
        muneco(d, x, yy, .5, P_AGACHA if 0 < f < .25 else P_PIE, 1, B)
    elif nombre in ("cima0", "cima"):
        top = iso(8 * 46 + 23, 75, 9 * ZS + 150, 1, CX - 190, CY + 160)
        escalera(d, 1, 9, CX - 190, CY + 160, 1.0)
        g = ease_out(tl / 1.2) if nombre == "cima" else .25
        luz = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(luz)
        dl.ellipse([top[0] - 200, top[1] - 200, top[0] + 200, top[1] + 200], fill=int(140 * g))
        capa.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), luz.filter(ImageFilter.GaussianBlur(60)))
        for k in range(16):
            ang = math.radians(k * 22.5 + tl * 15)
            r1 = 40 + 160 * g * (1 if k % 2 else .6)
            d.line([top[0], top[1], top[0] + r1 * math.cos(ang), top[1] + r1 * math.sin(ang)], fill=gris(.5 + .5 * g), width=3)
        d.polygon([(top[0] + 34 * math.cos(math.radians(a * 45)) * (1 if a % 2 == 0 else .4), top[1] + 34 * math.sin(math.radians(a * 45)) * (1 if a % 2 == 0 else .4)) for a in range(8)], fill=B)
        base = iso(-40, 75, 0, 1, CX - 190, CY + 160)
        muneco(d, base[0] - 60, base[1] + 20, .55, P_PIE, 1, gris(.7))


def main():
    P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True)
    prueba = None
    if "--prueba" in sys.argv:
        prueba = [float(x) for x in sys.argv[sys.argv.index("--prueba") + 1].split(",")]
    esc, trozos, DUR = voz(P)
    print("DUR", round(DUR, 2), [round(a, 2) for a, _ in esc])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - .5 * (((xx - W / 2) / W) ** 2 + ((yy - CY) / (H * .55)) ** 2), .45, 1)[..., None]
    fpal = fuente(F_BLACK, 76)
    estrellas = [(np.random.default_rng(9).uniform(0, W, 120)), (np.random.default_rng(10).uniform(250, 1400, 120))]

    def fotograma(t):
        k = max(i for i in range(len(esc)) if i == 0 or t >= esc[i][0] - .15)
        t0, t1 = esc[k]; fin = esc[k + 1][0] - .15 if k + 1 < len(esc) else DUR
        tl = t - (t0 - .15); u = clamp(tl / (fin - t0 + .15))
        txt, nombre = GUION[k]
        base = Image.new("RGB", (W, H), (6, 6, 7)); db = ImageDraw.Draw(base)
        for x, y in zip(*estrellas):
            a = .15 + .1 * math.sin(t * 2 + x)
            db.point((x, y), fill=gris(a))
        dib = Image.new("RGB", (W, H), (6, 6, 7)); dd = ImageDraw.Draw(dib)
        escena(nombre, dd, dib, u, tl if k else tl - .15)
        z = 1 + .04 * u
        dib = dib.crop((CX - CX / z, CY - CY / z, CX - CX / z + W / z, CY - CY / z + H / z)).resize((W, H), Image.BICUBIC)
        brillo = dib.filter(ImageFilter.GaussianBlur(12))
        entra = 1 if k == 0 else clamp(tl / .15)
        arr = np.maximum(np.asarray(base, np.float32), np.asarray(dib, np.float32) * entra) + np.asarray(brillo, np.float32) * .4 * entra
        # una palabra cada vez
        pal = txt.split(); pesos = [len(p) + 2 for p in pal]; acc = np.cumsum([0] + pesos) / sum(pesos)
        if t0 <= t <= t1 + .25:
            i = min(int(np.searchsorted(acc, clamp((t - t0) / (t1 - t0)), side="right") - 1), len(pal) - 1)
            w_ = pal[i].strip("…«».,")
            capa = Image.new("RGB", (W, H), (0, 0, 0)); dc = ImageDraw.Draw(capa)
            pop = back_out(clamp((t - (t0 + (t1 - t0) * acc[i])) / .12))
            f = fuente(F_BLACK, int(76 * (.85 + .15 * pop)))
            dc.text((CX + 4, 1250 + 4), w_, font=f, fill=(0, 0, 0), anchor="mm")
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((CX, 1250), w_, font=f, fill=255, anchor="mm")
            sombra = np.asarray(m.filter(ImageFilter.GaussianBlur(8)), np.float32)[..., None] / 255
            arr = arr * (1 - .8 * sombra)
            arr = np.maximum(arr, np.asarray(m, np.float32)[..., None] * .96)
        arr = arr * vig
        if t > DUR - .6: arr *= clamp((DUR - t) / .6)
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
    golpe = leer(SFX / "sub_drop_1.mp3"); imp = leer(SFX / "impact_hit_1.mp3"); sw = leer(SFX / "whoosh_deep_1.mp3")
    tick = leer(SFX / "clock_tick_1.mp3")
    for k, (nm) in enumerate(GUION):
        t0 = esc[k][0]
        if nm[1] in ("rompe", "muro4", "cima"): poner(fx, golpe, t0, .6); poner(fx, imp, t0 + (.5 if nm[1] == "rompe" else 0), .4)
        elif k: poner(fx, sw, t0 - .3, .1)
        if nm[1].startswith("reloj"):
            for j in range(int(esc[k + 1][0] - t0)): poner(fx, tick, t0 + j, .25)
    mu = np.zeros(N, np.float32)
    def nota(f, t0, durn, gn):
        n_ = int(durn * sr); x = np.arange(n_) / sr
        y = (np.sin(2 * np.pi * f * x) + .35 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 1.1) * np.clip(x / .005, 0, 1)
        poner(mu, y.astype(np.float32), t0, gn)
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 220.0, 261.63)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 293.66))]
    b = 0; t0 = 0.
    while t0 < DUR:
        r, ac = prog[b % 4]; nota(r, t0, 3.6, .5)
        for e, f in enumerate(ac): nota(f * 2, t0 + .5 * e, 3, .15)
        t0 += 3.6; b += 1
    pad = sum(g * np.sin(2 * np.pi * f * tt + g) for f, g in ((55, .35), (82.4, .15), (110, .12)))
    mu += (pad * .3).astype(np.float32)
    mu *= np.clip(tt / 1.0, 0, 1) * np.clip((DUR - tt) / 1.2, 0, 1)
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
    fotograma(esc[0][0] + 2.2).save(P / "portada.jpg", quality=92)
    mudo.unlink()


if __name__ == "__main__":
    main()
