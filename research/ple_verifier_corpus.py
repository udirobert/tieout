#!/usr/bin/env python3
"""Build an offline verifier/evidence corpus from captured PLE run directories.

This tool does not call models or replay containers. It scans already-paid
Harbor/trial evidence and aligns four records that are otherwise easy to
confuse:

* planner output and any machine-readable criteria blocks;
* evidence-ledger observability (`evidence.json` / `calc_report.json` mentions);
* verifier verdict events and their protocol/semantic state;
* deterministic checker or rubric-judge outcomes.

The result is a JSON corpus, a flat JSONL event stream, and a compact markdown
report. Stdlib only.
"""

import argparse
import collections
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_RUNS = ROOT / "ple-runs"
DEFAULT_OUT = ROOT / "out" / "ple-verifier-corpus.json"
DEFAULT_JSONL = ROOT / "out" / "ple-verifier-events.jsonl"
DEFAULT_MARKDOWN = ROOT / "out" / "ple-verifier-corpus.md"

CONTROL_PREFIXES = (
    "harness:",
    "exec ",
    "write_file ",
    "read_file ",
    "edit_file ",
    "view_image ",
    "cancel",
    "done after cancel",
    "serve ",
    "{\"type\"",
)
CRITERIA_ROW_RE = re.compile(
    r"^\s*C(\d{1,4})\s*\|\s*(pass|fail|unknown)\b", re.IGNORECASE | re.MULTILINE
)
PASS_WORD_RE = re.compile(r"\bPASS\b", re.IGNORECASE)
FAIL_WORD_RE = re.compile(r"\bFAIL(?:ED|URE)?\b", re.IGNORECASE)
GAP_WORD_RE = re.compile(
    r"\b(?:gap|gaps|missing|non[- ]conformance|fatal|must be fixed|placeholder)\b",
    re.IGNORECASE,
)
NEGATED_GAP_RE = re.compile(
    r"\b(?:no|zero|without)\s+(?:gaps?|missing\s+\w+|(?:blank/)?placeholders?(?:\s+cells)?)\b",
    re.IGNORECASE,
)


def read_json(path, default=None):
  try:
    return json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return default


def read_text(path):
  try:
    return Path(path).read_text(errors="replace")
  except OSError:
    return ""


def utcnow():
  return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def portable_path(path):
  """Return a repository-relative path when possible for portable artifacts."""
  try:
    return str(Path(path).resolve().relative_to(ROOT.parent.resolve()))
  except (OSError, ValueError):
    return str(path)


def finite(value):
  return isinstance(value, (int, float)) and math.isfinite(value)


def numbered(value):
  return float(value) if finite(value) else None


def event_blocks(log_text, prefix):
  """Extract possibly multi-line `harness: <prefix>` log events.

  The pre-v2.8 harness writes only the first 1000 characters of role output
  through `session.log`; continuity is still useful, but callers must treat
  `log_truncated` as a first-class measurement limitation.
  """
  blocks = []
  current = None
  for line in log_text.splitlines():
    if line.startswith(prefix):
      if current is not None:
        blocks.append("\n".join(current))
      content = line[len(prefix):]
      content = content.removeprefix(" ")
      current = [content]
    elif current is not None and line.startswith(CONTROL_PREFIXES):
      blocks.append("\n".join(current))
      current = None
    elif current is not None:
      current.append(line)
  if current is not None:
    blocks.append("\n".join(current))
  return blocks


def trace_events(log_text):
  """Parse v2.8+ structured `ple_trace` role events from a harness log."""
  events = []
  for line in (log_text or "").splitlines():
    if line.startswith("harness: ple_trace "):
      encoded = line[len("harness: ple_trace "):]
    elif line.startswith("ple_trace "):
      encoded = line[len("ple_trace "):]
    else:
      continue
    try:
      payload = json.loads(encoded)
    except ValueError:
      continue
    if isinstance(payload, dict) and payload.get("ple_trace"):
      events.append(payload)
  return events


def latest_trace_text(events, name):
  matches = [event for event in events if event.get("event") == name]
  if not matches:
    return "", False, 0
  latest = matches[-1]
  return (
      str(latest.get("text") or ""),
      bool(latest.get("truncated")),
      len(matches),
  )


def fenced_blocks(text, names):
  """Return lines inside the first matching fenced plan block."""
  if isinstance(names, str):
    names = (names,)
  for name in names:
    match = re.search(
        r"```" + re.escape(name) + r"\s*\n(.*?)```",
        text or "",
        re.IGNORECASE | re.DOTALL,
    )
    if match:
      return [
          re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", line).strip()
          for line in match.group(1).splitlines()
          if line.strip()
      ]
  return []


