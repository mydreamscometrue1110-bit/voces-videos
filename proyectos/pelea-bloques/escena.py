"""Pelea cinemática de personajes de bloques — escena completa en Blender (Eevee).

Se ejecuta de dos formas:
  blender -b -P escena.py -- [opciones]
  python3 escena.py [opciones]            (con el módulo bpy instalado)
Opciones:
  --preview            960x540, 15 fps, sin niebla volumétrica (revisión rápida)
  --res WxH            resolución del render final (por defecto 1920x1080)
  --start N --end N    fotogramas a renderizar (1..705 = 23,5 s a 30 fps; la pelea son 660)
  --frames a,b,c       fotogramas sueltos
  --out DIR            carpeta de salida (PNG numerados)
  --samples N          muestras de Eevee
Todo es procedural y determinista (semilla fija): el mismo comando da el mismo vídeo.
"""
import bpy, bmesh, math, random, sys, os, argparse, time
from mathutils import Vector, Euler, Matrix, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('--preview', action='store_true'); ap.add_argument('--res', default='1920x1080')
ap.add_argument('--start', type=int, default=1); ap.add_argument('--end', type=int, default=660)
ap.add_argument('--frames', default=''); ap.add_argument('--out', default='out/frames')
ap.add_argument('--samples', type=int, default=24); ap.add_argument('--save', default='')
ap.add_argument('--load', default='', help='abrir un .blend ya horneado y solo renderizar')
A = ap.parse_args(argv)

def render_frames(frames, out):
    """Renderiza fotograma a fotograma saltando los que ya existen (se puede relanzar tras un cuelgue)."""
    sc = bpy.context.scene; os.makedirs(out, exist_ok=True)
    for f in frames:
        path = os.path.join(os.path.abspath(out), f'{f:05d}.png')
        if os.path.exists(path): continue
        t0 = time.time(); sc.frame_set(f); sc.render.filepath = path + '.tmp.png'
        bpy.ops.render.render(write_still=True); os.replace(path + '.tmp.png', path)
        print('fotograma', f, round(time.time() - t0, 1), 's', flush=True)

if A.load:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(A.load))
    fr = list(map(int, A.frames.split(','))) if A.frames else list(range(A.start, A.end + 1, 2 if A.preview else 1))
    render_frames(fr, A.out); sys.exit(0)

FPS = 30
FIGHT = 22.0
NF = int(FIGHT * FPS)            # 660 fotogramas de pelea
R = random.Random(7)

# ====================================================================== utilidades
cl = lambda x, a=0.0, b=1.0: min(b, max(a, x))
seg = lambda t, a, b: cl((t - a) / (b - a))
lerp = lambda a, b, x: a + (b - a) * x
sm = lambda x: x * x * (3 - 2 * x)
eo = lambda x: 1 - (1 - x) ** 3
def lerpv(a, b, x): return Vector(a).lerp(Vector(b), x)
def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.fps = FPS
W, H = (960, 540) if A.preview else map(int, A.res.split('x'))
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
ee = sc.eevee
def tryset(o, k, v):
    try: setattr(o, k, v)
    except Exception as e: print('aviso:', k, e)
tryset(ee, 'taa_render_samples', 8 if A.preview else A.samples)
tryset(ee, 'use_shadows', True); tryset(ee, 'shadow_ray_count', 2); tryset(ee, 'shadow_step_count', 6)
tryset(ee, 'use_volumetric_shadows', True); tryset(ee, 'volumetric_tile_size', '8')
tryset(ee, 'volumetric_samples', 48); tryset(ee, 'volumetric_start', 0.5); tryset(ee, 'volumetric_end', 90)
tryset(ee, 'volumetric_light_clamp', 0); tryset(ee, 'use_raytracing', False)
tryset(ee, 'fast_gi_method', 'GLOBAL_ILLUMINATION'); tryset(ee, 'use_fast_gi', True)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
tryset(ee, 'motion_blur_steps', 1)
sc.view_settings.view_transform = 'AgX'
tryset(sc.view_settings, 'look', 'AgX - Base Contrast')
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.frame_start, sc.frame_end = 1, NF

def link(o, coll=None):
    (coll or sc.collection).objects.link(o); return o

def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

