# SPDX-License-Identifier: GPL-2.0-or-later
"""One arm only: local review prototype, not Bforartists Rigging Kit runtime."""
from pathlib import Path
import argparse
import json
import math
import sys
import bpy

HERE = Path(__file__).resolve().parent
FILE = HERE / "arm-marker-review.blend"

def proposals(side):
    data = json.loads((HERE / "marker-comparison.json").read_text())
    row = data["after"]["fragmented"][side]
    if not row["passes"] or not row["manual_review"]:
        raise ValueError("Expected ordered shoulder, elbow and wrist proposals needing review.")
    out = {role: tuple(m["pos"]) for role, m in zip(("shoulder", "elbow", "wrist"), row["markers"], strict=True)}
    if not all(len(p)==3 and all(math.isfinite(v) for v in p) for p in out.values()):
        raise ValueError("Expected finite joint coordinates.")
    return out

def review(part, chosen, confirmation):
    # Match the Part Contract's concepts, but do not claim asset compatibility.
    if tuple(confirmation) != ("shoulder", "elbow", "wrist"):
        raise ValueError("Confirm shoulder, elbow and wrist in that order before building.")
    if min(math.dist(chosen[a], chosen[b]) for a,b in (("shoulder","elbow"),("elbow","wrist"))) < .01:
        raise ValueError("Separate the adjacent joints before building.")
    data = bpy.data.armatures.new(part)
    ob = bpy.data.objects.new(part, data)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    upper = data.edit_bones.new("upper_arm")
    upper.head, upper.tail = chosen["shoulder"], chosen["elbow"]
    lower = data.edit_bones.new("forearm")
    lower.head, lower.tail = chosen["elbow"], chosen["wrist"]
    lower.parent, lower.use_connect = upper, True
    bpy.ops.object.mode_set(mode="OBJECT")
    ob["demo_shoulder_role"] = "plug to torso"
    ob["demo_wrist_role"] = "socket for hand"
    return ob

def verify(ob, chosen):
    upper, lower = [ob.data.bones[name] for name in ("upper_arm", "forearm")]
    assert all(math.dist(a,b) < 1e-6 for a,b in ((upper.head_local,chosen["shoulder"]),
               (upper.tail_local,chosen["elbow"]), (lower.head_local,chosen["elbow"]),
               (lower.tail_local,chosen["wrist"])))
    assert lower.parent == upper and lower.use_connect
    assert not bpy.data.texts and not ob.animation_data
    assert sum(len(pb.constraints) for pb in ob.pose.bones) == 0
    assert ob.get("demo_wrist_role") == "socket for hand"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["build", "verify"])
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    chosen = proposals("LEFT")
    if args.mode == "build":
        before = len(bpy.data.objects)
        try:
            review("Unconfirmed", chosen, ("shoulder", "wrist"))
        except ValueError:
            pass
        else:
            raise AssertionError("Skipped elbow accepted.")
        assert len(bpy.data.objects) == before
        # Scripted review input for repeatable testing only; not a completed UI.
        tested = review("Arm for local review", chosen, ("shoulder", "elbow", "wrist"))
        verify(tested, chosen)
        bpy.ops.wm.save_as_mainfile(filepath=str(FILE))
    else:
        verify(bpy.data.objects["Arm for local review"], chosen)
    print("PASS", args.mode, bpy.app.version_string)

if __name__ == "__main__":
    main()
