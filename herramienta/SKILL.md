---
name: diorama-animal
description: Hace reels verticales 100 % animados por código en el formato «Diorama animal 3D»: un animal low-poly facetado en un bloque de terreno flotante (Blender Eevee) que desmiente su mala fama punto por punto con datos verificados; término amarillo arriba, una palabra blanca a la vez, tarjetas de dato y checklist final; voz con ElevenLabs. Usar cuando el usuario pida «diorama animal», «animal 3D low-poly», «por qué no deberías usar X como insulto», «mitos de un animal en 3D».
---

# Diorama animal 3D · reel animado por código

Haces el video COMPLETO y lo entregas: guion → voz → animación → render → QA → video final abierto. No entregues planes ni partes.
Un video a la vez, con el tema y la voz del usuario. Nada de producción masiva ni de automatizar canales: el usuario crea su propio contenido.

Este formato se construyó con correcciones reales sobre videos terminados. **Cada regla de abajo es obligatoria**: existe porque algo salió
mal antes. Si el usuario te corrige algo nuevo, agrégalo a la sección 7 en el mismo turno.

**Regla de oro: una vez que empiezas, no le preguntas nada al usuario** ni le pides que confirme o elija: tú decides todo
(variante, guion, escenas, música, reintentos, gasto de voz) y sigues hasta entregar el video. La única pregunta es la de la voz (§ 0), una sola vez.

## Mapa de la skill
```
SKILL.md · INSTALAR.md · requirements.txt · perfil.ejemplo.json · env.ejemplo
motor/nucleo/          tiempo, texto, lienzo, subtítulos, audio, QA, voz, render (no lo cambies salvo para arreglar un error)
motor/herramientas/    ElevenLabs, verificación con Whisper, master de audio
motor/marca/           aquí van los PNG oficiales de logos y el avatar, si el usuario los da (el kit no trae ninguno)
motor/variantes/burro/motor.py         compone capas 3D + término arriba + palabra por palabra + tarjetas + checklist + audio; comandos capas, choques, camara, chequeo, prueba, render
motor/variantes/burro/linea.py         anclas: eventos, textos, tarjetas, checklist y efectos desde guion.json
motor/variantes/burro/toon3d.py        kit 3D (materiales, piezas con bisel, cámara, chequeo de choques, render)
motor/variantes/burro/escena_burro.py  la escena de ejemplo: el burro en tres bloques (rancho, experimento, noche)
ejemplos/burro/                        guion.json de ejemplo con todas sus anclas + descripcion.md con las fuentes
```
Llama `<SKILL>` a la carpeta de este archivo y `PY` al Python del entorno de la skill (ver INSTALAR.md): Mac `~/.venvs/diorama-animal/bin/python`
(o donde el usuario prefiera; anota la ruta en perfil.json → `python`) · Windows (Git Bash, el que usa Claude Code) `"$HOME/.venvs/diorama-animal/Scripts/python.exe"`. Ponlo siempre entre comillas: la ruta puede llevar espacios o acentos.
Si copias un motor fuera de la skill y no la instalaste en `~/.claude/skills/diorama-animal`, define `KIT_MOTOR=<SKILL>/motor`.

## 0 · Primera vez (una sola vez por computadora)
1. **Instala** con un solo comando (córrelo en segundo plano: la primera vez tarda 10–30 min; se puede repetir y sigue donde se quedó):
   Mac `bash "<SKILL>/instalar/instalar.sh"` · Windows `powershell -NoProfile -ExecutionPolicy Bypass -File "<SKILL>\instalar\instalar.ps1"`.
   Instala Python 3.12 y las librerías (con uv: sin contraseña ni administrador), **Blender** (de blender.org; si ya tiene uno 4.2 o superior, usa ese), el modelo de Whisper, deja `perfil.json`
   con valores por defecto y hace una prueba sin voz. Al final dice «LISTO», la ruta de `PY` y la de la prueba: mírala.
   Si falla, lee el error y el registro que indica, arréglalo tú y vuelve a correrlo. `INSTALAR.md` explica lo mismo a mano, solo por si hace falta.
   **Nunca le pidas al usuario que instale, copie, edite archivos o escriba comandos: todo lo haces tú.**