def pbr(name, col, rough=0.5, metal=0.0, emit=None, es=0.0, sss=0.0):
    m, nt, b = node_mat(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if sss: b.inputs['Subsurface Weight'].default_value = sss
    return m

def noisy(name, c1, c2, scale=6.0, rough=0.9, bump=0.3, detail=6.0):
    m, nt, b = node_mat(name); b.inputs['Roughness'].default_value = rough
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65
    nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def emissive(name, col, strength):
    """Material de efecto: emisión pura, se desvanece con el valor 'fade' (0..1) animable."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs['Fac'].default_value = 1.0
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    tryset(m, 'surface_render_method', 'BLENDED'); tryset(m, 'use_transparency_overlap', True)
    m['fade_node'] = mx.name; m['emit_node'] = e.name
    return m

def fade_key(m, val, f):
    n = m.node_tree.nodes[m['fade_node']]; n.inputs['Fac'].default_value = val
    n.inputs['Fac'].keyframe_insert('default_value', frame=f)

def strength_key(m, val, f):
    n = m.node_tree.nodes[m['emit_node']]; n.inputs['Strength'].default_value = val
    n.inputs['Strength'].keyframe_insert('default_value', frame=f)

def cube(name, size, loc=(0, 0, 0), m=None, parent=None, bevel=0.02, top_pivot=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if top_pivot: v.co.z -= size[2] / 2
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'NONE'
        for p in me.polygons: p.use_smooth = True
        tryset(o.modifiers.new('wn', 'WEIGHTED_NORMAL'), 'keep_sharp', True)
    if m: me.materials.append(m)
    if parent: o.parent = parent
    o.location = loc
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = link(bpy.data.objects.new(name, None)); o.empty_display_size = .2
    if parent: o.parent = parent
    o.location = loc; return o

def ico(name, r, loc, m, sub=2, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me)); o.location = loc
    if m: me.materials.append(m)
    if parent: o.parent = parent
    return o

KEYED = []   # objetos con transformación animada por fotograma
def key_tr(o, f):
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
def key_vis(o, vis, f):
    o.hide_render = not vis; o.keyframe_insert('hide_render', frame=f)
    o.hide_viewport = not vis; o.keyframe_insert('hide_viewport', frame=f)

# ====================================================================== mundo, sol y niebla
world = bpy.data.worlds.new('mundo'); sc.world = world; world.use_nodes = True
wbg = world.node_tree.nodes['Background']
wbg.inputs['Color'].default_value = (0.42, 0.52, 0.42, 1); wbg.inputs['Strength'].default_value = 0.9

sun_d = bpy.data.lights.new('sol', 'SUN'); sun_d.angle = math.radians(1.5)
sun = link(bpy.data.objects.new('sol', sun_d))
tryset(sun_d, 'shadow_soft_size', .5)
fill_d = bpy.data.lights.new('relleno', 'AREA'); fill_d.size = 30; fill_d.energy = 2500
fill = link(bpy.data.objects.new('relleno', fill_d)); fill.location = (0, -30, 14)
fill.rotation_euler = (Vector((0, 0, 1)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
tryset(fill_d, 'use_shadow', False)

fog_m, fnt, _ = node_mat('niebla'); fnt.nodes.remove(fnt.nodes['Principled BSDF'])   # niebla volumétrica en un cubo envolvente
fog_v = fnt.nodes.new('ShaderNodeVolumePrincipled')
fog_v.inputs['Density'].default_value = 0.015; fog_v.inputs['Anisotropy'].default_value = 0.5
fnt.links.new(fog_v.outputs[0], fnt.nodes['Material Output'].inputs['Volume'])
fog = cube('niebla', (90, 90, 26), (0, 2, 12.9), fog_m, bevel=0)
if A.preview: fog.hide_render = True

# ====================================================================== bosque
ground_m = noisy('suelo', hexc('#2c3a18'), hexc('#4a4826'), scale=2.5, bump=0.4)
bpy.ops.mesh.primitive_plane_add(size=200); ground = bpy.context.object; ground.data.materials.append(ground_m)

# arroyo: tira sinuosa de agua detrás de la zona de pelea
def stream_y(x): return 7.5 + 2.2 * math.sin(x * 0.12) + 1.0 * math.sin(x * 0.31 + 1)
water_m = pbr('agua', hexc('#1d3a34'), rough=0.04, metal=0.0)
bm = bmesh.new(); prev = None
for i in range(161):
    x = -45 + i * 0.6; y = stream_y(x); w = 1.3 + .3 * math.sin(x * .5)
    a = bm.verts.new((x, y - w, 0.03)); b = bm.verts.new((x, y + w, 0.03))
    if prev: bm.faces.new((prev[0], a, b, prev[1]))
    prev = (a, b)
me = bpy.data.meshes.new('arroyo'); bm.to_mesh(me); bm.free(); link(bpy.data.objects.new('arroyo', me)).data.materials.append(water_m)
rock_m = noisy('roca', hexc('#4a4a46'), hexc('#8a877c'), scale=4, rough=.8, bump=.8)
moss_m = noisy('musgo', hexc('#33451c'), hexc('#5d6b2c'), scale=8, rough=.9, bump=.5)
for i in range(70):
    x = R.uniform(-40, 40); y = stream_y(x) + R.choice([-1, 1]) * R.uniform(1.2, 2.2)
    o = ico('piedra', R.uniform(.2, .6), (x, y, 0), rock_m if R.random() < .7 else moss_m, sub=1, smooth=False)
    o.scale = (R.uniform(.8, 1.6), R.uniform(.8, 1.4), R.uniform(.4, .7)); o.rotation_euler.z = R.uniform(0, 6)

# hierba densa: briznas triangulares en una sola malla
grass_m = noisy('hierba', hexc('#3e5a1c'), hexc('#7d8a32'), scale=.8, rough=.7, bump=0)
grass_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .1
bm = bmesh.new()
NGR = 40000 if A.preview else 150000
for i in range(NGR):
    x = R.uniform(-26, 26); y = R.uniform(-20, 20)
    if abs(y - stream_y(x)) < 1.6: continue
    h = R.uniform(.18, .55) * (1.3 if abs(x) > 12 or abs(y) > 8 else 1)
    a = R.uniform(0, 6.28); lx, ly = math.cos(a) * .028, math.sin(a) * .028
    tx, ty = R.uniform(-.12, .12), R.uniform(-.12, .12)
    v1 = bm.verts.new((x - lx, y - ly, 0)); v2 = bm.verts.new((x + lx, y + ly, 0)); v3 = bm.verts.new((x + tx, y + ty, h))
    bm.faces.new((v1, v2, v3))
me = bpy.data.meshes.new('hierba'); bm.to_mesh(me); bm.free()
link(bpy.data.objects.new('hierba', me)).data.materials.append(grass_m)

bark_m = noisy('corteza', hexc('#2a2119'), hexc('#4c3d2e'), scale=14, rough=.95, bump=1.0)
leaf_ms = [noisy(f'hojas{i}', hexc(c1), hexc(c2), scale=5, rough=.75, bump=.6) for i, (c1, c2) in
           enumerate([('#1f3412', '#4b6a22'), ('#28401a', '#5f7a2a'), ('#1a2c10', '#3d5a1c')])]
for m in leaf_ms: m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .2
cloud = bpy.data.textures.new('nubes', 'CLOUDS'); cloud.noise_scale = .5

def tree(x, y, h, r, giant=False):
    me = bpy.data.meshes.new('tronco'); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=14, radius1=r * (1.6 if giant else 1.15), radius2=r * .45, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
        if v.co.z < .5: v.co.x *= 1.25; v.co.y *= 1.25        # base ensanchada (raíces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    t = link(bpy.data.objects.new('tronco', me)); t.location = (x, y, 0); me.materials.append(bark_m)
    for k in range(6 if giant else 4):
        a = R.uniform(0, 6.28); L = R.uniform(2.5, 4.5) * (1.6 if giant else 1); z = h * R.uniform(.55, .85)
        o = cube('rama', (r * .35, r * .35, L), (x + math.cos(a) * L * .35, y + math.sin(a) * L * .35, z + L * .3), bark_m, bevel=0)
        o.rotation_euler = (math.sin(a) * -.9, math.cos(a) * .9, 0)
    n = 26 if giant else 14
    for k in range(n):
        a = R.uniform(0, 6.28); rr = R.uniform(0, (7 if giant else 4))
        o = ico('copa', R.uniform(1.6, 2.8) * (1.5 if giant else 1), (x + math.cos(a) * rr, y + math.sin(a) * rr, h + R.uniform(-2, 3)),
                R.choice(leaf_ms), sub=3)
        o.scale.z = .8
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = cloud; d.strength = .9; d.texture_coords = 'GLOBAL'

tree(12.5, 9.0, 24, 1.5, giant=True)                    # árbol gigante (derecha en el plano inicial)
placed = 0
while placed < 55:
    x, y = R.uniform(-45, 45), R.uniform(-40, 45)
    d = math.hypot(x - 1, y)
    if d < 15 or (y < -6 and d < 28) or abs(y - stream_y(x)) < 2.5 or math.hypot(x - 12.5, y - 9) < 8: continue
    tree(x, y, R.uniform(12, 19), R.uniform(.45, .8)); placed += 1
bush_m = leaf_ms[1]
for i in range(40):
    x, y = R.uniform(-24, 24), R.uniform(-4, 22)
    if abs(y) < 4 and abs(x) < 14 or abs(y - stream_y(x)) < 2: continue
    for k in range(3):
        o = ico('arbusto', R.uniform(.5, .9), (x + R.uniform(-.6, .6), y + R.uniform(-.6, .6), .3), bush_m, sub=2)
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = cloud; d.strength = .35; d.texture_coords = 'GLOBAL'

# ====================================================================== personajes
U = 0.5   # 1 unidad de bloque = 0,5 m  (altura total 2,5 m)
WHITE = pbr('blanco', hexc('#E8E8EC'), rough=.45)
NAVY = pbr('azul_marino', hexc('#1B2340'), rough=.55)
BLACK = pbr('negro', hexc('#0b0b0d'), rough=.5)
GLOSSB = pbr('gafas', hexc('#050506'), rough=.08, metal=.3)
CYAN_E = pbr('cian', hexc('#1fe0ff'), rough=.4, emit=hexc('#1fe0ff'), es=12)
BAND = pbr('cinta', hexc('#11b8e0'), rough=.5)
RED_E = pbr('ojos_vex', hexc('#ff4a1a'), rough=.4, emit=hexc('#ff4a1a'), es=14)
STEEL = pbr('acero', hexc('#d8dde4'), rough=.12, metal=1.0)

class Fighter:
    def __init__(s, name, pants, belt):
        s.root = empty(name)
        s.hips = empty(name + '_cadera', (0, 0, -0.25 + 0 * U), s.root)        # root en el centro del cuerpo (z=1,25 sobre los pies)
        s.chest = empty(name + '_pecho', (0, 0, 0), s.hips)
        cube(name + '_torso', (1 * U, 2 * U, 2 * U), (0, 0, U), WHITE, s.chest)
        cube(name + '_cinturon', (1.04 * U, 2.04 * U, .3 * U), (0, 0, .15 * U), belt, s.chest)
        s.head = empty(name + '_cabeza', (0, 0, 2 * U), s.chest)
        cube(name + '_cara', (U, U, U), (0, 0, .5 * U), WHITE, s.head)
        s.aL = empty(name + '_hombroI', (0, 1.5 * U, 1.9 * U), s.chest)
        s.aR = empty(name + '_hombroD', (0, -1.5 * U, 1.9 * U), s.chest)
        s.armL = cube(name + '_brazoI', (U, U, 2 * U), (0, 0, .1 * U), WHITE, s.aL, top_pivot=True)
        s.armR = cube(name + '_brazoD', (U, U, 2 * U), (0, 0, .1 * U), WHITE, s.aR, top_pivot=True)
        s.lL = empty(name + '_caderaI', (0, .5 * U, 0), s.hips)
        s.lR = empty(name + '_caderaD', (0, -.5 * U, 0), s.hips)
        cube(name + '_piernaI', (U * .98, U * .98, 2 * U), (0, 0, 0), pants, s.lL, top_pivot=True)
        cube(name + '_piernaD', (U * .98, U * .98, 2 * U), (0, 0, 0), pants, s.lR, top_pivot=True)
        s.handL = empty(name + '_manoI', (0, 0, -1.75 * U), s.aL)
        s.handR = empty(name + '_manoD', (0, 0, -1.75 * U), s.aR)
        s.anim = [s.root, s.hips, s.chest, s.head, s.aL, s.aR, s.lL, s.lR]

K = Fighter('Kenji', NAVY, NAVY)
cube('Kenji_cinta', (1.06 * U, 1.06 * U, .2 * U), (0, 0, .78 * U), BAND, K.head)
K.tails = []
for i, yy in enumerate((.12, -.12)):
    p = empty(f'Kenji_tira{i}', (-.53 * U, yy * U, .78 * U), K.head)
    cube(f'Kenji_tiraM{i}', (.9 * U, .06 * U, .14 * U), (-.45 * U, 0, 0), BAND, p, bevel=.005)
    K.tails.append(p); K.anim.append(p)
for yy in (.2, -.2):
    cube('Kenji_ojo', (.04, .1 * U * 1.6, .07), (.505 * U, yy * U, .55 * U), CYAN_E, K.head, bevel=0)
# katana: grupo en la mano derecha, la hoja sale hacia delante del puño (+x local)
K.kat = empty('katana', (0, 0, 0), K.handR); K.anim.append(K.kat)
cube('tsuka', (.34, .05, .06), (.0, 0, 0), BLACK, K.kat, bevel=.008)
cube('tsuba', (.03, .16, .16), (.19, 0, 0), BLACK, K.kat, bevel=.005)
blade_me = bpy.data.meshes.new('hoja'); bm = bmesh.new()
for i in range(13):
    u = i / 12; x = .2 + u * 1.15; curve = .06 * u * u
    bm.verts.new((x, -.012, curve)); bm.verts.new((x, .012, curve)); bm.verts.new((x, 0, curve + .045 * (1 - u * .6)))
bm.verts.ensure_lookup_table(); vs = bm.verts
for i in range(12):
    a, b = i * 3, (i + 1) * 3
    bm.faces.new((vs[a], vs[b], vs[b + 2], vs[a + 2])); bm.faces.new((vs[a + 1], vs[a + 2], vs[b + 2], vs[b + 1])); bm.faces.new((vs[a], vs[a + 1], vs[b + 1], vs[b]))
bm.to_mesh(blade_me); bm.free(); hoja = link(bpy.data.objects.new('hoja', blade_me)); hoja.parent = K.kat; blade_me.materials.append(STEEL)
saya = cube('saya', (1.3, .07, .08), (-.55 * U, .9 * U, .1 * U), BLACK, K.chest, bevel=.01)   # vaina en la cadera izquierda
saya.rotation_euler = (0, -.55, .15)

V = Fighter('Vex', BLACK, BLACK)
hat_me = bpy.data.meshes.new('sombrero'); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1.45 * U, radius2=0.02, depth=.75 * U)
bm.to_mesh(hat_me); bm.free()
hat = link(bpy.data.objects.new('sombrero', hat_me)); hat.parent = V.head; hat.location = (0, 0, 1.2 * U); hat_me.materials.append(BLACK)
for p in hat_me.polygons: p.use_smooth = True
cube('gafas', (.06, 1.02 * U, .2 * U), (.5 * U, 0, .55 * U), GLOSSB, V.head, bevel=.01)
for yy in (.2, -.2):
    cube('Vex_ojo', (.02, .16 * U, .05), (.535 * U, yy * U, .55 * U), RED_E, V.head, bevel=0)
for arm in (V.armL, V.armR):
    cube('guante', (1.06 * U, 1.06 * U, .75 * U), (0, 0, -1.55 * U), BLACK, arm.parent, bevel=.02)

# ====================================================================== efectos
AMBER = hexc('#ffa31a'); CYAN = hexc('#3fe6ff')
def crescent_mesh(name, Rr, span, width, white_ratio=.38, n=40):
    """Media luna plana en el plano XY, centrada en +X. Capa cian + núcleo blanco."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    def strip(wf, z, mi):
        prev = None
        for i in range(n + 1):
            s = i / n; a = -span / 2 + span * s; th = width * wf * math.sin(math.pi * s) ** .8
            o = bm.verts.new((math.cos(a) * Rr, math.sin(a) * Rr, z)); inn = bm.verts.new((math.cos(a) * (Rr - th), math.sin(a) * (Rr - th), z))
            if prev:
                f = bm.faces.new((prev[0], o, inn, prev[1])); f.material_index = mi
            prev = (o, inn)
    strip(1.0, 0, 0); strip(white_ratio, .004, 1); strip(white_ratio, -.004, 1)
    bm.to_mesh(me); bm.free(); return me

CRES = []
def crescent(t0, loc, d, nrm, Rr=1.6, span=2.4, width=.45, col=CYAN, dark=False, life=6, grow=3, travel=None, travel_t=.2):
    """Crea un tajo que aparece en t0 (escala 0→1 en `grow` fotogramas) y se desvanece en `life` fotogramas."""
    me = crescent_mesh('tajo', Rr, span, width)
    if dark:
        m1 = pbr('tajo_negro', (0.005, 0.005, 0.008), rough=.3); m2 = emissive('tajo_borde', CYAN, 6)
    else:
        m1 = emissive('tajo_c', col, 14); m2 = emissive('tajo_b', (1, 1, 1), 30)
    me.materials.append(m1); me.materials.append(m2)
    o = link(bpy.data.objects.new('tajo', me))
    d = Vector(d).normalized(); nrm = Vector(nrm).normalized(); y = nrm.cross(d).normalized(); x = y.cross(nrm)
    o.rotation_euler = Matrix((x, y, nrm)).transposed().to_euler()
    f0 = round(t0 * FPS) + 1
    o.location = loc; o.scale = (.05, .05, .05); key_vis(o, False, 1); key_vis(o, False, f0 - 1); key_vis(o, True, f0)
    o.keyframe_insert('scale', frame=f0); o.keyframe_insert('location', frame=f0)
    o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=f0 + grow)
    if travel is not None:
        o.location = travel; o.keyframe_insert('location', frame=f0 + round(travel_t * FPS))
    o.scale = (1.15, 1.15, 1.15); o.keyframe_insert('scale', frame=f0 + grow + life)
    for m in (m1, m2):
        if 'fade_node' in m:
            fade_key(m, 1, f0 + grow); fade_key(m, 0, f0 + grow + life)
    key_vis(o, False, f0 + grow + life + 1)
    CRES.append(o); return o

