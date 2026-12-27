"""Voz neuronal de Microsoft (gratis, muy fluida) para las locuciones. Pasa por el proxy del entorno."""
import asyncio, os

VOZ = "es-ES-AlvaroNeural"


def sintetizar(texto, salida, voz=VOZ, rate="-4%", pitch="-10Hz"):
    import edge_tts
    os.environ.setdefault("SSL_CERT_FILE", "/root/.ccr/ca-bundle.crt")
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    texto = texto.replace("«", "").replace("»", "")
    asyncio.run(edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, proxy=px).save(str(salida)))
