"""Tests for the train-only codegen SFT sampling/building utilities."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

import build_codegen_sft
import codegen_sft
import sample_codegen_sft
import sb_split
import train_codegen_lora_fireworks as codegen_trainer
from sb import load_dataset


def make_dataset(directory: Path, n_cell: int = 8, n_sheet: int = 4) -> Path:
    dataset_dir = directory / "dataset"
    dataset_dir.mkdir(parents=True)
    items = []
    for prefix, kind, count in (
        ("c", "Cell-Level Manipulation", n_cell),
        ("s", "Sheet-Level Manipulation", n_sheet),
    ):
        for i in range(count):
            tid = f"{prefix}{i}"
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
                "instruction_type": kind,
                "spreadsheet_path": spreadsheet_path,
                "answer_position": "A1",
                "answer_sheet": "Sheet1",
                "data_position": "A1:A1",
            })
    (dataset_dir / "dataset.json").write_text(json.dumps(items, indent=2))
    return dataset_dir


CORRECT_CODE = """import openpyxl
wb = openpyxl.load_workbook(INIT_XLSX)
ws = wb["Sheet1"]
ws["A1"] = 1
wb.save(OUT_XLSX)
print('SUMMARY_JSON={"status":"ok","notes":"done"}')
"""

WRONG_CODE = CORRECT_CODE.replace('ws["A1"] = 1', 'ws["A1"] = 2')

BRANCHED_CODE = """import openpyxl
try:
    wb = openpyxl.load_workbook(INIT_XLSX)
    ws = wb["Sheet1"]
    ws["A1"] = 1
    wb.save(OUT_XLSX)
    print('SUMMARY_JSON={"status":"ok","notes":"done"}')
except Exception:
    print('SUMMARY_JSON={"status":"error","notes":"failed"}')
