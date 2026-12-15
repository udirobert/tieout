"""Offline tests for deterministic codegen decode-fallback analysis."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import analyze_codegen_decode_fallback as adf
import analyze_cascade_validation as acv


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


class DecodeFallbackAnalysisTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cohort_path = self.tmp / "cohort.json"
        self.values_dir = self.tmp / "values-eval"
        self.codegen_dir = self.tmp / "codegen-eval"
        self.fallback_dir = self.tmp / "fallback-eval"
        self.validation_ids = ["a", "b", "c"]
        self._write_cohort()
        self._write_arms()
        self._write_fallback_arm()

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
        cohort["cohort_sha256"] = acv.sha256_text(
            acv.canonical_json(acv.cohort_identity(cohort))
        )
        self.cohort_path.write_text(json.dumps(cohort, indent=2))

    @staticmethod
    def _response(tid: str, *, output: bool, cost: float, latency: int, duration=None):
        row = {
            "id": tid,
            "arm": "tuned",
            "model": "model-x",
            "status": "completed",
            "output": f"outputs/{tid}.xlsx" if output else None,
            "coverage_missing_cells": 0,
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
            self._response("a", output=True, cost=0.01, latency=1000),
            self._response("b", output=True, cost=0.01, latency=1000),
            self._response("c", output=False, cost=0.01, latency=1000),
        ]
        values_responses[1]["coverage_missing_cells"] = 1
        values_items = [
            self._item("a", "Sheet-Level Manipulation", status="graded", correct=2, passed=True),
            self._item("b", "Sheet-Level Manipulation", status="graded", correct=1, passed=False),
            self._item("c", "Cell-Level Manipulation", status="missing", correct=0, passed=False),
        ]
        codegen_b = self._response("b", output=True, cost=0.02, latency=2000, duration=100)
        codegen_b["execution_status"] = "output_written"
        codegen_c = self._response("c", output=False, cost=0.02, latency=2000)
        codegen_c.update(
            {
                "execution_status": "rejected_contract",
                "finish_reason": "length",
            }
        )
        codegen_items = [
            self._item("b", "Sheet-Level Manipulation", status="graded", correct=2, passed=True),
            self._item("c", "Cell-Level Manipulation", status="missing", correct=0, passed=False),
        ]
        self._write_arm(self.values_dir, values_responses, values_items)
        self._write_arm(self.codegen_dir, [codegen_b, codegen_c], codegen_items)

    def _write_fallback_arm(self):
        response = self._response("c", output=True, cost=0.03, latency=3000, duration=200)
        response["execution_status"] = "output_written"
        item = self._item("c", "Cell-Level Manipulation", status="graded", correct=2, passed=True)
        self._write_arm(self.fallback_dir, [response], [item])

    def analyze_fallback(self):
        return adf.analyze(
            cohort_path=self.cohort_path,
            values_dir=self.values_dir,
            codegen_dir=self.codegen_dir,
            fallback_dir=self.fallback_dir,
        )

    def test_replaces_only_base_cap_failures_and_adds_cost(self):
        result = self.analyze_fallback()
        self.assertEqual(result["decode_fallback_trigger"]["ids"], ["c"])
        self.assertEqual(result["base_cascade"]["passes"], 2)
        self.assertEqual(result["base_cascade"]["correct_cells"], 4)
        self.assertEqual(result["decode_fallback_cascade"]["passes"], 3)
        self.assertEqual(result["decode_fallback_cascade"]["correct_cells"], 6)
        self.assertEqual(result["deltas"]["passes_decode_fallback_minus_base_cascade"], 1)
        self.assertEqual(result["deltas"]["added_correct_cells"], 2)
        self.assertAlmostEqual(result["cost"]["base_cascade_cost_usd"], 0.07)
        self.assertAlmostEqual(result["cost"]["decode_fallback_additional_cost_usd"], 0.03)
        self.assertAlmostEqual(result["cost"]["decode_fallback_total_cost_usd"], 0.10)
        self.assertAlmostEqual(result["cost"]["marginal_fallback_cost_per_added_pass_usd"], 0.03)
        by_id = {row["id"]: row for row in result["tasks"]}
        self.assertFalse(by_id["b"]["decode_fallback_applied"])
        self.assertTrue(by_id["c"]["decode_fallback_applied"])
        self.assertEqual(by_id["c"]["decode_fallback_correct"], 2)
        self.assertTrue(by_id["c"]["decode_fallback_cascade_pass"])

    def test_fallback_rows_must_exactly_match_cap_failure_set(self):
        path = self.fallback_dir / "tuned" / "responses.jsonl"
        rows = acv.read_jsonl(path)
        extra = dict(rows[0])
        extra["id"] = "extra"
        write_jsonl(path, rows + [extra])
        with self.assertRaisesRegex(ValueError, "cap-failure set"):
            self.analyze_fallback()

    def test_long_valid_script_is_not_a_cap_failure(self):
        path = self.codegen_dir / "tuned" / "responses.jsonl"
        rows = acv.read_jsonl(path)
        for row in rows:
            if row["id"] == "c":
                row["output"] = "outputs/c.xlsx"
        write_jsonl(path, rows)
        with self.assertRaisesRegex(ValueError, "cap-failure set"):
            self.analyze_fallback()


if __name__ == "__main__":
    unittest.main()