def mk_bolt(name, length, m, seed):
    rr = random.Random(seed); pts = [Vector((0, 0, 0))]
    n = 9
    for i in range(1, n + 1):
        pts.append(Vector((length * i / n, rr.uniform(-.25, .25) * length * .18, rr.uniform(-.25, .25) * length * .18)))
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .018; cu.bevel_resolution = 1
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    # rama secundaria
    sp2 = cu.splines.new('POLY'); k = rr.randint(3, 6); base = pts[k]; sp2.points.add(4)
    for j, p in enumerate(sp2.points):
        p.co = (*(base + Vector((j * .12 * length / 4, (j * .5) * .1 * length * rr.choice([-1, 1]), rr.uniform(-.1, .1) * length))), 1)
    o = link(bpy.data.objects.new(name, cu)); cu.materials.append(m); return o

BOLT_M = emissive('rayo', AMBER, 45)
BOLT_W = emissive('rayo_b', (1, .93, .8), 60)
bolts_big = [mk_bolt('rayoG', R.uniform(3, 6), BOLT_M if i % 3 else BOLT_W, 100 + i) for i in range(18)]
bolts_small = [mk_bolt('rayoP', R.uniform(.6, 1.2), BOLT_M, 200 + i) for i in range(10)]

core_m = emissive('nucleo', (1, .97, .9), 80); core = ico('nucleo', 1, (0, 0, -20), core_m, sub=3)
wave_m = emissive('onda', AMBER, 20)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.04, major_segments=96, minor_segments=8)
wave = bpy.context.object; wave.data.materials.append(wave_m)
fire_m = emissive('fuego', (1, .45, .12), 40); fire = ico('fuego', 1, (0, 0, -20), fire_m, sub=3)
aura_m, ant, _ = node_mat('aura'); ant.nodes.remove(ant.nodes['Principled BSDF'])
aura_v = ant.nodes.new('ShaderNodeVolumePrincipled'); aura_v.inputs['Density'].default_value = 0.0
_tc = ant.nodes.new('ShaderNodeTexCoord'); _gr = ant.nodes.new('ShaderNodeTexGradient'); _gr.gradient_type = 'SPHERICAL'
_nz = ant.nodes.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 3
_mul = ant.nodes.new('ShaderNodeMath'); _mul.operation = 'MULTIPLY'; _dm = ant.nodes.new('ShaderNodeMath'); _dm.operation = 'MULTIPLY'
_em = ant.nodes.new('ShaderNodeMath'); _em.operation = 'MULTIPLY'
ant.links.new(_tc.outputs['Object'], _gr.inputs['Vector']); ant.links.new(_tc.outputs['Object'], _nz.inputs['Vector'])
ant.links.new(_gr.outputs['Fac'], _mul.inputs[0]); ant.links.new(_nz.outputs['Fac'], _mul.inputs[1])
aura_dval = _dm.inputs[1]; aura_eval = _em.inputs[1]
ant.links.new(_mul.outputs[0], _dm.inputs[0]); ant.links.new(_dm.outputs[0], aura_v.inputs['Density'])
ant.links.new(_mul.outputs[0], _em.inputs[0]); ant.links.new(_em.outputs[0], aura_v.inputs['Emission Strength'])
aura_v.inputs['Emission Color'].default_value = (*AMBER, 1)
ant.links.new(aura_v.outputs[0], ant.nodes['Material Output'].inputs['Volume'])
aura = ico('aura', 2.0, (0, 0, -20), aura_m, sub=2)
smoke = []
for i in range(7):
    sm_m, snt, _ = node_mat(f'humo{i}'); snt.nodes.remove(snt.nodes['Principled BSDF'])
    sv = snt.nodes.new('ShaderNodeVolumePrincipled'); sv.inputs['Color'].default_value = (.55, .53, .5, 1); sv.inputs['Density'].default_value = 0
    snt.links.new(sv.outputs[0], snt.nodes['Material Output'].inputs['Volume'])
    o = ico('humo', 1, (0, 0, -20), sm_m, sub=2); smoke.append((o, sv, Vector((R.uniform(-1.5, 1.5), R.uniform(-1.5, 1.5), R.uniform(.3, 2.2)))))
