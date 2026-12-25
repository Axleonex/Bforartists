# SPDX-License-Identifier: GPL-2.0-or-later
"""Measure two marker paths on the same generated surfaced body; not a port."""
import json, math, sys, os, types
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare_markers import load, LATEST
# Load the exact existing research modules from the pinned branch, without
# importing the full prototype add-on (same namespace as the local fixture).
reference = Path(os.environ.get("BFA_ROUND4_ROOT", str(
    HERE.parents[1] / "_misc/spikes/7178-drop-rig-part/round4/bfa_rigging"))).resolve()
for name in ("limb.py", "tube.py", "placement.py", "proxy.py"):
    if not (reference / name).is_file():
        raise FileNotFoundError(reference / name)
pkg = types.ModuleType("round4_reference")
pkg.__path__ = [str(reference)]
sys.modules["round4_reference"] = pkg
from round4_reference import limb
from build_review_arm import review, verify
kernel = load(LATEST)
ROLES = ("shoulder", "elbow", "wrist")

def fixture(mode):
    vv, ff = [], []
    def tube(a, b, radius, count, bend=None):
        a, b = Vector(a), Vector(b)
        dy = Vector((0,1,0))
        dz = (b-a).cross(dy).normalized()
        start = len(vv)
        rings = 12
        for k in range(count+1):
            t0 = k/count
            p = a.lerp(b,t0) if bend is None else (a.lerp(bend,t0*2) if t0 <= .5 else bend.lerp(b,(t0-.5)*2))
            for j in range(rings):
                t = 2*math.pi*j/rings
                vv.append(tuple(p+radius*(dy*math.cos(t)+dz*math.sin(t))))
        for k in range(count):
            for j in range(rings):
                i = start+k*rings
                n = (j+1)%rings
                ff.append((i+j,i+n,i+n+rings,i+j+rings))
        ff.extend((tuple(start+j for j in reversed(range(rings))),
                   tuple(start+count*rings+j for j in range(rings))))
    tube((0,0,.76),(0,0,1.41),.20,22)
    tube((0,0,1.42),(0,0,1.65),.105,8)
    for sign in (-1,1):
        tube((.11*sign,0,.20),(.11*sign,0,.83),.085,20)
    refs = {}
    for side, s in (("LEFT",1),("RIGHT",-1)):
        a, b, c = map(Vector, ((s*.19,0,1.40),(s*.44,0,1.28 if s==1 else 1.37),
                              (s*.68,0,1.14 if s==1 else 1.31)))
        refs[side] = (a,b,c)
        if mode == "fragmented":
            tube(a,a.lerp(b,.92),.05,10)
            tube(b.lerp(c,.10),c,.041,9)
        elif mode == "connected":
            tube(a,c,.05,24,bend=b)
        else:
            # Elbow included as a separate adjacent tube segment.
            tube(a,b,.05,11)
            tube(b,c,.04,10)
    mesh = bpy.data.meshes.new(mode)
    mesh.from_pydata(vv, [], ff)
    mesh.update()
    body = bpy.data.objects.new(mode,mesh)
    bpy.context.collection.objects.link(body)
    return body,refs,vv

def metrics(positions, actual):
    return {k:round((Vector(p)-t).length*1000,3)
            for k,p,t in zip(ROLES,positions,actual,strict=True)}

out = {"host":bpy.app.version_string,"fixtures":{}}
for mode in ("connected","segmented","fragmented"):
    body, refs, vv = fixture(mode)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    guessed = kernel.body_marker_proposals(kernel.guess_landmarks(vv))
    rows = {}
    for side, p in refs.items():
        markers = [guessed[k.upper()+"_"+side] for k in ROLES]
        record = dict(ground_truth=[list(v) for v in p],
                      bonecraft_mm=metrics([v["pos"] for v in markers],p),
                      bonecraft_confidence=[kernel.confidence_category(v["confidence"]) for v in markers])
        for aim, tip in (("forearm",p[1].lerp(p[2],.5)), ("ambiguous_torso",Vector((0,0,1.06)))):
            origin = Vector((tip.x,-2,tip.z))
            hit, loc, _, face = body.ray_cast(origin,Vector((0,1,0)),depsgraph=dg)
            if not hit:
                record[aim] = {"hit":False}
                continue
            r = limb.find_limb(limb.LimbCache(dg,body,proxy="never"),face,loc,part="arm")
            row = dict(hit=True,found=r["ok"],reason=r["reason"])
            if r["ok"]:
                joints = {k:v for k,v,_ in r["joints"]}
                row["errors_mm"] = metrics([joints[k] for k in ROLES],p)
            record[aim]=row
        if mode == "connected":
            chosen = dict(zip(ROLES,(tuple(v) for v in p),strict=True))
            before = (len(bpy.data.objects),len(bpy.data.armatures))
            try:
                review("Unconfirmed",chosen,("shoulder","wrist"))
            except ValueError:
                pass
            else:
                raise AssertionError("incomplete confirmation accepted")
            assert before == (len(bpy.data.objects),len(bpy.data.armatures))
            arm = review("Reviewed_"+side,chosen,ROLES)
            verify(arm,chosen)
            record["manual_ground_truth_confirmation"] = "PASS"
        rows[side]=record
    out["fixtures"][mode]=rows
(HERE/"surfaced-results.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
print(json.dumps(out))