2. **Perfil:** no preguntes nada. `perfil.json` ya queda con valores por defecto (sin firma, sin avatar, sin música, es-MX).
   Si el usuario te da su @, su foto o su música, guárdalos ahí.
3. **Voz — la única pregunta, una sola vez** (si `PY "<SKILL>/instalar/voz_ia.py" --estado` ya dice qué eligió, no preguntes):
   «¿Quieres que tus videos lleven voz con IA de ElevenLabs?»
   - **Sí:** pídele su API key (elevenlabs.io → Developers → API Keys → crear) y, cuando la pegue, `PY "<SKILL>/instalar/voz_ia.py" --clave <la clave>`.
     La valida, la guarda solo en su computadora (en todas sus skills de video), elige su voz (la suya clonada si tiene; si no, una de
     ElevenLabs) y dice su saldo. **Nunca repitas la clave ni la copies a otro lado.** Otra voz: `--voz "<nombre>"` (`--voces` las lista).
   - **No:** `PY "<SKILL>/instalar/voz_ia.py" --sin-ia`. Cada video lleva **su voz grabada**: con el guion listo, dáselo para que lo lea de
     corrido en una nota de voz del celular y pídele el archivo; luego `PY "<SKILL>/instalar/voz_propia.py" <proyecto> <archivo>`
     deja `voz.wav` y `palabras.json` (no gasta). Si dijo algo distinto, cambia el `texto` de esa línea a lo que dijo y vuelve a correrlo.

No vuelvas a preguntar lo que ya está en `perfil.json`.

## 1 · Flujo por cada video (en orden, sin saltarte nada)
1. **Elige la variante** (si el usuario no la dijo, propón una en una línea y por qué):
   - **burro** — la única variante (escena de ejemplo; para otro animal se escribe su escena, § 4).
2. **Proyecto:** crea una carpeta para el video (p. ej. `videos/<tema-corto>/`) FUERA de la skill; copia ahí el ejemplo de la variante como punto de partida.
3. **Guion** (forma en `ejemplos/<variante>/`; fórmula en § 3). **Investiga y verifica cada dato** en fuentes reales y guarda las URL en
   `descripcion.md`. Si un dato no tiene fuente, quítalo. Enséñale el guion en pocas líneas y sigue sin esperar su aprobación (decide tú).
4. **Prueba visual sin voz (gratis):** sin `palabras.json` el motor inventa tiempos de palabra, así que ya ves la animación: `PY <motor> <proyecto> prueba 0.5 3 6 9 …` → `revision/prueba.jpg`.
   Construye o ajusta la escena del tema (§ 4) y corrige lo que se vea mal ANTES de pagar la voz.
5. **Voz:** `PY <SKILL>/motor/nucleo/voz.py <proyecto> saldo` → que quepa en su saldo; genera sin pedir permiso y al entregar di cuánto costó.
   **Con su voz grabada** (eligió no usar IA, § 0): en lugar de esto, `PY <SKILL>/instalar/voz_propia.py <proyecto> <archivo>` (no gasta).
   Luego `PY <SKILL>/motor/nucleo/voz.py <proyecto>` (una sola toma corrida, verificación literal, marcas por palabra → `voz.wav`, `palabras.json`).
   Si algo falla, lee POR QUÉ (`audio/verificacion.json`) antes de pagar otro intento (§ 5).
6. **Ajusta las anclas** a la voz real y repite `prueba` en los momentos clave. Revisa tú cada imagen (§ 6).
7. **Render:** `PY <motor> <proyecto> render` (hasta 4 procesos; con poca RAM, `--procesos 2`). Hace mezcla, master a −14 LUFS y ≤ −1 dBTP,
   hoja de cuadros y QA. El video queda en `<proyecto>/final/<proyecto>.mp4`.
8. **QA:** `qa.json` debe decir `ok: true`. Abre `final/<proyecto>-hoja.jpg` y míralo completo con tus ojos.
9. **Entrega:** abre el video (`open` en Mac, `start` en Windows) y di en pocas líneas qué hiciste, qué revisar y la descripción con fuentes.

