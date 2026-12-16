# Grabar las voces de los 7 vídeos

Esta sesión tiene la clave nueva de ElevenLabs (guardada como secreto de red del entorno).
La otra sesión (la que renderiza los vídeos) no puede usarla, así que aquí solo se graban las voces.

## Pasos

1. Instala lo necesario:
   ```bash
   pip install numpy soundfile scipy imageio-ffmpeg faster-whisper
   sudo apt-get install -y ffmpeg || true
   ```
2. La clave la pone el proxy. Usa un valor de relleno para que el programa arranque:
   ```bash
   export ELEVENLABS_API_KEY=relleno
   ```
   La herramienta llama a `api.elevenlabs.io`. Si el secreto está guardado para `api.us.elevenlabs.io`,
   cambia el host en `herramienta/motor/herramientas/eleven_es.py` (las 2 URL) a `api.us.elevenlabs.io`.
   Si da 401/403, prueba con el otro host.
3. Para cada guion de `guiones/` (todos los .json de guiones/; primero zifio-buceo, topo-tunel, aguila-escondite, koala-dormir, perro-olfato, abejas-miel, huevo-avestruz; luego cocodrilo-lengua, elefante-pies, avestruz-cabeza, leon-rey):
   ```bash
   p=zifio-buceo
   mkdir -p proyectos/$p && cp guiones/$p.json proyectos/$p/guion.json
   python herramienta/motor/nucleo/voz.py proyectos/$p saldo
   python herramienta/motor/nucleo/voz.py proyectos/$p
   ```
   Cada guion cuesta unos 520–630 caracteres. Usa `herramienta/perfil.json` TAL CUAL: las líneas llevan who="C", que usa voz_id_2 (TX3LPaxmHKxFdv7VOQHJ, Liam).
   Esa es la voz de TODO el canal. Modelo eleven_v4. Host que funciona con la clave nueva: api.us.elevenlabs.io.
   La verificación literal tiene que salir bien. Un aviso por números escritos en cifras no es un fallo.
4. Sube los resultados (`voz.wav`, `voz-seca.wav`, `palabras.json`, `voz-verificacion.json` y la carpeta `audio/` de cada proyecto):
   ```bash
   git add proyectos && git commit -m "Voces grabadas" && git push
   ```
5. Avisa a la sesión que renderiza (session_019qpL1V9EMiANLPcHfKPizc) con send_message: «Voces subidas a voces-videos».