def is_verifier_pass(verdict):
  """Mirror the harness's legacy PASS gate for scan-time comparison."""
  clean = (verdict or "").strip("*_. \r\n\t")
  if not clean:
    return False
  if clean.upper().startswith("PASS"):
    return True
  lines = [ln.strip() for ln in (verdict or "").splitlines() if ln.strip()]
  if len(lines) >= 2 and lines[0].startswith("#"):
    nxt = lines[1].strip("*_. \t")
    if nxt.upper().startswith("PASS") and not re.search(
        r"(?m)^\s*1\.\s", verdict
    ):
      return True
  return False


def criterion_rows(verdict):
  rows = []
  for match in CRITERIA_ROW_RE.finditer(verdict or ""):
    rows.append({
        "criterion": int(match.group(1)),
        "status": match.group(2).lower(),
        "line": match.group(0).strip(),
    })
  return rows


def contract_state(verdict, expected_criteria):
  """Classify v2.5-style criterion-disposition coverage in one verdict."""
  rows = criterion_rows(verdict)
  state = {
      "row_count": len(rows),
      "rows": rows,
      "expected_criteria": expected_criteria,
      "state": "not_required",
      "gaps": [],
  }
  if expected_criteria <= 0:
    state["state"] = "legacy_no_numbered_contract"
    return state

  seen = {}
  duplicates = set()
  extra = set()
  failed = set()
  unknown = set()
  for row in rows:
    number = row["criterion"]
    if number in seen:
      duplicates.add(number)
    seen[number] = row["status"]
    if number < 1 or number > expected_criteria:
      extra.add(number)
    elif row["status"] == "fail":
      failed.add(number)
    elif row["status"] == "unknown":
      unknown.add(number)
  missing = [
      number for number in range(1, expected_criteria + 1) if number not in seen
  ]

  gaps = []
  if missing:
    gaps.append("missing:" + ",".join(f"C{n:03d}" for n in missing[:20]))
  if duplicates:
    gaps.append("duplicate:" + ",".join(f"C{n:03d}" for n in sorted(duplicates)))
  if extra:
    gaps.append("out_of_range:" + ",".join(f"C{n:03d}" for n in sorted(extra)))
  if failed:
    gaps.append("fail:" + ",".join(f"C{n:03d}" for n in sorted(failed)))
  if unknown:
    gaps.append("unknown:" + ",".join(f"C{n:03d}" for n in sorted(unknown)))
  state["gaps"] = gaps
  state["state"] = "complete" if not gaps else "incomplete"
  return state


def affirmative_gap_language(text):
  """Detect gap/missing language after removing explicit no-gap assurances."""
  scrubbed = NEGATED_GAP_RE.sub(" ", text or "")
  return bool(GAP_WORD_RE.search(scrubbed))


def verdict_event(
    text,
    index,
    expected_criteria,
    source="legacy_log",
    source_truncated=False,
    round_index=None,
    format_retry=False,
):
  stripped = (text or "").strip()
  protocol_pass = is_verifier_pass(stripped)
  semantic_pass = bool(PASS_WORD_RE.search(stripped))
  explicit_fail = bool(FAIL_WORD_RE.search(stripped))
  gap_like = affirmative_gap_language(stripped)
  contract = contract_state(stripped, expected_criteria)
  if not stripped:
    disposition = "empty"
  elif protocol_pass:
    disposition = "protocol_pass"
  elif semantic_pass:
    disposition = "semantic_pass_not_protocol"
  elif explicit_fail or gap_like:
    disposition = "reject_or_gap_list"
  else:
    disposition = "inconclusive_text"
  truncated = (
      len(stripped) >= 1000 if source == "legacy_log" else source_truncated
  )
  return {
      "index": index,
      "round": round_index,
      "format_retry": bool(format_retry),
      "source": source,
      "chars": len(stripped),
      "log_truncated": truncated,
      "source_truncated": source_truncated,
      "empty": not stripped,
      "protocol_pass": protocol_pass,
      "semantic_pass_claim": semantic_pass,
      "explicit_fail_claim": explicit_fail,
      "gap_like": gap_like,
      "disposition": disposition,
      "contract": contract,
      "text": stripped,
      "start_excerpt": stripped[:360],
      "end_excerpt": stripped[-360:],
  }


