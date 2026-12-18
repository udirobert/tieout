#!/usr/bin/env python3
"""Compare repeated offline PLE artifact-regrade result files."""

import argparse
import json
import sys
from pathlib import Path

from ple_scorecard import catalog_maps, domain_key, summarize_task_entries


def load(path):
  return json.loads(Path(path).read_text())


def score(row):
  for key in ("reward", "score"):
    value = row.get(key)
    if isinstance(value, (int, float)):
      return float(value)
  return 0.0


def compare(resultsets, catalog):
  by_id, _counts = catalog_maps(catalog)
  first = resultsets[0][1]
  labels = [label for label, _data in resultsets]
  rows = []
  for base in first.get("tasks") or []:
    task_id = base.get("id") or base.get("task_id")
    samples = []
    for _label, data in resultsets:
      row = next(
          (x for x in data.get("tasks") or [] if (x.get("id") or x.get("task_id")) == task_id),
          {},
      )
      samples.append(score(row) if row.get("measured") else None)
    numeric = [x for x in samples if x is not None]
    cat = by_id.get(task_id) or {}
    claimed = base.get("claimed")
    mean = sum(numeric) / len(numeric) if numeric else 0.0
    rows.append({
        "id": task_id,
        "domain": domain_key(cat.get("domain")),
        "grading": cat.get("grading") or "unknown",
        "claimed": float(claimed) if isinstance(claimed, (int, float)) else None,
        "samples": samples,
        "sample_mean": mean,
        "sample_min": min(numeric) if numeric else None,
        "sample_max": max(numeric) if numeric else None,
        "sample_range": (max(numeric) - min(numeric)) if numeric else None,
        "stable": bool(numeric) and max(numeric) - min(numeric) <= 5e-7,
    })

  entries = [{
      "id": row["id"],
      "reward": row["sample_mean"],
      "score": row["sample_mean"],
      "status": "ok",
  } for row in rows]
  hidden = summarize_task_entries(entries, catalog)
  sample_means = []
  for index in range(len(resultsets)):
    vals = [row["samples"][index] or 0.0 for row in rows]
    sample_means.append(sum(vals) / len(vals) if vals else None)
  mean_of_sample_means = sum(row["sample_mean"] for row in rows) / len(rows) if rows else None
  variable = sorted(rows, key=lambda row: row["sample_range"] or 0, reverse=True)
  catalog_count = len((catalog or {}).get("tasks") or [])
  return {
      "labels": labels,
      "task_count": len(rows),
      "catalog_task_count": catalog_count,
      "subset_warning": (
          f"variance subset covers {len(rows)} of {catalog_count} catalog tasks"
          if catalog_count and len(rows) != catalog_count else None
      ),
      "sample_raw_means_zero_missing": sample_means,
      "mean_of_sample_means_zero_missing": mean_of_sample_means,
      "hidden_weighted_full_dev_lower_bound_on_sample_means": hidden[
          "hidden_weighted_full_dev_lower_bound"
      ],
      "stable_tasks": sum(row["stable"] for row in rows),
      "variable_tasks": sum(not row["stable"] for row in rows),
      "tasks": rows,
      "largest_ranges": [row for row in variable if not row["stable"]],
  }


def fmt(value, digits=6):
  return "—" if value is None else f"{value:.{digits}f}"


def markdown(summary):
  lines = [
      "# PLE artifact-regrade variance report",
      "",
      f"- replicates: {', '.join(summary['labels'])}",
      f"- raw replicate means: {', '.join(fmt(x) for x in summary['sample_raw_means_zero_missing'])}",
      f"- mean of per-task sample means: **{fmt(summary['mean_of_sample_means_zero_missing'])}**",
      f"- hidden-weighted lower bound on sample means: **{fmt(summary['hidden_weighted_full_dev_lower_bound_on_sample_means'])}**",
      (f"- subset warning: {summary['subset_warning']}" if summary.get('subset_warning') else None),
      f"- stable tasks: **{summary['stable_tasks']}**; variable tasks: **{summary['variable_tasks']}**",
      "",
      "| task | grading | claimed | samples | mean | range |",
      "|---|---|---:|---|---:|---:|",
  ]
  lines = [line for line in lines if line is not None]
  for row in summary["tasks"]:
    samples = ", ".join(fmt(x) for x in row["samples"])
    lines.append(
        f"| `{row['id']}` | {row['grading']} | {fmt(row['claimed'])} | {samples} | "
        f"{fmt(row['sample_mean'])} | {fmt(row['sample_range'])} |"
    )
  lines.append("")
  return "\n".join(lines)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("results", nargs="+", type=Path)
  parser.add_argument("--catalog", type=Path, default=Path("research/data/ple-dev-catalog.json"))
  parser.add_argument("--out", type=Path)
  parser.add_argument("--markdown", type=Path)
  args = parser.parse_args(argv)
  resultsets = [(path.stem, load(path)) for path in args.results]
  summary = compare(resultsets, load(args.catalog))
  text = json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n"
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
