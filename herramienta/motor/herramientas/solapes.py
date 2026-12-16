"""Busca cuadros donde el rótulo de arriba (o el gancho) cae sobre algo cargado del 3D (personas, números 3D, columnas...).
uso: python solapes.py <proyecto> [paso]"""
import sys, cv2, numpy as np, json
sys.path.insert(0, '/root/.claude/skills/diorama-animal/motor/variantes/burro'); sys.path.insert(0, '/root/.claude/skills/diorama-animal/motor')
from linea import Linea
p = sys.argv[1]; paso = int(sys.argv[2]) if len(sys.argv) > 2 else 3
P = f'/home/user/videos/{p}'; L = Linea(P); rot = L.textos(); nf = L.nf
g = json.load(open(P + '/guion.json')); desde = int(g.get('textos_desde', 0))
def activo(f):
    if f < desde: return 'gancho'
    for j, (f0, t) in enumerate(rot):
        f1 = rot[j + 1][0] if j + 1 < len(rot) else nf + 30
        if t and max(f0, desde) <= f < f1: return t
    return None
malos = []
for f in range(0, nf, paso):
    t = activo(f)
    if not t: continue
    im = cv2.imread(f'{P}/capas/f{f:05d}.png')
    if im is None: continue
    y0, y1 = (240, 520) if t == 'gancho' else (270, 400)
    band = cv2.cvtColor(im[y0:y1, 60:1020], cv2.COLOR_BGR2GRAY)
    ed = cv2.Canny(band, 60, 140).mean() / 255
    if ed > .035: malos.append((f, round(ed, 3), t))
for m in malos: print(*m)
print('total', len(malos))