def evidence_observability(log_text):
  evidence_missing = bool(re.search(
      r"/tmp/ple_work/evidence\.json\s+MISSING"
      r"|evidence\.json: evidence ledger is missing or empty",
      log_text,
  ))
  calc_missing = bool(re.search(
      r"/tmp/ple_work/calc_report\.json\s+MISSING"
      r"|calc_report\.json: calculation report is missing or empty",
      log_text,
  ))
  evidence_sizes = [
      int(value) for value in re.findall(
          r"/tmp/ple_work/evidence\.json\s+(\d+)", log_text
      )
  ]
  calc_sizes = [
      int(value) for value in re.findall(
          r"/tmp/ple_work/calc_report\.json\s+(\d+)", log_text
      )
  ]
  return {
      "evidence_json_mentions": log_text.count("/tmp/ple_work/evidence.json"),
      "calc_report_mentions": log_text.count("/tmp/ple_work/calc_report.json"),
      "evidence_missing_observed": evidence_missing,
      "calc_missing_observed": calc_missing,
      "evidence_sizes_observed": evidence_sizes,
      "calc_sizes_observed": calc_sizes,
      "evidence_content_captured": False,
      "note": (
          "/tmp/ple_work ledgers are ephemeral in legacy captures; mention "
          "counts and sizes are observability evidence, not ledger content."
      ),
  }


def scenario_summary(metrics):
  scenarios = metrics.get("scenarios") or {}
  failed_counts = collections.Counter()
  unregistered_counts = collections.Counter()
  scenario_rows = []
  for name, row in sorted(scenarios.items()):
    failed = row.get("failed") or []
    unregistered = row.get("unregistered") or []
    failed_counts.update(failed)
    unregistered_counts.update(unregistered)
    scenario_rows.append({
        "scenario": name,
        "p": numbered(row.get("p")),
        "failed_count": len(failed),
        "unregistered_count": len(unregistered),
    })
  return {
      "scenario_count": len(scenarios),
      "scenarios": scenario_rows,
      "failed_family_counts": dict(sorted(failed_counts.items())),
      "unregistered_family_counts": dict(sorted(unregistered_counts.items())),
  }


def deterministic_outcome(trial_dir):
  verifier = Path(trial_dir) / "verifier"
  metrics_path = verifier / "metrics.json"
  grade_path = verifier / "grade.json"
  replay_source = read_text(verifier / "REPLAY_SOURCE.txt").strip()
  if metrics_path.exists():
    metrics = read_json(metrics_path, {}) or {}
    register = metrics.get("register") or {}
    outcome = {
        "kind": "checks_metrics",
        "path": str(metrics_path),
        "diagnostic_replay": bool(replay_source),
        "replay_source": replay_source or None,
        "status": metrics.get("status"),
        "parse_ok": metrics.get("parse_ok"),
        "score": numbered(metrics.get("combined_score")),
        "paper_score": numbered((read_json(verifier / "paper_score.json", {}) or {}).get("paper_score")),
        "installed_cost": numbered(metrics.get("installed_cost")),
        "bound": numbered(metrics.get("bound")),
        "objective_raw": numbered(metrics.get("objective_raw")),
        "objective_paid": numbered(metrics.get("objective_paid")),
        "feasible_all_scenarios": metrics.get("feasible_all_scenarios"),
        "mean_p": numbered(metrics.get("mean_p")),
        "hard_rate": numbered(metrics.get("hard_rate")),
        "register": {
            "rows_filed": register.get("rows_filed"),
            "wrong_rows": register.get("wrong_rows"),
            "neutral_rows": register.get("neutral_rows"),
            "recall_hard": numbered(register.get("recall_hard")),
            "recall_all": numbered(register.get("recall_all")),
            "precision": numbered(register.get("precision")),
            "voided": register.get("voided"),
        },
    }
    outcome.update(scenario_summary(metrics))
    outcome["passes_deterministic_gate"] = bool(
        outcome["parse_ok"]
        and outcome["feasible_all_scenarios"]
        and not outcome["register"].get("voided")
        and outcome["objective_paid"]
        and outcome["objective_paid"] > 0
    )
    return outcome

  if grade_path.exists():
    grade = read_json(grade_path, {}) or {}
    grades = grade.get("grades") or []
    passed = sum(1 for row in grades if row.get("passed"))
    weighted = numbered(grade.get("weighted_points"))
    possible = numbered(grade.get("possible_weighted_points"))
    return {
        "kind": "rubric_grade",
        "path": str(grade_path),
        "diagnostic_replay": False,
        "score": numbered(grade.get("score") or grade.get("reward")),
        "reward": numbered(grade.get("reward")),
        "weighted_points": weighted,
        "possible_weighted_points": possible,
        "weighted_fraction": (
            weighted / possible if weighted is not None and possible else None
        ),
        "criteria_count": len(grades),
        "criteria_passed": passed,
        "criteria_failed": len(grades) - passed,
        "judge_model": grade.get("judge_model"),
        "passes_deterministic_gate": None,
    }
  return {"kind": "none", "passes_deterministic_gate": None}


