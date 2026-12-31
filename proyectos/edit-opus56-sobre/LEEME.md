# Edit «haz un edit sobre claude opus 5.6» (45 s, 1080x1920, sin audio)
- 0–5 s: pelea 3D con muñecos de bloques (`pelea.html`, three.js). Se captura con `PAGE=pelea.html node cap.js range 0 150 pelea_fr`, sirviendo la carpeta `juego` en el puerto 8765.
- 5–45 s: parte 2D (`python3 render_opus56.py salida.mp4`). Usa `../edit-mira-cancion/render_edit.py`.
- Se unen con el filtro concat de ffmpeg.
Datos en pantalla: Opus 5.6 salió el 21-12-2026, tiene 1M de tokens de contexto y saca 57,6 % en FrontierCode 2.0 (Opus 5.5: 47,3 %). Comprobado el 31-12-2026.

## Versión 3D
`escenas3d.html` sustituye en 3D cuatro escenas: 21 de diciembre (fotogramas 300–405), iris (600–690), catedral (690–810) y estrellas (1158–1212). Para montarla: se extraen los fotogramas de la parte 2D numerados desde 150, se sobrescriben con los de la pelea (0–149) y con los 3D, y se codifica todo junto.

## Pelea cinematográfica (v2)
`pelea2.html`: plano 16:9 dentro del vertical, bosque denso, contraluz, desenfoque de fondo, etalonaje, viñeta y grano. Se renderiza con motion blur usando 4 subfotogramas por fotograma (`node cap_mb.js 0 150 mb`) y se promedian con `python3 avg_mb.py mb destino`.
