"""Read a generated IFC in a disposable task container, never on the host.

Diagnostic for the two frozen routing exports. No grader dependencies. The
counterfactual moves vertices in memory only; neither view is an official grade.
"""

import itertools
import json
import math
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.placement
import ifcopenshell.util.unit
import numpy as np


def rack_bounds(model):
  settings = ifcopenshell.geom.settings()
  settings.set("use-world-coords", True)
  settings.set("convert-back-units", False)
  mm = 1000 * ifcopenshell.util.unit.calculate_unit_scale(model)
  racks = [e for e in model.by_type("IfcFurniture") if e.ObjectType == "Rack"]
  if mm != 1 or not racks:
    raise ValueError("Expected the millimetre rack exports")
  bounds, origins = [], []
  for rack in racks:
    placement = rack.ObjectPlacement
    if placement.PlacementRelTo is not None:
      raise ValueError("Translation control requires unparented placements")
    origin = ifcopenshell.util.placement.get_local_placement(placement)[:3, 3] * mm
    shape = ifcopenshell.geom.create_shape(settings, rack)
    vertices = np.array(shape.geometry.verts).reshape(-1, 3) * 1000
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    # AABB penetration is exact here only for single axis-aligned rack boxes.
    solid, = rack.Representation.Representations[0].Items
    if not (solid.is_a("IfcExtrudedAreaSolid")
            and solid.SweptArea.is_a("IfcRectangleProfileDef")
            and np.all(hi > lo)
            and set(map(tuple, vertices.round(5))) ==
            set(itertools.product(*zip(lo.round(5), hi.round(5))))):
      raise ValueError("Non-box rack geometry; do not count AABB candidates as clashes")
    bounds.append([lo, hi])
    origins.append(origin)
  return np.array(bounds), np.array(origins)


def measure(boxes):
  lo, hi = boxes[:, 0], boxes[:, 1]
  centers = (lo + hi) / 2
  i, j = np.triu_indices(len(boxes), 1)
  overlap = np.minimum(hi[i], hi[j]) - np.maximum(lo[i], lo[j])
  count = int((overlap.min(axis=1) > 2.0 + 1e-6).sum())
  return {
      "center_span_mm": np.ptp(centers[:, :2], axis=0).round(3).tolist(),
      "median_size_mm": np.median(hi - lo, axis=0).round(3).tolist(),
      "rack_pairs_over_2mm": count,
  }


def main(path):
  # Face contact and exactly 2 mm must not count. A separated Z tier is clear.
  ref = [[0, 0, 0], [10, 10, 10]]
  for x, z, expected in [(10, 0, 0), (8, 0, 0), (7.9, 0, 1), (0, 12, 0)]:
    fixture = np.array([ref, [[x, 0, z], [x + 10, 10, z + 10]]])
    if measure(fixture)["rack_pairs_over_2mm"] != expected:
      raise AssertionError("Penetration control failed")
  boxes, origins = rack_bounds(ifcopenshell.open(path))
  observed = measure(boxes)
  # Reverse the generators' extra division by 1000, not the solid dimensions.
  control = measure(boxes + 999 * origins[:, None, :])
  if observed["median_size_mm"] != control["median_size_mm"]:
    raise AssertionError("The translation control changed shape dimensions")
  print(json.dumps({
      "ifcopenshell": ifcopenshell.version, "racks": len(boxes),
      "possible_pairs": math.comb(len(boxes), 2),
      "serialized": observed, "translation_control": control,
  }, sort_keys=True))


if __name__ == "__main__":
  main(sys.argv[1])
