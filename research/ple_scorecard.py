#!/usr/bin/env python3
"""Compute hidden-weighted PLE dev scorecards from the canonical run ledger.

The raw 29-task dev mean is not the prize objective: the hidden test set is
weighted toward mechanical and electrical engineering. This report therefore
keeps four quantities separate:

* ``hidden_weighted_full_dev_lower_bound`` — domain means over the full dev
  catalog with missing/unmeasured tasks counting zero, then hidden weights.
  This is the conservative submission-artifact analogue.
* ``hidden_weighted_coverage_renormalized`` — the same domain-mean weighting,
  renormalized over domains that have at least one measured task. This is a
  directional iteration metric on partial slices, not a dev score.
* ``measured_mean`` — unweighted mean over measured tasks only.
* coverage — how much of the hidden-weighted task mass the measured tasks
  represent, so partial results cannot masquerade as full-dev evidence.

Stdlib only.
"""

import argparse
import collections
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HIDDEN_TASK_COUNTS = {
    "structural": 6,
    "civil": 9,
    "electrical": 18,
    "mechanical": 23,
}
HIDDEN_TOTAL = sum(HIDDEN_TASK_COUNTS.values())
HIDDEN_WEIGHTS = {
    domain: count / HIDDEN_TOTAL
    for domain, count in HIDDEN_TASK_COUNTS.items()
}
DOMAIN_ORDER = ("mechanical", "electrical", "civil", "structural")

DEFAULT_CANARY = (
    Path(__file__).resolve().parent / "data" / "ple-canary-hiddenmix8.json"
)


def read_json(path, default=None):
  try:
    return json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return default


def domain_key(value):
  text = (value or "").strip().lower()
  for domain in DOMAIN_ORDER:
    if domain in text:
      return domain
  return text or "unknown"


def finite_number(value):
  return isinstance(value, (int, float)) and value == value and value not in (
      float("inf"), float("-inf"))


def score_value(task):
  for key in ("reward", "score"):
    value = task.get(key)
    if finite_number(value):
      return float(value)
  return 0.0


def is_measured(task):
  # eval/results.json uses reward=null for tasks that never produced a
  # measurement; score is still present and zero in that case. Harness errors
  # after model output can be measured and retain a numeric reward.
  return finite_number(task.get("reward")) or task.get("status") == "ok"


def cost_value(task):
  cost = task.get("estimated_cost_usd") or {}
  value = cost.get("total_if_no_cache_discount")
  return float(value) if finite_number(value) else 0.0


def cache_rate_cost_value(task):
  cost = task.get("estimated_cost_usd") or {}
  value = cost.get("total_if_cached_input_at_cache_rate")
  if finite_number(value):
    return float(value)
  # Older ledger rows predate provider cache-rate extraction; use the same
  # conservative uncached number rather than pretending caching is free.
  return cost_value(task)


def seconds_value(task):
  value = task.get("seconds")
  return float(value) if finite_number(value) else 0.0


def parse_date(value):
  if not value:
    return datetime.min.replace(tzinfo=timezone.utc)
  try:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
  except ValueError:
    return datetime.min.replace(tzinfo=timezone.utc)


def catalog_maps(catalog):
  tasks = catalog.get("tasks") or []
  by_id = {task["id"]: task for task in tasks if task.get("id")}
  dev_counts = collections.Counter(
      domain_key(task.get("domain")) for task in tasks
  )
  return by_id, dict(dev_counts)


def load_canary(path):
  data = read_json(path, {}) or {}
  ids = [item.get("id") for item in data.get("tasks") or [] if item.get("id")]
  return data, ids


def empty_domain_stats(dev_counts):
  return {
      domain: {
          "dev_task_count": int(dev_counts.get(domain, 0)),
          "measured_task_count": 0,
          "scores": [],
          "mean_measured": None,
          "mean_full_dev_zero_missing": 0.0,
          "hidden_weight": HIDDEN_WEIGHTS[domain],
      }
      for domain in DOMAIN_ORDER
  }


