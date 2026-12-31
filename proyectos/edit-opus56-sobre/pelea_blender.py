"""Pelea en Blender (Cycles): bosque con niebla volumétrica, contraluz y muñecos de bloques.
Uso: python3 pelea_blender.py OUTDIR [--frames 0,45,100] [--samples 48] [--range 0 150]
Se renderiza a 1080x608 (16:9); después se coloca dentro del vertical.
"""
import bpy, math, random, sys, argparse, os
from mathutils import Vector, Euler

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--frames', default=''); ap.add_argument('--samples', type=int, default=48)
ap.add_argument('--range', nargs=2, type=int, default=None); ap.add_argument('--blend', default='')
A = ap.parse_args()
random.seed(4)
FPS = 30

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = A.samples
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.cycles.transparent_max_bounces = 4
sc.cycles.volume_step_rate = 4.0
sc.render.resolution_x, sc.render.resolution_y = 1080, 608
sc.render.fps = FPS
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = False

def mat(name, col, rough=0.6, emit=None, strength=0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def noise_mat(name, c1, c2, scale=8, rough=0.9, bump=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def link(o):
    bpy.context.collection.objects.link(o); return o

# ---------------------------------------------------------------- mundo y niebla
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.6, 0.5, 1); bg.inputs['Strength'].default_value = 1.4
vol = w.node_tree.nodes.new('ShaderNodeVolumePrincipled')
vol.inputs['Density'].default_value = 0.022; vol.inputs['Color'].default_value = (0.85, 0.88, 0.8, 1); vol.inputs['Anisotropy'].default_value = 0.6
w.node_tree.links.new(vol.outputs['Volume'], w.node_tree.nodes['World Output'].inputs['Volume'])
FOG = vol

sun_d = bpy.data.lights.new('sun', 'SUN'); sun_d.energy = 6; sun_d.color = (1.0, 0.86, 0.66); sun_d.angle = math.radians(2)
fill = link(bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA'))); fill.data.energy = 900; fill.data.size = 12; fill.data.color = (.8, .88, 1)
fill.location = (0, -14, 9); fill.rotation_euler = Euler((math.radians(55), 0, 0))
sun = link(bpy.data.objects.new('sun', sun_d)); sun.rotation_euler = Euler((math.radians(65), 0, math.radians(160)))  # contraluz

# ---------------------------------------------------------------- suelo, hierba, árboles
bpy.ops.mesh.primitive_plane_add(size=120, location=(0, -10, 0))
ground = bpy.context.object
bpy.ops.object.modifier_add(type='SUBSURF'); ground.modifiers[-1].levels = 0; ground.modifiers[-1].render_levels = 0
ground.data.materials.append(noise_mat('suelo', (0.05, 0.07, 0.025), (0.16, 0.14, 0.06), scale=30, bump=0.6))

grass_m = noise_mat('hierba', (0.06, 0.12, 0.03), (0.2, 0.25, 0.08), scale=3, rough=0.7, bump=0)
grass_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.0
import bmesh
bm = bmesh.new()
for i in range(70000):
    x = random.uniform(-22, 22); y = random.uniform(-14, 22); h = random.uniform(.25, .75); a = random.uniform(0, 6.28)
    lx, ly = math.cos(a) * .035, math.sin(a) * .035; tx, ty = random.uniform(-.15, .15), random.uniform(-.15, .15)
    v1 = bm.verts.new((x - lx, y - ly, 0)); v2 = bm.verts.new((x + lx, y + ly, 0)); v3 = bm.verts.new((x + tx, y + ty, h))
    bm.faces.new((v1, v2, v3))
gm = bpy.data.meshes.new('hierba'); bm.to_mesh(gm); bm.free()
go = link(bpy.data.objects.new('hierba', gm)); gm.materials.append(grass_m)

bark = noise_mat('corteza', (0.06, 0.045, 0.03), (0.18, 0.14, 0.1), scale=40, bump=0.8)
leafm = noise_mat('hojas', (0.04, 0.09, 0.02), (0.18, 0.26, 0.07), scale=6, rough=0.6, bump=0.5)
leafm.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.15
trees = []
def tree(x, y, h, r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=h, location=(x, y, h / 2))
    t = bpy.context.object; t.data.materials.append(bark)
    t.data.vertices.foreach_get  # noqa
    for v in t.data.vertices:
        if v.co.z > 0: v.co.x *= 0.45; v.co.y *= 0.45
    for k in range(5):
        a = random.uniform(0, 6.28); L = random.uniform(2, 3.5); z = h * random.uniform(.55, .9)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r * .22, depth=L, location=(x + math.cos(a) * L * .4, y + math.sin(a) * L * .4, z + L * .3),
                                            rotation=(math.sin(a) * .9, -math.cos(a) * .9 * 0, a))
        bpy.context.object.data.materials.append(bark)
    for k in range(14):
        a = random.uniform(0, 6.28); rr = random.uniform(0, 4)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(1.2, 2.4),
                                              location=(x + math.cos(a) * rr, y + math.sin(a) * rr, h + random.uniform(-1.5, 2.5)))
        o = bpy.context.object; o.scale.z = .75; o.data.materials.append(leafm)
        d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('n', 'CLOUDS'); tx.noise_scale = .4; d.texture = tx; d.strength = .7