fistglow = [ico('punoLuz', .2, (0, 0, -1.75 * U), emissive('puno', AMBER, 30), sub=2, parent=a) for a in (V.aL, V.aR)]
streak_m = emissive('estela', AMBER, 25)
streaks = [cube('estela', (1.6, .08, .08), (0, 0, -20), streak_m, bevel=0) for _ in range(6)]

def light(name, kind, col, loc=(0, 0, -20), size=.3):
    d = bpy.data.lights.new(name, kind); d.color = col; d.energy = 0; d.shadow_soft_size = size
    return link(bpy.data.objects.new(name, d))
L_hit = light('luzGolpe', 'POINT', CYAN); L_amb = light('luzAmbar', 'POINT', AMBER, size=1)
L_exp = light('luzExpl', 'POINT', (1, .85, .6), size=2); L_fire = light('luzFuego', 'POINT', (1, .5, .2), size=1)

# chispas: un emisor de partículas por impacto
spark_inst = cube('chispa', (.05, .05, .05), (0, 0, -30), emissive('chispa', (1, .8, .45), 60), bevel=0)
spark_inst_c = cube('chispaC', (.05, .05, .05), (0, 0, -30), emissive('chispaC', (.7, .95, 1), 60), bevel=0)
fire_inst = ico('llama', .14, (0, 0, -30), emissive('llama', (1, .4, .08), 35), sub=1)
def sparks(t, loc, n=110, inst=None, speed=5.0, life=16, grav=1.0):
    f = round(t * FPS) + 1
    e = ico('emisor', .06, loc, None, sub=1)
    ps = e.modifiers.new('p', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    st.count = n; st.frame_start = f; st.frame_end = f + 1; st.lifetime = life; st.lifetime_random = .6
    st.emit_from = 'FACE'; st.normal_factor = speed; st.factor_random = speed * .8
    st.render_type = 'OBJECT'; st.instance_object = inst or spark_inst; st.particle_size = 1; st.size_random = .6
    st.effector_weights.gravity = grav; st.use_rotations = False
    ps.seed = int(t * 100); e.show_instancer_for_render = False; e.show_instancer_for_viewport = False
    ps.point_cache.frame_start = 1; ps.point_cache.frame_end = NF + 60
    return e

# brasas flotando todo el vídeo
ember_inst = cube('brasa', (.035, .035, .035), (0, 0, -30), emissive('brasa', (1, .55, .18), 35), bevel=0)
em = cube('emisorBrasas', (36, 26, 7), (0, 2, 3.6), None, bevel=0)
eps = em.modifiers.new('p', 'PARTICLE_SYSTEM').particle_system; es_ = eps.settings
es_.count = 450 if not A.preview else 200; es_.frame_start = 1; es_.frame_end = 1; es_.lifetime = 5000; es_.emit_from = 'VOLUME'
es_.normal_factor = 0; es_.object_align_factor[2] = .25; es_.factor_random = .2; es_.brownian_factor = .25; es_.damping = .1
es_.effector_weights.gravity = 0; es_.render_type = 'OBJECT'; es_.instance_object = ember_inst; es_.size_random = .7
em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
eps.point_cache.frame_start = 1; eps.point_cache.frame_end = NF + 60

# ====================================================================== coreografía
HITSTOP = [(2.50, 3), (8.00, 3), (12.50, 2), (14.60, 3)]
def at(t):
    """Tiempo de animación: se congela 2–3 fotogramas en los golpes grandes (hit-stop)."""
    for a, n in HITSTOP:
        if a <= t < a + n / FPS: return a
    return t

def keys_interp(keys, t):
    """keys: lista [(t, {param: valor})]; cada parámetro se interpola entre las claves que lo definen."""
    out = {}
    params = set(k for _, d in keys for k in d)
    for p in params:
        ks = [(tk, d[p]) for tk, d in keys if p in d]
        if t <= ks[0][0]: out[p] = ks[0][1]; continue
        if t >= ks[-1][0]: out[p] = ks[-1][1]; continue
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                x = (t - t0) / (t1 - t0); out[p] = v0 + (v1 - v0) * sm(x); break
    return out

GUARD = dict(aL=1.0, aR=1.3, sL=.15, sR=.1, lL=.35, lR=-.35, lean=.08, tw=0)
KK = [  # ---- Kenji (mira hacia +x)
    (0.0, dict(x=-30, y=0, z=0, yaw=0, pitch=0, run=0, aL=.2, aR=.5, sL=.1, sR=.1, lL=0, lR=0, lean=0, tw=0, kr=0, kx=0)),
    (1.19, dict(x=-30, run=0)),
    (1.2, dict(x=-13, run=1, aR=.5, aL=-.3, lean=.35)),
    (2.1, dict(x=0.9, run=1, lean=.35)),
    (2.25, dict(x=1.2, run=0, aL=2.7, aR=2.9, sL=0, sR=0, lL=.55, lR=-.45, lean=-.15)),
    (2.5, dict(aL=.75, aR=.7, lean=.35, tw=-.25, x=1.5)),
    (2.95, dict(aL=1.0, aR=1.25, lean=.1, tw=0, x=1.3, lL=.35, lR=-.35)),
    (3.4, dict(aR=1.9, sR=.9, tw=.6, aL=.6, x=1.4)),
    (3.6, dict(aR=1.3, sR=-.5, tw=-.7)),
    (3.8, dict(x=1.0, lean=-.15, aR=1.5, sR=.1, tw=0)),
    (4.0, dict(aR=2.8, aL=2.4, sR=0, lean=-.1, x=1.3)),
    (4.15, dict(aR=.6, aL=.7, lean=.35)),
    (4.4, dict(aR=1.7, sR=.8, tw=.5, aL=.4, lean=.1)),
    (4.55, dict(aR=1.2, sR=-.6, tw=-.6)),
    (4.9, dict(x=-.2, aR=1.3, aL=1.1, sR=.1, tw=0, lean=.1, lL=.45, lR=-.45)),
    (6.4, dict(x=0.2)),
    (6.6, dict(x=0.9, aR=1.7, aL=1.6, sR=-.3, sL=.3, lean=-.05)),
    (7.9, dict(x=0.4, lean=-.2)),
    (8.0, dict(x=0.3, z=0, pitch=0)),
    (8.45, dict(x=-5.5, z=1.9, pitch=-3.2, aL=2.5, aR=2.2, lL=.6, lR=-.3, lean=0)),
    (9.0, dict(x=-8.6, z=0.0, pitch=-6.6)),
    (9.5, dict(x=-9.2, z=-.95, pitch=-7.85)),
    (10.2, dict(x=-11.0, z=-.5, pitch=-11.5, aL=1.5, aR=1.5)),
    (10.6, dict(x=-11.3, z=-.45, pitch=-12.57, lL=1.2, lR=-1.0, lean=.5, aR=.6, aL=.3)),
    (11.0, dict(x=-11.2, z=0, pitch=-12.57, lL=.5, lR=-.5, lean=.4, aR=1.2, aL=1.0)),
    (11.15, dict(x=-9.5, aR=2.8, aL=2.5, run=0)),
    (11.3, dict(x=-8.0, aR=.4, aL=.5, lean=.5)),
    (11.65, dict(x=-5.0, aR=2.8, aL=2.5)),
    (11.8, dict(x=-3.8, aR=.4, aL=.5)),
    (12.15, dict(x=-1.2, aR=2.8, aL=2.5)),
    (12.3, dict(x=0.0, aR=.4, aL=.5)),
    (12.8, dict(x=0.6, aR=1.1, aL=.9, lean=.2)),
    (14.0, dict(x=1.2, z=0, lL=.7, lR=-.7, lean=.5, aR=-.6, aL=-.5)),
    (14.45, dict(x=6.6, z=4.8, aR=2.9, aL=2.6, lL=.9, lR=-.2, lean=-.1)),
    (14.6, dict(x=7.0, z=5.0, aR=.6, aL=.7, lean=.4)),
    (15.2, dict(x=6.0, z=4.6, aR=1.6, sR=.9, aL=.2, sL=.6, lean=.2)),
    (18.59, dict(x=6.0, z=4.6, yaw=0, y=0)),
    (18.6, dict(x=0, y=0, z=0, yaw=-math.pi / 2, pitch=-12.57, aR=1.1, sR=0, aL=.35, sL=.1, lL=0, lR=0, lean=0, tw=0, kr=0, kx=0)),
    (20.2, dict(aR=1.0, kr=0)),
    (21.0, dict(aR=.25, sR=-.05, aL=.55, tw=.2, kr=1, kx=0)),
    (21.9, dict(aR=.15, aL=.4, tw=.1, kr=1, kx=1)),
]
VK = [  # ---- Vex (mira hacia -x: yaw = pi)
    (0.0, dict(x=40, y=0, z=0, yaw=math.pi, pitch=0, aL=1.2, aR=1.0, sL=.2, sR=.2, lL=.25, lR=-.25, lean=.05, tw=0, ch=0)),
    (1.19, dict(x=40)),
    (1.2, dict(x=3.2)),
    (2.25, dict(aL=1.3, aR=1.1)),
    (2.42, dict(aL=2.5, sL=-.1, lean=-.05)),
    (2.95, dict(aL=1.3, sL=.2, x=3.4)),
    (3.5, dict(aL=2.3, aR=.8)),
    (3.75, dict(aR=.6, aL=1.2, x=3.1)),
    (3.9, dict(aR=1.65, tw=-.4, lean=.2)),
    (4.1, dict(aR=2.4, sR=-.1, tw=0, lean=0)),
    (4.3, dict(aR=1.0, aL=.6)),
    (4.45, dict(aL=1.65, tw=.4, lean=.2, aR=2.3)),
    (4.6, dict(aL=1.2, aR=1.1, tw=0, lean=0)),
    (5.0, dict(x=4.6, aL=-.25, aR=-.25, sL=.55, sR=.55, lL=.45, lR=-.45, lean=-.12, ch=1)),
    (6.45, dict(x=4.5, ch=1)),
    (6.62, dict(x=2.6, aL=.4, aR=.4, sL=.1, sR=.1, lean=.3)),
    (7.9, dict(x=2.1)),
    (8.0, dict(aL=1.6, aR=1.6, sL=-.15, sR=-.15, lean=.25, ch=0)),
    (8.4, dict(x=2.5, aL=1.0, aR=1.0, lean=0)),
    (11.0, dict(x=3.0, aL=1.2, aR=1.0, sL=.2, sR=.2)),
    (11.4, dict(aL=1.75, aR=1.75, sL=-.45, sR=-.45, lean=-.1)),
    (12.6, dict(x=3.0, lean=-.25)),
    (12.8, dict(x=3.1, z=0, pitch=0)),
    (13.4, dict(x=6.4, z=4.2, pitch=2.8, aL=2.2, aR=2.6, sL=.5, sR=.4, lean=0)),
    (14.0, dict(x=7.9, z=5.4, pitch=5.6)),
    (14.6, dict(x=8.2, z=5.2, pitch=6.28)),
    (15.2, dict(x=8.4, z=5.0, aL=.4, aR=.3, sL=.9, sR=.8)),
    (18.59, dict(x=8.3, z=4.5, pitch=6.28 + .6, y=0, yaw=math.pi)),
    (18.6, dict(x=6.5, y=4.6, z=-1.0, yaw=2.4, pitch=1.5707, aL=.3, aR=2.6, sL=.6, sR=.3, lL=.2, lR=-.1, lean=0, ch=0)),
    (22.0, dict(x=6.5)),
]

def run_cycle(p, t):
    r = p.get('run', 0)
    if r <= 0: return
    w = t * 2 * math.pi * 3.2
    p['lL'] += r * .9 * math.sin(w); p['lR'] -= r * .9 * math.sin(w)
    p['aL'] += r * .25 * math.sin(w); p['z'] += r * abs(math.sin(w)) * .12

def apply(F, p, t):
    F.root.location = (p['x'], p['y'], p['z'] + 1.25)
    F.root.rotation_euler = Euler((0, p['pitch'], p['yaw']), 'XYZ')
    F.chest.rotation_euler = Euler((0, p['lean'], p['tw']))
    F.aL.rotation_euler = Euler((p['sL'], -p['aL'], 0)); F.aR.rotation_euler = Euler((-p['sR'], -p['aR'], 0))
    F.lL.rotation_euler = Euler((0, -p['lL'], 0)); F.lR.rotation_euler = Euler((0, -p['lR'], 0))

def chars(t, tv):
    ta = at(t)
    pk = keys_interp(KK, ta); run_cycle(pk, ta); apply(K, pk, ta)
    pv = keys_interp(VK, ta); apply(V, pv, ta)
    # espiral 15,2–18,6: Kenji gira alrededor de Vex
    if 15.2 <= ta < 18.6:
        u = (ta - 15.2) / 3.4; C = Vector((pv['x'], 0, pv['z'] + 1.25))
        a = -math.pi / 2 + u * 2 * math.pi * 2.2; rr = 2.6 - .6 * math.sin(u * math.pi)
        K.root.location = C + Vector((math.cos(a) * rr, math.sin(a) * rr, .6 * math.sin(u * 9)))
        K.root.rotation_euler = Euler((0, 0, a + math.pi / 2 + u * 40), 'XYZ')
        V.root.rotation_euler = Euler((.3, pv['pitch'], math.pi + u * 1.2), 'XYZ')
    # temblor de Vex mientras carga
    if pv.get('ch', 0) > .01:
        j = pv['ch'] * .03; V.root.location.x += math.sin(tv * 71) * j; V.root.location.y += math.cos(tv * 63) * j
    # katana: en la mano, o en la vaina al final
    kr, kx = pk.get('kr', 0), pk.get('kx', 0)
    K.kat.rotation_euler = Euler((0, lerp(0, 2.2, kr), lerp(0, -.2, kr)))
    K.kat.location = Vector((lerp(0, -.5, kx), 0, lerp(0, .3, kx)))
    hoja.hide_render = kx > .97; hoja.hide_viewport = hoja.hide_render
    # cintas de la cabeza ondeando
    for i, tp in enumerate(K.tails):
        tp.rotation_euler = Euler((math.sin(tv * 6 + i) * .25, -.25 + math.sin(tv * 5.3 + i * 1.7) * .2, math.sin(tv * 7.1 + i) * .35 * (1 if i else -1)))
    return pk, pv

# ====================================================================== cámara
cam_d = bpy.data.cameras.new('camara'); cam = link(bpy.data.objects.new('camara', cam_d)); sc.camera = cam
cam_d.sensor_width = 36; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.4; cam_d.clip_end = 300

IMPACTS = [(2.5, 1.0), (3.6, .5), (4.15, .6), (4.55, .5), (8.0, 1.6), (11.5, .5), (12.0, .5), (12.5, .9), (12.8, .6), (14.6, 1.2)] + \
          [(6.62 + i * .12, .22) for i in range(11)] + [(15.4 + i * .35, .3) for i in range(9)]
def shake(t):
    s = 0
    for ti, a in IMPACTS:
        if 0 <= t - ti < .5: s += a * math.exp(-(t - ti) * 9)
    return s

def camera(t, pk, pv):
    kp = Vector((pk['x'], pk['y'], pk['z'] + 1.25)); vp = Vector((pv['x'], pv['y'], pv['z'] + 1.25))
    if t < 1.2:
        u = t / 1.2; pos = lerpv((-7, -17, 2.0), (-5, -12.5, 1.8), u); tgt = Vector((6, 4, 4.5)); lens = 26; foc = 14
    elif t < 2.2:
        pos = Vector((kp.x - 2.2, -5.2, .55)); tgt = Vector((kp.x + 1.6, 0, 1.25)); lens = 28; foc = 5.2
    elif t < 3.4:
        z = eo(seg(t, 2.35, 2.5)); pos = Vector((1.9, -7.5 + z * 2.5, 1.6)); tgt = Vector((2.3, 0, 1.9)); lens = lerp(28, 35, z); foc = (pos - tgt).length
    elif t < 4.6:
        u = sm(seg(t, 3.4, 4.6)); a = math.radians(lerp(-100, -10, u)); c = Vector((2.3, 0, 1.4))
        pos = c + Vector((math.cos(a) * 6.5, math.sin(a) * 6.5, .3)); tgt = c + Vector((0, 0, .4)); lens = 30; foc = 6.5
    elif t < 6.5:
        u = seg(t, 4.6, 6.5); pos = lerpv((1.0, -7.2, .4), (2.0, -5.6, .5), u); tgt = Vector((4.6, 0, 2.0)); lens = 26; foc = (pos - Vector((4.6, 0, 1.5))).length
    elif t < 8.0:
        k = int((t - 6.5) / .5) % 3
        if k == 0: pos = Vector((-2.6, -3.6, 2.0)); tgt = Vector((2.0, 0, 1.6)); lens = 35
        elif k == 1: pos = Vector((1.5, -5.6, 1.3)); tgt = Vector((1.5, 0, 1.6)); lens = 30
        else: pos = Vector((0.4, -3.9, .45)); tgt = Vector((2.0, 0, 2.0)); lens = 24
        foc = (pos - Vector((1.5, 0, 1.6))).length
    elif t < 9.5:
        u = seg(t, 8.0, 9.5); pos = lerpv((0.5, -8.5, 2.0), (-1.5, -10.5, 2.4), u); tgt = Vector((lerp(1.0, -5, u), 0, 1.6)); lens = 26; foc = 9
    elif t < 11.0:
        pos = Vector((-7.5, -6.5, 1.1)); tgt = Vector((kp.x, 0, max(.8, kp.z))); lens = 32; foc = (pos - kp).length
    elif t < 12.8:
        k = int((t - 11.0) / .6)
        if k == 0: pos = Vector((kp.x - 4.5, -1.7, .5)); tgt = Vector((3, 0, 1.3)); lens = 28; foc = 4.8
        elif k == 1: pos = Vector((-.5, -3.2, .25)); tgt = Vector((kp.x, 0, 1.2)); lens = 26; foc = (pos - kp).length
        else: pos = Vector((6.6, -2.6, .4)); tgt = Vector((kp.x, 0, 1.2)); lens = 30; foc = (pos - kp).length
    elif t < 14.0:
        pos = Vector((1.5, -8.5, 1.0)); tgt = vp.copy(); lens = 26; foc = (pos - vp).length
    elif t < 15.2:
        pos = Vector((4.6, -4.4, .3)); tgt = Vector((7.4, 0, 5.4)); lens = 24; foc = (pos - Vector((7.4, 0, 6))).length
    elif t < 18.6:
        u = seg(t, 15.2, 18.6); a = -math.pi / 2 + u * 2 * math.pi; c = vp
        pos = c + Vector((math.cos(a) * 7.0, math.sin(a) * 7.0, .8)); tgt = c.copy(); lens = 28; foc = 7
    else:
        u = sm(seg(t, 18.6, 22.0)); pos = lerpv((0.4, -9.5, 1.9), (0.1, -2.9, 2.3), u); tgt = lerpv((0.3, 0, 1.9), (0, 0, 2.3), u); lens = 35
        foc = (pos - Vector((0, 0, 2.3))).length
    # cámara en mano + sacudidas
    s = shake(t); hh = .012
    rx = math.sin(t * 1.7) * hh + math.sin(t * 3.1 + 1) * hh * .5 + math.sin(t * 91) * s * .03
    ry = math.sin(t * 1.3 + 2) * hh + math.cos(t * 83) * s * .03
    pos = pos + Vector((math.sin(t * 77) * s * .12, math.cos(t * 69) * s * .08, math.sin(t * 59) * s * .12))
    cam.location = pos
    q = (tgt - pos).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Quaternion((1, 0, 0), rx) @ Quaternion((0, 1, 0), ry)).to_euler()
    cam_d.lens = lens; cam_d.dof.focus_distance = max(.5, foc)