Comandos del motor:
```
PY <motor> <proyecto> prueba 0.5 3.2 8.1     → revision/prueba.jpg (cuadros sueltos)
PY <motor> <proyecto> secuencia 7.9 12       → revision/seq-7.9.jpg (12 cuadros seguidos: para revisar movimiento)
PY <motor> <proyecto> render [--procesos 2]  → final/<proyecto>.mp4 + -hoja.jpg + qa.json
PY <motor> <proyecto> audio | qa             → solo remezcla | solo QA
PY <motor> <proyecto> demo 0 8 [salida.mp4]  → clip mudo de 8 s con loop (para mostrar el estilo)
```

## 2 · El estilo (especificación medida)
**Qué es:** un animal 3D low-poly en un bloque de terreno flotante; la voz repite el insulto o la fama del animal y **la desmiente
punto por punto con datos verificados**. 1080×1920, 30 fps, H.264, 50–80 s. Blender Eevee **sin contorno** + composición en skia.
**Look:**
- Animal facetado (caras planas, sin suavizado ni contorno): el volumen lo dan las facetas con un sol difuso real.
- Bloque de terreno ~14 × 14 m con **corte visible de estratos** (4 tonos de tierra), pasto seco en conos, utilería de rancho (cerca, palapa,
  tambo, acacia, heno); dunas y nubes low-poly detrás, cielo azul liso. Un bloque por idea (aquí: rancho de día, experimento, noche).
- Noche para el dato que pasa de noche: mundo azul oscuro, estrellas, luna, ojos que brillan.
**Cámara:** por **tomas con corte seco** ancladas a palabras, lente 60: general (d ≈ 28), medio (≈ 12), primer plano de cabeza (≈ 3),
cenital (elevación ≈ 50°). Dentro de cada toma, un empuje lento.
**Texto (4 capas, zonas fijas):** término **amarillo** con contorno negro arriba (y≈330) · **una palabra blanca a la vez** a media altura
(y≈1240) · **tarjeta de dato** con borde blanco al centro (y≈640) · **checklist final** con palomitas y tachas.
**Audio:** voz + pop en cada término y tarjeta, efecto en cada acción (whoosh cuando corre, golpe cuando cae algo), palomita / sello en el checklist. −14 LUFS.

## 3 · Guion (fórmula)
1. **Gancho = el insulto o la fama en lista** («Llamarle X a alguien es decirle A, B, C y D»).
2. **Giro inmediato:** «casi nada de eso es cierto».
3. **Cada punto como pregunta** («¿A?») + **un dato verificado que lo desmiente**, mostrado con el animal haciendo exactamente eso.
4. **El único que sí es cierto** («¿D? Ahí sí…») + por qué hasta eso es útil.
5. **Checklist en voz** («A: falso. B: falso. C: falso. D: cierto.») y **cierre propio** que voltea el insulto.
6. Frases de 2–5 s, segunda persona, presente. **Cada dato con fuente en `descripcion.md`**; si el dato es secundario, dilo («se reporta»).

## 4 · Cómo se hace un tema nuevo
Todo se ancla a **palabras** del guion en `guion.json` (copia `ejemplos/burro/`):
- `lineas`: la voz (texto + tts). `escena`: qué escena 3D usa (`"burro"` = `motor/variantes/burro/escena_burro.py`).
- `eventos`: `{nombre: ANCLA}` — el cuadro en que empieza cada acción o toma. La escena dice qué nombres necesita (lista `REQ` arriba de
  `escena_burro.py`; si falta uno, el motor lo dice).
- `textos`: `[[ANCLA, "TÉRMINO"], …]` — el término amarillo de arriba; `""` lo quita. Cada uno se queda hasta que entra el siguiente.
- `tarjetas`: `[{"de": ANCLA, "a": ANCLA, …}]` con `titulo`, `grande`, `chico`, `icono` (`ojo` | `gota` | `termometro` | vacío) o `filas`
  `[["NOMBRE", "detalle", 1|0], …]` (tabla con palomita / tacha). Sin ícono = número grande solo.
