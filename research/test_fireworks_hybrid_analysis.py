"""Offline tests for zero-spend Fireworks hybrid reanalysis."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import analyze_fireworks_hybrid as hybrid


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def item(tid: str, cells: int, correct: int, *, pass_: bool, missing: bool = False) -> dict:
    row = {"id": tid, "type": "Sheet-Level Manipulation", "cells": cells, "correct": correct}
    if missing:
        row["status"] = "missing"
    else:
        row.update({"status": "graded", "pass": pass_, "mismatches": []})
    return row


class HybridAnalysisTests(unittest.TestCase):
    def make_fixture(self, root: Path) -> tuple[Path, Path]:
        values_dir = root / "values"
        codegen_dir = root / "codegen"
        write_json(values_dir / "eval_config.json", {"split_hash": "split", "prompts_sha256": "values"})
        write_json(
            codegen_dir / "eval_config.json",
            {
                "split_hash": "split",
                "prompts_sha256": "codegen",
                "target_rule": "sheet-or-large",
                "large_cell_threshold": 100,
                "selection": {"selected_ids": ["t2", "t3"]},
            },
        )

        tuned_items = [
            item("t1", 10, 10, pass_=True),
            item("t2", 20, 10, pass_=False),
            item("t3", 20, 0, pass_=False, missing=True),
            item("t4", 10, 5, pass_=False),
        ]
        tuned_responses = [
            {"id": "t1", "output": "outputs/t1.xlsx", "coverage_missing_cells": 0, "cost_usd": 0.1, "latency_ms": 1000},
            {"id": "t2", "output": "outputs/t2.xlsx", "coverage_missing_cells": 2, "cost_usd": 0.1, "latency_ms": 1000},
            {"id": "t3", "coverage_missing_cells": None, "cost_usd": 0.1, "latency_ms": 1000},
            {"id": "t4", "output": "outputs/t4.xlsx", "coverage_missing_cells": 0, "cost_usd": 0.1, "latency_ms": 1000},
        ]
        base_items = [item(tid, cells, 0, pass_=False, missing=True) for tid, cells in (("t1", 10), ("t2", 20), ("t3", 20), ("t4", 10))]
        base_responses = [{"id": tid, "cost_usd": 0.01, "latency_ms": 100} for tid in ("t1", "t2", "t3", "t4")]
        for arm, items, responses in (
            ("base", base_items, base_responses),
            ("tuned", tuned_items, tuned_responses),
        ):
            write_json(values_dir / arm / "scored_items.json", {"summary": {}, "items": items})
            write_jsonl(values_dir / arm / "responses.jsonl", responses)

        cg_tuned_items = [
            item("t2", 20, 20, pass_=True),
            item("t3", 20, 20, pass_=True),
        ]
        cg_base_items = [
            item("t2", 20, 0, pass_=False, missing=True),
            item("t3", 20, 0, pass_=False, missing=True),
        ]
        for arm, items in (("base", cg_base_items), ("tuned", cg_tuned_items)):
            responses = [
                {"id": row["id"], "execution_status": "output_written", "cost_usd": 0.5, "latency_ms": 5000}
                for row in items
            ]
            write_json(codegen_dir / arm / "scored_items.json", {"summary": {}, "items": items})
            write_jsonl(codegen_dir / arm / "responses.jsonl", responses)
        return values_dir, codegen_dir

    def test_fallback_uses_contract_evidence_without_new_inference(self):
        with tempfile.TemporaryDirectory() as td:
            values_dir, codegen_dir = self.make_fixture(Path(td))
            result = hybrid.analyze(values_dir, codegen_dir)

        self.assertEqual(result["integrity"]["values_task_count"], 4)
        self.assertEqual(result["integrity"]["codegen_task_count"], 2)
        baseline = result["strategies"]["values_tuned_all"]
        self.assertEqual(baseline["summary"]["pass_count"], 1)
        self.assertEqual(baseline["summary"]["cell_accuracy"], 0.4167)

        missing = result["strategies"]["fallback_missing_output_values_tuned__codegen_tuned"]
        self.assertEqual(missing["summary"]["pass_count"], 2)
        self.assertEqual(missing["summary"]["cell_accuracy"], 0.75)
        self.assertEqual(missing["codegen_task_ids"], ["t3"])
        self.assertAlmostEqual(missing["usage_derived_cost_usd"], 0.9)

        missing_cells = result["strategies"][
            "fallback_missing_or_missing_cells_values_tuned__codegen_tuned"
        ]
        self.assertEqual(missing_cells["summary"]["pass_count"], 3)
        self.assertEqual(missing_cells["summary"]["cell_accuracy"], 0.9167)
        self.assertEqual(missing_cells["codegen_task_ids"], ["t2", "t3"])
        self.assertAlmostEqual(missing_cells["usage_derived_cost_usd"], 1.4)
        self.assertEqual(
            missing_cells["paired_vs_values_tuned_all"]["strategy_only"],
            2,
        )

        route = result["strategies"]["route_values_tuned__codegen_tuned"]
        self.assertEqual(route["summary"]["pass_count"], 3)
        self.assertAlmostEqual(route["usage_derived_cost_usd"], 1.2)

    def test_validation_rejects_codegen_ids_outside_config(self):
        with tempfile.TemporaryDirectory() as td:
            values_dir, codegen_dir = self.make_fixture(Path(td))
            config_path = codegen_dir / "eval_config.json"
            config = json.loads(config_path.read_text())
            config["selection"]["selected_ids"] = ["t2"]
            config_path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                hybrid.analyze(values_dir, codegen_dir)


if __name__ == "__main__":
    unittest.main()