# ====================================================================== luz por momentos
def lighting(t, pv):
    # estados: mañana verde, dorado (carga), atardecer rosado (13–18,6), mañana otra vez al final
    gold = seg(t, 4.6, 5.4) * (1 - seg(t, 8.6, 9.8))
    dusk = seg(t, 12.8, 13.8) * (1 - (t >= 18.6))
    sun_dir = Vector((.25, -1, -.42)).lerp(Vector((.6, -1, -.2)), dusk).normalized()
    sun.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()
    morning = Vector(hexc('#ffe9b8')); golden = Vector(hexc('#ffb347')); pink = Vector(hexc('#ff8a6a'))
    c = morning.lerp(golden, gold).lerp(pink, dusk)
    sun_d.color = c; sun_d.energy = lerp(lerp(5.5, 4.0, gold), 3.5, dusk)
    fog_col = Vector(hexc('#c8d6b8')).lerp(Vector(hexc('#ffc86a')), gold).lerp(Vector(hexc('#f0a890')), dusk)
    fog_v.inputs['Color'].default_value = (*fog_col, 1)
    fog_v.inputs['Density'].default_value = lerp(.015, .022, gold)
    wb = Vector((.42, .52, .42)).lerp(Vector((.7, .5, .2)), gold).lerp(Vector((.6, .4, .4)), dusk)
    wbg.inputs['Color'].default_value = (*wb, 1)
    fill_d.color = tuple(Vector((.8, .9, 1)).lerp(Vector((1, .8, .5)), gold))