def plan_summary(plan_text, source="legacy_log", source_truncated=False):
  criteria = fenced_blocks(plan_text, ("criteria", "criterion"))
  deliverables = fenced_blocks(plan_text, ("deliverables", "deliverable"))
  objective = fenced_blocks(plan_text, "objective")
  stripped = (plan_text or "").strip()
  truncated = (
      len(stripped) >= 1000 if source == "legacy_log" else source_truncated
  )
  return {
      "source": source,
      "chars": len(stripped),
      "log_truncated": truncated,
      "source_truncated": source_truncated,
      "criteria": criteria,
      "criteria_count": len(criteria),
      "deliverables": deliverables,
      "objective_lines": objective,
      "text": stripped,
      "start_excerpt": stripped[:360],
  }


def extract_trial(trial_dir, run_name):
  trial_dir = Path(trial_dir)
  result = read_json(trial_dir / "result.json", {}) or {}
  config = read_json(trial_dir / "config.json", {}) or {}
  trajectory = read_json(trial_dir / "agent" / "trajectory.json", {}) or {}
  log_text = read_text(trial_dir / "agent" / "plan-verify.txt")
  final_message = read_text(trial_dir / "deliverables" / "final_message.md")

  traces = trace_events(log_text)
  plan_trace, plan_trace_truncated, plan_trace_count = latest_trace_text(
      traces, "planner_final"
  )
  if plan_trace:
    plan = plan_summary(
        plan_trace, source="ple_trace", source_truncated=plan_trace_truncated
    )
  else:
    plans = event_blocks(log_text, "harness: plan:")
    plan = plan_summary(plans[-1] if plans else "")

  verdict_traces = [
      event for event in traces if event.get("event") == "verifier_verdict"
  ]
  if verdict_traces:
    verdicts = [
        verdict_event(
            event.get("text") or "",
            index,
            plan["criteria_count"],
            source="ple_trace",
            source_truncated=bool(event.get("truncated")),
            round_index=event.get("round"),
            format_retry=bool(event.get("format_retry")),
        )
        for index, event in enumerate(verdict_traces, start=1)
    ]
  else:
    verdicts = [
        verdict_event(text, index, plan["criteria_count"])
        for index, text in enumerate(
            event_blocks(log_text, "harness: verifier:"), start=1
        )
    ]
  worker_trace, worker_trace_truncated, worker_trace_count = latest_trace_text(
      traces, "worker_final"
  )
  deterministic_gap_events = [
      {
          "round": event.get("round"),
          "text": str(event.get("text") or ""),
          "truncated": bool(event.get("truncated")),
      }
      for event in traces
      if event.get("event") == "deterministic_artifact_gaps"
  ]
  evidence_ledger_events = [
      {
          "round": event.get("round"),
          "path": event.get("path"),
          "sha256": event.get("sha256"),
          "ledger_bytes": event.get("ledger_bytes"),
          "excerpt_bytes": event.get("excerpt_bytes"),
          "truncated": bool(event.get("truncated")),
          "content_truncated": bool(event.get("content_truncated")),
          "text": str(event.get("text") or ""),
      }
      for event in traces
      if event.get("event") == "evidence_ledger"
  ]

  agent_info = result.get("agent_info") or {}
  model_info = agent_info.get("model_info") or {}
  config_agent = config.get("agent") or {}
  configured_model = str(config_agent.get("model_name") or "").removeprefix(
      "google-cloud/"
  ) or None
  configured_kwargs = config_agent.get("kwargs") or {}
  agent_result = result.get("agent_result") or {}
  verifier_result = result.get("verifier_result") or {}
  rewards = verifier_result.get("rewards") or {}
  exception = result.get("exception_info") or {}
  outcome = deterministic_outcome(trial_dir)
  if outcome.get("path"):
    outcome["path"] = portable_path(outcome["path"])
  worker_text = final_message or worker_trace
  trace_counts = collections.Counter(
      str(event.get("event") or "unknown") for event in traces
  )
  evidence = evidence_observability(log_text)
  evidence["trace_events"] = len(evidence_ledger_events)
  evidence["evidence_content_captured"] = any(
      event.get("path") == "/tmp/ple_work/evidence.json" and event.get("text")
      for event in evidence_ledger_events
  )
  evidence["calc_content_captured"] = any(
      event.get("path") == "/tmp/ple_work/calc_report.json" and event.get("text")
      for event in evidence_ledger_events
  )

  task_name = result.get("task_name") or trial_dir.name.split("__", 1)[0]
  task_id = str(task_name).removeprefix("ple/")
  record = {
      "run": run_name,
      "attempt": (
          trial_dir.parents[2].name if len(trial_dir.parents) >= 3 else None
      ),
      "trial": trial_dir.name,
      "trial_dir": portable_path(trial_dir),
      "task_id": task_id,
      "model": model_info.get("name") or configured_model,
      "harness_version": (
          agent_info.get("version")
          or configured_kwargs.get("image")
          or configured_kwargs.get("harness")
      ),
      "started_at": result.get("started_at"),
      "finished_at": result.get("finished_at"),
      "exception_type": exception.get("exception_type"),
      "cancelled": bool(exception) or "cancel" in str(trajectory.get("notes") or "").lower(),
      "trajectory_notes": trajectory.get("notes"),
      "trajectory_steps": len(trajectory.get("steps") or []),
      "reward": numbered(rewards.get("reward")),
      "tokens": {
          "input": agent_result.get("n_input_tokens"),
          "cache": agent_result.get("n_cache_tokens"),
          "output": agent_result.get("n_output_tokens"),
      },
      "plan": plan,
      "evidence": evidence,
      "control_events": {
          "artifact_format_gaps": log_text.count("harness: artifact format gaps"),
          "deliverables_missing": log_text.count("harness: deliverables missing"),
          "empty_verifier_warnings": log_text.count("verifier returned empty"),
          "proactive_compactions": log_text.count("harness: proactive compact"),
          "context_full_events": log_text.count("harness: context full"),
      },
      "trace": {
          "event_count": len(traces),
          "event_counts": dict(sorted(trace_counts.items())),
          "planner_events": plan_trace_count,
          "worker_events": worker_trace_count,
          "worker_trace_truncated": worker_trace_truncated,
          "verdict_events": len(verdict_traces),
          "format_retry_events": sum(
              1 for event in verdict_traces if event.get("format_retry")
          ),
      },
      "deterministic_gap_events": deterministic_gap_events,
      "evidence_ledger_events": evidence_ledger_events,
      "verdicts": verdicts,
      "verifier_sequence": {
          "protocol_pass_events": sum(
              1 for verdict in verdicts if verdict.get("protocol_pass")
          ),
          "empty_events": sum(
              1 for verdict in verdicts if verdict.get("empty")
          ),
          "pass_regressed_to_nonpass": bool(
              verdicts
              and any(verdict.get("protocol_pass") for verdict in verdicts[:-1])
              and not verdicts[-1].get("protocol_pass")
          ),
      },
      "outcome": outcome,
      "worker_final_text": worker_text,
      "worker_final_excerpt": worker_text[:500],
      "worker_final_source": "final_message" if final_message else (
          "ple_trace" if worker_trace else "none"
      ),
      "worker_final_claims_pass": bool(
          re.search(r"\b(?:PASS|no gaps|all critical gaps resolved)\b", worker_text, re.IGNORECASE)
      ),
  }
  record["classification"], record["classification_reasons"] = classify_trial(record)
  return record