for i in range(70):
    x = random.uniform(-32, 32); y = random.uniform(5, 50)
    tree(x, y, random.uniform(11, 18), random.uniform(.4, .8))
for x, y in [(-15, -3), (14, -2)]:
    tree(x, y, 15, .8)

rock_m = noise_mat('roca', (0.15, 0.14, 0.13), (0.35, 0.33, 0.3), scale=5, bump=1)
for i in range(25):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(.3, .9), location=(random.uniform(-14, 14), random.uniform(-2, 20), 0))
    o = bpy.context.object; o.scale.z = random.uniform(.4, .7); o.data.materials.append(rock_m)

# ---------------------------------------------------------------- muñecos
white = mat('blanco', (0.85, 0.85, 0.84), 0.45)
grey = mat('gris', (0.18, 0.18, 0.2), 0.5)
dark = mat('negro', (0.02, 0.02, 0.025), 0.2, metal=0.6)
def rbox(name, size, loc, m, parent, pivot_top=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if pivot_top:
        for v in o.data.vertices: v.co.z -= size[2] / 2 - 0.1
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = min(size) * .12; bv.segments = 3
    o.data.materials.append(m); o.parent = parent; o.location = loc
    bpy.ops.object.shade_smooth()
    return o

def fighter(name, accent):
    root = link(bpy.data.objects.new(name, None))
    acc = mat(name + 'acc', accent, 0.4, emit=accent, strength=0)
    eye = mat(name + 'eye', accent, 0.3, emit=accent, strength=8)
    F = {'G': root}
    F['torso'] = rbox('torso', (.8, 1.5, 1.5), (0, 0, 1.95), white, root)
    F['head'] = rbox('head', (1, 1, 1), (0, 0, 3.15), white, root)
    rbox('sash', (.85, 1.55, .25), (0, 0, 1.5), acc, root)
    F['aL'] = rbox('aL', (.5, .5, 1.4), (0, -1, 2.6), white, root, True)
    F['aR'] = rbox('aR', (.5, .5, 1.4), (0, 1, 2.6), white, root, True)
    F['lL'] = rbox('lL', (.6, .6, 1.3), (0, -.38, 1.25), grey, root, True)
    F['lR'] = rbox('lR', (.6, .6, 1.3), (0, .38, 1.25), grey, root, True)
    rbox('visor', (.06, .8, .22), (.5, 0, 3.25), dark, root)
    for yy in (-.22, .22): rbox('eye', (.04, .14, .08), (.53, yy, 3.25), eye, root)
    for yy in (-.95, .95): rbox('pad', (.7, .7, .3), (0, yy, 2.75), dark, root)
    return F

FA = fighter('A', (1, 0.08, 0.05)); FB = fighter('B', (0.55, 0.25, 1.0))
sword = rbox('sword', (.12, .12, 2.6), (0, 0, -1.6), dark, FA['aR'])
blade_m = mat('filo', (1, .1, .05), .3, emit=(1, .15, .08), strength=25)
rbox('blade', (.14, .05, 2.4), (0, 0, -.1), blade_m, sword)

# ---------------------------------------------------------------- efectos
def emit_mat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF']); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = s
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0]); return m, e
slash_m, slash_e = emit_mat('slash', (1, .12, .05), 30)
bpy.ops.mesh.primitive_torus_add(major_radius=2.6, minor_radius=.12, major_segments=64, minor_segments=8)
slash = bpy.context.object; slash.data.materials.append(slash_m)
# recortar el toro a un arco
for v in slash.data.vertices:
    if math.atan2(v.co.y, v.co.x) < -1.2: v.co *= 0.001