def fx(t, tv, pk, pv):
    ta = at(t)
    kp = Vector((pk['x'], 0, pk['z'] + 1.25)); vp = Vector((pv['x'], 0, pv['z'] + 1.25))
    # aura de carga ámbar (4,6–8,0)
    ch = seg(ta, 4.6, 5.2) * (1 - seg(ta, 8.0, 8.3))
    aura.location = vp + Vector((0, 0, .2)); aura.scale = [1 + .08 * math.sin(tv * 23)] * 3
    aura_dval.default_value = .05 * ch
    aura_eval.default_value = ch * (9 + 3 * math.sin(tv * 31))
    for g in fistglow:
        g.hide_render = ch < .05; g.scale = [.6 + ch * .6 + .1 * math.sin(tv * 40)] * 3
    L_amb.location = vp + Vector((-.6, 0, .4)); L_amb.data.energy = ch * (1600 + 500 * math.sin(tv * 37))
    rr = random.Random(int(tv * FPS))
    for i, b in enumerate(bolts_small):
        vis = ch > .3 and rr.random() < .35
        b.hide_render = not vis
        if vis:
            h = (V.handL if i % 2 else V.handR).matrix_world.translation
            b.location = h; b.rotation_euler = (rr.uniform(0, 6.28), rr.uniform(0, 6.28), rr.uniform(0, 6.28))
    # estelas de puñetazo (6,6–7,9)
    for i, s in enumerate(streaks):
        k = int((ta - 6.62) / .12); vis = 6.62 <= ta < 7.95 and (k % len(streaks)) == i and ((ta - 6.62) % .12) < .07
        s.hide_render = not vis
        if vis:
            s.location = vp + Vector((-1.0, (.3 if k % 2 else -.3), .45 + rr.uniform(-.15, .15)))
    # explosión 8,0
    e = ta - 8.0; C = Vector((1.2, 0, 1.5))
    core.hide_render = not (0 <= e < .55); core.location = C; core.scale = [lerp(.15, 1.1, eo(seg(e, 0, .12))) * (1 - seg(e, .2, .55) * .8)] * 3
    core_m.node_tree.nodes[core_m['emit_node']].inputs['Strength'].default_value = 120 * (1 - seg(e, .1, .55))
    wave.hide_render = not (0 <= e < .8); wave.location = (C.x, 0, .15); wave.scale = (lerp(.5, 14, eo(seg(e, 0, .8))),) * 2 + (1,)
    wave_m.node_tree.nodes[wave_m['fade_node']].inputs['Fac'].default_value = 1 - seg(e, .2, .8)
    L_exp.location = C + Vector((0, -1, .5)); L_exp.data.energy = 60000 * math.exp(-max(0, e) * 4) if e >= 0 and e < 1.5 else 0
    for i, b in enumerate(bolts_big):
        vis = 0 <= e < 1.1 and rr.random() < (.75 - e * .5)
        b.hide_render = not vis
        if vis: b.location = C; b.rotation_euler = (rr.uniform(0, 6.28), rr.uniform(-1.2, 1.2), rr.uniform(0, 6.28)); b.scale = [1 + e] * 3
    for o, sv, off in smoke:
        o.location = C + off * (1 + seg(e, 0, 2.5) * 1.5); o.scale = [lerp(.8, 2.6, seg(e, 0, 2.5))] * 3
        sv.inputs['Density'].default_value = (1.4 * seg(e, .05, .3) * (1 - seg(e, 1.2, 2.9))) if e >= 0 else 0
        o.hide_render = not (0 <= e < 3.0)
    # choque en el aire 14,6 (fuego naranja)
    f = ta - 14.6; FC = Vector((7.6, 0, 6.3))
    fire.hide_render = not (0 <= f < .7); fire.location = FC; fire.scale = [lerp(.3, 2.2, eo(seg(f, 0, .25)))] * 3
    fire_m.node_tree.nodes[fire_m['fade_node']].inputs['Fac'].default_value = 1 - seg(f, .25, .7)
    L_fire.location = FC + Vector((0, -1, 0)); L_fire.data.energy = 25000 * math.exp(-max(0, f) * 4) if 0 <= f < 1.5 else 0
    # luz de cada impacto de katana
    L_hit.data.energy = 0
    for ti, pnt in HITS:
        d = ta - ti
        if 0 <= d < .3: L_hit.location = pnt + Vector((0, -.8, 0)); L_hit.data.energy = 3500 * (1 - d / .3)