def summarize_task_entries(entries, catalog, canary_ids=None):
  """Summarizes canonical task entries.

  ``entries`` should contain at most one canonical observation per task for
  domain-mean interpretation. Run-level summaries satisfy this naturally;
  group-level summaries are deduplicated before calling this function.
  """
  by_id, dev_counts = catalog_maps(catalog)
  canary_ids = list(canary_ids or [])
  domains = empty_domain_stats(dev_counts)
  measured = []
  unmeasured = []
  unknown_tasks = []

  for entry in entries:
    task_id = entry.get("task_id") or entry.get("id")
    cat = by_id.get(task_id)
    if not cat:
      unknown_tasks.append(task_id)
      continue
    dom = domain_key(cat.get("domain"))
    if is_measured(entry):
      score = score_value(entry)
      measured.append((task_id, dom, score, entry))
      domains[dom]["scores"].append(score)
    else:
      unmeasured.append((task_id, dom, entry))

  for dom in DOMAIN_ORDER:
    scores = domains[dom]["scores"]
    domains[dom]["measured_task_count"] = len(scores)
    if scores:
      domains[dom]["mean_measured"] = sum(scores) / len(scores)
    dev_n = domains[dom]["dev_task_count"]
    # Missing and unmeasured tasks count zero in this conservative analogue.
    domains[dom]["mean_full_dev_zero_missing"] = (
        sum(scores) / dev_n if dev_n else 0.0
    )

  full_lower = sum(
      HIDDEN_WEIGHTS[dom] * domains[dom]["mean_full_dev_zero_missing"]
      for dom in DOMAIN_ORDER
  )
  measured_domains = [
      dom for dom in DOMAIN_ORDER if domains[dom]["measured_task_count"]
  ]
  measured_domain_weight = sum(HIDDEN_WEIGHTS[dom] for dom in measured_domains)
  weighted_measured_contribution = sum(
      HIDDEN_WEIGHTS[dom] * (domains[dom]["mean_measured"] or 0.0)
      for dom in measured_domains
  )
  coverage_renorm = (
      weighted_measured_contribution / measured_domain_weight
      if measured_domain_weight
      else None
  )

  # Task-level hidden-weight coverage: each dev task in a domain represents
  # hidden_weight(domain)/dev_task_count(domain) of the hidden-weighted proxy.
  coverage_weight = 0.0
  for task_id, dom, _score, _entry in measured:
    dev_n = domains[dom]["dev_task_count"]
    if dev_n:
      coverage_weight += HIDDEN_WEIGHTS[dom] / dev_n

  measured_scores = [score for _id, _dom, score, _entry in measured]
  total_cost = sum(cost_value(entry) for entry in entries)
  total_cache_rate_cost = sum(cache_rate_cost_value(entry) for entry in entries)
  total_seconds = sum(seconds_value(entry) for entry in entries)

  canary_attempt_entries = [
      entry for entry in entries
      if (entry.get("task_id") or entry.get("id")) in canary_ids
  ]
  canary_entries = [
      entry for task_id, _dom, _score, entry in measured if task_id in canary_ids
  ]
  canary_scores = [score_value(entry) for entry in canary_entries]

  return {
      "measured_tasks": len(measured),
      "unmeasured_tasks": len(unmeasured),
      "catalog_tasks": len(by_id),
      "measured_mean": (
          sum(measured_scores) / len(measured_scores) if measured_scores else None
      ),
      "hidden_weighted_full_dev_lower_bound": full_lower,
      "hidden_weighted_coverage_renormalized": coverage_renorm,
      "hidden_weighted_measured_contribution": weighted_measured_contribution,
      "hidden_weighted_task_coverage": coverage_weight,
      "hidden_weighted_domain_coverage": measured_domain_weight,
      "domains": domains,
      "cost_total_usd": total_cost,
      "cost_total_cache_rate_usd": total_cache_rate_cost,
      "cost_per_measured_task_usd": (
          total_cost / len(measured) if measured else None
      ),
      "cost_per_measured_task_cache_rate_usd": (
          total_cache_rate_cost / len(measured) if measured else None
      ),
      "seconds_total": total_seconds,
      "minutes_per_measured_task": (
          total_seconds / len(measured) / 60 if measured else None
      ),
      "canary": {
          "measured_tasks": len(canary_entries),
          "total_tasks": len(canary_ids),
          "mean": (
              sum(canary_scores) / len(canary_scores) if canary_scores else None
          ),
          "cost_total_usd": sum(cost_value(entry) for entry in canary_attempt_entries),
          "cost_total_cache_rate_usd": sum(
              cache_rate_cost_value(entry) for entry in canary_attempt_entries
          ),
      },
      "unknown_tasks": sorted(x for x in unknown_tasks if x),
      "measured_task_ids": sorted(task_id for task_id, _dom, _s, _e in measured),
      "unmeasured_task_ids": sorted(task_id for task_id, _dom, _e in unmeasured),
  }