"""


def fenced(code: str) -> str:
    return f"```python\n{code.strip()}\n```"


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
    return path


class CanonicalCodegenTests(unittest.TestCase):
    def test_canonical_script_completion_normalizes_and_roundtrips(self):
        canonical, code, error = codegen_sft.canonical_script_completion(fenced(CORRECT_CODE))
        self.assertIsNone(error)
        self.assertEqual(code, CORRECT_CODE.strip())
        self.assertEqual(canonical, fenced(CORRECT_CODE))
        roundtrip, roundtrip_error = codegen_sft.script_from_completion(canonical)
        self.assertIsNone(roundtrip_error)
        self.assertEqual(roundtrip, code)

    def test_canonical_script_completion_allows_branched_summary_prints(self):
        code = (
            "import openpyxl\n"
            "try:\n"
            "    wb = openpyxl.load_workbook(INIT_XLSX)\n"
            "    wb.save(OUT_XLSX)\n"
            "    print('SUMMARY_JSON={\"status\":\"ok\"}')\n"
            "except Exception:\n"
            "    print('SUMMARY_JSON={\"status\":\"error\"}')"
        )
        _canonical, parsed, error = codegen_sft.canonical_script_completion(fenced(code))
        self.assertIsNone(error)
        self.assertEqual(parsed, code)

    def test_canonical_script_completion_rejects_unsafe_or_malformed_scripts(self):
        cases = {
            "empty_script": "",
            "unsafe_or_invalid_script": fenced("import os\nprint('SUMMARY_JSON={}')"),
            "missing_summary_marker": fenced("x = INIT_XLSX\ny = OUT_XLSX\nprint('hello')"),
            "missing_required_workbook_refs": fenced("x = 1\nprint('SUMMARY_JSON={}')"),
            "too_long": fenced("x = INIT_XLSX\ny = OUT_XLSX\n" + "#" * 200 + "\nprint('SUMMARY_JSON={}')"),
        }
        for expected, raw in cases.items():
            with self.subTest(expected=expected):
                _canonical, _code, error = codegen_sft.canonical_script_completion(raw, max_chars=120)
                self.assertEqual(error, expected)

    def test_canonical_input_excludes_mutable_skill_fragments(self):
        task = {
            "id": "x",
            "instruction": "Set the date in A1.",
            "instruction_type": "Cell-Level Manipulation",
            "answer_sheet": "Sheet1",
            "answer_position": "A1",
        }
        with mock.patch.object(codegen_sft, "graded_refs", return_value=["Sheet1!A1"]), mock.patch.object(
            codegen_sft, "serialize_task_workbook", return_value="workbook"
        ):
            system, prompt = codegen_sft.canonical_codegen_input(task)
        self.assertNotIn("Domain Skill", system)
        self.assertNotIn("Domain Skill", prompt)
        self.assertIn("single Python script", prompt)


class CodegenExecutionAndSelectionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir = make_dataset(self.tmp)
        self.split = sb_split.build_split_file(self.dataset_dir, seed=7)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")
        self.train_cell = next(t for t in self.split["train_ids"] if t.startswith("c"))
        self.train_sheet = next(t for t in self.split["train_ids"] if t.startswith("s"))
        self.holdout_cell = next(t for t in self.split["holdout_ids"] if t.startswith("c"))
        self.tasks = {task["id"]: task for task in load_dataset(self.dataset_dir)}

    def tearDown(self):
        self._tmp.cleanup()

    def test_execute_and_verify_script_accepts_exact_train_golden_match(self):
        task = self.tasks[self.train_cell]
        meta, error = codegen_sft.execute_and_verify_script(
            task, CORRECT_CODE, self.tmp / "verify-good"
        )
        self.assertIsNone(error)
        self.assertEqual(meta["graded_cells"], 1)
        self.assertTrue(meta["output_sha256"])

        _meta, error = codegen_sft.execute_and_verify_script(
            task, WRONG_CODE, self.tmp / "verify-wrong"
        )
        self.assertEqual(error, "golden_mismatch")

        no_output_code = (
            "x = INIT_XLSX\n"
            "y = OUT_XLSX\n"
            "print('SUMMARY_JSON={\"status\":\"ok\"}')"
        )
        _meta, error = codegen_sft.execute_and_verify_script(
            task, no_output_code, self.tmp / "verify-no-output"
        )
        self.assertTrue((error or "").startswith("executor_"))

    def test_selection_refuses_holdout_or_outside_group_ids(self):
        with self.assertRaises(ValueError) as holdout:
            codegen_sft.select_codegen_tasks(
                self.split_path,
                self.dataset_dir,
                target_group="all-train",
                ids=self.holdout_cell,
            )
        self.assertIn("outside the frozen train split", str(holdout.exception))

        with mock.patch.object(
            codegen_sft,
            "values_exclusion_by_id",
            return_value={self.train_cell: "too_long"},
        ):
            with self.assertRaises(ValueError) as outside:
                codegen_sft.select_codegen_tasks(
                    self.split_path,
                    self.dataset_dir,
                    target_group="values-excluded",
                    ids=self.train_sheet,
                )
            self.assertIn("outside target group", str(outside.exception))
            tasks, meta = codegen_sft.select_codegen_tasks(
                self.split_path,
                self.dataset_dir,
                target_group="values-excluded",
            )
            self.assertEqual([task["id"] for task in tasks], [self.train_cell])
            self.assertEqual(meta["selected_count"], 1)

        with mock.patch.object(
            codegen_sft,
            "values_exclusion_by_id",
            return_value={self.train_cell: "too_long"},
        ), mock.patch.object(
            codegen_sft,
            "graded_change_count",
            side_effect=lambda task: 0 if task["id"] == self.train_cell else 1,
        ):
            tasks, meta = codegen_sft.select_codegen_tasks(
                self.split_path,
                self.dataset_dir,
                target_group="values-excluded",
            )
            self.assertEqual(tasks, [])
            self.assertEqual(meta["unchanged_excluded_ids"], [self.train_cell])

    def codegen_record(self, tid: str, kind: str, completion: str, **overrides) -> dict:
        system, prompt = codegen_sft.canonical_codegen_input(self.tasks[tid])
        record = {
            "id": tid,
            "kind": kind,
            "path": "codegen",
            "system": system,
            "prompt": prompt,
            "completion": completion,
            "sample_idx": 0,
            "latency_s": 0.1,
            "in_tokens": 10,
            "out_tokens": 5,
            "cost_usd": 0.001,
            "input_contract": codegen_sft.CODEGEN_INPUT_CONTRACT,
            "output_contract": codegen_sft.CODEGEN_OUTPUT_CONTRACT,
            "target_group": "all-train",
        }
        record.update(overrides)
        return record

    def test_builder_validates_executes_dedupes_and_exports(self):
        good = fenced(CORRECT_CODE)
        rows = [
            self.codegen_record(self.train_cell, "cell-level", good),
            self.codegen_record(self.train_cell, "cell-level", good, sample_idx=1),
            self.codegen_record(self.train_cell, "cell-level", fenced(WRONG_CODE), sample_idx=2),
            self.codegen_record(self.train_cell, "cell-level", good, sample_idx=3, prompt="stale prompt"),
        ]
        traj_path = write_jsonl(self.tmp / "codegen_trajectories.jsonl", rows)
        out_dir = self.tmp / "built"
        manifest = build_codegen_sft.build(
            traj_path,
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            target_group="all-train",
            min_target_coverage=0.0,
        )
        self.assertEqual(manifest["kept"], 1)
        self.assertEqual(manifest["kept_task_ids"], [self.train_cell])
        self.assertEqual(manifest["rejected"]["duplicate_script"], 1)
        self.assertEqual(manifest["rejected"]["reverify_golden_mismatch"], 1)
        self.assertEqual(manifest["rejected"]["stale_input"], 1)
        self.assertEqual(
            manifest["outputs"]["fireworks_jsonl"]["sha256"],
            codegen_sft.sha256_file(out_dir / "fireworks_sft.jsonl"),
        )
        self.assertTrue(manifest["readiness"]["ready"])
        fw_rows = [json.loads(line) for line in (out_dir / "fireworks_sft.jsonl").read_text().splitlines()]
        self.assertEqual(len(fw_rows), 1)
        messages = fw_rows[0]["messages"]
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant"])
        self.assertEqual(messages[2]["content"], good)
        self.assertIn("SUMMARY_JSON", messages[2]["content"])
        self.assertNotIn("Domain Skill", messages[1]["content"])

        validated_manifest, _split, trainer_rows = codegen_trainer.validate_assets(
            out_dir / "fireworks_sft.jsonl",
            out_dir / "manifest.json",
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            sft_path=out_dir / "sft_train.jsonl",
        )
        self.assertEqual(validated_manifest["kept"], len(trainer_rows))
        args = argparse.Namespace(
            base_model=codegen_trainer.DEFAULT_BASE_MODEL,
            python="",
            cookbook_dir=str(self.tmp / "cookbook"),
            lora_rank=16,
            max_seq_len=32768,
            epochs=1,
            batch_size=8,
            learning_rate=1e-4,
            log_path=str(self.tmp / "logs"),
            tokenizer_model="",
            output_model_id="",
        )
        cmd = codegen_trainer.build_command(args, out_dir / "fireworks_sft.jsonl", python="/venv/python")
        self.assertEqual(cmd[:3], ["/venv/python", "-m", "examples.sft.train_sft_serverless"])
        self.assertEqual(cmd[cmd.index("--training-tier") + 1], "free")

    def test_reverify_saved_contract_rows_recovers_valid_branched_script(self):
        task = self.tasks[self.train_cell]
        prompts = sample_codegen_sft.render_prompts([task])
        out_dir = self.tmp / "reverify-out"
        out_dir.mkdir()
        raw = fenced(BRANCHED_CODE)
        row = {
            "id": self.train_cell,
            "sample_idx": 0,
            "status": "rejected_contract",
            "reason": "summary_marker_count",
            "content": raw,
            "content_sha256": sample_codegen_sft.sha256_text(raw),
            "prompt_sha256": prompts[self.train_cell]["sha256"],
            "latency_ms": 10,
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            "cost_usd": 0.001,
        }
        write_jsonl(out_dir / "samples.jsonl", [row])
        args = argparse.Namespace(
            out_dir=str(out_dir),
            max_script_chars=codegen_sft.DEFAULT_MAX_SCRIPT_CHARS,
            target_group="all-train",
        )
        summary = asyncio.run(sample_codegen_sft.reverify_saved_contract_rows(
            [task], prompts, args, asyncio.Semaphore(1)
        ))
        self.assertEqual(summary["accepted"], 1)
        updated = json.loads((out_dir / "samples.jsonl").read_text().strip())
        self.assertEqual(updated["status"], "accepted")
        trajectories = [json.loads(line) for line in (out_dir / "codegen_trajectories.jsonl").read_text().splitlines()]
        self.assertEqual(len(trajectories), 1)
        self.assertEqual(trajectories[0]["completion"], fenced(BRANCHED_CODE))

    def test_builder_refuses_holdout_trajectory(self):
        traj_path = write_jsonl(self.tmp / "bad.jsonl", [
            self.codegen_record(self.holdout_cell, "cell-level", fenced(CORRECT_CODE))
        ])
        with self.assertRaises(SystemExit):
            build_codegen_sft.build(
                traj_path,
                out_dir=self.tmp / "bad-out",
                split_path=self.split_path,
                dataset_dir=self.dataset_dir,
                target_group="all-train",
                min_target_coverage=0.0,
            )


class SamplingPlanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir = make_dataset(self.tmp)
        self.split = sb_split.build_split_file(self.dataset_dir, seed=7)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_sampler_dry_run_is_network_free_and_execute_requires_approval(self):
        base = [
            "--split", str(self.split_path),
            "--dataset-dir", str(self.dataset_dir),
            "--target-group", "all-train",
            "--out-dir", str(self.tmp / "samples"),
            "--n", "1",
        ]
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(sample_codegen_sft.main(base), 0)
        text = stdout.getvalue()
        self.assertIn("dry run; no network calls", text)
        self.assertIn("all-train / 9", text)
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                sample_codegen_sft.main(base + ["--execute"])
        self.assertIn("--approval-quote", str(ctx.exception))

    def test_cost_estimate_scales_with_samples_and_output_cap(self):
        tasks, _meta = codegen_sft.select_codegen_tasks(
            self.split_path,
            self.dataset_dir,
            target_group="all-train",
        )
        prompts = sample_codegen_sft.render_prompts(tasks[:2])
        args = argparse.Namespace(n=2, max_completion_tokens=1000, contingency=0.2)
        estimate = sample_codegen_sft.estimate_upper_bound(
            tasks[:2], prompts, samples_per_task=args.n,
            max_completion_tokens=args.max_completion_tokens,
            contingency=args.contingency,
        )
        self.assertEqual(estimate["output_upper_tokens"], 4000)
        self.assertEqual(
            estimate["input_upper_tokens"],
            sum(prompts[task["id"]]["chars"] for task in tasks[:2]) * 2,
        )
        self.assertAlmostEqual(
            estimate["upper_cost_with_contingency_usd"],
            estimate["upper_cost_usd"] * 1.2,
        )


if __name__ == "__main__":
    unittest.main()