- `checklist`: `{"items": [[ANCLA, "TEXTO", 1|0], …], "fin": ANCLA}`.
- `sfx` (opcional): `[[ANCLA, "pop", 0.4], …]` — si falta, la escena «burro» trae los suyos. Efectos: pop, ding, palomita, tecla, whoosh, sello, golpe, tic, destello.
- **ANCLA:** `"3:quieto"` (palabra «quieto» de la línea 3; sin acentos; prefijo de ≥ 4 letras vale) · `"3:se#2"` (la 2.ª «se») · `"3:quieto>"`
  (final de la palabra) · `"3:^"` / `"3:$"` (inicio / final de la línea) · corrimientos `"+0.3"` s o `"-6f"` cuadros · `"evento:corre+10f"`.
  Sin voz, el motor inventa tiempos de palabra; con la voz real (`palabras.json`), las anclas se mueven solas.

**Con la escena «burro»:** reescribe el guion con tus palabras y vuelve a anclar cada evento a la palabra que lo dice. Las ideas van en ese
orden (terco → tonto → flojo → agua → orejas → checklist); puedes acortar frases pero no saltarte bloques.

**Animal nuevo:** escribe `motor/variantes/burro/escena_<animal>.py` copiando la forma de `escena_burro.py`:
1. Lista los 3–5 datos del guion y, para cada uno, **qué hace el animal en pantalla** (eso decide los bloques de terreno y la utilería).
2. El animal sale de `animal(nombre, especie, escala)` (cuadrúpedo por partes: tronco, cuello, cabeza, orejas, 4 patas con rodilla, cola);
   agrega la especie en `ESP` con sus colores y proporciones (`hip`, `oreja`, `cuello`, `cabeza`, `largo`, `panza`, `cola`). Para un animal que
   no sea cuadrúpedo, modélalo con `loft` (secciones elípticas sin suavizado) y `bola` (icosfera facetada).
3. Poses con `pose(...)`, caminatas con `ruta(puntos, f0, f1, f)`, tomas con `toma(f0, f1, mira, az, el, d)`. `update(f)` debe ser **función pura del cuadro**.
4. Declara `REQ` con los nombres de evento que usas, ponlos en `guion.json → eventos` y `"escena": "<animal>"`.

**Comandos (en este orden):**
```
PY <motor> <proyecto> capas --escala .5 --samples 6 --frames 0-2000:60   # pocos cuadros a media resolución (rápido)
PY <motor> <proyecto> prueba 1 5 9 …        → revision/prueba.jpg  (míralo: encuadre, animal, textos)
PY <motor> <proyecto> choques               → tiene que dar 0 choques (BVH) antes del render final
PY <motor> <proyecto> camara                → 0 cuadros con la cámara dentro de un objeto
PY <motor> <proyecto> chequeo               → 0 textos encimados o fuera de zona
(voz) → borra capas/ → PY <motor> <proyecto> capas   (calidad final, por bloques de 25, no pisa lo hecho)
PY <motor> <proyecto> render
```
`--frames` acepta `a-b`, listas `1,5,9` y saltos `a-b:paso`. Si cambias la voz o los eventos, borra `capas/` y vuelve a correrlo.

## 5 · Voz (ElevenLabs)
- Modelo `eleven_v4`, `language_code: "es"`, stability 0.5, similarity 0.85 (lo fija `voz.py`). La voz es la del usuario (`perfil.json → voz_id`).
- **Una sola voz = TOMA CORRIDA:** todo el guion en una sola petición (`voz.py` lo hace por defecto). Nunca pegues líneas sueltas ni uses `next_text`.
- `tts` por línea: base natural y etiquetas solo en momentos clave: `[curious]`, `[warm]`, `[playful]`, `[firm]`, `[short pause]`. **Una emoción por frase.**
  Pausas: o `[short pause]` o puntos suspensivos en todo el guion, **nunca las dos** (`voz.py` corta antes de gastar si las mezclas).
