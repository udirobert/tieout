#!/usr/bin/env python3
"""Positive-control tests for the offline PLE verifier corpus scanner."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

import ple_verifier_corpus as corpus


def write_json(path, value):
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value))


def make_trial(
    root,
    run="run-x",
    task="wind-diaphragm-shear",
    plan="plan text",
    verdicts=(),
    final_message="",
    metrics=None,
    result_reward=None,
    attempt="attempt1",
):
  trial = Path(root) / run / attempt / "jobs" / "dev" / f"{task}__abc123"
  agent = trial / "agent"
  agent.mkdir(parents=True)
  lines = [f"harness: plan: {plan}"]
  lines.extend(f"harness: verifier: {verdict}" for verdict in verdicts)
  (agent / "plan-verify.txt").write_text("\n".join(lines) + "\n")
  write_json(trial / "config.json", {
      "agent": {
          "model_name": "google-cloud/gpt-oss-120b",
          "kwargs": {"image": "plebench-serve:test"},
      }
  })
  write_json(trial / "result.json", {
      "task_name": f"ple/{task}",
      "agent_info": {
          "version": "plan-verify (test)",
          "model_info": {"name": "gpt-oss-120b"},
      },
      "agent_result": {
          "n_input_tokens": 10,
          "n_cache_tokens": 2,
          "n_output_tokens": 3,
      },
      "verifier_result": (
          {"rewards": {"reward": result_reward}} if result_reward is not None else None
      ),
  })
  if final_message:
    (trial / "deliverables").mkdir(exist_ok=True)
    (trial / "deliverables" / "final_message.md").write_text(final_message)
  if metrics is not None:
    write_json(trial / "verifier" / "metrics.json", metrics)
  return trial


def failing_wind_metrics():
  return {
      "status": "ok",
      "parse_ok": True,
      "combined_score": 0.0,
      "objective_paid": 0.0,
      "feasible_all_scenarios": False,
      "mean_p": 0.0,
      "register": {
          "rows_filed": 1,
          "wrong_rows": 1,
          "neutral_rows": 4,
          "recall_hard": 0.0,
          "precision": 0.0,
          "voided": True,
      },
      "scenarios": {
          "W01": {"p": 0.0, "failed": ["G1_FOOTPRINT"], "unregistered": ["D4_QH"]}
      },
  }


def passing_wind_metrics():
  return {
      "status": "ok",
      "parse_ok": True,
      "combined_score": 0.8,
      "objective_paid": 0.5,
      "feasible_all_scenarios": True,
      "mean_p": 1.0,
      "register": {
          "rows_filed": 10,
          "wrong_rows": 0,
          "neutral_rows": 0,
          "recall_hard": 1.0,
          "precision": 1.0,
          "voided": False,
      },
      "scenarios": {
          "W01": {"p": 1.0, "failed": [], "unregistered": []}
      },
  }


class TestLogExtraction(unittest.TestCase):

  def test_event_blocks_preserve_multiline_until_control_line(self):
    log = (
        "harness: verifier: first line\n"
        "continuation line\n"
        "harness: context full: cut 1 old tool results\n"
        "harness: verifier: second\n"
    )
    blocks = corpus.event_blocks(log, "harness: verifier:")
    self.assertEqual(blocks, ["first line\ncontinuation line", "second"])

  def test_harness_pass_detection_allows_markdown_prefix(self):
    self.assertTrue(corpus.is_verifier_pass("**PASS — objective: 1**"))
    self.assertTrue(corpus.is_verifier_pass("## Review\nPASS"))
    self.assertFalse(corpus.is_verifier_pass("## Review\nPASS\n1. Missing worksheet"))

  def test_negated_gap_assurance_is_not_gap_language(self):
    text = "No blank/placeholder cells and zero gaps were found."
    self.assertFalse(corpus.affirmative_gap_language(text))
    self.assertTrue(corpus.affirmative_gap_language("2. Missing worksheet"))

  def test_headed_bare_fenced_plan_blocks_are_visible_to_scanner(self):
    plan = """plan
