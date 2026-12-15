"""Offline tests for the paired Fireworks codegen evaluator."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

import evaluate_fireworks_codegen as cg
import fireworks_smi
import sb_split
from evaluate import score
from sb import load_dataset


def script_for_value(value: int, *, summary: bool = True) -> str:
    lines = [
        "import json",
        "import openpyxl",
        "wb = openpyxl.load_workbook(INIT_XLSX)",
        "ws = wb['Sheet1']",
        f"ws['A1'] = {value}",
        "wb.save(OUT_XLSX)",
    ]
    if summary:
        lines.append("print('SUMMARY_JSON=' + json.dumps({'status': 'ok'}))")
    return "```python\n" + "\n".join(lines) + "\n```"


def make_dataset(directory: Path) -> tuple[Path, list[dict]]:
    dataset_dir = directory / "dataset"
    dataset_dir.mkdir(parents=True)
    specs = []
    for i in range(4):
        if i < 2:
            kind = "Sheet-Level Manipulation"
            answer = "A1:A1"
            name = f"sheet{i}"
        elif i == 2:
            kind = "Cell-Level Manipulation"
            answer = "A1:A1"
            name = "smallcell"
        else:
            kind = "Cell-Level Manipulation"
            answer = "A1:A101"
            name = "largecell"
        specs.append((name, kind, answer))
    items = []
    for tid, kind, answer in specs:
        spreadsheet_path = f"spreadsheet/{tid}"
        folder = dataset_dir / spreadsheet_path
        folder.mkdir(parents=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        for row in range(1, 102):
            ws.cell(row=row, column=1).value = 0
        wb.save(folder / f"1_{tid}_init.xlsx")
        for row in range(1, 102):
            ws.cell(row=row, column=1).value = 1
        wb.save(folder / f"1_{tid}_golden.xlsx")
        items.append({
            "id": tid,
            "instruction": "Set graded cells to the required values.",
            "instruction_type": kind,
            "spreadsheet_path": spreadsheet_path,
            "answer_position": answer,
            "answer_sheet": "Sheet1",
            "data_position": "A1:A101",
        })
    (dataset_dir / "dataset.json").write_text(json.dumps(items, indent=2))
    return dataset_dir, items


class FireworksCodegenEvalTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir, _raw_items = make_dataset(self.tmp)
        self.items = load_dataset(self.dataset_dir)
        self.split = sb_split.build_split_file(self.dataset_dir, seed=7)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_sheet_or_large_rule_uses_metadata_not_golden_values(self):
        selected, _split, metadata = cg.select_tasks(
            self.split_path,
            self.dataset_dir,
            part="train",
            target_rule="sheet-or-large",
        )
        by_id = {task["id"]: task for task in self.items}
        self.assertTrue(selected)
        for task in selected:
            is_sheet = task["instruction_type"].startswith("Sheet")
            self.assertTrue(is_sheet or task["id"] == "largecell")
        self.assertNotIn("smallcell", {task["id"] for task in selected})
        self.assertEqual(metadata["selected_count"], len(selected))
        small = next(task for task in self.items if task["id"] == "smallcell")
        if small["id"] in self.split["train_ids"]:
            with self.assertRaises(ValueError):
                cg.select_tasks(
                    self.split_path,
                    self.dataset_dir,
                    part="train",
                    ids="smallcell",
                    target_rule="sheet-or-large",
                )

    def test_process_response_executes_valid_script_and_scores_output(self):
        task = next(task for task in self.items if task["id"] == "smallcell")
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        record = {"id": task["id"], "status": "completed", "content": script_for_value(1)}
        result = cg.process_response_record(record, task, arm_dir, max_script_chars=24000)
        self.assertEqual(result["execution_status"], "output_written")
        self.assertTrue(result["script_static_valid"])
        self.assertTrue(result["contract_exact"])
        self.assertTrue(result["sanity_pass"])
        self.assertEqual(result["summary_status"], "ok")
        self.assertTrue((arm_dir / "outputs" / f"{task['id']}.xlsx").exists())
        predictions = cg.write_predictions([task], [result], arm_dir)
        summary, _items = score(
            predictions,
            [task],
            recalc=False,
            oracle=False,
            predictions_path=arm_dir / "predictions.jsonl",
        )
        self.assertEqual(summary["pass_rate"], 1.0)

    def test_process_response_rejects_non_script_contract(self):
        task = self.items[0]
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        record = {"id": task["id"], "status": "completed", "content": "I cannot help."}
        result = cg.process_response_record(record, task, arm_dir, max_script_chars=24000)
        self.assertEqual(result["execution_status"], "rejected_contract")
        self.assertEqual(result["script_static_error"], "unsafe_or_invalid_script")
        self.assertFalse((arm_dir / "outputs" / f"{task['id']}.xlsx").exists())

    def test_missing_summary_marker_is_rejected_before_execution(self):
        task = next(task for task in self.items if task["id"] == "smallcell")
        arm_dir = self.tmp / "arm"
        (arm_dir / "outputs").mkdir(parents=True)
        record = {
            "id": task["id"],
            "status": "completed",
            "content": script_for_value(1, summary=False),
        }
        result = cg.process_response_record(record, task, arm_dir, max_script_chars=24000)
        self.assertEqual(result["execution_status"], "rejected_contract")
        self.assertEqual(result["script_static_error"], "missing_summary_marker")
        predictions = cg.write_predictions([task], [result], arm_dir)
        self.assertNotIn("output", predictions[0])
        summary, _items = score(
            predictions,
            [task],
            recalc=False,
            oracle=False,
            predictions_path=arm_dir / "predictions.jsonl",
        )
        self.assertEqual(summary["pass_rate"], 0.0)

    def test_score_all_builds_paired_comparison(self):
        task = next(task for task in self.items if task["id"] == "smallcell")
        tasks = [task]
        out_dir = self.tmp / "eval"
        base_dir = out_dir / "base"
        tuned_dir = out_dir / "tuned"
        for directory in (base_dir / "outputs", tuned_dir / "outputs"):
            directory.mkdir(parents=True)
        base_record = cg.process_response_record(
            {"id": task["id"], "status": "completed", "content": script_for_value(1)},
            task,
            base_dir,
            max_script_chars=24000,
        )
        tuned_record = cg.process_response_record(
            {"id": task["id"], "status": "completed", "content": script_for_value(0)},
            task,
            tuned_dir,
            max_script_chars=24000,
        )
        cg.shared.append_jsonl(base_dir / "responses.jsonl", base_record)
        cg.shared.append_jsonl(tuned_dir / "responses.jsonl", tuned_record)
        result = cg.score_all(
            tasks,
            [{"key": "base", "model": "base"}, {"key": "tuned", "model": "tuned"}],
            out_dir,
        )
        self.assertEqual(result["arms"]["base"]["benchmark"]["pass_rate"], 1.0)
        self.assertEqual(result["arms"]["tuned"]["benchmark"]["pass_rate"], 0.0)
        self.assertEqual(result["comparison"]["paired"]["base_only"], 1)
        self.assertEqual(
            result["comparison"]["paired_strict_missing_as_failure"]["base_only"], 1
        )
        self.assertEqual(
            result["comparison"]["output_completion_paired"]["both_output"], 1
        )
        self.assertEqual(result["comparison"]["paired_strict_mcnemar_p"], 1.0)
        self.assertEqual(result["comparison"]["pass_rate_delta_tuned_minus_base"], -1.0)
        self.assertTrue((out_dir / "comparison.json").exists())
        self.assertTrue((base_dir / "scored_items.json").exists())

    def test_dry_run_prints_plan_without_writing_config(self):
        train_sheet = next(tid for tid in self.split["train_ids"] if tid.startswith("sheet"))
        args = [
            "--dataset-dir", str(self.dataset_dir),
            "--split", str(self.split_path),
            "--part", "train",
            "--ids", train_sheet,
            "--target-rule", "sheet-or-large",
            "--out-dir", str(self.tmp / "eval"),
        ]
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = cg.main(args)
        self.assertEqual(code, 0)
        text = stdout.getvalue()
        self.assertIn("dry run; no network calls", text)
        self.assertIn("max_completion_tokens=12000", text)
        self.assertIn("sheet-or-large", text)
        self.assertFalse((self.tmp / "eval" / "eval_config.json").exists())

    def test_execute_requires_approval_quote_before_network(self):
        train_sheet = next(tid for tid in self.split["train_ids"] if tid.startswith("sheet"))
        args = [
            "--dataset-dir", str(self.dataset_dir),
            "--split", str(self.split_path),
            "--part", "train",
            "--ids", train_sheet,
            "--out-dir", str(self.tmp / "eval"),
            "--execute",
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            code = cg.main(args)
        self.assertEqual(code, 2)
        self.assertFalse((self.tmp / "eval" / "eval_config.json").exists())


class FireworksSmiHelperTests(unittest.TestCase):
    def test_model_resource_accepts_ids_and_full_resources(self):
        self.assertEqual(
            fireworks_smi.model_resource("papajams", "adapter-1"),
            "accounts/papajams/models/adapter-1",
        )
        full = "accounts/other/models/adapter-1"
        self.assertEqual(fireworks_smi.model_resource("papajams", full), full)

    def test_deployed_id_uses_trailing_resource_segment(self):
        self.assertEqual(
            fireworks_smi.deployed_id("accounts/papajams/deployedModels/abc123"),
            "abc123",
        )


if __name__ == "__main__":
    unittest.main()
