# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate synthetic, freely reusable Motion View hover fixture (no add-on/assets)."""
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if out.exists():
    raise FileExistsError(f"Refusing to overwrite {out}")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 24
armature = bpy.data.armatures.new("Hover test")
rig = bpy.data.objects.new("Hover test armature", armature)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bone = armature.edit_bones.new("Wrist")
bone.head, bone.tail = (0, 0, 0), (0, 0.55, 0)
bpy.ops.object.mode_set(mode="OBJECT")
bone = rig.pose.bones["Wrist"]

# A straight, fast section with generous frame spacing at useful zoom.
for frame in range(1, 25):
    x = (frame - 12) * 0.75
    y = 0 if frame <= 18 else (frame - 18) * 0.2
    bone.location = (x, y, 0)
    bone.keyframe_insert("location", frame=frame, group="Wrist")

# Visible mesh goes with the wrist, giving the overlay real geometry to ghost.
bpy.ops.mesh.primitive_cube_add(size=0.42)
mesh = bpy.context.object
mesh.name = "Wrist geometry"
mesh.parent = rig
mesh.parent_type = "BONE"
mesh.parent_bone = "Wrist"
mesh.location = (0, -0.55, 0)

mesh.select_set(False)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.select_all(action="SELECT")
armature.bones.active = armature.bones["Wrist"]

for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "VIEW_3D" and space.region_3d:
                space.region_3d.view_rotation = Quaternion((1, 0, 0, 0))
                space.region_3d.view_perspective = "ORTHO"
                space.region_3d.view_location = Vector((3.8, 0, 0))
                space.region_3d.view_distance = 7.5

def sample(frame):
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_rig = rig.evaluated_get(depsgraph)
    eval_mesh = mesh.evaluated_get(depsgraph)
    return eval_rig.pose.bones["Wrist"].head.x, eval_mesh.matrix_world.translation.x

a, b = sample(15), sample(16)
assert all(abs(y - x - 0.75) < 1e-4 for x, y in zip(a, b)), (a, b)
scene.frame_set(4)
assert bpy.context.object == rig and rig.mode == "POSE"
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print(f"GHOST_FIXTURE_OK samples frame15={a} frame16={b} playhead={scene.frame_current}")
