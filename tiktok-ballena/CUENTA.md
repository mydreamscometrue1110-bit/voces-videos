# Kit de la cuenta de TikTok

## Archivos
- `out/ciervo-ballena.mp4`: el vídeo (1080×1920, 73 s, audio a −14 LUFS)
- `out/foto-perfil.png`: foto de perfil (1080×1080; TikTok la recorta en círculo)
- `out/portada.png`: portada del vídeo (súbela como portada personalizada)

## Nombre
- **Nombre visible:** ¿Y si tu animal…?
- **@ propuesto:** `@situanimal` (alternativas: `@situanimal.es`, `@yasitransforma`, `@animalquecambia`)
  La disponibilidad no está comprobada: mírala en la app al crear la cuenta.

## Biografía (80 caracteres como máximo)
> Si tu animal cambiara de vida… ¿en qué se convertiría? 🐋 Datos 100 % reales

## Texto del vídeo
> Si tu ciervo quisiera vivir en el mar… 🦌➡️🐋 ¿Sabías que la ballena es pariente del hipopótamo? Comenta qué animal transformo en el siguiente 👇
> #ballena #animales #evolucion #sabiasque #curiosidades #ciencia #aprendeentiktok

## Fuentes (por si te preguntan en comentarios)
- Indohyus, un animal parecido a un ciervo y del tamaño de un mapache, que se escondía en el agua (Thewissen et al., Nature 2007): https://www.heraldnet.com/2007/12/19/deer-like-creature-identified-as-possible-whale-ancestor/
- Fósiles de transición, nariz que se desplaza hacia el espiráculo, pelvis vestigial, natación arriba-abajo, Ambulocetus (hace unos 50 millones de años): https://talkorigins.org/features/whales/default.htm
- El hipopótamo es el pariente vivo más cercano (Gatesy et al. 1996, citado en la fuente anterior)

## Próximos vídeos con el mismo formato (gancho «Si tu X quisiera Y, acabaría convertido en Z»)
1. Si tu oso pardo quisiera vivir en el hielo → oso polar
2. Si tu lobo quisiera vivir con humanos → perro
3. Si tu dinosaurio quisiera volar → pájaro
4. Si tu lagarto quisiera vivir bajo tierra → serpiente
5. Si tu oso quisiera comer solo bambú → panda (adaptación, no ancestro directo: hay que decirlo con cuidado)

## Rehacer el vídeo
```
cd tiktok-ballena && npm i
npx remotion render Ballena out/raw.mp4 --concurrency=4
ffmpeg -i out/raw.mp4 -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k out/ciervo-ballena.mp4
```
El navegador ya está configurado en `remotion.config.ts`.