### criteria
```
1. first requirement
   a. nested detail
2. second requirement
```
### deliverables
```
/filesystem/reply.docx
```
"""
    self.assertEqual(
        corpus.fenced_blocks(plan, "criteria"),
        ["first requirement a. nested detail", "second requirement"],
    )
    self.assertEqual(
        corpus.fenced_blocks(plan, "deliverables"), ["/filesystem/reply.docx"]
    )

  def test_gap_list_with_pass_fail_vocab_is_not_semantic_pass(self):
    verdict = (
        "**Engineering Gaps**\n"
        "1. Missing permit evidence.\n"
        "2. The checklist does not display the RTU pass/fail status."
    )
    event = corpus.verdict_event(verdict, 1, 0)
    self.assertEqual(event["disposition"], "reject_or_gap_list")
    self.assertTrue(event["pass_vocabulary"])
    self.assertFalse(event["semantic_pass_claim"])
    self.assertTrue(event["gap_like"])

  def test_artifact_gap_missing_wording_counts_as_missing_ledgers(self):
    evidence = corpus.evidence_observability(
        "harness: artifact format gaps: ["
        "'/tmp/ple_work/evidence.json: evidence ledger is missing or empty', "
        "'/tmp/ple_work/calc_report.json: calculation report is missing or empty'"
        "]"
    )
    self.assertTrue(evidence["evidence_missing_observed"])
    self.assertTrue(evidence["calc_missing_observed"])

  def test_trace_events_accept_harness_prefixed_and_bare_lines(self):
    payload = json.dumps({"ple_trace": 1, "event": "verifier_verdict", "text": "PASS"})
    events = corpus.trace_events(
        "harness: ple_trace " + payload + "\n"
        "ple_trace " + payload + "\n"
        "harness: ple_trace {malformed\n"
    )
    self.assertEqual(len(events), 2)
    self.assertEqual(events[0]["event"], "verifier_verdict")

  def test_contract_state_missing_duplicate_unknown(self):
    verdict = (
        "PASS\n"
        "C001 | pass | ok\n"
        "C001 | pass | duplicate\n"
        "C002 | unknown | not checked\n"
    )
    state = corpus.contract_state(verdict, 3)
    self.assertEqual(state["state"], "incomplete")
    self.assertTrue(any(gap.startswith("missing:C003") for gap in state["gaps"]))
    self.assertTrue(any(gap.startswith("duplicate:C001") for gap in state["gaps"]))
    self.assertTrue(any(gap.startswith("unknown:C002") for gap in state["gaps"]))

  def test_contract_state_complete(self):
    verdict = "PASS\nC001 | pass | ok\nC002 | pass | ok"
    state = corpus.contract_state(verdict, 2)
    self.assertEqual(state["state"], "complete")
    self.assertEqual(state["row_count"], 2)


class TestLedgerQuality(unittest.TestCase):

  def test_legacy_cat_fragment_is_decoded(self):
    output = 'exit_code=0\n{\n  "criteria_coverage": []\n}'
    line = (
        'exec {"command": "cat /tmp/ple_work/evidence.json", "timeout_sec": 120} -> '
        + repr(output)
        + ' (0.2s)'
    )
    row = corpus.parse_exec_ledger_line(line)
    self.assertIsNotNone(row)
    self.assertEqual(row["path"], "/tmp/ple_work/evidence.json")
    self.assertEqual(row["kind"], "evidence")
    self.assertTrue(row["partial"])
    self.assertIn('"criteria_coverage": []', row["text"])

  def test_structured_citation_and_artifact_fields_count_as_evidence(self):
    self.assertTrue(corpus.citation_present({"section": "2.1"}))
    self.assertTrue(corpus.citation_present({"clause": "26 05 19-2.3"}))
    self.assertFalse(corpus.citation_present({"section": "unknown"}))
    self.assertTrue(corpus.citation_present({
        "document": "unknown",
        "section": "2.1",
    }))
    self.assertTrue(corpus.artifact_present({
        "artifact_evidence": "parsed Piers worksheet rows 2-31",
    }))
    self.assertTrue(corpus.artifact_present({"artifact_path": "output/design_basis.md"}))
    self.assertTrue(corpus.artifact_present({
        "artifact": "unknown",
        "artifact_path": "output/design_basis.md",
    }))
    self.assertFalse(corpus.artifact_present({"artifact_evidence": "yes"}))
    self.assertFalse(corpus.calculation_method_present({
        "value": 10,
        "computed_value": 10,
        "units": "psf",
    }))
    self.assertTrue(corpus.calculation_method_present({
        "value": 10,
        "formula": "q=0.00256*V^2",
    }))

  def test_generic_repeated_pass_coverage_is_high_risk(self):
    evidence = {
        "criteria_coverage": [
            {
                "criterion_id": f"C{index:03d}",
                "status": "pass",
                "source": "submission.zip",
                "details": "All required artifacts satisfied.",
            }
            for index in range(1, 4)
        ]
    }
    analysis = corpus.analyze_ledger_text(json.dumps(evidence), "evidence")
    self.assertEqual(analysis["status"], "high_risk")
    self.assertEqual(analysis["risk_counts"]["generic_pass_text"], 3)
    self.assertEqual(analysis["risk_counts"]["repeated_generic_pass_text"], 3)
    self.assertEqual(analysis["risk_counts"]["thin_pass_evidence"], 3)
    self.assertEqual(analysis["risk_counts"]["missing_source_citation"], 3)
    self.assertEqual(analysis["risk_counts"]["missing_artifact_evidence"], 3)

  def test_placeholder_zero_unitless_calculations_are_high_risk(self):
    calculations = {
        "calculations": [
            {
                "criterion_id": f"C{index:03d}",
                "status": "pass",
                "description": f"Placeholder calc for C{index:03d}",
                "value": 0,
                "units": "",
            }
            for index in range(1, 4)
        ]
    }
    analysis = corpus.analyze_ledger_text(
        json.dumps(calculations), "calculation"
    )
    self.assertEqual(analysis["status"], "high_risk")
    self.assertEqual(analysis["risk_counts"]["placeholder_calculation"], 3)
    self.assertEqual(analysis["risk_counts"]["repeated_placeholder_calculations"], 3)
    self.assertEqual(analysis["risk_counts"]["zero_unitless_result"], 3)
    self.assertEqual(analysis["risk_counts"]["missing_formula_or_method"], 3)

  def test_concrete_cited_quantitative_ledgers_are_low_risk(self):
    evidence = {
        "criteria_coverage": [
            {
                "criterion_id": "C001",
                "status": "pass",
                "document_path": "project/AHJ Letter.pdf",
                "clause": "2.1",
                "artifact_path": "output/design_basis.md",
                "details": "Risk Category III and V=115 mph are carried into the design basis.",
            }
        ]
    }
    calculations = {
        "calculations": [
            {
                "criterion_id": "C001",
                "status": "pass",
                "formula": "q=0.00256*Kz*Kzt*Kd*V^2",
                "inputs": {"V": 115},
                "value": 31.2,
                "units": "psf",
                "residual": 0.0,
            }
        ]
    }
    evidence_analysis = corpus.analyze_ledger_text(
        json.dumps(evidence), "evidence"
    )
    calculation_analysis = corpus.analyze_ledger_text(
        json.dumps(calculations), "calculation"
    )
    self.assertEqual(evidence_analysis["status"], "low_risk")
    self.assertEqual(evidence_analysis["risk_counts"], {})
    self.assertEqual(calculation_analysis["status"], "low_risk")
    self.assertEqual(calculation_analysis["risk_counts"], {})

  def test_truncated_json_still_yields_fragment_fields(self):
    truncated = (
        '{"criteria_coverage":[{"criterion_id":"C001","status":"pass",'
        '"source":"submission.zip","details":"All required artifacts satisfied."},'
        '{"criterion_id":"C002"'
    )
    analysis = corpus.analyze_ledger_text(
        truncated, "evidence", partial_input=True
    )
    self.assertFalse(analysis["parse_ok"])
    self.assertEqual(analysis["extraction"], "fragment_fields")
    self.assertEqual(analysis["status"], "high_risk")
    self.assertEqual(analysis["risk_counts"]["generic_pass_text"], 1)

  def test_workspace_index_shape_is_not_mistaken_for_criterion_ledger(self):
    analysis = corpus.analyze_ledger_text(
        '{"files":[{"rel_path":"source.pdf","content_snippet":"text"',
        "evidence",
        partial_input=True,
    )
    self.assertEqual(analysis["status"], "wrong_shape_workspace_index")
    self.assertEqual(analysis["entry_count"], 0)

  def test_truncated_fragment_without_entries_is_unauditable_not_low_risk(self):
    analysis = corpus.analyze_ledger_text(
        '{"criteria_coverage":[{"criterion_id"', "evidence", partial_input=True
    )
    self.assertEqual(analysis["status"], "unauditable_no_criterion_entries")
    self.assertEqual(analysis["extraction"], "no_entries")
    self.assertFalse(analysis["parse_ok"])

  def test_ever_high_latest_low_distinguishes_repaired_ledger_state(self):
    bad = json.dumps({
        "criteria_coverage": [{
            "criterion_id": "C001",
            "status": "pass",
            "details": "All required artifacts satisfied.",
        }]
    })
    good = json.dumps({
        "criteria_coverage": [{
            "criterion_id": "C001",
            "status": "pass",
            "document_path": "project/AHJ Letter.pdf",
            "clause": "2.1",
            "artifact_path": "output/design_basis.md",
            "details": "V=115 mph is carried into the design basis.",
        }]
    })
    observations = [
        {
            "path": "/tmp/ple_work/evidence.json",
            "kind": "evidence",
            "source": "ple_trace",
            "text": bad,
            "partial": False,
            "line_index": 10,
        },
        {
            "path": "/tmp/ple_work/evidence.json",
            "kind": "evidence",
            "source": "ple_trace",
            "text": good,
            "partial": False,
            "line_index": 20,
        },
    ]
    quality = corpus.analyze_ledger_observations(observations)
    self.assertEqual(quality["status"], "high_risk")
    self.assertEqual(quality["latest_status"], "low_risk")
    self.assertTrue(quality["ever"]["hard_risk"])
    self.assertFalse(quality["latest"]["hard_risk"])


class TestCorpusScan(unittest.TestCase):

  def test_protocol_pass_contradicting_failed_checks_is_false_pass(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["PASS — objective looks good"],
          metrics=failing_wind_metrics(),
          result_reward=0.0,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(len(trials), 1)
      self.assertEqual(trials[0]["classification"], "false_pass_deterministic")
      self.assertTrue(trials[0]["verdicts"][-1]["protocol_pass"])

  def test_numbered_contract_incomplete_pass_is_rejected(self):
    plan = "intro\n```criteria\nexact archive\nall scenarios pass\n```"
    verdict = "PASS\nC001 | pass | archive exists"
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          plan=plan,
          verdicts=[verdict],
          metrics=passing_wind_metrics(),
          result_reward=0.8,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(
          trials[0]["classification"], "incomplete_contract_pass_rejected"
      )
      self.assertIn(
          "missing:C002", trials[0]["classification_reasons"][0]
      )

  def test_worker_no_gaps_claim_with_failed_checks_is_false_pass_claim(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["Narrative review with positive assertions but no explicit verdict."],
          final_message="The reviewer found no gaps and the package is ready.",
          metrics=failing_wind_metrics(),
          result_reward=0.0,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(trials[0]["classification"], "false_pass_worker_claim")

  def test_worker_overclaim_caught_by_verifier_is_consistent_rejection(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["1. Missing tiedown column"],
          final_message="All checks pass and the package is ready.",
          metrics=failing_wind_metrics(),
          result_reward=0.0,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(trials[0]["classification"], "consistent_reject_or_repair_loop")
      self.assertIn("overclaims", "; ".join(trials[0]["classification_reasons"]))

  def test_valid_protocol_pass_agrees_with_checks(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["PASS — independently recomputed values agree"],
          metrics=passing_wind_metrics(),
          result_reward=0.8,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(trials[0]["classification"], "consistent_pass")
      self.assertFalse(
          trials[0]["verifier_sequence"]["pass_regressed_to_nonpass"]
      )

  def test_pass_regressed_to_nonpass_is_recorded(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["PASS — first pass", "1. Missing worksheet"],
          metrics=failing_wind_metrics(),
          result_reward=0.0,
      )
      trials = corpus.scan(tmp)
      self.assertTrue(
          trials[0]["verifier_sequence"]["pass_regressed_to_nonpass"]
      )

  def test_structured_trace_preferred_over_legacy_truncated_events(self):
    def trace_line(event, text, **fields):
      payload = {
          "ple_trace": 1,
          "event": event,
          "text": text,
          "truncated": False,
      }
      payload.update(fields)
      return "harness: ple_trace " + json.dumps(payload)

    plan = (
        "planner output\n```criteria\n"
        "exact archive\nall scenarios pass\n```"
    )
    verdict = "PASS\nC001 | pass | archive ok\nC002 | pass | scenarios ok"
    with tempfile.TemporaryDirectory() as tmp:
      trial = make_trial(
          tmp,
          verdicts=["1. Missing legacy verdict that should be ignored"],
          metrics=passing_wind_metrics(),
          result_reward=0.8,
      )
      log = trial / "agent" / "plan-verify.txt"
      with log.open("a") as handle:
        handle.write(trace_line("planner_final", plan) + "\n")
        handle.write(
            trace_line("verifier_verdict", verdict, round=0, format_retry=True)
            + "\n"
        )
        handle.write(trace_line("worker_final", "PASS: final worker summary", phase="final") + "\n")
        handle.write(
            trace_line(
                "evidence_ledger",
                '{"criteria_coverage":[{"criterion_id":"C001","status":"pass"}]}',
                round=0,
                path="/tmp/ple_work/evidence.json",
                sha256="ledger-sha",
                ledger_bytes=72,
                excerpt_bytes=72,
            )
            + "\n"
        )
        handle.write("ple_trace {malformed\n")

      trials = corpus.scan(tmp)
      self.assertEqual(len(trials), 1)
      trial_record = trials[0]
      self.assertEqual(trial_record["classification"], "consistent_pass")
      self.assertEqual(trial_record["plan"]["source"], "ple_trace")
      self.assertEqual(trial_record["plan"]["criteria_count"], 2)
      self.assertIn("exact archive", trial_record["plan"]["text"])
      self.assertEqual(trial_record["verdicts"][0]["source"], "ple_trace")
      self.assertEqual(trial_record["verdicts"][0]["round"], 0)
      self.assertTrue(trial_record["verdicts"][0]["format_retry"])
      self.assertEqual(trial_record["verdicts"][0]["text"], verdict)
      self.assertEqual(trial_record["worker_final_source"], "ple_trace")
      self.assertEqual((trial_record["trace"] or {}).get("event_count"), 4)
      self.assertEqual((trial_record["trace"] or {}).get("format_retry_events"), 1)
      self.assertEqual(len(trial_record["evidence_ledger_events"]), 1)
      self.assertEqual(
          trial_record["evidence_ledger_events"][0]["sha256"], "ledger-sha"
      )
      self.assertTrue(trial_record["evidence"]["evidence_content_captured"])

  def test_legacy_ledger_cat_fragment_feeds_quality_analysis(self):
    evidence = {
        "criteria_coverage": [
            {
                "criterion_id": "C001",
                "status": "pass",
                "source": "submission.zip",
                "details": "All required artifacts satisfied.",
            }
        ]
    }
    output = "exit_code=0\n" + json.dumps(evidence, indent=2)
    with tempfile.TemporaryDirectory() as tmp:
      trial = make_trial(
          tmp,
          verdicts=["1. Missing tiedown column"],
          metrics=failing_wind_metrics(),
          result_reward=0.0,
      )
      log = trial / "agent" / "plan-verify.txt"
      with log.open("a") as handle:
        handle.write('harness: bash {"command":"cat /tmp/ple_work/evidence.json"}\n')
        handle.write(
            'exec {"command": "cat /tmp/ple_work/evidence.json", "timeout_sec": 120} -> '
            + repr(output)
            + " (0.2s)\n"
        )
      trials = corpus.scan(tmp)
      trial_record = trials[0]
      quality = trial_record["ledger_quality"]
      self.assertEqual(len(trial_record["legacy_ledger_fragments"]), 1)
      self.assertTrue(trial_record["evidence"]["evidence_content_captured"])
      self.assertEqual(quality["status"], "high_risk")
      self.assertEqual(quality["latest_status"], "high_risk")
      self.assertTrue(quality["ever"]["hard_risk"])
      self.assertIn("generic_pass_text", quality["ever"]["risk_flags"])
      self.assertIn(
          "high-risk ledger-quality",
          "; ".join(trial_record["classification_reasons"]),
      )

  def test_rejection_without_outcome_is_unmeasured_not_consistent(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["1. Missing final memo"],
          result_reward=None,
      )
      trials = corpus.scan(tmp)
      self.assertEqual(trials[0]["classification"], "unmeasured_reject_or_repair_loop")

  def test_scan_includes_later_attempts(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["PASS — retry"],
          metrics=passing_wind_metrics(),
          result_reward=0.8,
          attempt="attempt2",
      )
      trials = corpus.scan(tmp)
      self.assertEqual(len(trials), 1)
      self.assertEqual(trials[0]["attempt"], "attempt2")

  def test_write_outputs_creates_json_jsonl_and_markdown(self):
    with tempfile.TemporaryDirectory() as tmp:
      make_trial(
          tmp,
          verdicts=["PASS — objective looks good"],
          metrics=failing_wind_metrics(),
      )
      built = corpus.build_corpus(tmp)
      out = Path(tmp) / "corpus.json"
      jsonl = Path(tmp) / "events.jsonl"
      markdown = Path(tmp) / "report.md"
      corpus.write_outputs(built, out, jsonl, markdown)
      self.assertTrue(out.exists())
      self.assertEqual(len(jsonl.read_text().splitlines()), 1)
      self.assertIn("false_pass_deterministic", markdown.read_text())


if __name__ == "__main__":
  unittest.main()