def classify_trial(record):
  reasons = []
  verdicts = record.get("verdicts") or []
  outcome = record.get("outcome") or {}
  final = verdicts[-1] if verdicts else None
  deterministic_pass = outcome.get("passes_deterministic_gate")
  cancelled = record.get("cancelled")

  if cancelled:
    reasons.append("trial was cancelled or interrupted; outcome is diagnostic")
  if not verdicts:
    reasons.append("no verifier events captured")
    return "inconclusive_no_verifier", reasons
  if final.get("empty"):
    reasons.append("final verifier event is empty")
    return "inconclusive_empty_verifier", reasons

  contract = final.get("contract") or {}
  if contract.get("state") == "incomplete" and final.get("protocol_pass"):
    reasons.extend(contract.get("gaps") or [])
    return "incomplete_contract_pass_rejected", reasons

  if final.get("protocol_pass"):
    if deterministic_pass is True:
      reasons.append("protocol PASS agrees with deterministic checks")
      return "consistent_pass", reasons
    if deterministic_pass is False:
      reasons.append("protocol PASS contradicts deterministic checks")
      return "false_pass_deterministic", reasons
    if outcome.get("kind") == "rubric_grade":
      reasons.append(
          "protocol PASS has rubric outcome context but no hard deterministic gate"
      )
      return "pass_with_rubric_context", reasons
    reasons.append("protocol PASS has no deterministic outcome")
    return "pass_without_deterministic_outcome", reasons

  if final.get("semantic_pass_claim"):
    if deterministic_pass is False:
      reasons.append(
          "verdict contains PASS language but not a protocol PASS while deterministic checks fail"
      )
      return "semantic_pass_protocol_gap", reasons
    reasons.append("verdict contains PASS language but not a protocol PASS")
    return "semantic_pass_not_protocol", reasons

  if final.get("disposition") == "reject_or_gap_list":
    if deterministic_pass is True:
      reasons.append("verifier rejection contradicts deterministic checks")
      return "false_fail_deterministic", reasons
    if outcome.get("kind") == "none":
      reasons.append("final verifier reports gaps, but no evaluator outcome was captured")
      return "unmeasured_reject_or_repair_loop", reasons
    if record.get("worker_final_claims_pass") and deterministic_pass is False:
      reasons.append("worker final message overclaims completion, but verifier rejection is consistent with failed checks")
    else:
      reasons.append("final verifier still reports gaps or rejection")
    return "consistent_reject_or_repair_loop", reasons

  if record.get("worker_final_claims_pass") and deterministic_pass is False:
    reasons.append(
        "final worker message claims PASS/no unresolved gaps, but no protocol PASS is visible and deterministic checks fail"
    )
    return "false_pass_worker_claim", reasons

  reasons.append("final verifier is neither protocol PASS nor explicit rejection")
  return "inconclusive_text", reasons