- En `tts` las cifras van en palabras y las marcas como se pronuncian («Yutub», «Clod»…); `texto` conserva la ortografía real.
- **Tope: 2,500 caracteres por video**, reintentos incluidos. Antes de generar, `saldo` (que quepa). No pidas permiso: al entregar, di cuánto costó.
- **Una sola toma por defecto:** `voz.py` genera UNA vez (`--intentos 1`). Solo tras leer por qué falló, `--intentos 2` (decídelo tú; una vez por video). Tope propio del video en `guion.json → "tope_caracteres"` (p. ej. 350 para una prueba).
- El saldo de ElevenLabs tarda unos minutos en actualizarse; el gasto real queda en `audio/eleven_gasto.json`.
- **Antes de pagar un reintento, lee por qué falló.** Lo que no cuesta: `armar`, `verificar`, `recorte_ini` (quita un silencio o un «Eh» real
  antes de la primera palabra) y `toma` (elige una toma ya pagada). Whisper duda con cifras: si la pasada literal coincide y solo fallan
  numerales, la línea PASA.
- **No regeneres una voz que el usuario ya aprobó.** Si cambias el guion después, avisa cuánto cuesta rehacerla.
- **Nunca recortes la voz a mano.** `recortar()` solo acorta pausas > 0.8 s dentro del silencio real; el final conserva toda la cola natural.

## 6 · QA y revisión con tus ojos
El QA del motor (`qa.json`) exige: voz en el cuadro 0 · pausas ≤ 0.8 s · cierre ≤ 0.6 s tras el final COMPLETO de la última palabra ·
ninguna palabra cortada (`palabras_completas`) · pasada literal del `voz.wav` final contra el guion (`literal_final`; lee `aceptadas`) ·
zona segura · −14 LUFS / ≤ −1 dBTP · vetos de texto. Si algo falla: arréglalo, no lo ignores. Si decides aceptar una alerta (p. ej. Whisper
oye mal una palabra que sí está bien dicha), mídela, escríbelo y díselo al usuario.

**Revisión visual obligatoria** (hoja de cuadros completa + `prueba` en cada momento clave). Pregúntate en cada cuadro:
- ¿Lo que se ve representa LITERALMENTE lo que se dice en ese momento? ¿Se entiende sin sonido?
- ¿Hay una sola idea en pantalla? ¿Algo de la escena anterior sigue estorbando?
- ¿Algo se encima (texto sobre texto, objeto sobre subtítulo, píldora sobre el protagonista)?
- ¿El protagonista ocupa 60–75 % del ancho y está al centro? ¿Algo importante cae en la zona de la interfaz?
- ¿Se ve con volumen y textura, o plano como clip-art?
Corrige y vuelve a revisar hasta que todo pase.

- **Falso positivo:** si mides que una falla no es real (p. ej. un final carrasposo que baja poco a poco), anótalo en `guion.json → "qa_aceptadas": {"palabras_completas": "medido: cola baja a −60 dB antes de la siguiente palabra"}` y dile al usuario cuál aceptaste y por qué. Nunca lo uses para tapar un corte real.

## 7 · Reglas que salieron de correcciones reales (obligatorias)
**Del formato**
1. **Lente 60** (nunca < 40), y la cámara **nunca dentro de un objeto** (`camara` = 0): corte seco entre tomas, empuje lento dentro de la toma.
2. **Nada se interpenetra:** `choques` tiene que dar 0 antes del render final (animal contra utilería, contra el terreno y contra el pasto:
   el pasto se excluye por zonas alrededor de cada animal y de cada pieza).
3. **El mundo es el animal:** un bloque por idea, con la utilería que esa idea necesita; nada de escenografía que no se explica.
4. **Lo que se ve es literalmente lo que se dice:** «se queda quieto» = el animal quieto mientras el otro huye; el dato llega con la acción.
5. **Datos verificados** con fuente en `descripcion.md`; nada inventado ni exagerado. Si es un dato reportado, dilo así.
6. **Zonas fijas de texto:** término arriba (y≈330), tarjeta al centro (y≈640), palabra blanca abajo (y≈1240); una tarjeta a la vez y nunca
   encima del término (`chequeo` = 0).