orb_m, orb_e = emit_mat('orb', (.6, .3, 1), 20)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, -50)); orb = bpy.context.object; orb.data.materials.append(orb_m)
orb_l = link(bpy.data.objects.new('orbL', bpy.data.lights.new('orbL', 'POINT'))); orb_l.data.color = (.6, .3, 1); orb_l.data.shadow_soft_size = 1
sl_l = link(bpy.data.objects.new('slL', bpy.data.lights.new('slL', 'POINT'))); sl_l.data.color = (1, .2, .1)
ember_m, _ = emit_mat('ascua', (1, .5, .15), 40)
embers = []
for i in range(50):
    bpy.ops.mesh.primitive_cube_add(size=.06); e = bpy.context.object; e.data.materials.append(ember_m)
    embers.append((e, random.uniform(-10, 10), random.uniform(0, 6), random.uniform(-4, 10), random.random()))
floats = []
for i in range(30):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); r = bpy.context.object; r.data.materials.append(rock_m)
    floats.append((r, random.uniform(0, 6.28), random.uniform(2, 6), random.uniform(1, 5), random.uniform(.15, .45), random.random()))
spark_m, _ = emit_mat('chispa', (1, .75, .35), 60)
sparks = []
for i in range(120):
    bpy.ops.mesh.primitive_cube_add(size=1); s = bpy.context.object; s.scale = (.04, .04, .35); s.data.materials.append(spark_m)
    d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 1.2))).normalized()
    sparks.append((s, d, random.uniform(4, 14)))

cam_d = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', cam_d)); sc.camera = cam
cam_d.sensor_width = 36; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.2

# ---------------------------------------------------------------- animación (misma coreografía que pelea2.html)
cl = lambda x, a=0, b=1: min(b, max(a, x)); seg = lambda t, a, b: cl((t - a) / (b - a)); lerp = lambda a, b, x: a + (b - a) * x
eo = lambda x: 1 - (1 - x) ** 3
# eje: x de la pelea → x de Blender; z de three (profundidad) → -y; y de three → z
def P(x, y, z): return Vector((x, -z, y))

def pose(F, p):
    F['aL'].rotation_euler = Euler((-(p.get('aLz', 0)), p.get('aL', 0), 0))
    F['aR'].rotation_euler = Euler((-(p.get('aRz', 0)), p.get('aR', 0), 0))
    F['lL'].rotation_euler = Euler((0, p.get('lL', 0), 0)); F['lR'].rotation_euler = Euler((0, p.get('lR', 0), 0))
    F['torso'].rotation_euler = Euler((0, 0, p.get('tw', 0)))