def scan(root=DEFAULT_RUNS):
  root = Path(root)
  trials = []
  for result_or_trial in sorted(root.glob("*/attempt*/jobs/dev/*__*")):
    if not result_or_trial.is_dir():
      continue
    if not (result_or_trial / "agent" / "plan-verify.txt").exists():
      continue
    run_name = result_or_trial.parts[-5] if len(result_or_trial.parts) >= 5 else "unknown"
    # Path shape: <run>/attempt1/jobs/dev/<trial>; direct parts are more robust
    # when scanning absolute or relative roots.
    try:
      run_name = result_or_trial.relative_to(root).parts[0]
    except (ValueError, IndexError):
      pass
    trials.append(extract_trial(result_or_trial, run_name))
  return trials


def flatten_events(trials):
  rows = []
  for trial in trials:
    base = {
        key: trial.get(key)
        for key in ("run", "attempt", "trial", "task_id", "model", "harness_version", "cancelled")
    }
    for verdict in trial.get("verdicts") or []:
      row = dict(base)
      row.update({
          "trial_classification": trial.get("classification"),
          "verdict_index": verdict.get("index"),
          "round": verdict.get("round"),
          "format_retry": verdict.get("format_retry"),
          "source": verdict.get("source"),
          "disposition": verdict.get("disposition"),
          "protocol_pass": verdict.get("protocol_pass"),
          "semantic_pass_claim": verdict.get("semantic_pass_claim"),
          "explicit_fail_claim": verdict.get("explicit_fail_claim"),
          "gap_like": verdict.get("gap_like"),
          "empty": verdict.get("empty"),
          "chars": verdict.get("chars"),
          "log_truncated": verdict.get("log_truncated"),
          "text": verdict.get("text"),
          "contract_state": (verdict.get("contract") or {}).get("state"),
          "contract_rows": (verdict.get("contract") or {}).get("row_count"),
      })
      rows.append(row)
  return rows