0. **Animales lo más realistas posible dentro del estilo** (pedido del dueño, para siempre): mismo estilo low-poly/cartoon de siempre,
   pero la anatomía tiene que leerse al instante como el animal real. Antes de modelar, repasa los rasgos que lo identifican
   (proporciones, forma de cabeza, ojos del tamaño y color reales, nariz/hocico, orejas, color y marcas del pelaje, postura) y
   compara la vista previa con cómo es de verdad. Nada de ojos grandes y blancos de dibujo si el animal real no los tiene, ni piezas
   que parezcan sombreros, conos o bolas sueltas. Ejemplo corregido: el gorila (cresta redondeada hacia atrás, ceja gruesa, cara negra,
   ojos pequeños marrones hundidos, nariz ancha, orejas pequeñas, espalda plateada).
   También: colmillos que asoman con la boca cerrada = dientes de sable; en el león, los superiores solo se ven al abrir la boca.
00. **Mientras sale el gancho grande (2 líneas, primeros 75 cuadros), NADA debajo** (pedido del dueño): ni rótulo amarillo ni
   subtítulos. Pon `"textos_desde": 75` en guion.json (motor.py no dibuja rótulo ni palabra antes de ese cuadro) y los
   subtítulos empiezan justo cuando termina el gancho.
000. **NUNCA texto encima de otro texto ni de nada importante: que se vea todo limpio** (pedido del dueño, para siempre).
   - Nada de números/letreros en 3D que repitan o choquen con el rótulo amarillo (ej.: el «6» 3D del mosquito, los carteles
     «1 KM» del león detrás de la cabeza del chico): si el rótulo ya lo dice, el 3D sobra; si algo 3D sale cortado en un borde, fuera.
   - Nada de gente/columnas/objetos pasando por detrás del rótulo: vacía ese rótulo ("" en textos) o muévelo con
     `"rotulo_y": [[f0, f1, y]]` en guion.json.
   - Ningún rótulo que repita el gancho justo después (el «¿HASTA DÓNDE SE OYE?» tras «¿DESDE CUÁNTOS KM…?»).
   - COMPROBAR SIEMPRE antes de mandar: `$PY motor/herramientas/solapes.py <proyecto>` (marca cuadros con algo cargado
     detrás del rótulo/gancho) + hoja de 1 cuadro por segundo del vídeo final mirada entera.
7. **Animales sin contorno y facetados:** sin suavizado; el color plano de cada parte y el sol hacen el look.
8. **Rendimiento:** renderiza por bloques (el motor lo hace: proceso nuevo cada 25 cuadros) y oculta lo que no está en toma.
   Para que la Mac no se duerma: `caffeinate -dims PY <motor> <proyecto> capas`. En Windows no existe `caffeinate` ni hace falta: `PY <motor> <proyecto> capas` (el motor le pide a Windows que no se suspenda mientras corre Blender).
9. Blender **uno a la vez** (el motor espera si hay otro abierto) y RAM ≤ 80 %.

**Generales**
**Escenas y encuadre**
1. **Una escena por concepto.** Las escenas no se mezclan: deja en pantalla SOLO lo que se está explicando; lo de la escena anterior sale antes de que entre lo nuevo.
2. **El mundo es el del tema.** No metas objetos o lugares que no aporten a la explicación (un decorado bonito que no se explica distrae).
3. **Lo que se ve representa lo que se dice**, al cuadro: cada sustantivo importante aparece cuando se nombra (0–6 cuadros después).
4. **Encuadre:** el protagonista ocupa 60–75 % del ancho; lo importante al centro; nada importante en la zona de la interfaz.
5. **Nada encimado y espacios parejos:** zonas fijas por elemento; titulares y subtítulos sin huecos de palabras que aún no salen.
6. **Entradas suaves** con desenfoque de movimiento; sin rebotes duros ni sacudidas largas.
7. **Formas con forma:** nada distorsionado ni piezas que se meten unas en otras; si un objeto atraviesa a otro, corrígelo.
8. **Logos:** nunca dibujados con código. Si hace falta uno, PNG oficial que dé el usuario; si no, no se pone.
9. **Cero texto escrito dentro del código** que dependa del tema: todo va en `guion.json` o `plan.json`.

