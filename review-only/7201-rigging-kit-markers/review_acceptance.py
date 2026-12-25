# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise edited and cancelled proposals in disposable scenes; no production install."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from build_review_arm import proposals, review, verify

for side in ("LEFT", "RIGHT"):
    guessed = proposals(side)
    edited = dict(guessed)
    x, y, z = edited["elbow"]
    edited["elbow"] = (x, y + .02, z)
    before = (len(bpy.data.objects), len(bpy.data.armatures))
    for confirmed in ((), ("shoulder", "wrist"), ("elbow", "shoulder", "wrist")):
        try:
            review("Rejected", edited, confirmed)
        except ValueError:
            pass
        else:
            raise AssertionError(confirmed)
        assert before == (len(bpy.data.objects), len(bpy.data.armatures))
    rig = review("Edited_" + side, edited, ("shoulder", "elbow", "wrist"))
    verify(rig, edited)
    assert math.isclose(math.dist(guessed["elbow"], rig.data.bones["forearm"].head_local),
                        .02, abs_tol=1e-6)
    bpy.ops.object.mode_set(mode="POSE")
    pb = rig.pose.bones["forearm"]
    start = pb.tail.copy()
    pb.rotation_mode = "XYZ"
    pb.rotation_euler.x = .4
    bpy.context.view_layer.update()
    assert math.dist(start, pb.tail) > .01
    bpy.ops.object.mode_set(mode="OBJECT")
    print("PASS", side, "rejected incomplete confirmations, honored edit, posed normal arm")