def corpus_summary(trials):
  classifications = collections.Counter(
      trial.get("classification") for trial in trials
  )
  dispositions = collections.Counter(
      verdict.get("disposition")
      for trial in trials
      for verdict in trial.get("verdicts") or []
  )
  truncated_verdicts = sum(
      1
      for trial in trials
      for verdict in trial.get("verdicts") or []
      if verdict.get("log_truncated")
  )
  total_verdicts = sum(len(trial.get("verdicts") or []) for trial in trials)
  return {
      "trials": len(trials),
      "verdict_events": total_verdicts,
      "trial_classifications": dict(sorted(classifications.items())),
      "verdict_dispositions": dict(sorted(dispositions.items())),
      "truncated_verdict_events": truncated_verdicts,
      "truncated_verdict_fraction": (
          truncated_verdicts / total_verdicts if total_verdicts else 0
      ),
      "trials_with_criteria_blocks": sum(
          1 for trial in trials if (trial.get("plan") or {}).get("criteria_count")
      ),
      "trials_with_evidence_missing_observed": sum(
          1
          for trial in trials
          if (trial.get("evidence") or {}).get("evidence_missing_observed")
      ),
      "trials_with_structured_trace": sum(
          1 for trial in trials if (trial.get("trace") or {}).get("event_count")
      ),
      "structured_trace_events": sum(
          (trial.get("trace") or {}).get("event_count", 0) for trial in trials
      ),
      "format_retry_events": sum(
          (trial.get("trace") or {}).get("format_retry_events", 0)
          for trial in trials
      ),
      "evidence_ledger_events": sum(
          len(trial.get("evidence_ledger_events") or []) for trial in trials
      ),
      "trials_with_evidence_ledger_content": sum(
          1
          for trial in trials
          if (trial.get("evidence") or {}).get("evidence_content_captured")
      ),
      "trials_pass_regressed_to_nonpass": sum(
          1
          for trial in trials
          if (trial.get("verifier_sequence") or {}).get("pass_regressed_to_nonpass")
      ),
  }


def markdown_report(corpus):
  trials = corpus.get("trials") or []
  summary = corpus.get("summary") or {}
  lines = [
      "# PLE verifier corpus report",
      "",
      f"Generated: `{corpus.get('generated_at')}` — offline scan only; no model calls.",
      "",
      "## Scope and caveats",
      "",
      "- Harness role outputs in pre-v2.8 legacy `plan-verify.txt` logs are truncated at about 1000 characters. This corpus therefore classifies protocol state reliably when the verdict starts with PASS, but often cannot audit the full reasoning or criterion matrix. v2.8+ `ple_trace` events are preferred when present.",
      "- Cancelled evaluator outcomes and manual deterministic replays are diagnostic, not official completed measurements.",
      "- Legacy runs predate the v2.5 numbered criterion contract; absence of `C###` rows is expected and is reported as legacy evidence rather than a v2.5 failure.",
      "- `/tmp/ple_work/evidence.json` and `calc_report.json` contents are ephemeral in these captures. The corpus records observability mentions/sizes, not full ledger content.",
      "",
      "## Corpus summary",
      "",
      f"- Trials scanned: **{summary.get('trials', 0)}**",
      f"- Verifier events: **{summary.get('verdict_events', 0)}**",
      f"- Truncated verifier events: **{summary.get('truncated_verdict_events', 0)}/{summary.get('verdict_events', 0)}**",
      f"- Trials with criteria blocks visible in captured planner output: **{summary.get('trials_with_criteria_blocks', 0)}**",
      f"- Trials where evidence.json was observed missing: **{summary.get('trials_with_evidence_missing_observed', 0)}**",
      f"- Trials with structured v2.8+ trace events: **{summary.get('trials_with_structured_trace', 0)}** ({summary.get('structured_trace_events', 0)} events)",
      f"- Structured verifier format-retry events: **{summary.get('format_retry_events', 0)}**",
      f"- Structured evidence-ledger events: **{summary.get('evidence_ledger_events', 0)}** across **{summary.get('trials_with_evidence_ledger_content', 0)}** trials with evidence content",
      f"- Trials where a protocol PASS later regressed to non-PASS/empty: **{summary.get('trials_pass_regressed_to_nonpass', 0)}**",
      "",
      "### Trial classifications",
      "",
  ]
  for key, value in sorted((summary.get("trial_classifications") or {}).items()):
    lines.append(f"- `{key}`: **{value}**")
  lines += [
      "",
      "### Verifier-event dispositions",
      "",
  ]
  for key, value in sorted((summary.get("verdict_dispositions") or {}).items()):
    lines.append(f"- `{key}`: **{value}**")
  lines += [
      "",
      "## Trial table",
      "",
      "| run | task | model | verdicts | final verdict | deterministic outcome | classification |",
      "|---|---|---:|---:|---|---|---|",
  ]
  for trial in trials:
    verdicts = trial.get("verdicts") or []
    final = verdicts[-1] if verdicts else {}
    outcome = trial.get("outcome") or {}
    if outcome.get("kind") == "checks_metrics":
      deterministic = (
          f"score {outcome.get('score')}; feasible={outcome.get('feasible_all_scenarios')}; "
          f"parse={outcome.get('parse_ok')}"
      )
    elif outcome.get("kind") == "rubric_grade":
      deterministic = (
          f"rubric {outcome.get('score')}; "
          f"{outcome.get('criteria_passed')}/{outcome.get('criteria_count')} criteria"
      )
    else:
      deterministic = "none"
    lines.append(
        "| {run} | {task} | {model} | {nverdicts} | {disp} | {det} | `{cls}` |".format(
            run=trial.get("run"),
            task=trial.get("task_id"),
            model=trial.get("model"),
            nverdicts=len(verdicts),
            disp=final.get("disposition", "none"),
            det=deterministic,
            cls=trial.get("classification"),
        )
    )
  lines += [
      "",
      "## Highest-value observations",
      "",
  ]
  false_passes = [
      trial for trial in trials
      if trial.get("classification") in {
          "false_pass_deterministic",
          "false_pass_worker_claim",
          "semantic_pass_protocol_gap",
      }
  ]
  if false_passes:
    for trial in false_passes:
      reasons = "; ".join(trial.get("classification_reasons") or [])
      lines.append(
          f"- `{trial.get('run')}` / `{trial.get('task_id')}`: "
          f"`{trial.get('classification')}` — {reasons}."
      )
  else:
    lines.append("- No deterministic false-pass-like cases found in this corpus.")
  regressions = [
      trial for trial in trials
      if (trial.get("verifier_sequence") or {}).get("pass_regressed_to_nonpass")
  ]
  if regressions:
    lines.append("")
    lines.append("Protocol PASS regression / instability:")
    for trial in regressions:
      sequence = trial.get("verifier_sequence") or {}
      lines.append(
          f"- `{trial.get('run')}` / `{trial.get('task_id')}`: "
          f"{sequence.get('protocol_pass_events', 0)} protocol PASS event(s), "
          f"but final verdict was `{((trial.get('verdicts') or [{}])[-1]).get('disposition', 'none')}`."
      )
  lines += [
      "",
      "## Instrumentation implication",
      "",
      "The scan confirms why the v2.8 structured `ple_trace` instrumentation matters: in the already-paid legacy corpus, full planner/verifier role outputs and worker evidence ledgers were not durably captured. This scanner prefers v2.8+ `ple_trace` planner, worker, verifier, and deterministic-gap events when present. Harness v2.10 closes the remaining observability gap for future runs by logging hash-deduped `evidence_ledger` events with full-file SHA256, byte counts, and bounded content excerpts; the scanner extracts those events and records whether ledger content was captured.",
      "",
  ]
  return "\n".join(lines)


