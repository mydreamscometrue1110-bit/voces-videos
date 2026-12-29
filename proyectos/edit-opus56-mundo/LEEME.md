# Edit «lo que podría crear opus 5.6» (mundo 3D de bloques)

Vertical 1080x1920, 25 s, 30 fps, sin audio (la música se pone en TikTok).
Escena three.js 0.170 (mundo.html) renderizada fotograma a fotograma con Chromium sin pantalla (cap.js).
El texto lo plantea como «lo que podría crear», no como «lo hizo»: la escena la hizo Claude en otra sesión, no Opus 5.6.

Render: copiar fuentes (JetBrainsMono Bold/Regular, InterDisplay-Black) junto a mundo.html, `npm i three@0.170.0`,
`python3 -m http.server 8765` en la carpeta, y `node cap.js range 0 750 x fr` → `ffmpeg -framerate 30 -i fr/%05d.jpg ...`
