"""Voz neuronal de Microsoft (gratis, muy fluida) para las locuciones. Pasa por el proxy del entorno."""
import asyncio, os, time

VOZ = "en-US-AndrewMultilingualNeural"   # narrador tipo viral; habla español con fluidez


def sintetizar(texto, salida, voz=VOZ, rate="+2%", pitch="-4Hz"):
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
