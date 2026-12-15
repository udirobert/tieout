"""Offline tests for deterministic cascade validation analysis."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import analyze_cascade_validation as acv


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


class CascadeValidationAnalysisTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cohort_path = self.tmp / "cohort.json"
        self.values_dir = self.tmp / "values-eval"
        self.codegen_dir = self.tmp / "codegen-eval"
        self.validation_ids = ["a", "b", "c"]
        self._write_cohort()
        self._write_arms()

    def tearDown(self):
        self._tmp.cleanup()

    def _write_cohort(self):
        tasks = [
            {"id": "a", "kind": "sheet-level", "graded_cells": 2},
            {"id": "b", "kind": "sheet-level", "graded_cells": 2},
            {"id": "c", "kind": "cell-level", "graded_cells": 2},
        ]
        cohort = {
            "schema": "cascade-values-excluded-train-validation-v1",
            "split": {"split_hash": "sha256:test"},
            "inputs": {
                "values_sft_manifest": {"sha256": "values-manifest"},
                "codegen_sft_manifest": {"sha256": "codegen-manifest"},
            },
            "selection": {
                "target_ids": ["a", "b", "c", "trained"],
                "codegen_sft_task_ids": ["trained"],
                "validation_ids": list(self.validation_ids),
            },
            "tasks": tasks,
        }
        identity = acv.cohort_identity(cohort)
        cohort["cohort_sha256"] = acv.sha256_text(acv.canonical_json(identity))
        self.cohort_path.write_text(json.dumps(cohort, indent=2))

    @staticmethod
    def _response(tid: str, *, output: bool, missing: int, cost: float, latency: int, duration=None):
        row = {
            "id": tid,
            "arm": "tuned",
            "model": "model-x",
            "status": "completed",
            "output": f"outputs/{tid}.xlsx" if output else None,
            "coverage_missing_cells": missing,
            "cost_usd": cost,
            "latency_ms": latency,
        }
        if duration is not None:
            row["execution_duration_ms"] = duration
        return row

    @staticmethod
    def _item(tid: str, kind: str, *, status: str, correct: int, passed: bool):
        item = {"id": tid, "type": kind, "status": status, "cells": 2, "correct": correct}
        if status == "graded":
            item["pass"] = passed
        return item

    def _write_arm(self, root: Path, responses: list[dict], items: list[dict]):
        arm = root / "tuned"
        arm.mkdir(parents=True, exist_ok=True)
        write_jsonl(arm / "responses.jsonl", responses)
        (arm / "scored_items.json").write_text(json.dumps({"items": items}, indent=2))

    def _write_arms(self):
        values_responses = [
            self._response("a", output=True, missing=0, cost=0.01, latency=1000),
            self._response("b", output=True, missing=1, cost=0.01, latency=1000),
            self._response("c", output=False, missing=0, cost=0.01, latency=1000),
        ]
        values_items = [
            self._item("a", "Sheet-Level Manipulation", status="graded", correct=2, passed=True),
            self._item("b", "Sheet-Level Manipulation", status="graded", correct=1, passed=False),
            self._item("c", "Cell-Level Manipulation", status="missing", correct=0, passed=False),
        ]
        codegen_responses = [
            self._response("b", output=True, missing=0, cost=0.02, latency=2000, duration=100),
            self._response("c", output=True, missing=0, cost=0.02, latency=2000, duration=300),
        ]
        for row in codegen_responses:
            row["execution_status"] = "output_written"
        codegen_items = [
            self._item("b", "Sheet-Level Manipulation", status="graded", correct=2, passed=True),
            self._item("c", "Cell-Level Manipulation", status="graded", correct=1, passed=False),
        ]
        self._write_arm(self.values_dir, values_responses, values_items)
        self._write_arm(self.codegen_dir, codegen_responses, codegen_items)

    def analyze(self):
        return acv.analyze(
            cohort_path=self.cohort_path,
            values_dir=self.values_dir,
            codegen_dir=self.codegen_dir,
        )

    def test_combines_triggered_fallback_outputs_and_costs(self):
        result = self.analyze()
        self.assertEqual(result["trigger_summary"]["triggered_ids"], ["b", "c"])
        self.assertEqual(result["trigger_summary"]["not_triggered_ids"], ["a"])
        self.assertEqual(result["values_only"]["passes"], 1)
        self.assertEqual(result["values_only"]["correct_cells"], 3)
        self.assertEqual(result["cascade"]["passes"], 2)
        self.assertEqual(result["cascade"]["correct_cells"], 5)
        self.assertEqual(result["cascade"]["cell_accuracy"], round(5 / 6, 4))
        self.assertEqual(result["deltas"]["passes_cascade_minus_values"], 1)
        self.assertAlmostEqual(result["cost_and_latency"]["values_cost_usd"], 0.03)
        self.assertAlmostEqual(result["cost_and_latency"]["codegen_cost_usd"], 0.04)
        self.assertAlmostEqual(result["cost_and_latency"]["total_cost_usd"], 0.07)
        self.assertAlmostEqual(result["deltas"]["marginal_cost_per_added_pass_usd"], 0.04)
        self.assertEqual(result["cost_and_latency"]["mean_serial_api_latency_s"], 2.333)
        self.assertEqual(
            result["cost_and_latency"]["mean_codegen_execution_latency_per_cohort_task_s"],
            0.133,
        )
        narrow = result["missing_output_only_counterfactual"]
        self.assertEqual(narrow["triggered_ids"], ["c"])
        self.assertEqual(narrow["passes"], 1)
        self.assertEqual(narrow["correct_cells"], 4)
        self.assertEqual(narrow["cell_accuracy"], round(4 / 6, 4))
        self.assertAlmostEqual(narrow["codegen_cost_usd"], 0.02)
        self.assertAlmostEqual(narrow["total_cost_usd"], 0.05)
        by_id = {row["id"]: row for row in result["tasks"]}
        self.assertEqual(by_id["a"]["chosen_arm"], "tuned")
        self.assertEqual(by_id["b"]["chosen_arm"], "tuned")
        self.assertEqual(by_id["a"]["chosen_stage"], "values")
        self.assertEqual(by_id["b"]["chosen_stage"], "codegen")
        self.assertFalse(by_id["a"]["triggered"])
        self.assertTrue(by_id["b"]["triggered"])
        self.assertTrue(by_id["b"]["cascade_pass"])
        self.assertFalse(by_id["c"]["cascade_pass"])

    def test_write_analysis_emits_deterministic_json(self):
        result = self.analyze()
        path = acv.write_analysis(result, self.tmp / "analysis" / "analysis.json")
        loaded = json.loads(path.read_text())
        self.assertEqual(loaded["schema"], acv.SCHEMA)
        self.assertEqual(loaded["cascade"]["passes"], 2)

    def test_empty_trigger_set_does_not_require_codegen_artifacts(self):
        values_responses = [
            self._response(tid, output=True, missing=0, cost=0.01, latency=1000)
            for tid in self.validation_ids
        ]
        values_items = [
            self._item(
                tid,
                "Sheet-Level Manipulation",
                status="graded",
                correct=2,
                passed=True,
            )
            for tid in self.validation_ids
        ]
        self._write_arm(self.values_dir, values_responses, values_items)
        shutil.rmtree(self.codegen_dir)
        result = self.analyze()
        self.assertEqual(result["trigger_summary"]["triggered_count"], 0)
        self.assertEqual(result["cascade"]["passes"], 3)
        self.assertEqual(result["cost_and_latency"]["codegen_cost_usd"], 0.0)

    def test_codegen_rows_must_exactly_match_trigger_set(self):
        path = self.codegen_dir / "tuned" / "responses.jsonl"
        rows = acv.read_jsonl(path)
        write_jsonl(path, rows[:1])
        with self.assertRaisesRegex(ValueError, "trigger set"):
            self.analyze()

    def test_cohort_hash_is_validated(self):
        cohort = json.loads(self.cohort_path.read_text())
        cohort["selection"]["validation_ids"] = ["a", "b", "x"]
        self.cohort_path.write_text(json.dumps(cohort, indent=2))
        with self.assertRaisesRegex(ValueError, "hash"):
            self.analyze()


if __name__ == "__main__":
    unittest.main()