19. **Nivel del ejemplo, no menos (prueba real: un tema nuevo salió más plano que el original).** Cada objeto protagonista se arma con
    VARIAS piezas (cuerpo, borde, tapa, asa, detalle), cada pieza con degradado de dos tonos, reflejo especular suave, sombra de contacto
    en el piso y una textura sutil del material (grano, poros, vetas). El fondo nunca es liso: degradado + viñeta + bokeh o partículas lentas.
20. Antes de la voz, compara tu `prueba` lado a lado con el mismo momento del ejemplo de la variante (`ejemplos/<variante>`): si el tuyo
    se ve más plano, más chico o más vacío, agrega piezas y textura hasta igualarlo.

**Voz y audio**
10. Toma corrida, emoción con etiquetas, pausas naturales ≤ 0.8 s, sin silencios muertos, sin ecos ni palabras incompletas.
11. Ninguna palabra se corta, ni al inicio ni al final; el video termina ≤ 0.6 s después del final real de la última palabra. Sin outro.
12. Sin música por defecto; SFX mínimos y nunca sobre palabras: colócalos en el hueco ANTES de la palabra ancla o en una pausa, nunca en `F[palabra]`. Nada de ruidos constantes de fondo.

**Contenido**
13. Datos verificados con fuente (URL en `descripcion.md`); sin cifras inventadas.
14. Guion propio del usuario: nunca copies textos, personajes, marcas ni nombres de cuentas de videos de referencia; se toma solo la técnica.
15. Un video a la vez. Nada de producción masiva ni de canales automatizados.

**Proceso**
16. Mira tú cada imagen de prueba antes de seguir; nunca entregues sin revisar la hoja completa.
17. Antes de gastar voz: guion revisado por ti + que quepa en el saldo; al entregar, di cuánto costó (sin pedir permiso antes).
18. Si el usuario corrige algo, aplícalo y agrégalo aquí como regla nueva, para que no se repita.
19. (Panda rojo) La primera palabra debe sonar completa y clara: el recorte del arranque y la etiqueta [playful] la dejaron atropellada («Mucha» en 0.34 s). Mide la primera palabra; si dura notoriamente menos que en una toma corta de prueba, regenera solo la frase inicial (3 semillas, ~57 caracteres c/u), empálmala en el valle antes de la 3.ª palabra igualando volumen y quita la diferencia del centro de la primera pausa larga (solo silencio). Así el resto de la voz y el largo del video quedan iguales; re-renderiza solo los cuadros hasta esa pausa.
21. (Panda rojo, 2.ª corrección: «dice muha en vez de mucha») Whisper con contexto oye «Mucha» aunque suene «Muja»: la prueba válida es transcribir SOLO los primeros 0.7/0.9/1.1 s sin contexto; si sale «Muja/Buja», la «ch» inicial está floja. Quitar [playful] no bastó. Lo que sí funcionó: regenerar solo la frase inicial con `previous_text` de contexto (p. ej. «Escucha bien esto.») y sin etiqueta; pasa la prueba sin contexto. Empalmar en el valle antes de la 3.ª palabra (rms igualado, fundido 8 ms) y compensar en la primera pausa de silencio; si la diferencia es < 1 cuadro no hace falta re-renderizar capas, solo `render`. Haz esta prueba sin contexto a la primera palabra de TODO video antes de entregar.
22. (Hipo persigue, «no ha enganchado»: 38,5 % deslizaba en el rino) El cuadro 0 tiene que enseñar YA el momento más fuerte del video (el animal grande, boca abierta, encima del protagonista), nunca a gente de espaldas o el animal pequeño al fondo. Si la historia empieza tranquila, adelanta ~0.5 s el clímax (`update(f)` remapea los primeros cuadros a un cuadro posterior, `--hook`) y luego vuelve al principio. Encima, gancho de texto en dos líneas con `gancho_overlay.py` («EL TONTO DE TU AMIGO / VS. UN …»). Y en cada toma, el protagonista centrado (calcula el encuadre antes de renderizar). **Ojo al re-renderizar:** `gancho_overlay.py` reutiliza `final/<p>-sin-gancho.mp4` si ya existe: bórralo antes de volver a pasarlo, o el gancho se monta sobre el video viejo (pasó en mordida/carrera).
20. (Canal) El arte del canal (banner y foto de perfil) es genérico: varios animales de la serie juntos, nunca atado a un solo video. Se hace con `--arte` (opciones `transparente`, `ocultar`, `solo`) y se compone sobre fondo propio; pausar la cola de render mientras tanto (un Blender a la vez).

