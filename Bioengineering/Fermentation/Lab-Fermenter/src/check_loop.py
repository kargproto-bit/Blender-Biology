"""Validate the animation in the saved Blender scene."""
import math
import bpy

scene = bpy.context.scene
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 120, 24)
bubbles = [obj for obj in scene.objects if obj.name.startswith("Bubble")]
assert len(bubbles) == 74
shaft = scene.objects["Rotation"]
assert len(shaft.children) == 17
states = []
angles = []
for frame in range(1, 122):
    scene.frame_set(frame)
    camera = scene.camera
    states.append((tuple(camera.location), tuple(camera.rotation_euler),
                   camera.data.ortho_scale,
                   [(tuple(obj.location), tuple(obj.scale)) for obj in bubbles]))
    angles.append(shaft.rotation_euler.z)
assert states[0] == states[-1]
assert math.isclose(angles[-1] - angles[0], 6 * math.pi, abs_tol=1e-5)
assert all(b > a for a, b in zip(angles, angles[1:]))
print("Loop OK: 120 frames, 3 turns, 74 bubbles")
