#!/bin/bash
# Render de la pelea, a prueba de cuelgues: hornea la escena una vez en out/escena.blend
# y relanza el render saltando los fotogramas que ya existen.
#   ./render.sh preview          960x540, 15 fps, sin niebla  -> out/prev
#   ./render.sh final [ini fin]  RES=1920x1080 SAMPLES=24     -> out/frames
set -u; cd "$(dirname "$0")"
RUN="python3 escena.py"; command -v blender >/dev/null && RUN="blender -b -P escena.py --"
MODE=${1:-final}; INI=${2:-1}; FIN=${3:-660}
if [ "$MODE" = preview ]; then BL=out/escena_prev.blend; OPTS="--preview"; OUT=out/prev
else BL=out/escena_${RES:-1920x1080}.blend; OPTS="--res ${RES:-1920x1080} --samples ${SAMPLES:-24}"; OUT=out/frames; fi
mkdir -p out
[ -f "$BL" ] || $RUN $OPTS --save "$BL" --frames 1 --out "$OUT"
STEP=1; [ "$MODE" = preview ] && STEP=2
falta() { for f in $(seq $INI $STEP $FIN); do [ -f "$OUT/$(printf %05d $f).png" ] || return 0; done; return 1; }
while falta; do $RUN $OPTS --load "$BL" --start $INI --end $FIN --out "$OUT" || echo "cuelgue: relanzo"; done
echo "render completo en $OUT"
