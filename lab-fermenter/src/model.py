import bpy as b, math, random, os
from math import sin, cos, pi
from mathutils import Vector
if not b.app.background:
    raise RuntimeError('Run in background mode (-b) only')
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.name = 'F01 | Glass fermenter'
out = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'outputs')
os.makedirs(out, exist_ok=True)

def group(n):
    global g
    g = b.data.collections.new(n)
    s.collection.children.link(g)

def mat(n, c, m=0, r=0.3, alpha=1):
    a = b.data.materials.new(n)
    a.use_nodes = True
    a.diffuse_color = (*c, alpha)
    t = a.node_tree
    p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'))
    for k, v in [('Base Color', (*c, 1)), ('Metallic', m), ('Roughness', r)]:
        p.inputs[k].default_value = v
    if alpha < 1:
        x = t.nodes.new('ShaderNodeMixShader')
        x.location = (350, 160)
        tr = t.nodes.new('ShaderNodeBsdfTransparent')
        tr.location = (0, 420)
        tr.inputs[0].default_value = (*((0.99, 1, 1) if alpha < 0.2 else (1, 0.67, 0.28)), 1)
        f = t.nodes.new('ShaderNodeLayerWeight')
        f.location = (-450, 500)
        add = t.nodes.new('ShaderNodeMath')
        add.operation = 'ADD'
        add.inputs[1].default_value = alpha
        add.location = (-180, 600)
        mul = t.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = 0.42
        mul.location = (-330, 770)
        t.links.new(f.outputs['Facing'], mul.inputs[0])
        t.links.new(mul.outputs[0], add.inputs[0])
        t.links.new(add.outputs[0], x.inputs[0])
        t.links.new(tr.outputs[0], x.inputs[1])
        t.links.new(p.outputs[0], x.inputs[2])
        o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'))
        o.location = (600, 160)
        t.links.new(x.outputs[0], o.inputs[0])
    return a
steel = mat('Satin steel', (0.56, 0.63, 0.69), 0.92, 0.235)
chrome = mat('Polished fittings', (0.78, 0.82, 0.86), 0.98, 0.14)
ink = mat('Graphite', (0.018, 0.034, 0.05), 0.42, 0.32)
white = mat('Porcelain', (0.83, 0.89, 0.92), 0.2, 0.24)
teal = mat('Petrol enamel', (0.008, 0.23, 0.25), 0.46, 0.22)
rub = mat('Elastomer', (0.009, 0.014, 0.02), 0, 0.49)
glass = mat('Glass | display transparency', (0.43, 0.77, 0.82), 0.65, 0.1, 0.058)
liq = mat('Amber | illustrative fill', (0.95, 0.31, 0.027), 0.14, 0.17, 0.27)
tube = mat('Silicone', (0.58, 0.81, 0.84), 0.09, 0.35)

def done(o, n, a, w=0):
    o.name = n
    for h in list(o.users_collection):
        h.objects.unlink(o)
    g.objects.link(o)
    o.data.materials.append(a)
    if w:
        mod = o.modifiers.new('Edge radius', 'BEVEL')
        mod.width = w
        mod.segments = 4
        o.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return o

def cyl(n, x, y, z, r, d, a=steel, w=0.018, N=80):
    b.ops.mesh.primitive_cylinder_add(vertices=N, radius=r, depth=d, location=(x, y, z))
    o = b.context.object
    if N > 10:
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    return done(o, n, a, min(w, d * 0.24, r * 0.28))

def ring(n, x, y, z, R, r, a):
    b.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=112, minor_segments=16, location=(x, y, z))
    o = b.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    return done(o, n, a)

def box(n, x, y, z, d, a, w=0.025, ang=0):
    b.ops.mesh.primitive_cube_add(location=(x, y, z))
    o = b.context.object
    o.dimensions = d
    b.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler.z = ang
    return done(o, n, a, w)

def path(n, pts, r, a):
    c = b.data.curves.new(n, 'CURVE')
    c.dimensions = '3D'
    c.resolution_u = 24
    c.bevel_depth = r
    c.bevel_resolution = 5
    c.use_fill_caps = True
    sp = c.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for p, v in zip(sp.bezier_points, pts):
        p.co = v
        p.handle_left_type = p.handle_right_type = 'AUTO'
    return done(b.data.objects.new(n, c), n, a)

def label(n, txt, x, y, z, size, a, ang=0):
    c = b.data.curves.new(n, 'FONT')
    c.body = txt
    c.align_x = 'CENTER'
    c.align_y = 'CENTER'
    c.size = size
    c.extrude = 0.002
    o = b.data.objects.new(n, c)
    o.location = (x, y, z)
    o.rotation_euler = (pi / 2, 0, ang)
    return done(o, n, a)

