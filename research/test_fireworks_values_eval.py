"""Offline tests for the paired Fireworks values evaluator."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

import evaluate_fireworks_values as ev
import sb_split
from evaluate import score
from sb import load_dataset


def make_dataset(directory: Path, n: int = 4) -> tuple[Path, list[dict]]:
    dataset_dir = directory / "dataset"
    dataset_dir.mkdir(parents=True)
    items = []
    for i in range(n):
        tid = f"t{i}"
        spreadsheet_path = f"spreadsheet/{tid}"
        folder = dataset_dir / spreadsheet_path
        folder.mkdir(parents=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        ws["A1"] = 0
        wb.save(folder / f"1_{tid}_init.xlsx")
        ws["A1"] = 1
        wb.save(folder / f"1_{tid}_golden.xlsx")
        items.append({
            "id": tid,
            "instruction": "Set A1 to the required value.",
            "instruction_type": "Cell-Level Manipulation",
            "spreadsheet_path": spreadsheet_path,
            "answer_position": "A1",
            "answer_sheet": "Sheet1",
            "data_position": "A1:A1",
        })
    (dataset_dir / "dataset.json").write_text(json.dumps(items, indent=2))
    return dataset_dir, items


class FireworksValuesEvalTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir, _raw_items = make_dataset(self.tmp)
        self.items = load_dataset(self.dataset_dir)
        self.split = sb_split.build_split_file(self.dataset_dir, seed=7)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_select_tasks_restricts_ids_to_frozen_part(self):
        tasks, split = ev.select_tasks(self.split_path, self.dataset_dir, part="holdout")
        self.assertEqual([task["id"] for task in tasks], self.split["holdout_ids"])
        self.assertTrue(split["split_hash"].startswith("sha256:"))
        self.assertEqual(len(split["holdout_ids"]), len(self.split["holdout_ids"]))
        train_id = self.split["train_ids"][0]
        with self.assertRaises(ValueError):
            ev.select_tasks(self.split_path, self.dataset_dir, part="holdout", ids=train_id)
        holdout_id = self.split["holdout_ids"][0]
        one, _ = ev.select_tasks(self.split_path, self.dataset_dir, part="holdout", ids=holdout_id)
        self.assertEqual([task["id"] for task in one], [holdout_id])

    def test_cost_upper_bound_accounts_for_both_arms_and_hard_output_cap(self):
        tasks = [{"id": "a"}, {"id": "b"}]
        prompts = {
            "a": {"chars": 100},
            "b": {"chars": 300},
        }
        estimate = ev.estimate_upper_bound(
            tasks,
            prompts,
            [{"key": "base"}, {"key": "tuned"}],
            max_completion_tokens=6000,
            contingency=0.2,
        )
        self.assertEqual(estimate["input_upper_tokens"], 800)
        self.assertEqual(estimate["output_upper_tokens"], 24000)
        expected = (800 * ev.INPUT_USD_PER_MTOK + 24000 * ev.OUTPUT_USD_PER_MTOK) / 1_000_000
        self.assertAlmostEqual(estimate["upper_cost_usd"], expected)
        self.assertAlmostEqual(estimate["upper_cost_with_contingency_usd"], expected * 1.2)

    def test_process_response_writes_workbook_and_format_metrics(self):
        task = self.items[0]
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        record = {
            "id": task["id"],
            "status": "completed",
            "content": '{"cells":[{"cell":"A1","value":1}]}',
        }
        result = ev.process_response_record(record, task, arm_dir)
        self.assertEqual(result["parse_status"], "ok")
        self.assertTrue(result["canonical_schema_valid"])
        self.assertTrue(result["canonical_exact"])
        self.assertTrue(result["exact_graded_coverage"])
        self.assertEqual(result["coverage_missing_cells"], 0)
        self.assertTrue((arm_dir / "outputs" / f"{task['id']}.xlsx").exists())

    def test_process_response_parse_error_leaves_no_output(self):
        task = self.items[0]
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        record = {"id": task["id"], "status": "completed", "content": "not json"}
        result = ev.process_response_record(record, task, arm_dir)
        self.assertEqual(result["parse_status"], "parse_error")
        self.assertFalse((arm_dir / "outputs" / f"{task['id']}.xlsx").exists())

    def test_predictions_score_pass_and_missing_as_zero(self):
        tasks = self.items[:2]
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        good = ev.process_response_record(
            {"id": tasks[0]["id"], "status": "completed", "content": '{"cells":[{"cell":"A1","value":1}]}'},
            tasks[0],
            arm_dir,
        )
        predictions = ev.write_predictions(tasks, [good], arm_dir)
        self.assertEqual(predictions[0]["status"], "ok")
        self.assertEqual(predictions[1]["status"], "missing_response")
        summary, items = score(
            predictions,
            tasks,
            recalc=False,
            oracle=False,
            predictions_path=arm_dir / "predictions.jsonl",
        )
        self.assertEqual(summary["pass_rate"], 0.5)
        self.assertEqual(summary["cell_accuracy"], 0.5)
        self.assertEqual(len(items), 2)

    def test_score_all_builds_paired_comparison(self):
        tasks = self.items[:1]
        out_dir = self.tmp / "eval"
        base_dir = out_dir / "base"
        tuned_dir = out_dir / "tuned"
        for directory in (base_dir / "outputs", tuned_dir / "outputs"):
            directory.mkdir(parents=True)
        base_record = ev.process_response_record(
            {"id": tasks[0]["id"], "status": "completed", "content": '{"cells":[{"cell":"A1","value":1}]}'},
            tasks[0],
            base_dir,
        )
        tuned_record = ev.process_response_record(
            {"id": tasks[0]["id"], "status": "completed", "content": '{"cells":[{"cell":"A1","value":0}]}'},
            tasks[0],
            tuned_dir,
        )
        ev.append_jsonl(base_dir / "responses.jsonl", base_record)
        ev.append_jsonl(tuned_dir / "responses.jsonl", tuned_record)
        result = ev.score_all(
            tasks,
            [{"key": "base", "model": "base"}, {"key": "tuned", "model": "tuned"}],
            out_dir,
        )
        self.assertEqual(result["arms"]["base"]["benchmark"]["pass_rate"], 1.0)
        self.assertEqual(result["arms"]["tuned"]["benchmark"]["pass_rate"], 0.0)
        self.assertEqual(result["comparison"]["paired"]["base_only"], 1)
        self.assertEqual(result["comparison"]["pass_rate_delta_tuned_minus_base"], -1.0)
        self.assertTrue((out_dir / "comparison.json").exists())
        for arm in ("base", "tuned"):
            scored_path = out_dir / arm / "scored_items.json"
            self.assertTrue(scored_path.exists())
            scored = json.loads(scored_path.read_text())
            self.assertEqual([item["id"] for item in scored["items"]], [tasks[0]["id"]])
            self.assertIn("pass", scored["items"][0])

    def test_usage_cost_uses_cached_input_rate(self):
        cost = ev.usage_cost_usd({
            "prompt_tokens": 1_000_000,
            "completion_tokens": 1_000_000,
            "prompt_tokens_details": {"cached_tokens": 500_000},
        })
        self.assertAlmostEqual(cost, 0.15 * 0.5 + 0.03 * 0.5 + 0.50)

    def test_dry_run_prints_plan_without_writing_config(self):
        args = [
            "--dataset-dir", str(self.dataset_dir),
            "--split", str(self.split_path),
            "--part", "holdout",
            "--out-dir", str(self.tmp / "eval"),
        ]
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = ev.main(args)
        self.assertEqual(code, 0)
        text = stdout.getvalue()
        self.assertIn("dry run; no network calls", text)
        self.assertIn("max_completion_tokens=6000", text)
        self.assertFalse((self.tmp / "eval" / "eval_config.json").exists())

    def test_response_record_extracts_usage_and_reasoning_hash_only(self):
        task = self.items[0]
        message = SimpleNamespace(content='{"cells":[]}', reasoning_content="hidden reasoning")
        choice = SimpleNamespace(message=message, finish_reason="stop")
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        response = SimpleNamespace(choices=[choice], usage=usage)
        record = ev.response_record(response, task, {"key": "base", "model": "m"}, 12)
        self.assertEqual(record["reasoning_chars"], len("hidden reasoning"))
        self.assertNotIn("hidden reasoning", json.dumps(record))
        self.assertEqual(record["usage"]["prompt_tokens"], 10)
        self.assertAlmostEqual(record["cost_usd"], (10 * 0.15 + 5 * 0.50) / 1_000_000)


if __name__ == "__main__":
    unittest.main()
