#!/usr/bin/env python3
"""Short «Tus nudillos te dicen cuántos días tiene cada mes» (mismo estilo que el ×11).

  python herramienta/truco/render_nudillos.py proyectos/nudillos [--prueba 1,5,9]

Voz: voz.wav + palabras.json (Liam). Si no existen, voz-preview.wav + palabras-preview.json (solo para maquetar; no se oye).
Anclas «linea:palabra», «linea:palabra#2» (2.ª vez en la línea), «linea:^», «linea:$».
"""
import json, math, re, subprocess, sys, unicodedata, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro, subtitulo, check)

ROJO = (240, 70, 70)
PIEL = (236, 236, 236)
CX = 330


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


NUM = {"treintayuno": "31", "treinta": "30", "veintiocho": "28"}


def para_pantalla(pal):
    """Une «treinta y uno» → «31», «treinta» → «30», «veintiocho» → «28» conservando la puntuación final."""
    out, i = [], 0
    while i < len(pal):
        w = pal[i]
        if i + 2 < len(pal) and norm(w["w"]) == "treinta" and norm(pal[i + 1]["w"]) == "y" and norm(pal[i + 2]["w"]) == "uno":
            p = re.sub(r"^.*?([.,:;!?…]*)$", r"\1", pal[i + 2]["w"])
            out.append(dict(w, w="31" + p, e=pal[i + 2]["e"])); i += 3; continue
        n = NUM.get(norm(w["w"]))
        if n and n != "31":
            p = re.sub(r"^.*?([.,:;!?…]*)$", r"\1", w["w"]); out.append(dict(w, w=n + p)); i += 1; continue
        out.append(w); i += 1
    return out


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    final = (P / "voz.wav").exists() and (P / "palabras.json").exists()
    voz = P / ("voz.wav" if final else "voz-preview.wav")
    PAL = json.loads((P / ("palabras.json" if final else "palabras-preview.json")).read_text(encoding="utf-8"))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + 1.8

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

    DISP = para_pantalla(PAL)
    frases, cur = [], []
    for w in DISP:
        if cur and w["linea"] != cur[-1]["linea"]: frases.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!…]$", w["w"]): frases.append(cur); cur = []
    if cur: frases.append(cur)
    sub = [[(w["w"], w["s"], w["e"], bool(re.match(r"^\d", w["w"]))) for w in f] for f in frases]

    def frase_en(t):
        for k, ws in enumerate(sub):
            fin = sub[k + 1][0][1] - .05 if k + 1 < len(sub) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    L = {n: (A(f"{n}:^"), A(f"{n}:$")) for n in range(1, 6)}
    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y); fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    parp = np.random.default_rng(3).normal(0, 1, int(dur * FPS) + 10)

    # posiciones del puño: nudillos y huecos (orden de conteo)
    FY, FS = 1010, 1.0
    KX = [-195, -65, 65, 195]
    POS = [KX[0], -130, KX[1], 0, KX[2], 130, KX[3]]               # n1 h1 n2 h2 n3 h3 n4
    secuencia = [  # (ancla, mes, días, índice de posición)
        ("3:enero", "ENERO", 31, 0), ("3:febrero", "FEBRERO", 28, 1), ("3:marzo", "MARZO", 31, 2), ("3:abril", "ABRIL", 30, 3),
        ("3:mayo", "MAYO", 31, 4), ("3:junio", "JUNIO", 30, 5), ("3:julio", "JULIO", 31, 6), ("4:agosto", "AGOSTO", 31, 0)]
    T_SEQ = [A(a) for a, *_ in secuencia]
    t_listo, t_ahora, t_nov = A("4:listo"), L[5][0], A("5:noviembre")

    def col_dias(n): return ORO if n == 31 else (ROJO if n == 28 else BLANCO)

    def puño(d, dg, cx, cy, s, a, hk=(0, 0, 0, 0), hg=(0, 0, 0), apriete=0.):
        if a <= .01: return
        s = s * (1 - .05 * apriete)
        al = int(255 * a)
        # muñeca
        d.rounded_rectangle([cx - 150 * s, cy + 200 * s, cx + 150 * s, cy + 330 * s], int(40 * s), fill=(210, 210, 210, al))
        # dorso
        d.rounded_rectangle([cx - 262 * s, cy - 40 * s, cx + 262 * s, cy + 235 * s], int(80 * s), fill=PIEL + (al,))
        # dedos doblados (segunda falange), uno por nudillo
        for kx in KX:
            x = cx + kx * s
            d.rounded_rectangle([x - 60 * s, cy + 20 * s, x + 60 * s, cy + 150 * s], int(40 * s), fill=(244, 244, 244, al),
                                outline=(180, 180, 180, al), width=max(1, int(4 * s)))
        # nudillos
        for i, kx in enumerate(KX):
            x = cx + kx * s; r = 66 * s
            c = tuple(int(PIEL[j] + (ORO[j] - PIEL[j]) * hk[i]) for j in range(3))
            d.ellipse([x - r, cy - 40 * s - r, x + r, cy - 40 * s + r], fill=c + (al,), outline=(190, 190, 190, al), width=max(1, int(3 * s)))
            if hk[i] > 0: dg.ellipse([x - r, cy - 40 * s - r, x + r, cy - 40 * s + r], fill=ORO + (int(al * hk[i] * .8),))
        for j, gx in enumerate((-130, 0, 130)):
            if hg[j] > 0:
                x = cx + gx * s; y = cy - 60 * s
                dg.ellipse([x - 40 * s, y - 40 * s, x + 40 * s, y + 40 * s], fill=BLANCO + (int(al * hg[j] * .9),))
                d.polygon([(x - 24 * s, y - 36 * s), (x + 24 * s, y - 36 * s), (x, y + 4 * s)], fill=(255, 255, 255, int(al * hg[j])))
        # pulgar cruzando por delante, con uña
        d.rounded_rectangle([cx - 255 * s, cy + 125 * s, cx + 10 * s, cy + 215 * s], int(45 * s), fill=(228, 228, 228, al),
                            outline=(175, 175, 175, al), width=max(1, int(4 * s)))

    def fotograma(t, n):
        on_l = ease_out((t - A("1:nudillos") + .15) / .35) * .7 + .3
        luz = base + fL * on_l * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        if t_listo <= t < t_listo + .5: luz = luz + fL * .5 * (1 - (t - t_listo) / .5)
        im = Image.fromarray(np.clip(luz * 255, 0, 255).astype(np.uint8)).convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        def T(txt, x, y, size, col, a=1., k=None, fnt=F_BLACK, brillo=0.):
            esc = max(k, .01) if k is not None else 1.
            texto_centro(capa, txt, x, y, size, col, a, fnt=fnt, escala=esc)
            if brillo: texto_centro(glow, txt, x, y, size, col, a * brillo, fnt=fnt, escala=esc)

        # ---- puño: visible desde el primer fotograma hasta el reto ----
        a_p = (1 - .55 * clamp((t - t_ahora) / .35))
        ent = back_out((t + .15) / .45)
        hk, hg = [0., 0, 0, 0], [0., 0, 0]
        apr = ventana(t, A("2:cierra"), A("2:cierra") + .5, .15)
        # gancho: 31 · 30 · 31 … sobre cada posición
        if t < L[2][0] + .1:
            t0 = .35
            for i, px in enumerate(POS):
                kk = back_out((t - t0 - i * .09) / .3)
                if kk > 0:
                    v = 31 if i % 2 == 0 else 30
                    T(str(v), CX + px, FY - (190 if v == 31 else 140), 58 if v == 31 else 44, col_dias(v) if v == 31 else (170, 170, 170), clamp((L[2][0] + .1 - t) / .25), kk, brillo=.6 if v == 31 else 0)
                    if i % 2 == 0: hk[i // 2] = max(hk[i // 2], .55 * clamp(kk))
            # «¿31?» flotando en el foco derecho, como el «×11»
            sc = back_out((t - .1) / .45)
            T("¿31?", 790, 860 + 6 * math.sin(t * 2.2), 118, BLANCO, clamp((L[2][0] - t) / .25), sc, brillo=1.)
        # línea 2: nudillo = 31, hueco = 30
        if L[2][0] <= t < L[3][0] + .1:
            a2 = clamp((L[3][0] + .1 - t) / .2)
            tn, th = A("2:nudillo"), A("2:hueco")
            u = ventana(t, tn, L[3][0], .15)
            for i in range(4): hk[i] = u
            if t >= tn: T("31", CX, FY - 185, 120, ORO, a2, back_out((t - tn) / .3), brillo=.9)
            if t >= th:
                for j in range(3): hg[j] = ventana(t, th, L[3][0], .15)
                for i in range(4): hk[i] = 1 - clamp((t - th) / .2)
                T("31", CX, FY - 185, 120, ORO, a2 * clamp(1 - (t - th) / .15), 1.)
                T("30", CX, FY - 185, 120, BLANCO, a2, back_out((t - th) / .3), brillo=.6)
        # líneas 3-4: el puntero salta mes a mes
        if T_SEQ[0] - .05 <= t < t_ahora + .3:
            k = max(i for i, tt in enumerate(T_SEQ) if tt - .05 <= t) if t >= T_SEQ[0] - .05 else 0
            a3 = clamp(1 - (t - t_ahora) / .3)
            _, mes, dias, pi = secuencia[k]
            prev = secuencia[k - 1][3] if k else pi
            u = ease_io((t - T_SEQ[k] + .05) / .22)
            x = CX + POS[prev] + (POS[pi] - POS[prev]) * u
            arco = -90 * math.sin(math.pi * u) if k == 7 else -25 * math.sin(math.pi * u)
            y = FY - 140 + arco
            d.polygon([(x - 26, y - 34), (x + 26, y - 34), (x, y)], fill=ORO + (int(255 * a3),))
            dg.polygon([(x - 26, y - 34), (x + 26, y - 34), (x, y)], fill=ORO + (int(200 * a3),))
            if pi % 2 == 0: hk[pi // 2] = max(hk[pi // 2], u)
            else: hg[pi // 2] = max(hg[pi // 2], u)
            kk = back_out((t - T_SEQ[k] + .05) / .25)
            T(mes, CX, 640, 84, BLANCO, a3, kk)
            T(str(dias), CX, 755, 118, col_dias(dias), a3, kk, brillo=.9 if dias == 31 else .5)
            # etiquetas acumuladas bajo el suelo
            for j in range(k + 1):
                if j == k and t < T_SEQ[j] + .1: continue
                _, m2, d2, _ = secuencia[j]
                fila, colu = divmod(j, 4)
                ex, ey = 85 + colu * 150, 1360 + fila * 86
                ka = ease_out((t - T_SEQ[j] - .1) / .2)
                c = col_dias(d2)
                d.rounded_rectangle([ex - 66, ey - 34, ex + 66, ey + 34], 16, fill=(22, 22, 22, int(230 * a3 * ka)), outline=c + (int(255 * a3 * ka),), width=3)
                d.text((ex, ey), f"{m2[:3]} {d2}", font=fuente(F_BOLD, 34), fill=c + (int(255 * a3 * ka),), anchor="mm")
            # agosto: «otra vez 31» junto a julio
            if k == 7 and t >= T_SEQ[7] + .3:
                T("JUL + AGO = 31 · 31", CX, 1560, 44, ORO, a3 * clamp((t - T_SEQ[7] - .3) / .25), fnt=F_BOLD)
        # ¡listo!
        if t_listo <= t < t_ahora + .2:
            check(d, 790, 560, 70, clamp((t - t_listo) / .35), clamp(1 - (t - t_ahora) / .2))
        puño(d, dg, CX, FY, FS * max(ent, .01), a_p, tuple(clamp(v) for v in hk), tuple(clamp(v) for v in hg), apr)

        # reto
        if t >= t_ahora:
            al = clamp((t - t_ahora) / .3)
            if t >= t_nov - .1:
                kk = back_out((t - t_nov + .1) / .4)
                T("NOVIEMBRE", CX, 660, 90, BLANCO, al, kk, brillo=.6)
                k2 = back_out((t - t_nov - .45) / .35); puls = 1 + .06 * math.sin((t - t_nov) * 7)
                if t >= t_nov + .45:
                    T("= ?", CX, 800, 120, ORO, al, k2 * puls, brillo=1.)
            else:
                T("AHORA TÚ", CX, 700, 110, BLANCO, al, back_out((t - t_ahora) / .35))

        # figura (foco derecho)
        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
        señala = clamp(ventana(t, A("1:nudillos"), L[2][0] + .3, .25) + ventana(t, T_SEQ[0], t_listo, .25) + ventana(t, t_ahora + .3, None, .25))
        pose["izq"] += (115 - pose["izq"]) * ease_io(señala)
        if L[2][0] <= t < L[3][0] - .2:                       # levanta el puño
            pose["der"] = 150 * ventana(t, L[2][0], L[3][0] - .2, .25)
        if t_listo <= t < t_listo + 1.0:
            u = (t - t_listo) / 1.0
            pose["salto"] = 90 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
            pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))
        fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        figura(ImageDraw.Draw(fig), 800, SUELO_Y - 4 + 2 * math.sin(t * 2), .95, pose, t)

        ws = frase_en(t)
        if ws: subtitulo(capa, ws, t)
        g = glow.filter(ImageFilter.GaussianBlur(26))
        im.alpha_composite(g); im.alpha_composite(g); im.alpha_composite(fig); im.alpha_composite(capa)
        if t > dur - .25: im = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, clamp((dur - t) / .25))
        return im.convert("RGB")

    if prueba:
        (P / "revision").mkdir(parents=True, exist_ok=True)
        ims = [fotograma(t, int(t * FPS)).resize((360, 640)) for t in prueba]
        hoja = Image.new("RGB", (360 * len(ims), 640))
        for i, x in enumerate(ims): hoja.paste(x, (360 * i, 0))
        hoja.save(P / "revision" / "prueba.jpg", quality=88); print(P / "revision" / "prueba.jpg"); return

    # ---------- audio (igual que el ×11: voz + efectos + colchón suave) ----------
    sr = 48000; N = int(dur * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = max(int(t0 * sr), 0); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    v = leer(voz); poner(v / max(np.abs(v).max(), 1e-6), 0, 1.0 if final else 0.0)
    ef = [("whoosh_deep_1", 0.0, .5), ("impact_hit_1", A("1:nudillos"), .4), ("swish_soft_1", A("2:cierra"), .5),
          ("ui_pop_2", A("2:nudillo"), .4), ("ui_pop_1", A("2:hueco"), .4)]
    for i, tt in enumerate(T_SEQ): ef.append((("ui_pop_1", "ui_pop_2")[i % 2], tt, .32))
    ef += [("whoosh_fast_1", T_SEQ[7] - .05, .4), ("impact_hit_2", t_listo, .5), ("sub_drop_1", t_listo, .35),
           ("whoosh_deep_2", t_ahora, .45), ("tick_roll_1", t_nov, .3)]
    for nombre, tt, g in ef: poner(leer(SFX / f"{nombre}.mp3"), tt, g)
    tt = np.arange(N) / sr
    pad = np.zeros(N, np.float32)
    for fr, g in ((55, .5), (110, .35), (130.81, .22), (164.81, .2), (220, .1)):
        pad += g * np.sin(2 * np.pi * fr * tt + 3 * np.sin(2 * np.pi * .07 * tt))
    pad *= (.55 + .45 * np.sin(2 * np.pi * .125 * tt)) * 10 ** (-30 / 20)
    pad *= np.clip(tt / 1.0, 0, 1) * np.clip((dur - tt) / .8, 0, 1)
    mix += pad
    mix = mix[:int(dur * sr)]; mix = mix / max(np.abs(mix).max(), 1e-6) * .93
    wav = P / "mezcla.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    out = P / ("video.mp4" if final else "video-preview.mp4")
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