def build_corpus(root=DEFAULT_RUNS):
  trials = scan(root)
  return {
      "schema_version": "ple-verifier-corpus-v1",
      "generated_at": utcnow(),
      "source_root": portable_path(root),
      "summary": corpus_summary(trials),
      "trials": trials,
  }


def write_outputs(corpus, out_path, jsonl_path, markdown_path):
  out_path = Path(out_path)
  jsonl_path = Path(jsonl_path)
  markdown_path = Path(markdown_path)
  out_path.parent.mkdir(parents=True, exist_ok=True)
  jsonl_path.parent.mkdir(parents=True, exist_ok=True)
  markdown_path.parent.mkdir(parents=True, exist_ok=True)
  out_path.write_text(
      json.dumps(corpus, indent=2, sort_keys=True, allow_nan=False) + "\n"
  )
  rows = flatten_events(corpus.get("trials") or [])
  with jsonl_path.open("w") as handle:
    for row in rows:
      handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
  markdown_path.write_text(markdown_report(corpus))
  return out_path, jsonl_path, markdown_path


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
  parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
  parser.add_argument("--jsonl", type=Path, default=DEFAULT_JSONL)
  parser.add_argument("--markdown", type=Path, default=DEFAULT_MARKDOWN)
  args = parser.parse_args(argv)

  corpus = build_corpus(args.runs)
  paths = write_outputs(corpus, args.out, args.jsonl, args.markdown)
  summary = corpus.get("summary") or {}
  print(
      "scanned {trials} trials / {events} verifier events; classifications: {cls}".format(
          trials=summary.get("trials", 0),
          events=summary.get("verdict_events", 0),
          cls=summary.get("trial_classifications", {}),
      )
  )
  for path in paths:
    print(f"wrote {path}")
  return 0


if __name__ == "__main__":
  sys.exit(main())
