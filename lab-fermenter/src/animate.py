import bpy as b, random, math, os
from math import sin, cos, pi
from mathutils import Vector
root = os.path.dirname(os.path.dirname(__file__))
out = root + '/outputs/'
if not b.app.background:
    raise RuntimeError('Run in background mode (-b) only')
b.ops.wm.open_mainfile(filepath=out + 'Fermenter.blend')
s = b.context.scene
s.name = 'F01 | In motion'
N = 120
s.frame_start = 1
s.frame_end = N
s.render.fps = 24
s.render.resolution_x = 640
s.render.resolution_y = 800
s.cycles.samples = 5
s.cycles.use_adaptive_sampling = False
s.render.use_persistent_data = True
s.render.filepath = '//frames/f'

def pivot(n, coll):
    o = b.data.objects.new(n, None)
    coll.objects.link(o)
    return o
rot = pivot('Rotation', s.collection)
for o in list(s.objects):
    if o.name.startswith(('Blade', 'Disk', 'Rotor', 'Spindle')):
        o.parent = rot
cam = s.camera
cam.rotation_mode = 'XYZ'
random.seed(27)
foam = b.data.materials.new('Pearl')
foam.use_nodes = True
p = next((n for n in foam.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'))
p.inputs['Base Color'].default_value = (1, 0.79, 0.37, 1)
p.inputs['Metallic'].default_value = 0.64
p.inputs['Roughness'].default_value = 0.17
p.inputs['Emission Color'].default_value = (1, 0.58, 0.18, 1)
p.inputs['Emission Strength'].default_value = 0.38
bubbles = []
for o in s.objects:
    if o.name.startswith('Bubble'):
        o.data.materials[0] = foam
        bubbles.append((o, random.random(), random.uniform(0.46, 1.27), random.random() * 2 * pi, random.choice([2, 3]), random.uniform(0.017, 0.042) / max((v.co.length for v in o.data.vertices))))
    if o.name in ['Glass vessel', 'Sample']:
        o.hide_set(True)
for i in range(N + 1):
    t = 2 * pi * i / N
    rot.rotation_euler.z = 3 * t
    rot.keyframe_insert('rotation_euler', frame=i + 1)
    angle = 0.32 + 0.52 * sin(t)
    cam.location = (17 * sin(angle), -17 * cos(angle), 8.5 + 0.92 * cos(t))
    cam.rotation_euler = (Vector((0, 0, 3.45)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=i + 1)
    cam.keyframe_insert('rotation_euler', frame=i + 1)
    cam.data.ortho_scale = 8.45 + 0.29 * cos(t)
    cam.data.keyframe_insert('ortho_scale', frame=i + 1)
    for o, offset, r, a, k, size in bubbles:
        u = (offset + k * i / N) % 1
        th = a + 2.5 * u + 0.13 * sin(3 * t + a)
        rr = r + 0.051 * sin(13 * u + a)
        o.location = (rr * cos(th), rr * sin(th), 1.12 + 1.86 * u)
        h = size * min(1, u * 12, (1 - u) * 14) * (0.75 + 0.32 * u)
        o.scale = (h, h, h * 1.12)
        o.keyframe_insert('location', frame=i + 1)
        o.keyframe_insert('scale', frame=i + 1)
s.frame_set(1)
print('bubbles', len(bubbles), 'rotor', len(rot.children), flush=True)
for o in s.objects:
    if o.name.startswith('Bubble'):
        for v in o.data.vertices:
            v.co *= 1.23
    if o.name.startswith(('Glass vessel', 'Sample')):
        nodes = o.active_material.node_tree.nodes
        for n in nodes:
            if n.type == 'MATH' and n.operation == 'ADD':
                n.inputs[1].default_value = 0.024 if o.name.startswith('Glass') else 0.155
            if n.type == 'MATH' and n.operation == 'MULTIPLY':
                n.inputs[1].default_value = 0.23
p = next((n for n in b.data.materials['Pearl'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'))
p.inputs['Emission Strength'].default_value = 1.1
s.cycles.samples = 24
s.cycles.denoiser = 'OPENIMAGEDENOISE'
s.cycles.use_animated_seed = False
assert len(rot.children) == 17 and len(bubbles) == 74
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
b.ops.wm.save_as_mainfile(filepath=out + 'Fermenter-Animated.blend')
