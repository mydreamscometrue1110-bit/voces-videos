# Edit «haz un edit sobre claude opus 5.6» (45 s, 1080x1920, sin audio)
- 0–5 s: pelea 3D con muñecos de bloques (`pelea.html`, three.js). Se captura con `PAGE=pelea.html node cap.js range 0 150 pelea_fr`, sirviendo la carpeta `juego` en el puerto 8765.
- 5–45 s: parte 2D (`python3 render_opus56.py salida.mp4`). Usa `../edit-mira-cancion/render_edit.py`.
- Se unen con el filtro concat de ffmpeg.
Datos en pantalla: Opus 5.6 salió el 21-12-2026, tiene 1M de tokens de contexto y saca 57,6 % en FrontierCode 2.0 (Opus 5.5: 47,3 %). Comprobado el 31-12-2026.