def state(t):
    ax = lerp(-7, -1.6, eo(seg(t, .1, .7))); ay = 0; bx = 1.6; by = 0; aRot = 0
    aP = {'aR': lerp(.3, -2.6, seg(t, .1, .6)), 'aL': .6, 'lL': -.6, 'lR': .5}
    if t > .6: aP = {'aR': lerp(-2.6, 1.2, eo(seg(t, .6, .85))), 'aL': -.4, 'lL': .4, 'lR': -.6, 'tw': -.6}
    bP = {'aL': -1.4, 'aR': -1.4, 'aLz': .4, 'aRz': -.4, 'lL': .2, 'lR': -.2}
    if t > 1.9: bP = {'aL': -2.9, 'aR': -2.9, 'aLz': .5, 'aRz': -.5, 'lL': .3, 'lR': -.3}; by = lerp(0, 1.8, eo(seg(t, 2.0, 3.0)))
    if t > 3.2:
        u = seg(t, 3.2, 4.2); ax = lerp(-1.6, -9, eo(u)); ay = math.sin(math.pi * u) * 2.5; aRot = u * 5
        bP = {'aL': -1.2, 'aR': -1.6, 'aLz': 1.2, 'aRz': -1.2, 'lL': .2, 'lR': -.2}; by = lerp(1.8, .4, u)
    if t > 4.2:
        u = seg(t, 4.2, 4.8); ax = lerp(-9, -1.8, eo(u)); ay = math.sin(math.pi * u) * 3; aRot = lerp(0, math.pi * 4, eo(u))
        aP = {'aR': -1.6, 'aRz': 1.4, 'aL': .5, 'lL': -.8, 'lR': .6}
    FA['G'].location = P(ax, ay, 0); FA['G'].rotation_euler = Euler((0, 0, aRot))
    FB['G'].location = P(bx, by, 0); FB['G'].rotation_euler = Euler((0, 0, math.pi))
    pose(FA, aP); pose(FB, bP)
    # tajos
    s1 = seg(t, .6, 1.1); s2 = seg(t, 4.3, 5.0)
    vis = (.6 < t < 1.15) or t > 4.3
    if t < 2:
        slash.location = P(0, 2.4, 0); slash.rotation_euler = Euler((math.pi / 2, lerp(-.4, 1.9, eo(s1)), 0)); k = 1 - s1; slash.scale = [1 + s1 * .4] * 3
    else:
        slash.location = P(ax, 2.2, 0); slash.rotation_euler = Euler((0, 0, lerp(0, 7, eo(s2)))); k = .8 * (1 - s2); slash.scale = [.8 + s2 * .5] * 3
    slash_e.inputs['Strength'].default_value = 18 * k if vis else 0
    slash.hide_render = not vis
    sl_l.location = slash.location; sl_l.data.energy = 500 * k if vis else 0
    # carga morada
    ch = seg(t, 2.0, 3.2); on = 2 < t < 3.7
    orb.hide_render = not on
    orb.location = P(bx, by + 4.6, 0)
    ob = lerp(.2, 1.6, ch) * (1 + .08 * math.sin(t * 40)) if t < 3.2 else lerp(1.6, 9, seg(t, 3.2, 3.7))
    orb.scale = [ob] * 3; orb_e.inputs['Strength'].default_value = (15 if t < 3.2 else 15 * (1 - seg(t, 3.2, 3.7)))
    orb_l.location = orb.location; orb_l.data.energy = (lerp(0, 8000, ch) * (1 if t < 3.2 else 1 - seg(t, 3.2, 3.8))) if 2 < t < 3.8 else 0
    pur = min(ch * 1.2, 1) * (1 if t < 3.2 else 1 - seg(t, 3.2, 3.9)) if 2 < t < 3.9 else 0
    FOG.inputs['Color'].default_value = (lerp(.85, .6, pur), lerp(.88, .45, pur), lerp(.8, 1, pur), 1)
    sun_d.energy = lerp(6, 1.5, pur)
    for r, a, d, h, s, sp in floats:
        rise = eo(seg(t, 2.0 + sp * .4, 3.0)); blow = seg(t, 3.2, 4.0); dd = d + blow * 14
        r.hide_render = not (2.0 < t < 4.2)
        r.location = P(bx + math.cos(a + t * .6) * dd, .2 + rise * h + math.sin(t * 3 + a) * .15 + blow * 3, math.sin(a + t * .6) * dd)
        r.scale = [s] * 3; r.rotation_euler = Euler((t * sp * 3, t * (1 - sp) * 2, 0))
    for e, x, y, z, sp in embers:
        e.location = P(x + math.sin(t + sp * 9) * .5, (y + t * (.4 + sp)) % 6, z)
    # chispas
    bursts = [(.95, P(0, 2.4, 0)), (3.2, P(bx, by + 4, 0)), (4.65, P(0, 2.5, 0))]
    st = None
    for t0, c in bursts:
        if t0 <= t < t0 + 1.0: st, cen = t - t0, c
    for s, d, v in sparks:
        s.hide_render = st is None
        if st is not None:
            pos = cen + d * v * st + Vector((0, 0, -6 * st * st))
            s.location = pos; s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            s.scale = (.04, .04, .35 * max(0.05, 1 - st))
    # cámara
    if t < .95: cp, lk, fl = P(lerp(-3, 0, t), 1.6, lerp(13, 12, t)), P(-1.5, 2.0, 0), 40
    elif t < 1.9: u = seg(t, .95, 1.9); cp, lk, fl = P(3 + u, 2.2, 7.5 - u * .8), P(0, 2.4, 0), 45
    elif t < 3.2: u = seg(t, 1.9, 3.2); cp, lk, fl = P(6 - u * 2, .8 + u * 1.2, 10), P(bx, by + 3.2, 0), lerp(32, 42, u)
    elif t < 4.2: u = seg(t, 3.2, 4.2); cp, lk, fl = P(-2 - u * 3, 2.4, 12), P(ax, ay + 2, 0), 35
    else: u = seg(t, 4.2, 5); cp, lk, fl = P(-1 + u * 2, 2.0 + u * .6, 10.5 - u * 2), P(ax * .5, 2.4, 0), 38
    sh = (.16 if (.95 < t < 1.25) or (3.2 < t < 3.5) or (4.65 < t < 4.9) else 0) + .025
    cp = cp + Vector((math.sin(t * 97) * sh + math.sin(t * 1.3) * .08, 0, math.cos(t * 83) * sh + math.sin(t * 1.7) * .05))
    cam.location = cp; cam.rotation_euler = (lk - cp).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = fl
    foc = P(ax, 2.2, 0) if 3.2 < t < 4.2 else P((ax + bx) / 2, 2.2, 0)
    cam_d.dof.focus_distance = (foc - cp).length

ANIM = [FA['G'], FB['G'], cam, slash, orb] + [FA[k] for k in ('aL', 'aR', 'lL', 'lR', 'torso')] + [FB[k] for k in ('aL', 'aR', 'lL', 'lR', 'torso')] \
       + [f[0] for f in floats] + [e[0] for e in embers] + [s[0] for s in sparks]
def key_all():
    for f in range(0, 152):
        state(f / FPS)
        for o in ANIM:
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
        cam_d.keyframe_insert('lens', frame=f)
key_all()

def render(f):
    sc.frame_set(f); state(f / FPS)
    sc.render.filepath = os.path.join(A.out, f'{f:05d}.png')
    bpy.ops.render.render(write_still=True)

os.makedirs(A.out, exist_ok=True)
if A.blend: bpy.ops.wm.save_as_mainfile(filepath=A.blend)
import time
if A.frames:
    for f in map(int, A.frames.split(',')):
        t0 = time.time(); render(f); print('frame', f, round(time.time() - t0, 1), 's', flush=True)
elif A.range:
    for f in range(*A.range):
        t0 = time.time(); render(f); print('frame', f, round(time.time() - t0, 1), 's', flush=True)
