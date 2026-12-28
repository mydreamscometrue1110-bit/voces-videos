# Edit «no puedo oír esta canción, así que la miré» (ES)

Versión en español, vertical 9:16, del formato «una IA que mira la canción». Visuales propios hechos por código.
**Sin audio**: la canción se pone en TikTok (sonido original del vídeo de referencia, empezando en 0:00).
Los cortes siguen los tiempos de la referencia (100,5 s): silencio en 50,06–52,92 s y drop en 52,92 s.

Render: `python3 render_edit.py feat.npz guia.f32 salida.mp4 --jobs 4`
(feat.npz y guia.f32 salen del audio de la grabación de referencia; no se suben al repo).
