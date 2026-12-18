#!/usr/bin/env python3
"""Measure criterion pass/fail stability across repeated PLE judge samples."""

import argparse
import json
import sys
from pathlib import Path

from ple_regrade_criteria import grade_map, grade_path, load, task_rows

LABELS = ["generation", "var1", "var2"]


def stability(paths):
  loaded = []
  for n, path in enumerate(paths):
    label = path.parent.name if path.name == "results.json" else path.stem
    if label in ("results", "original") and n < len(LABELS):
      label = LABELS[n] if label == "results" else label
    loaded.append((label, path, task_rows(load(path))))
  labels = [x[0] for x in loaded]
  common = sorted(set.intersection(*(set(rows) for _label, _path, rows in loaded)))
  criteria = []
  totals = {"criteria": 0, "weight": 0.0, "unstable_criteria": 0,
            "unstable_weight": 0.0, "pass_count_distribution": {}}
  per_task = {}
  for task_id in common:
    sample_grades = []
    for _label, path, rows in loaded:
      row = rows.get(task_id) or {}
      sample_grades.append(grade_map(grade_path(path, row)) if row.get("measured") else {})
    indexes = sorted(set.intersection(*(set(x) for x in sample_grades))) if all(sample_grades) else []
    if not indexes:
      continue
    task_rows_out = []
    for index in indexes:
      rows = [grades[index] for grades in sample_grades]
      passes = [bool(row.get("passed")) for row in rows]
      pass_count = sum(passes)
      weight = float(rows[0].get("weight") or 0.0)
      out = {
          "task": task_id,
          "index": index,
          "weight": weight,
          "pass_count": pass_count,
          "passes": passes,
          "scores": [row.get("score") for row in rows],
      }
      criteria.append(out)
      task_rows_out.append(out)
      totals["criteria"] += 1
      totals["weight"] += weight
      totals["pass_count_distribution"][str(pass_count)] = (
          totals["pass_count_distribution"].get(str(pass_count), 0) + 1
      )
      if 0 < pass_count < len(passes):
        totals["unstable_criteria"] += 1
        totals["unstable_weight"] += weight
    per_task[task_id] = {
        "criteria": len(indexes),
        "unstable_criteria": sum(0 < row["pass_count"] < len(labels) for row in task_rows_out),
        "unstable_weight": sum(row["weight"] for row in task_rows_out if 0 < row["pass_count"] < len(labels)),
        "unstable": [row for row in task_rows_out if 0 < row["pass_count"] < len(labels)],
    }
  totals["unstable_weight_fraction"] = (
      totals["unstable_weight"] / totals["weight"] if totals["weight"] else 0.0
  )
  return {"labels": labels, "totals": totals, "tasks": per_task, "criteria": criteria}


def markdown(summary):
  t = summary["totals"]
  lines = [
      "# PLE criterion stability across judge samples",
      "",
      f"- replicates: {', '.join(summary['labels'])}",
      f"- compared portable-rubric criteria: **{t['criteria']}**; total weight **{t['weight']:.3f}**",
      f"- unstable criteria: **{t['unstable_criteria']}** ({t['unstable_criteria']/t['criteria']:.1%} of criteria)",
      f"- unstable weight: **{t['unstable_weight']:.3f}** ({t['unstable_weight_fraction']:.1%} of weight)",
      f"- pass-count distribution: {json.dumps(t['pass_count_distribution'], sort_keys=True)}",
      "",
      "| task | unstable criteria | unstable weight | indices (pass count) |",
      "|---|---:|---:|---|",
  ]
  for task, row in sorted(summary["tasks"].items(), key=lambda kv: kv[1]["unstable_weight"], reverse=True):
    if not row["unstable"]:
      continue
    indices = ", ".join(f"{x['index']} ({x['pass_count']}/{len(summary['labels'])})" for x in row["unstable"])
    lines.append(f"| `{task}` | {row['unstable_criteria']} | {row['unstable_weight']:.3f} | {indices} |")
  lines.append("")
  return "\n".join(lines)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("results", nargs="+", type=Path)
  parser.add_argument("--out", type=Path)
  parser.add_argument("--markdown", type=Path)
  args = parser.parse_args(argv)
  summary = stability(args.results)
  text = json.dumps(summary, indent=2, sort_keys=True) + "\n"
  if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
  if args.markdown:
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.write_text(markdown(summary))
  sys.stdout.write(text)
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
