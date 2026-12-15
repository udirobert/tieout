"""Offline tests for deterministic codegen decode-strategy analysis."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import analyze_cascade_validation as acv
import analyze_codegen_decode_strategies as ads


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


class DecodeStrategyAnalysisTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cohort_path = self.tmp / "cohort.json"
        self.values_dir = self.tmp / "values-eval"
        self.max_dir = self.tmp / "max-eval"
        self.high_cap_dir = self.tmp / "high-cap-eval"
        self.high_controls_dir = self.tmp / "high-controls-eval"
        self.validation_ids = ["a", "b", "c"]
        self._write_cohort()
        self._write_values()
        self._write_max()
        self._write_high()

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
    def _response(tid, *, output, cost, finish="stop", status="output_written", duration=10):
        row = {
            "id": tid,
            "arm": "tuned",
            "model": "model-x",
            "status": "completed",
            "output": f"outputs/{tid}.xlsx" if output else None,
            "coverage_missing_cells": 0,
            "cost_usd": cost,
            "latency_ms": 1000,
            "execution_status": status,
            "finish_reason": finish,
            "usage": {"completion_tokens": 10, "completion_tokens_details": {"reasoning_tokens": 2}},
        }
        if status != "rejected_contract":
            row["execution_duration_ms"] = duration
        return row

    @staticmethod
    def _item(tid, kind, *, status, correct, passed=False):
        item = {"id": tid, "type": kind, "status": status, "cells": 2, "correct": correct}
        if status == "graded":
            item["pass"] = passed
        return item

    def _write_arm(self, root, responses, items):
        arm = root / "tuned"
        arm.mkdir(parents=True, exist_ok=True)
        write_jsonl(arm / "responses.jsonl", responses)
        (arm / "scored_items.json").write_text(json.dumps({"items": items}, indent=2))

    def _write_values(self):
        responses = [
            self._response("a", output=True, cost=0.01, duration=None),
            self._response("b", output=False, cost=0.01, duration=None),
            self._response("c", output=False, cost=0.01, duration=None),
        ]
        for row in responses:
            row.pop("execution_status", None)
            row.pop("finish_reason", None)
        items = [
            self._item("a", "Sheet-Level Manipulation", status="graded", correct=2, passed=True),
            self._item("b", "Sheet-Level Manipulation", status="missing", correct=0),
            self._item("c", "Cell-Level Manipulation", status="missing", correct=0),
        ]
        self._write_arm(self.values_dir, responses, items)

    def _write_max(self):
        b = self._response("b", output=False, cost=0.01, finish="length", status="rejected_contract")
        c = self._response("c", output=True, cost=0.01)
        items = [
            self._item("b", "Sheet-Level Manipulation", status="missing", correct=0),
            self._item("c", "Cell-Level Manipulation", status="graded", correct=2, passed=True),
        ]
        self._write_arm(self.max_dir, [b, c], items)

    def _write_high(self):
        b = self._response("b", output=True, cost=0.02)
        c = self._response("c", output=False, cost=0.02, finish="length", status="rejected_contract")
        self._write_arm(
            self.high_cap_dir,
            [b],
            [self._item("b", "Sheet-Level Manipulation", status="graded", correct=2, passed=True)],
        )
        self._write_arm(
            self.high_controls_dir,
            [c],
            [self._item("c", "Cell-Level Manipulation", status="missing", correct=0)],
        )

    def analyze(self):
        return ads.analyze(
            cohort_path=self.cohort_path,
            values_dir=self.values_dir,
            max_codegen_dir=self.max_dir,
            high_cap_dir=self.high_cap_dir,
            high_controls_dir=self.high_controls_dir,
        )

    def test_reconstructs_bidirectional_fallbacks_and_costs(self):
        result = self.analyze()
        self.assertEqual(result["coverage"]["max_cap_failure_ids"], ["b"])
        self.assertEqual(result["coverage"]["high_cap_failure_ids"], ["c"])
        strategies = result["strategies"]
        self.assertEqual(strategies["max_only"]["codegen_on_triggered"]["passes"], 1)
        self.assertEqual(strategies["high_first"]["codegen_on_triggered"]["passes"], 1)
        self.assertEqual(strategies["max_then_high"]["codegen_on_triggered"]["passes"], 2)
        self.assertEqual(strategies["high_then_max"]["codegen_on_triggered"]["passes"], 2)
        self.assertAlmostEqual(strategies["max_only"]["codegen_on_triggered"]["cost_usd"], 0.02)
        self.assertAlmostEqual(strategies["high_first"]["codegen_on_triggered"]["cost_usd"], 0.04)
        self.assertAlmostEqual(strategies["max_then_high"]["codegen_on_triggered"]["cost_usd"], 0.04)
        self.assertAlmostEqual(strategies["high_then_max"]["codegen_on_triggered"]["cost_usd"], 0.05)
        self.assertEqual(strategies["max_then_high"]["broad_values_first_cascade"]["passes"], 3)
        by_id = {row["id"]: row for row in result["tasks"]}
        self.assertEqual(by_id["b"]["strategies"]["max_then_high"]["invocations"], ["max", "high"])
        self.assertEqual(by_id["c"]["strategies"]["high_then_max"]["invocations"], ["high", "max"])

    def test_high_artifacts_must_match_expected_coverage(self):
        path = self.high_controls_dir / "tuned" / "responses.jsonl"
        rows = acv.read_jsonl(path)
        write_jsonl(path, [])
        with self.assertRaisesRegex(ValueError, "control responses"):
            self.analyze()
        write_jsonl(path, rows)


if __name__ == "__main__":
    unittest.main()
