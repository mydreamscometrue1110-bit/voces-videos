#!/usr/bin/env python3
"""Short «×11 parte 2: cuando la suma pasa de 9» (mismo estilo y gancho que el ×11).

  python herramienta/truco/render_once2.py proyectos/once-parte2 [--prueba 1,5,9]
"""
import json, math, re, subprocess, sys, unicodedata, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_truco import (W, H, FPS, SFX, F_BOLD, F_BLACK, ORO, BLANCO, SUELO_Y, fuente, clamp, ease_out, ease_io,  # noqa: E402
                          back_out, ventana, capa_foco, fondo_base, figura, texto_centro, subtitulo, check, cronometro)

ROJO = (235, 45, 50)
CX, CY = 330, 920


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


NUMS = [(("novecientos", "cincuenta", "y", "siete"), "957"), (("ochenta", "y", "siete"), "87"), (("once",), "11"),
        (("ocho",), "8"), (("siete",), "7"), (("quince",), "15"), (("cinco",), "5"), (("uno",), "1"), (("dos",), "2")]


def para_pantalla(pal):
    out, i = [], 0
    while i < len(pal):
        for seq, dig in NUMS:
            n = len(seq)
            if i + n <= len(pal) and tuple(norm(pal[i + k]["w"]) for k in range(n)) == seq:
                p = re.sub(r"^.*?([.,:;!?…]*)$", r"\1", pal[i + n - 1]["w"])
                out.append(dict(pal[i], w=dig + p, e=pal[i + n - 1]["e"])); i += n; break
        else:
            out.append(pal[i]); i += 1
    return out