# ====================================================================== tajos y chispas (eventos)
HITS = []
def hit(t, p, n=110, inst=None):
    HITS.append((t, Vector(p))); sparks(t, p, n, inst)
# primer choque 2,5 (tajo vertical descendente)
crescent(2.38, (1.9, 0, 2.0), (1, 0, -.35), (0, 1, 0), Rr=1.7, span=2.6, width=.5, life=6, grow=3)
hit(2.5, (2.75, 0, 2.15), 140, spark_inst_c)
# intercambio 3,4–4,6
crescent(3.5, (1.6, 0, 1.6), (1, -.2, 0), (0, 0, 1), Rr=1.6, span=2.4, width=.4)
hit(3.6, (2.6, -.2, 1.6), 90)
crescent(4.05, (1.6, 0, 1.9), (1, 0, -.5), (0, 1, .2), Rr=1.6, span=2.4, width=.42)
hit(4.15, (2.5, 0, 1.7), 90)
crescent(4.47, (1.6, 0, 1.5), (1, .2, .1), (0, -.2, 1), Rr=1.5, span=2.4, width=.4)
hit(4.55, (2.5, .2, 1.5), 90)
for i in range(11): sparks(6.62 + i * .12, (1.5, R.uniform(-.3, .3), 1.6 + R.uniform(-.2, .2)), 25)
sparks(8.0, (1.2, 0, 1.5), 150, fire_inst, speed=9, life=22, grav=.4)
# contraataque: tres tajos que vuelan en línea recta hasta los guantes de Vex
for i, (t0, x0) in enumerate([(11.25, -7.5), (11.75, -3.3), (12.25, .5)]):
    tilt = (-.4, .3, 0)[i]
    crescent(t0, (x0, 0, 1.4), (1, 0, 0), (0, math.sin(tilt), math.cos(tilt)), Rr=1.2, span=2.6, width=.5, life=6, grow=3,
             travel=(2.6, 0, 1.6), travel_t=.25)
    hit(t0 + .25, (2.55, 0, 1.6), 120, spark_inst_c)