def run_group_key(record):
  return (
      record.get("submission") or "unknown-submission",
      record.get("model") or "unknown-model",
      record.get("judge_model") or "unknown-judge",
  )


def group_records(records):
  groups = collections.defaultdict(list)
  for record in records:
    groups[run_group_key(record)].append(record)
  return groups


def canonical_latest_tasks(group_runs):
  """Latest measured observation per task across a group of runs.

  This is an evidence view, not a promotion rule: replicates still need their
  own distribution analysis. Unmeasured newer attempts do not erase the most
  recent measured evidence, but they are counted separately in run summaries.
  """
  chosen = {}
  for record in sorted(group_runs, key=lambda r: parse_date(r.get("date"))):
    date = parse_date(record.get("date"))
    for task in record.get("tasks") or []:
      task_id = task.get("task_id") or task.get("id")
      if not task_id or not is_measured(task):
        continue
      old = chosen.get(task_id)
      if old is None or date >= old[0]:
        enriched = dict(task)
        enriched["run_dir"] = record.get("run_dir")
        enriched["run_date"] = record.get("date")
        enriched["model"] = record.get("model")
        enriched["submission"] = record.get("submission")
        enriched["judge_model"] = record.get("judge_model")
        chosen[task_id] = (date, enriched)
  return [item[1] for _task_id, item in sorted(chosen.items())]


def build_scorecard(ledger, catalog, canary):
  canary_ids = [item.get("id") for item in canary.get("tasks") or [] if item.get("id")]
  records = ledger if isinstance(ledger, list) else []

  run_summaries = []
  for record in records:
    summary = summarize_task_entries(record.get("tasks") or [], catalog, canary_ids)
    summary.update({
        "run_dir": record.get("run_dir"),
        "submission": record.get("submission"),
        "model": record.get("model"),
        "judge_model": record.get("judge_model"),
        "date": record.get("date"),
        "run_score_reported": record.get("score"),
        "complete": record.get("complete"),
    })
    run_summaries.append(summary)

  group_summaries = []
  for key, group_runs in sorted(group_records(records).items()):
    canonical = canonical_latest_tasks(group_runs)
    summary = summarize_task_entries(canonical, catalog, canary_ids)
    submission, model, judge = key
    attempt_entries = [
        task
        for record in group_runs
        for task in record.get("tasks") or []
    ]
    attempt_cost = sum(cost_value(task) for task in attempt_entries)
    attempt_cache_cost = sum(
        cache_rate_cost_value(task) for task in attempt_entries
    )
    summary.update({
        "attempt_cost_total_usd": attempt_cost,
        "attempt_cost_total_cache_rate_usd": attempt_cache_cost,
        "attempt_cost_per_measured_task_usd": (
            attempt_cost / summary["measured_tasks"]
            if summary["measured_tasks"]
            else None
        ),
        "submission": submission,
        "model": model,
        "judge_model": judge,
        "run_count": len(group_runs),
        "run_dirs": [record.get("run_dir") for record in group_runs],
        "evidence": {
            "aggregation": "latest measured observation per task",
            "note": "use matched replicates before promotion; this is coverage evidence, not a noise-controlled comparison",
        },
    })
    group_summaries.append(summary)

  return {
      "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
      "hidden_task_counts": HIDDEN_TASK_COUNTS,
      "hidden_weights": HIDDEN_WEIGHTS,
      "canary": canary,
      "groups": group_summaries,
      "runs": run_summaries,
  }


def fmt(value, digits=4, missing="—"):
  if value is None:
    return missing
  if isinstance(value, float):
    return f"{value:.{digits}f}"
  return str(value)


def money(value):
  return "—" if value is None else f"${value:.2f}"


