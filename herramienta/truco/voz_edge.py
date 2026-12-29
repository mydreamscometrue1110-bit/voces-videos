"""Locuciones: ElevenLabs Brian en caché (voces_el), si no Chatterbox (voces_cb), si no Edge. Pasa por el proxy del entorno."""
import asyncio, hashlib, os, subprocess, time
from pathlib import Path

CACHE_EL = Path(__file__).parent / "voces_el"   # ElevenLabs Brian (eleven_v4), verificadas
CACHE_CB = Path(__file__).parent / "voces_cb"   # locuciones de Chatterbox (voz tipo Brian) ya verificadas

VOZ = "en-US-AndrewMultilingualNeural"   # narrador tipo viral; habla español con fluidez


def sintetizar(texto, salida, voz=VOZ, rate="+2%", pitch="-4Hz"):
    limpio = texto.replace("«", "").replace("»", "").replace("…", ",")
    el = CACHE_EL / (hashlib.md5(limpio.encode()).hexdigest()[:12] + ".mp3")
    if el.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(el), "-af", "atempo=1.25", str(salida)], check=True)
        return
    cb = CACHE_CB / (hashlib.md5(limpio.encode()).hexdigest()[:12] + ".wav")
    if cb.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cb), "-af", "atempo=1.2", str(salida)], check=True)
        return
    import edge_tts
    os.environ.setdefault("SSL_CERT_FILE", "/root/.ccr/ca-bundle.crt")
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    texto = texto.replace("«", "").replace("»", "")
    for intento in range(6):
        try:
            asyncio.run(edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, proxy=px).save(str(salida)))
            return
        except Exception as e:
            if intento == 5: raise
            time.sleep(4 * (intento + 1))
