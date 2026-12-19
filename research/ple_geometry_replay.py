"""Offline integration test for v2.30 in the runner's cached task images.

Requires PLE_HARNESS_SERVE pointing at the experimental serve.py. The only
generators executed are the two pinned blobs, inside disposable containers.
"""

import base64
import json
import os
import subprocess

from test_ple_harness_v2 import SERVE_PATH, serve

CASES = (
    ("3a2c19e695692a8eccc41107e5cd98aa6d7df6aa",
     "b38e3e7a487dc18f41b9aeb377b17cd95f501bd58ba60d6e2efd1893bc54cb9a", 8128),
    ("45d78a4a162b7bbcc0d8debfdd20577cfb724e50",
     "8303bd2ef31108511b971dc6884123707f80884d8d5a25b3d8e86c5e2dee6b66", 4371),
)

CONTROLS = r"""
import base64, json, os, subprocess, sys
from pathlib import Path
import ifcopenshell

def lint(path):
  env = dict(os.environ, CHECK_PATHS_B64=base64.b64encode(json.dumps([path]).encode()).decode(),
             CHECK_WORKROOT_B64=base64.b64encode(b"/tmp").decode())
  out = subprocess.check_output([sys.executable, "-IB", "lint.py"], env=env, text=True)
  return [json.loads(line[13:])["reason"] for line in out.splitlines()
          if line.startswith("ARTIFACT_GAP ")]

script = "solution.py"
scratch = "ple_work/geometry.ifc"
Path("ple_work").mkdir()
assert "missing or stale" in str(lint(script))
subprocess.run([sys.executable, "-IB", script, scratch], timeout=90, check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
notes = lint(script)
assert len(notes) == 1 and "collapsed placements" in notes[0], notes
print(json.dumps(notes))
os.utime(scratch, (1, 1))
assert "missing or stale" in str(lint(script))

# Separate synthetic control: four copies of a box in a new layout. Never
# rewrite the generated file. A full-width centre spacing means face contact.
model = ifcopenshell.open(scratch)
racks = [e for e in model.by_type("IfcFurniture") if e.ObjectType == "Rack"][:4]
assert len(racks) == 4
for obj in model.by_type("IfcElement"):
  if obj not in racks:
    obj.Representation = None
for idx, rack in enumerate(racks):
  rack.Representation = racks[0].Representation
  placement = rack.ObjectPlacement.RelativePlacement
  placement.RefDirection = None
  placement.Axis = None
  width = racks[0].Representation.Representations[0].Items[0].SweptArea.XDim
  placement.Location.Coordinates = (idx * width, 0., 0.)
model.write("contact.ifc")
assert not lint("contact.ifc"), "face contact must not generate a warning"
racks[0].ObjectPlacement.RelativePlacement.Location.Coordinates = (5., 0., 0.)
model.write("overlap.ifc")
single = lint("overlap.ifc")
assert "1/6 candidate overlaps" in str(single) and "collapsed" not in str(single), single
"""


def replay(blob, image, pairs):
  generator = subprocess.check_output(
      ["git", "-C", str(SERVE_PATH.parent), "cat-file", "blob", blob]
  )
  files = {"solution.py": generator, "lint.py": serve.FORMAT_LINT_SCRIPT.encode(),
           "control.py": CONTROLS.encode()}
  commands = ["set -eu"]
  for name, data in files.items():
    commands.append(f"printf %s {base64.b64encode(data).decode()} | base64 -d > {name}")
  commands.append("timeout 190 python3 -IB control.py")
  remote = (
      "docker run --rm -i --pull=never --network none --read-only "
      "--tmpfs /tmp:rw,nosuid,nodev,size=128m --cap-drop ALL "
      "--security-opt no-new-privileges --user 65534:65534 --memory=1500m "
      "--cpus=2 --pids-limit=64 -e OPENBLAS_NUM_THREADS=1 -e HOME=/tmp "
      "--workdir /tmp --entrypoint /bin/sh sha256:" + image
  )
  output = subprocess.check_output(
      ["ssh", "-o", "BatchMode=yes", "ple-runner", remote],
      input="\n".join(commands) + "\n", text=True, timeout=210,
  )
  notes = json.loads(output)
  hard, advisory = serve.split_artifact_gaps(notes)
  if hard or f"{pairs}/{pairs} candidate overlaps" not in " ".join(advisory):
    raise AssertionError(notes)
  print(blob[:7], *advisory, flush=True)


if __name__ == "__main__":
  if not os.environ.get("PLE_HARNESS_SERVE") or not hasattr(serve, "IFC_GEOMETRY_SCRIPT"):
    raise SystemExit("Set PLE_HARNESS_SERVE to the experimental v2.30 serve.py")
  for case in CASES:
    replay(*case)
