# SPDX-License-Identifier: GPL-2.0-or-later
import bpy, os, sys
from mathutils import Vector
p=os.environ["BONE_TEST_ROOT"]
sys.path[:0]=[p,os.path.join(p,"tests")]
import boneforge
boneforge.register()
from boneforge.autorig import wizard
from boneforge.autorig.session import get_body_marker, recalculate_derived_joints
from boneforge.autorig.body_gen import generate_body_rig
from test_rig_integrate_host import _box_humanoid, MARKERS
mesh,_=_box_humanoid()
bpy.context.view_layer.objects.active=mesh
mesh.select_set(True)
assert bpy.ops.boneforge.autorig_wizard_start()=={"FINISHED"}
s=bpy.context.scene.boneforge_autorig_session
s.mesh_object_name=mesh.name
s.rig_type="BODY_ONLY"
s.finger_count=0
for name,pos in MARKERS.items():
    marker=get_body_marker(s,name)
    marker.position=pos
    marker.confidence=1.0
    marker.confirmed=True
s.wizard_step=wizard.STEP_BODY_MARKERS
wrist=get_body_marker(s,"WRIST_LEFT")
wrist.confirmed=False
before=(len(bpy.data.objects),len(bpy.data.armatures))
assert bpy.ops.boneforge.autorig_wizard_next()=={"CANCELLED"}
assert not generate_body_rig(bpy.context,s).success
assert before==(len(bpy.data.objects),len(bpy.data.armatures))
assert bpy.ops.boneforge.autorig_confirm_marker(marker_name="WRIST_LEFT")=={"FINISHED"}
for name,side in [("ELBOW_LEFT","left"),("ELBOW_RIGHT","right")]:
    marker=get_body_marker(s,name)
    pos=Vector(MARKERS[name]); pos.y+=.02 if side=="left" else -.02
    marker.position=pos; marker.confirmed=False
    recalculate_derived_joints(s,bpy.context)
    assert (Vector(getattr(s,"derived_elbow_"+side))-pos).length>.01
    assert bpy.ops.boneforge.autorig_confirm_marker(marker_name=name)=={"FINISHED"}
    recalculate_derived_joints(s,bpy.context)
    assert (Vector(getattr(s,"derived_elbow_"+side))-pos).length<1e-6
s.wizard_step=wizard.STEP_REVIEW
assert bpy.ops.boneforge.autorig_generate()=={"FINISHED"}
arm=next(m.object for m in mesh.modifiers if m.type=="ARMATURE" and m.object)
for name,side in [("ELBOW_LEFT","L"),("ELBOW_RIGHT","R")]:
    pos=Vector(get_body_marker(s,name).position)
    b=arm.data.bones.get("forearm."+side)
    assert b is not None, list(arm.data.bones.keys())
    assert (b.head_local-pos).length<1e-5,(b.name,b.head_local,pos)
print("PASS actual current wizard rejects missing required confirmation without object/armature creation; ignores unconfirmed elbow; honors corrected elbows both sides in generated rig")