def markdown_report(scorecard):
  lines = [
      "# PLE hidden-weighted scorecard",
      "",
      f"Generated: `{scorecard['generated_at']}`",
      "",
      "Hidden weights: mechanical 23/56, electrical 18/56, civil 9/56, structural 6/56.",
      "`full-dev lower` counts missing/unmeasured dev tasks as zero; `renorm` renormalizes over domains with measurements and is directional only.",
      "",
      "## Configuration groups (latest measured evidence per task)",
      "",
      "| submission | model | judge | runs | measured | mean meas. | full-dev lower | renorm | coverage | cost/meas. |",
      "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
  ]
  for group in scorecard["groups"]:
    lines.append(
        "| {submission} | {model} | {judge} | {runs} | {meas} | {mean} | {lower} | {renorm} | {cover} | {cost} |".format(
            submission=group["submission"],
            model=group["model"],
            judge=group["judge_model"],
            runs=group["run_count"],
            meas=group["measured_tasks"],
            mean=fmt(group["measured_mean"]),
            lower=fmt(group["hidden_weighted_full_dev_lower_bound"]),
            renorm=fmt(group["hidden_weighted_coverage_renormalized"]),
            cover=fmt(group["hidden_weighted_task_coverage"], digits=3),
            cost=money(group["attempt_cost_per_measured_task_usd"]),
        )
    )

  lines += [
      "",
      "## Runs",
      "",
      "| run | model | date | measured | mean meas. | full-dev lower | renorm | canary mean | cost |",
      "|---|---|---|---:|---:|---:|---:|---:|---:|",
  ]
  for run in scorecard["runs"]:
    canary = run.get("canary") or {}
    lines.append(
        "| {run} | {model} | {date} | {meas} | {mean} | {lower} | {renorm} | {cmean} | {cost} |".format(
            run=(run.get("run_dir") or "").split("/")[-1],
            model=run.get("model"),
            date=run.get("date"),
            meas=run["measured_tasks"],
            mean=fmt(run["measured_mean"]),
            lower=fmt(run["hidden_weighted_full_dev_lower_bound"]),
            renorm=fmt(run["hidden_weighted_coverage_renormalized"]),
            cmean=fmt(canary.get("mean")),
            cost=money(run.get("cost_total_usd")),
        )
    )

  lines += [
      "",
      "## Domain detail by configuration group",
      "",
  ]
  for group in scorecard["groups"]:
    lines += [
        f"### {group['submission']} / {group['model']}",
        "",
        "| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |",
        "|---|---:|---:|---:|---:|",
    ]
    for dom in DOMAIN_ORDER:
      stat = group["domains"][dom]
      lines.append(
          "| {dom} | {meas}/{dev} | {mean} | {full} | {weight} |".format(
              dom=dom,
              meas=stat["measured_task_count"],
              dev=stat["dev_task_count"],
              mean=fmt(stat["mean_measured"]),
              full=fmt(stat["mean_full_dev_zero_missing"]),
              weight=fmt(stat["hidden_weight"], digits=3),
          )
      )
    lines.append("")

  lines += [
      "## Interpretation guardrails",
      "",
      "- Partial-slice `renorm` is not a full dev score and must be read with coverage.",
      "- Latest-measured aggregation is not noise-controlled; do not promote harness changes from it without matched replicates.",
      "- Costs are conservative uncached estimates where provider billing is uncertain; run/group cost includes unmeasured and cancelled attempts.",
      "- Missing/unmeasured tasks count zero in `full-dev lower`, matching the artifact-submission risk.",
      "",
  ]
  return "\n".join(lines)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--ledger", type=Path, default=Path("research/data/ple-ledger.json"))
  parser.add_argument("--catalog", type=Path, default=Path("research/data/ple-dev-catalog.json"))
  parser.add_argument("--canary", type=Path, default=DEFAULT_CANARY)
  parser.add_argument("--out", type=Path, help="write machine-readable scorecard JSON")
  parser.add_argument("--markdown", type=Path, help="write Markdown report")
  args = parser.parse_args(argv)

  ledger = read_json(args.ledger, [])
  catalog = read_json(args.catalog, {})
  canary = read_json(args.canary, {})
  scorecard = build_scorecard(ledger or [], catalog or {}, canary or {})

  text = json.dumps(scorecard, indent=2, sort_keys=True, allow_nan=False) + "\n"
  if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
  if args.markdown:
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.write_text(markdown_report(scorecard))
  sys.stdout.write(text)
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
