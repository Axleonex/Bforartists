# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare the exact old/new BoneCraft geometry kernels, without installing an add-on."""
from pathlib import Path
import importlib.util
import os
import json
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("BONECRAFT_REFERENCE_REPO",str(HERE / "bonecraft-reference"))).resolve()
KERNEL = "bonecraft/boneforge/autorig/geo_detect.py"
OLD = "ad54a3d"
LATEST = "0d9d05c5dc763fadc0467c11367a2cad959fffcc"
TAG = "0b6d835ab7da08ae152fd97f8471e5e84f8feb9f"

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO.as_posix()}", "-C", str(REPO), *args])

def load(commit):
    spec = importlib.util.spec_from_loader(f"geometry_{commit}", loader=None)
    module = importlib.util.module_from_spec(spec)
    source = git("show", f"{commit}:{KERNEL}")
    exec(compile(source, f"{commit}:{KERNEL}", "exec"), module.__dict__)
    return module

def fixtures():
    rng = random.Random(7)
    points = []
    def box(cx, cy, cz, sx, sy, sz):
        points.extend((cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), cz + rng.uniform(-sz, sz))
                      for _ in range(120))
    box(0, 0, 1.5, .12, .10, .12)
    box(0, 0, 1.1, .18, .10, .30)
    box(.55, 0, 1.45, .35, .06, .06)
    box(-.55, 0, 1.45, .35, .06, .06)
    box(.12, 0, .45, .07, .07, .45)
    box(-.12, 0, .45, .07, .07, .45)
    fragmented = [p for p in points if abs(p[0]) < .19]
    for side in [-1., 1.]:
        for x in [.20, .27, .36, .43, .58, .63, .69, .74]:
            for dy, dz in [(-.012, 0), (.012, 0), (0, .012), (0, -.012)]:
                fragmented.append((side*x, dy, 1.45 - .45*x + dz))
    return points, fragmented

def evaluate(kernel, points, descending):
    proposals = kernel.body_marker_proposals(kernel.guess_landmarks(points))
    result = {}
    for side, sign in (("LEFT", 1), ("RIGHT", -1)):
        markers = [proposals[f"{joint}_{side}"] for joint in ("SHOULDER", "ELBOW", "WRIST")]
        steps = [(end["pos"][0] - start["pos"][0])*sign for start, end in zip(markers, markers[1:])]
        falling = all(a["pos"][2] > b["pos"][2] for a, b in zip(markers, markers[1:]))
        result[side] = {"markers": markers, "outward_steps": steps, "falls_in_z": falling,
                        "passes": min(steps) > .08 and (falling or not descending),
                        "manual_review": all(kernel.confidence_category(p["confidence"]) != "CONFIRMED"
                                             for p in markers)}
    return result

def main():
    complete, fragmented = fixtures()
    assert git("rev-parse", f"{LATEST}:{KERNEL}")==git("rev-parse", f"{TAG}:{KERNEL}")
    data = {"source": {"before": git("rev-parse", OLD).decode().strip(), "after": LATEST,
                       "blob": git("rev-parse", f"{LATEST}:{KERNEL}").decode().strip()},
            "fixture": fragmented}
    for label, revision in (("before", OLD), ("after", LATEST)):
        kernel = load(revision)
        data[label] = {"complete": evaluate(kernel, complete, False),
                       "fragmented": evaluate(kernel, fragmented, True)}
    assert all(i["passes"] for label in ("before", "after") for i in data[label]["complete"].values())
    assert not all(i["passes"] for i in data["before"]["fragmented"].values())
    assert all(i["passes"] and i["manual_review"] for i in data["after"]["fragmented"].values())
    (HERE/"marker-comparison.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for label in ("before", "after"):
        print(label, {s: {k: r[k] for k in ("outward_steps", "falls_in_z", "manual_review")}
                      for s,r in data[label]["fragmented"].items()})

if __name__ == "__main__":
    main()