def main():
    P = Path(sys.argv[1])
    prueba = [float(v) for v in sys.argv[sys.argv.index("--prueba") + 1].split(",")] if "--prueba" in sys.argv else None
    voz = P / "voz.wav"
    PAL = json.loads((P / "palabras.json").read_text(encoding="utf-8"))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)],
                               capture_output=True, text=True).stdout) + 2.3

    def A(ancla):
        n, p = ancla.split(":"); n = int(n)
        ws = [w for w in PAL if w["linea"] == n]
        if p == "^": return ws[0]["s"]
        if p == "$": return ws[-1]["e"]
        p, _, k = p.partition("#"); k = int(k or 1)
        for w in ws:
            if norm(w["w"]).startswith(norm(p)):
                k -= 1
                if k == 0: return w["s"]
        raise SystemExit(f"ancla no encontrada: {ancla}")

    DISP = para_pantalla(PAL)
    frases, cur = [], []
    for w in DISP:
        if cur and w["linea"] != cur[-1]["linea"]: frases.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!:]$", w["w"]): frases.append(cur); cur = []
    if cur: frases.append(cur)
    sub = [[(w["w"], w["s"], w["e"], bool(re.match(r"^\d", w["w"]))) for w in f] for f in frases]

    def frase_en(t):
        for k, ws in enumerate(sub):
            fin = sub[k + 1][0][1] - .05 if k + 1 < len(sub) else 1e9
            if ws[0][1] - .1 <= t < fin: return ws
        return None

    base = fondo_base()
    fL = capa_foco(330, 70, 470, -40, SUELO_Y); fR = capa_foco(790, 60, 380, -40, SUELO_Y)
    parp = np.random.default_rng(3).normal(0, 1, int(dur * FPS) + 10)
    t_dos, t_seg = A("1:dos"), A("1:segundos")
    t_num, t_suma, t_15, t_medio, t_uno, t_957 = A("2:ochenta"), A("2:ocho#1"), A("2:quince"), A("2:cinco"), A("2:uno"), A("2:novecientos")
    t_listo, t_ahora = A("3:listo"), A("4:ahora")

    def fotograma(t, n):
        on_l = ease_out((t - t_num + .15) / .35) * .95 + .05
        luz = base + fL * on_l * (1 + .02 * parp[n]) + fR * (1 + .015 * parp[n - 1])
        if t_listo <= t < t_listo + .5: luz = luz + fL * .5 * (1 - (t - t_listo) / .5)
        im = Image.fromarray(np.clip(luz * 255, 0, 255).astype(np.uint8)).convert("RGBA")
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa); dg = ImageDraw.Draw(glow)

        def T(txt, x, y, size, col, a=1., k=None, fnt=F_BLACK, brillo=0.):
            esc = max(k, .01) if k is not None else 1.
            texto_centro(capa, txt, x, y, size, col, a, fnt=fnt, escala=esc)
            if brillo: texto_centro(glow, txt, x, y, size, col, a * brillo, fnt=fnt, escala=esc)

        # ---- gancho: «×11» + «PARTE 2» en el foco derecho; «¿y si suma más de 9?» ----
        a = ventana(t, -1, t_num, .25)
        if a > 0:
            sc = back_out((t + .2) / .45)
            T("×11", 790, 870 + 6 * math.sin(t * 2.2), 120, BLANCO, a, sc, brillo=1.)
            kp = back_out((t + .1) / .4)
            s = max(kp, .01); f = fuente(F_BLACK, 46 * s); w = d.textlength("PARTE 2", font=f)
            d.rounded_rectangle([790 - w / 2 - 22 * s, 740 - 34 * s, 790 + w / 2 + 22 * s, 740 + 34 * s], int(18 * s), fill=ROJO + (int(255 * a),))
            d.text((790, 740), "PARTE 2", font=f, fill=(255, 255, 255, int(255 * a)), anchor="mm")
            T("¿Y SI SUMA", CX, 760, 74, BLANCO, a, back_out((t + .3) / .35))
            T("MÁS DE 9?", CX, 850, 96, ORO, a, back_out((t + .2) / .35), brillo=.8)
            if t >= t_dos:
                T("2s", CX, 1010, 130, ORO, a, back_out((t - t_dos) / .35), brillo=.8)

        # ---- 87 × 11 → 8 + 7 = 15 → 5 en medio → 1 al 8 → 957 ----
        if t_num - .1 <= t < t_ahora + .3:
            sal = 1 - ease_io((t - t_ahora) / .3)
            ent = back_out((t - t_num) / .4)
            sep = ease_io((t - t_suma) / .5)
            a_x = clamp(1 - (t - t_suma) / .3) * clamp((t - t_num) / .25)
            gx = 140 * sep; pre = (1 - sep) * 70
            x8 = CX - 72 - gx + pre; x7 = CX + 72 + gx + pre
            junta = ease_io((t - t_957 + .25) / .4)
            x8 = x8 + (CX - 165 - x8) * junta; x7 = x7 + (CX + 165 - x7) * junta
            size = 230 * max(ent, .01)
            h8 = ventana(t, t_suma, A("2:mas"), .1); h7 = ventana(t, A("2:siete#1"), t_15, .1)
            nueve = ease_io((t - t_uno - .25) / .3)            # el 8 se convierte en 9
            dig = "9" if nueve > .5 else "8"
            for c, f in ((capa, 1), (glow, .9)):
                texto_centro(c, dig, x8, CY, size, ORO if (h8 > .5 or nueve > .5) else BLANCO, sal * f)
                texto_centro(c, "7", x7, CY, size, ORO if h7 > .5 else BLANCO, sal * f)
            if a_x > 0:
                texto_centro(capa, "× 11", CX + 395 - 40 * (1 - ent), CY, 125, (200, 200, 200), a_x * sal)
            # suma arriba
            f = fuente(F_BOLD, 80)
            piezas = [("8", t_suma), (" + ", A("2:mas")), ("7", A("2:siete#1")), (" = ", t_15), ("1", t_15), ("5", t_15)]
            anchos = [d.textlength(p, font=f) for p, _ in piezas]
            xs = CX - sum(anchos) / 2
            x1 = xs + sum(anchos[:4]) + anchos[4] / 2; x5 = x1 + anchos[4] / 2 + anchos[5] / 2
            a_s = ventana(t, t_suma - .1, t_uno + .6, .2) * sal
            if a_s > 0:
                x = xs
                for j, ((p, tt), w) in enumerate(zip(piezas, anchos)):
                    kk = ease_out((t - tt + .05) / .15)
                    if j == 5 and t >= t_medio: kk *= 0              # el 5 baja al medio
                    if j == 4 and t >= t_uno: kk *= 0                # el 1 vuela al 8
                    if kk > 0:
                        col = ORO if j >= 4 else (200, 200, 200)
                        d.text((x, 700 - (1 - kk) * 15), p, font=f, fill=col + (int(255 * kk * a_s),), anchor="lm")
                    x += w
            # 5 → medio (se queda hasta el final)
            if t >= t_medio:
                u = ease_io((t - t_medio) / .45)
                for c, ff in ((capa, 1), (glow, 1)):
                    texto_centro(c, "5", x5 + (CX - x5) * u, 700 + (CY - 700) * u, 80 + 150 * u, ORO, sal * ff)
            # 1 → encima del 8
            if t_uno <= t < t_uno + .55:
                u = ease_io((t - t_uno) / .45); a1 = sal * clamp(1 - (t - t_uno - .35) / .2)
                for c in (capa, glow):
                    texto_centro(c, "+1", x1 + (x8 - x1) * u, 700 + (CY - 170 - 700) * u, 80, ORO, a1)
            # 957: subrayado + destello
            if t >= t_957:
                u = ease_out((t - t_957) / .35)
                d.rounded_rectangle([CX - 230 * u, CY + 140, CX + 230 * u, CY + 152], 6, fill=ORO + (int(255 * sal),))
                fl = clamp(1 - (t - t_957) / .4)
                if fl > 0: dg.ellipse([CX - 300, CY - 200, CX + 300, CY + 200], fill=(255, 220, 150, int(90 * fl)))

        # cronómetro y check en el foco derecho
        a_c = ventana(t, t_suma, t_ahora + .1, .2)
        if a_c > 0:
            v = 2.0 * clamp((t - t_suma) / (t_listo - t_suma))
            cronometro(d, 790, 760, 78, v, a_c, hecho=t >= t_listo)
        if t_listo <= t < t_ahora + .2:
            check(d, 790, 560, 70, clamp((t - t_listo) / .35), clamp(1 - (t - t_ahora) / .2))

        # reto
        if t >= t_ahora:
            al = clamp((t - t_ahora) / .3); kk = back_out((t - t_ahora) / .4)
            T("79 × 11", CX, 880, 150, BLANCO, al, kk, brillo=.7)
            t2 = t_ahora + .55
            if t >= t2:
                puls = 1 + .06 * math.sin((t - t2) * 7)
                T("= ?", CX, 1050, 150, ORO, al, back_out((t - t2) / .35) * puls, brillo=1.)

        # figura
        pose = {"izq": 8 + 4 * math.sin(t * 1.7), "der": 8 + 4 * math.sin(t * 1.7 + 1)}
        señala = clamp(ventana(t, t_num, t_listo, .25) + ventana(t, t_ahora + .3, None, .25))
        pose["izq"] += (115 - pose["izq"]) * ease_io(señala)
        if t_listo <= t < t_listo + 1.0:
            u = (t - t_listo) / 1.0
            pose["salto"] = 90 * math.sin(math.pi * clamp(u / .55)) if u < .55 else 0
            pose["izq"] = pose["der"] = 160 * math.sin(math.pi * clamp(u))
        if t < t_num:                                            # gancho: mano a la cabeza
            pose["der"] = 150 * ventana(t, .4, t_num, .3); pose["cabeceo"] = 4 * math.sin(t * 5)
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

    # ---------- audio: igual que el ×11 ----------
    sr = 48000; N = int(dur * sr) + sr
    def leer(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    mix = np.zeros(N, np.float32)
    def poner(x, t0, g=1.):
        i0 = max(int(t0 * sr), 0); x = x[:N - i0] * g; mix[i0:i0 + len(x)] += x
    v = leer(voz); poner(v, 0)
    for nm, tt, g in [("whoosh_deep_1", 0.0, .5), ("ui_pop_1", t_dos, .45), ("impact_hit_1", t_num, .45), ("swish_soft_1", t_suma, .5),
                      ("ui_pop_2", t_15, .4), ("whoosh_fast_1", t_medio, .45), ("ui_pop_1", t_uno, .4), ("impact_hit_2", t_957, .55),
                      ("sub_drop_1", t_listo, .35), ("whoosh_deep_2", t_ahora, .45), ("tick_roll_1", t_ahora + .55, .3)]:
        poner(leer(SFX / f"{nm}.mp3"), tt, g)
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
    out = P / "video.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for n in range(nf):
        pr.stdin.write(fotograma(n / FPS, n).tobytes())
    pr.stdin.close(); pr.wait(); print(out)


if __name__ == "__main__":
    main()