## 8 · Trampas que lo abaratan
1. Insultar al animal sin desmentirlo con un dato → es solo burla; cada punto necesita su dato y su fuente.
2. Cámara que atraviesa el terreno o el animal en un empuje → corre `camara` antes del render.
3. Animal suavizado o con contorno → pierde el look facetado.
4. Dos tarjetas o tarjeta + checklist a la vez → el ojo no sabe qué leer.
5. Saltarse `choques` → patas metidas en la cerca o en el pasto que se notan en el teléfono.

## 9 · Notas de esta máquina (Linux en la nube, sin GPU)
- Blender: la descarga de blender.org está bloqueada; se usa `bpy==4.2.0` de PyPI en `~/.club-videos/blender/bpyenv` con el lanzador
  `~/.club-videos/blender/blender` (entiende `--version`, `-b`, `-P`, `--python-expr`, `--`). Eevee va por software (mesa/EGL: `apt-get install libegl1 libegl-mesa0 libgl1-mesa-dri`): es lento.
- Si el contenedor es nuevo: reinstala corriendo `instalar/instalar.py` con `BLENDER=~/.club-videos/blender/blender` (ver arriba) — instalar.sh solo sirve en Mac.
- Red: Hugging Face (huggingface.co, us.aws.cdn.hf.co…) ya está permitido. La clave de ElevenLabs NO está en archivos: la pone el proxy en el
  encabezado `xi-api-key`; en `.env` va un valor de relleno (`proxy-injected-placeholder-key-000000`). Si da 401, la clave guardada está mal: pedirla otra vez con el formulario seguro.
- La clave actual no tiene permiso `user_read`: el saldo sale «no disponible»; antes de generar voz, calcula el costo por caracteres en vez de pedir el saldo.
- `eleven_es.saldo()` ya tolera la clave sin `user_read` (devuelve un saldo «infinito» y manda el tope del video).
- Render en esta máquina: ~7 s por cuadro a 1080×1920 con `--samples 6` (≈3.5 h para 58 s). `capas` no pisa lo hecho: si se corta, vuelve a correrlo.

- El lanzador de Blender fija PYTHONHASHSEED=0 (se re-ejecuta solo). Sin eso, `hash(nombre)` cambia en cada bloque de 25 cuadros y la escena se arma distinta: montes, montoncitos y facetas saltan cada 25 cuadros. Si alguna vez cambias de Blender, revisa que dos llamadas den el mismo `hash("x")` antes de renderizar; compara cuadros 24/25 en la hoja.

- **Memoria (dic 2026):** una escena con multitud (p. ej. 100 personas del gorila) ocupa ~5,4 GB por Blender. Dos o tres renders a la vez
  hacen que el sistema mate procesos sin avisar (OOM) y la cadena monta el vídeo con cuadros que faltan. Renders en serie, y antes de montar
  comprobar que `capas/` tiene NF cuadros (ver `cola_serie.sh`: repite `capas` hasta que no falte ninguno).

## 10 · Escenas hechas
- `escena_panda.py` (panda rojo): tronco nevado, bolita con cola-bufanda que se enrosca (`bolita()` + `enroscar()`), bosque de bambú con panda gigante,
  bosque de montaña con picos nevados y copos con ráfagas. Proyecto: `/home/user/videos/panda-rojo`. Sirve de base para cualquier animal de nieve.
