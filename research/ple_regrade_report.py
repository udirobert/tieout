#!/usr/bin/env python3
"""Summarize an offline PLE artifact-regrade against its claimed scores."""

import argparse
import collections
import json
import math
import sys
from pathlib import Path

from ple_scorecard import catalog_maps, domain_key, summarize_task_entries

EPSILON = 5e-7


def finite(value):
  return isinstance(value, (int, float)) and math.isfinite(value)


def number(value, default=0.0):
  return float(value) if finite(value) else default


def load_json(path):
  return json.loads(Path(path).read_text())


def summarize(results, catalog):
  rows = list(results.get("tasks") or [])
  by_id, _dev_counts = catalog_maps(catalog)
  entries = []
  comparisons = []
  grading = collections.defaultdict(lambda: {
      "tasks": 0,
      "exact": 0,
      "changed": 0,
      "artifact_ungraded": 0,
      "pending": 0,
      "abs_delta_total": 0.0,
      "delta_total": 0.0,
  })

  for row in rows:
    task_id = row.get("id") or row.get("task_id")
    cat = by_id.get(task_id) or {}
    kind = cat.get("grading") or "unknown"
    claimed = row.get("claimed")
    reward = row.get("reward")
    score = number(row.get("score"), number(reward))
    pending = not row.get("measured")
    artifact_ungraded = bool(
        row.get("measured") and (row.get("kind") == "artifact" or not finite(reward))
    )
    delta = None if pending or not finite(claimed) else score - float(claimed)
    exact = delta is not None and abs(delta) <= EPSILON and not artifact_ungraded

    stat = grading[kind]
    stat["tasks"] += 1
    if pending:
      stat["pending"] += 1
    elif artifact_ungraded:
      stat["artifact_ungraded"] += 1
    elif exact:
      stat["exact"] += 1
    else:
      stat["changed"] += 1
    if delta is not None:
      stat["delta_total"] += delta
      stat["abs_delta_total"] += abs(delta)

    comparisons.append({
        "id": task_id,
        "domain": domain_key(cat.get("domain")),
        "grading": kind,
        "claimed": float(claimed) if finite(claimed) else None,
        "regrade": score,
        "reward": float(reward) if finite(reward) else None,
        "delta": delta,
        "exact": exact,
        "artifact_status": row.get("artifact"),
        "kind": row.get("kind"),
        "pending": pending,
        "seconds": row.get("seconds"),
    })
    entries.append({
        "id": task_id,
        "reward": reward if finite(reward) else None,
        "score": score,
        "status": row.get("status"),
        "seconds": row.get("seconds"),
    })

  hidden = summarize_task_entries(entries, catalog)
  scores = [number(row.get("score"), number(row.get("reward"))) for row in rows]
  claimed_scores = [float(row["claimed"]) for row in rows if finite(row.get("claimed"))]
  changed = sorted(
      (x for x in comparisons if x["delta"] is not None and abs(x["delta"]) > EPSILON),
      key=lambda x: abs(x["delta"] or 0),
      reverse=True,
  )
  return {
      "complete": bool(results.get("complete")),
      "run_score": results.get("score"),
      "task_count": len(rows),
      "measured_rows": sum(1 for row in rows if row.get("measured")),
      "raw_mean_zero_ungraded": sum(scores) / len(scores) if scores else None,
      "claimed_mean_zero_missing": (
          sum(claimed_scores) / len(rows) if rows and claimed_scores else None
      ),
      "hidden_weighted_full_dev_lower_bound": hidden[
          "hidden_weighted_full_dev_lower_bound"
      ],
      "domains": hidden["domains"],
      "unknown_tasks": hidden["unknown_tasks"],
      "grading": dict(sorted(grading.items())),
      "comparisons": comparisons,
      "largest_deltas": changed,
  }


def fmt(value, digits=6):
  if value is None:
    return "—"
  return f"{value:.{digits}f}"


def markdown(summary):
  lines = [
      "# PLE artifact regrade report",
      "",
      f"- complete: `{summary['complete']}`",
      f"- rows: **{summary['measured_rows']}/{summary['task_count']}**",
      f"- raw mean, empty/ungraded as zero: **{fmt(summary['raw_mean_zero_ungraded'])}**",
      f"- claimed mean over the same rows: **{fmt(summary['claimed_mean_zero_missing'])}**",
      f"- hidden-weighted full-dev lower bound: **{fmt(summary['hidden_weighted_full_dev_lower_bound'])}**",
      "",
      "| grading | tasks | exact | changed | artifact-ungraded | pending | net delta | mean abs delta |",
      "|---|---:|---:|---:|---:|---:|---:|---:|",
  ]
  for kind, stat in summary["grading"].items():
    n = max(1, stat["tasks"])
    lines.append(
        f"| {kind} | {stat['tasks']} | {stat['exact']} | {stat['changed']} | "
        f"{stat['artifact_ungraded']} | {stat['pending']} | {stat['delta_total']:+.6f} | "
        f"{stat['abs_delta_total'] / n:.6f} |"
    )
  lines += [
      "",
      "| task | grading | claimed | regrade | delta |",
      "|---|---|---:|---:|---:|",
  ]
  for row in summary["comparisons"]:
    lines.append(
        f"| `{row['id']}` | {row['grading']} | {fmt(row['claimed'])} | "
        f"{fmt(row['regrade'])} | {fmt(row['delta'])} |"
    )
  lines.append("")
  return "\n".join(lines)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("results", type=Path)
  parser.add_argument("--catalog", type=Path, default=Path("research/data/ple-dev-catalog.json"))
  parser.add_argument("--out", type=Path)
  parser.add_argument("--markdown", type=Path)
  args = parser.parse_args(argv)

  summary = summarize(load_json(args.results), load_json(args.catalog))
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
