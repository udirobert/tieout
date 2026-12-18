#!/usr/bin/env python3
"""Compare criterion-level rubric decisions between two PLE regrade results."""

import argparse
import json
import sys
from pathlib import Path


def load(path):
  return json.loads(Path(path).read_text())


def task_rows(data):
  return {
      row.get("id") or row.get("task_id"): row
      for row in data.get("tasks") or []
      if row.get("id") or row.get("task_id")
  }


def grade_path(results_path, row):
  trial = row.get("trial")
  if not trial:
    return None
  path = Path(results_path).parent / trial / "verifier" / "grade.json"
  return path if path.exists() else None


def grade_map(path):
  if path is None:
    return {}
  data = load(path)
  return {int(row["index"]): row for row in data.get("grades") or [] if "index" in row}


def compare_results(paths):
  loaded = [((path.parent.name if path.name == "results.json" else path.stem), path, load(path)) for path in paths]
  if len(loaded) != 2:
    raise ValueError("exactly two regrade result files are required")
  (label_a, path_a, data_a), (label_b, path_b, data_b) = loaded
  rows_a, rows_b = task_rows(data_a), task_rows(data_b)
  common = sorted(set(rows_a) & set(rows_b))
  tasks = []
  totals = {"criteria": 0, "both_pass": 0, "both_fail": 0, "flips": 0,
            "flip_weight": 0.0, "stable_weight": 0.0}
  for task_id in common:
    row_a, row_b = rows_a[task_id], rows_b[task_id]
    if not (row_a.get("measured") and row_b.get("measured")):
      continue
    grades_a = grade_map(grade_path(path_a, row_a))
    grades_b = grade_map(grade_path(path_b, row_b))
    indexes = sorted(set(grades_a) & set(grades_b))
    if not indexes:
      continue
    flips = []
    both_pass = both_fail = stable_weight = flip_weight = 0
    for index in indexes:
      a, b = grades_a[index], grades_b[index]
      weight = float(a.get("weight") or b.get("weight") or 0.0)
      pa, pb = bool(a.get("passed")), bool(b.get("passed"))
      if pa and pb:
        both_pass += 1
        stable_weight += weight
      elif not pa and not pb:
        both_fail += 1
        stable_weight += weight
      else:
        flip_weight += weight
        flips.append({
            "index": index,
            "weight": weight,
            "a_passed": pa,
            "b_passed": pb,
            "a_score": a.get("score"),
            "b_score": b.get("score"),
            "a_evidence": a.get("evidence", ""),
            "b_evidence": b.get("evidence", ""),
            "a_reason": a.get("reason", ""),
            "b_reason": b.get("reason", ""),
        })
    tasks.append({
        "id": task_id,
        "a_score": row_a.get("reward", row_a.get("score")),
        "b_score": row_b.get("reward", row_b.get("score")),
        "criteria": len(indexes),
        "both_pass": both_pass,
        "both_fail": both_fail,
        "flips": len(flips),
        "flip_weight": flip_weight,
        "stable_weight": stable_weight,
        "flip_rows": flips,
    })
    totals["criteria"] += len(indexes)
    totals["both_pass"] += both_pass
    totals["both_fail"] += both_fail
    totals["flips"] += len(flips)
    totals["flip_weight"] += flip_weight
    totals["stable_weight"] += stable_weight
  return {
      "labels": [label_a, label_b],
      "tasks": sorted(tasks, key=lambda row: (row["flip_weight"], row["flips"]), reverse=True),
      "totals": totals,
  }


def markdown(summary):
  lines = [
      "# PLE criterion-level regrade variance",
      "",
      f"- replicates: {summary['labels'][0]} versus {summary['labels'][1]}",
      f"- compared criteria: **{summary['totals']['criteria']}**",
      f"- pass flips: **{summary['totals']['flips']}**",
      f"- flipped weight: **{summary['totals']['flip_weight']:.3f}**; stable weight: **{summary['totals']['stable_weight']:.3f}**",
      "",
      "| task | score A | score B | criteria | flips | flipped weight | flipped indices |",
      "|---|---:|---:|---:|---:|---:|---|",
  ]
  for row in summary["tasks"]:
    indices = ", ".join(str(x["index"]) for x in row["flip_rows"])
    lines.append(
        f"| `{row['id']}` | {row['a_score']:.6f} | {row['b_score']:.6f} | "
        f"{row['criteria']} | {row['flips']} | {row['flip_weight']:.3f} | {indices} |"
    )
  lines.append("")
  return "\n".join(lines)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("results", nargs=2, type=Path)
  parser.add_argument("--out", type=Path)
  parser.add_argument("--markdown", type=Path)
  args = parser.parse_args(argv)
  summary = compare_results(args.results)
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