def lathe(n, profile, a):
    N = 144
    vs = [(r * cos(i * 2 * pi / N), r * sin(i * 2 * pi / N), z) for r, z in profile for i in range(N)]
    fs = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(profile) - 1) for i in range(N)]
    me = b.data.meshes.new(n)
    me.from_pydata(vs, [], fs)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    return done(b.data.objects.new(n, me), n, a)

group('01  |  Frame')
for x in (-1.36, 1.36):
    for y in (-0.94, 0.94):
        cyl('Foot', x, y, 0.105, 0.235, 0.21, rub)
box('Plinth', 0, 0, 0.34, (3.94, 3.55, 0.36), ink, 0.15)
box('Upper deck', 0, 0, 0.51, (3.89, 3.5, 0.135), steel, 0.064)
box('Enamel fascia', 0, -1.772, 0.345, (2.08, 0.03, 0.235), teal, 0.012)
label('Series', 'F 0 1    /    B I O R E A C T O R', 0, -1.792, 0.35, 0.126, white)
for x in (-1.68, 1.68):
    for z, r, d, a in [(0.72, 0.21, 0.29, steel), (2.83, 0.087, 4.12, chrome), (0.88, 0.15, 0.12, ink), (4.6, 0.14, 0.32, steel), (4.85, 0.165, 0.16, teal), (5, 0.105, 0.15, chrome)]:
        cyl('Support', x, 0.23, z, r, d, a)
for z, r, d, a in [(0.64, 1.58, 0.15, ink), (0.78, 1.55, 0.2, steel), (0.895, 1.51, 0.065, teal), (0.94, 1.49, 0.05, rub)]:
    cyl('Cradle', 0, 0, z, r, d, a)

group('02  |  Vessel and scale')
lathe('Glass vessel', [(0.001, 0.91), (1.23, 0.91), (1.34, 0.94), (1.4, 1), (1.44, 1.1), (1.44, 4.48), (1.48, 4.56), (1.48, 4.61), (1.39, 4.61), (1.39, 1.12), (1.35, 1.04), (1.27, 0.99), (0.001, 0.99)], glass)
for z in [1.1, 4.49]:
    ring('Rolled edge', 0, 0, z, 1.423, 0.031, glass)
for i in range(29):
    z = 1.5 + i * 0.1
    L = 0.19 if i % 5 == 0 else 0.089
    box('Scale', -0.07, -1.445, z, (L, 0.012, 0.017), white, 0.004)
    if i % 5 == 0:
        label('Graduation', str(15 + i * 3), 0.136, -1.445, z, 0.112, white)
label('Scale unit', '%', 0.14, -1.444, 4.24, 0.12, white)

group('03  |  Sample liquid • optional')
cyl('Sample', 0, 0, 2.01, 1.378, 2.02, liq, 0.045, 128)
ring('Meniscus', 0, 0, 3.019, 1.354, 0.025, liq)
random.seed(9)
for i in range(74):
    t = random.uniform(0, 2 * pi)
    r = random.uniform(0.4, 1.34)
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(0.009, 0.036), location=(r * cos(t), r * sin(t), random.uniform(1.23, 3.035)))
    done(b.context.object, 'Bubble', glass)

group('04  |  Agitator')
cyl('Spindle', 0, 0, 3, 0.061, 3.63, chrome)
for z in (1.55, 2.61):
    cyl('Rotor', 0, 0, z, 0.156, 0.24, steel)
    cyl('Disk', 0, 0, z, 0.425, 0.05, steel)
    for i in range(6):
        t = i * pi / 3
        box('Blade', 0.52 * cos(t), 0.52 * sin(t), z, (0.42, 0.044, 0.204), steel, 0.015, t)

group('05  |  Headplate')
for z, r, d, a in [(4.57, 1.58, 0.13, steel), (4.66, 1.555, 0.075, rub), (4.775, 1.64, 0.185, steel), (4.873, 1.47, 0.035, chrome)]:
    cyl('Lid', 0, 0, z, r, d, a, 0.03, 128)
for i in range(12):
    t = i * pi / 6
    x, y = (1.49 * cos(t), 1.49 * sin(t))
    cyl('Washer', x, y, 4.89, 0.109, 0.04, chrome)
    cyl('Bolt', x, y, 4.955, 0.087, 0.102, steel, 0.01, 6)
    cyl('Socket', x, y, 5.008, 0.042, 0.005, ink, 0.001, 6)