# choque en el aire
crescent(14.5, (6.8, 0, 6.4), (1, 0, -.4), (0, 1, 0), Rr=1.6, span=2.6, width=.5)
sparks(14.6, (7.6, 0, 6.3), 140, fire_inst, speed=7, life=20, grav=.6)
# torbellino: medias lunas cian y negras alrededor de Vex
for i in range(22):
    t0 = 15.3 + i * .14; a = R.uniform(0, 6.28); b = R.uniform(-.9, .9)
    nrm = Vector((math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b)))
    d = nrm.orthogonal().normalized()
    crescent(t0, (8.4 + R.uniform(-.3, .3), R.uniform(-.3, .3), 6.0 + R.uniform(-.4, .4)), d, nrm, Rr=R.uniform(1.6, 2.6), span=R.uniform(2.0, 3.2),
             width=R.uniform(.3, .6), dark=(i % 3 == 2), life=7, grow=3)
for i in range(9): sparks(15.4 + i * .35, (8.4, 0, 6.0), 40, spark_inst_c)

# ====================================================================== hornear la animación
t_start = time.time()
FRAMES = range(1, NF + 1)
for f in FRAMES:
    tv = (f - 1) / FPS
    pk, pv = chars(tv, tv)
    bpy.context.view_layer.update()
    camera(tv, pk, pv); lighting(tv, pv); fx(tv, tv, pk, pv)
    for F in (K, V):
        for o in F.anim: key_tr(o, f)
    for o in [K.kat]: key_tr(o, f)
    key_tr(cam, f); cam_d.keyframe_insert('lens', frame=f); cam_d.dof.keyframe_insert('focus_distance', frame=f)
    sun.keyframe_insert('rotation_euler', frame=f); sun_d.keyframe_insert('color', frame=f); sun_d.keyframe_insert('energy', frame=f)
    fill_d.keyframe_insert('color', frame=f)
    fog_v.inputs['Color'].keyframe_insert('default_value', frame=f); fog_v.inputs['Density'].keyframe_insert('default_value', frame=f)
    wbg.inputs['Color'].keyframe_insert('default_value', frame=f)
    aura.keyframe_insert('location', frame=f); aura.keyframe_insert('scale', frame=f)
    aura_dval.keyframe_insert('default_value', frame=f); aura_eval.keyframe_insert('default_value', frame=f)
    for o in fistglow + streaks + bolts_small + bolts_big + [core, wave, fire, hoja] + [s[0] for s in smoke]:
        o.keyframe_insert('hide_render', frame=f); key_tr(o, f)
    for o, sv, _ in smoke: sv.inputs['Density'].keyframe_insert('default_value', frame=f)
    for L in (L_amb, L_exp, L_fire, L_hit):
        L.keyframe_insert('location', frame=f); L.data.keyframe_insert('energy', frame=f)
    for m in (core_m,):
        m.node_tree.nodes[m['emit_node']].inputs['Strength'].keyframe_insert('default_value', frame=f)
    for m in (wave_m, fire_m):
        m.node_tree.nodes[m['fade_node']].inputs['Fac'].keyframe_insert('default_value', frame=f)
# curvas: interpolación constante en lo que cambia a saltos (cortes de plano, visibilidad)
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        for fc in getattr(o.animation_data.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if fc.data_path in ('hide_render', 'hide_viewport') else 'LINEAR'
print('animación horneada en', round(time.time() - t_start, 1), 's', flush=True)

if A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))

# ====================================================================== render
fr = list(map(int, A.frames.split(','))) if A.frames else list(range(A.start, A.end + 1, 2 if A.preview else 1))
render_frames(fr, A.out)