group('06  |  Drive')
for z, r, d, a in [(4.96, 0.49, 0.14, steel), (5.09, 0.36, 0.15, ink), (5.25, 0.26, 0.23, chrome), (5.43, 0.39, 0.16, steel), (5.56, 0.49, 0.14, ink), (5.68, 0.51, 0.115, teal), (6.23, 0.47, 1.03, ink), (6.82, 0.507, 0.2, teal), (6.948, 0.475, 0.072, chrome), (7.02, 0.415, 0.1, ink)]:
    cyl('Drive', 0, 0, z, r, d, a, 0.04)
for i in range(28):
    t = i * pi / 14
    box('Cooling fin', 0.473 * cos(t), 0.473 * sin(t), 6.233, (0.076, 0.04, 0.88), ink, 0.013, t)
for i in range(5):
    ring('Vent', 0, 0, 7.071, 0.08 + i * 0.059, 0.012, steel)

group('07  |  Probes and connections')
for i, (x, y) in enumerate([(-1, 0), (0.99, 0.05), (0.44, -0.94), (-0.58, -0.83), (-0.45, 0.94), (0.56, 0.87)]):
    for z, r, d, a in [(4.94, 0.195, 0.1, steel), (5.06, 0.158, 0.15, chrome), (5.19, 0.13, 0.12, teal if i % 2 else ink), (5.32, 0.098, 0.16, steel)]:
        cyl('Port', x, y, z, r, d, a, 0.014, 6 if z == 5.06 else 48)
    if i in (2, 3):
        cyl('Probe', x, y, 3.63, 0.055, 2.57, chrome)
        cyl('Sensor', x, y, 2.3, 0.065, 0.24, white)
        cyl('Plug', x, y, 5.52, 0.107, 0.27, ink)
        ring('ID', x, y, 5.57, 0.105, 0.015, teal if i == 2 else white)
for sign in [-1, 1]:
    path('Return line', [(sign, 0.04, 5.38), (sign * 1.09, 0.05, 5.85), (sign * 1.55, 0.02, 6.07), (sign * 2.04, 0, 5.79), (sign * 2.17, 0.09, 4.52), (sign * 2.05, 0.69, 2.43), (sign * 1.54, 1, 1.24), (sign * 1.54, 1, 0.78)], 0.061, tube)
    cyl('Coupler', sign * 1.54, 1, 0.72, 0.115, 0.29, steel)
path('Lead A', [(0.44, -0.94, 5.61), (0.56, -0.88, 5.97), (1.15, -0.55, 6.22), (1.62, 0.58, 5.7), (1.57, 1.15, 3.35), (1.39, 1.33, 0.58)], 0.032, ink)
path('Lead B', [(-0.58, -0.83, 5.61), (-0.69, -0.81, 5.89), (-1.24, -0.48, 6.36), (-1.58, 0.62, 5.67), (-1.54, 1.3, 0.59)], 0.033, ink)

group('08  |  Studio')
floor = mat('Studio', (0.19, 0.26, 0.31), 0, 0.39)
box('Ground', 0, 0, -0.06, (200, 200, 0.12), floor)

def aim(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat('-Z', 'Y').to_euler()

def light(x, y, z, pow, w, h, c):
    d = b.data.lights.new('Softbox', 'AREA')
    d.shape = 'RECTANGLE'
    d.size = w
    d.size_y = h
    d.energy = pow
    d.color = c
    o = b.data.objects.new('Softbox', d)
    g.objects.link(o)
    o.location = (x, y, z)
    aim(o, (0, 0, 3))
light(-5, -4, 7, 780, 2, 7, (0.84, 0.94, 1))
light(5, -2, 6, 580, 1.15, 6, (1, 0.92, 0.78))
light(-2, 4, 6, 1100, 4, 5, (0.71, 0.91, 1))
light(1, 0, 10, 680, 4, 4, (1, 1, 1))
s.world = b.data.worlds.new('Sky')
s.world.color = (0.24, 0.29, 0.34)
d = b.data.cameras.new('Portrait')
cam = b.data.objects.new('Portrait', d)
g.objects.link(cam)
cam.location = (6, -16, 8.22)
aim(cam, (0, 0, 3.49))
d.type = 'ORTHO'
d.ortho_scale = 8.52
s.camera = cam
s.render.engine = 'CYCLES'
s.cycles.samples = 16
s.cycles.use_denoising = True
s.render.resolution_x = 960
s.render.resolution_y = 1200
s.render.resolution_percentage = 100
s.view_settings.look = 'AgX - Medium High Contrast'
b.ops.object.select_all(action='DESELECT')
for a in b.context.screen.areas:
    if a.type == 'VIEW_3D':
        v = a.spaces.active
        v.region_3d.view_perspective = 'CAMERA'
        v.overlay.show_overlays = False
        v.shading.color_type = 'MATERIAL'
        v.shading.show_cavity = True
s.render.filepath = '//Fermenter.png'
assert len(s.objects) == 283
b.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'Fermenter.blend'))
