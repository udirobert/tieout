"""Tests for the clean-split SpreadsheetBench training arm prep."""

from __future__ import annotations

import argparse
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

import build_sft_clean
import sb_split
import train_lora_fireworks as fw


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


def canon_cell(value=1, cell="A1", sheet=None):
    entry = {"cell": cell, "value": value}
    if sheet is not None:
        entry["sheet"] = sheet
    return json.dumps({"cells": [entry]}, ensure_ascii=False, separators=(",", ":"))


def traj(tid: str, kind: str, completion: str, prompt: str = "apply the instruction") -> dict:
    return {
        "id": tid,
        "kind": kind,
        "path": "values",
        "system": "you are a spreadsheet expert",
        "prompt": prompt,
        "completion": completion,
        "sample_idx": 0,
        "latency_s": 0.1,
        "in_tokens": 10,
        "out_tokens": 5,
    }


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return path


class SplitTests(unittest.TestCase):
    def test_frozen_split_file_verifies(self):
        split = sb_split.load_verified_split()
        self.assertEqual(split["task_count"], 400)
        self.assertEqual(split["train_count"], 300)
        self.assertEqual(split["holdout_count"], 100)
        self.assertEqual(split["strata"]["Cell-Level Manipulation"], {"total": 275, "train": 206, "holdout": 69})
        self.assertEqual(split["strata"]["Sheet-Level Manipulation"], {"total": 125, "train": 94, "holdout": 31})
        self.assertFalse(set(split["train_ids"]) & set(split["holdout_ids"]))
        self.assertEqual(len(set(split["train_ids"]) | set(split["holdout_ids"])), 400)
        self.assertTrue(split["split_hash"].startswith("sha256:"))
        recomputed = sb_split.build_split_file(name=split["name"])
        self.assertEqual(recomputed, split)

    def test_split_is_deterministic_and_seed_sensitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            dataset_dir = make_dataset(Path(tmp))
            a = sb_split.build_split_file(dataset_dir, seed=7)
            b = sb_split.build_split_file(dataset_dir, seed=7)
            c = sb_split.build_split_file(dataset_dir, seed=8)
            self.assertEqual(a, b)
            self.assertNotEqual(a["split_hash"], c["split_hash"])
            self.assertEqual(a["train_count"], 9)
            self.assertEqual(a["holdout_count"], 3)
            self.assertEqual(a["strata"]["Cell-Level Manipulation"], {"total": 8, "train": 6, "holdout": 2})
            self.assertEqual(a["strata"]["Sheet-Level Manipulation"], {"total": 4, "train": 3, "holdout": 1})

    def test_verify_detects_id_swap_and_hash_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            dataset_dir = make_dataset(Path(tmp))
            split = sb_split.build_split_file(dataset_dir, seed=7)
            tampered = json.loads(json.dumps(split))
            a, b = tampered["train_ids"][0], tampered["holdout_ids"][0]
            tampered["train_ids"][0], tampered["holdout_ids"][0] = b, a
            tampered["train_ids"].sort()
            tampered["holdout_ids"].sort()
            with self.assertRaises(ValueError):
                sb_split.verify_split(tampered, dataset_dir)
            tampered2 = json.loads(json.dumps(split))
            tampered2["split_hash"] = "sha256:" + "0" * 64
            with self.assertRaises(ValueError):
                sb_split.verify_split(tampered2, dataset_dir)

    def test_filter_train_tasks_refuses_holdout_and_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            dataset_dir = make_dataset(Path(tmp))
            split = sb_split.build_split_file(dataset_dir, seed=7)
            tasks = [{"id": tid} for tid in split["train_ids"] + split["holdout_ids"]]
            with self.assertRaises(ValueError):
                sb_split.filter_train_tasks(tasks, split, {split["holdout_ids"][0]})
            with self.assertRaises(ValueError):
                sb_split.filter_train_tasks(tasks, split, {"nope"})
            everything = sb_split.filter_train_tasks(tasks, split)
            self.assertEqual({t["id"] for t in everything}, set(split["train_ids"]))
            subset = sb_split.filter_train_tasks(tasks, split, {split["train_ids"][0]})
            self.assertEqual([t["id"] for t in subset], [split["train_ids"][0]])


class CanonicalGateTests(unittest.TestCase):
    def test_accepts_canonical_cell_and_sheet_answers(self):
        text, err = build_sft_clean.canonical_completion(canon_cell(1.5, "B7"))
        self.assertIsNone(err)
        self.assertEqual(text, '{"cells":[{"cell":"B7","value":1.5}]}')
        text2, err2 = build_sft_clean.canonical_completion(canon_cell(None, "A2", "Sheet1"))
        self.assertIsNone(err2)
        self.assertEqual(text2, '{"cells":[{"cell":"A2","value":null,"sheet":"Sheet1"}]}')
        cross_sheet = '{"cells":[{"cell":"A1","value":1,"sheet":"Sheet1"},{"cell":"A1","value":2,"sheet":"Sheet2"}]}'
        _text3, err3 = build_sft_clean.canonical_completion(cross_sheet)
        self.assertIsNone(err3)
        ordered = '{"cells":[{"cell":"A1","value":1},{"cell":"B2","value":2}]}'
        text4, err4 = build_sft_clean.canonical_completion(ordered)
        self.assertIsNone(err4)
        self.assertEqual(text4, ordered)
        messy = ' {"cells": [{"value": 2, "cell": "B2"}, {"cell": "A1", "value": 1}]} '
        text5, err5 = build_sft_clean.canonical_completion(messy)
        self.assertIsNone(err5)
        self.assertEqual(text5, ordered)

    def test_rejects_malformed_and_schema_invalid_completions(self):
        cases = {
            "parse_error": [
                '{"cells":[{"cell":"A1","value":1}]},',
                '{"cells":[{"cell":"A1","value":1}]}{"cells":[]}',
                '{"cells":[{"cell":"A1","value":1}],"cells":[{"cell":"A1","value":1}]}',
            ],
            "schema_error": [
                '{"cells":[{"cell":"A1","value":1}],"notes":"ok"}',
                '{"cells":[{"cell":"a1","value":1}]}',
                '{"cells":[{"cell":"A1","value":{"nested":1}}]}',
            ],
            "empty_cells": ['{"cells":[]}'],
            "duplicate_cell": [
                '{"cells":[{"cell":"A1","value":1},{"cell":"A1","value":2}]}',
                '{"cells":[{"cell":"A1","value":1},{"cell":"A1","value":2,"sheet":"Sheet1"}]}',
                '{"cells":[{"cell":"A1","value":1,"sheet":"Sheet1"},{"cell":"A1","value":2}]}',
            ],
            "too_long": [canon_cell("x" * 200)],
        }
        for expected, raws in cases.items():
            for raw in raws:
                with self.subTest(expected=expected, raw=raw[:60]):
                    _text, err = build_sft_clean.canonical_completion(raw, max_chars=120)
                    self.assertEqual(err, expected)


class BuilderAndTrainerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir = make_dataset(self.tmp)
        self.split = sb_split.build_split_file(self.dataset_dir, seed=7)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")
        self.holdout_sheet = next(t for t in self.split["holdout_ids"] if t.startswith("s"))
        self.holdout_cell = next(t for t in self.split["holdout_ids"] if t.startswith("c"))
        self.train_sheet = next(t for t in self.split["train_ids"] if t.startswith("s"))
        self.train_cell = next(t for t in self.split["train_ids"] if t.startswith("c"))

    def tearDown(self):
        self._tmp.cleanup()

    def test_builder_excludes_holdout_and_rejects_bad_records(self):
        traj_path = self.tmp / "trajectories.jsonl"
        good_sheet = canon_cell(1, "A1", "Sheet1")
        good_cell = canon_cell(1, "A1")
        write_jsonl(
            traj_path,
            [
                traj(self.train_sheet, "sheet-level", good_sheet),
                traj(self.train_sheet, "sheet-level", good_sheet),  # duplicate
                traj(self.train_cell, "cell-level", good_cell),
                traj(self.train_cell, "cell-level", canon_cell(2, "A1")),  # wrong value
                traj(self.train_cell, "cell-level", '{"cells":[{"cell":"A1","value":1}]},'),
                traj(self.train_cell, "cell-level", '{"cells": [{"cell":"A1","value":1}]}'),
                traj(self.train_cell, "sheet-level", good_sheet),  # kind mismatch
                traj(self.holdout_sheet, "sheet-level", good_sheet),
                traj(self.holdout_cell, "cell-level", good_cell),
            ],
        )
        out_dir = self.tmp / "out"
        manifest = build_sft_clean.build(
            traj_path,
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
        )
        self.assertEqual(manifest["kept"], 2)
        self.assertEqual(manifest["cell_level"], 1)
        self.assertEqual(manifest["sheet_level"], 1)
        self.assertEqual(manifest["holdout_records_included"], 0)
        self.assertTrue(set(manifest["kept_task_ids"]) <= set(self.split["train_ids"]))
        self.assertFalse(set(manifest["kept_task_ids"]) & set(self.split["holdout_ids"]))
        self.assertEqual(manifest["split"]["split_hash"], self.split["split_hash"])
        self.assertEqual(manifest["rejected"]["holdout_id"], 2)
        self.assertEqual(manifest["rejected"]["parse_error"], 1)
        self.assertNotIn("non_canonical", manifest["rejected"])
        self.assertEqual(manifest["rejected"]["kind_mismatch"], 1)
        self.assertEqual(manifest["rejected"]["golden_mismatch"], 1)
        self.assertEqual(manifest["rejected"]["duplicate"], 2)
        self.assertEqual(manifest["outputs"]["fireworks_jsonl"]["sha256"], build_sft_clean.sha256_file(out_dir / "fireworks_sft.jsonl"))
        self.assertEqual(manifest["outputs"]["sft_train_jsonl"]["sha256"], build_sft_clean.sha256_file(out_dir / "sft_train.jsonl"))
        self.assertTrue(manifest["contract"]["serializer_sha256"])
        fw_rows = [json.loads(l) for l in (out_dir / "fireworks_sft.jsonl").read_text().splitlines() if l.strip()]
        self.assertEqual(len(fw_rows), 2)
        self.assertEqual([m["role"] for m in fw_rows[0]["messages"]], ["system", "user", "assistant"])
        for row in fw_rows:
            self.assertEqual(row["messages"][0]["content"], build_sft_clean.SYSTEM_VALUES)
            self.assertNotIn("INIT_XLSX", row["messages"][1]["content"])
            self.assertNotIn("SUMMARY_JSON", row["messages"][1]["content"])
            self.assertNotIn("Python script", row["messages"][1]["content"])
            self.assertIn('"sheet":"Sheet2"', row["messages"][1]["content"])
            _canon, err = build_sft_clean.canonical_completion(row["messages"][2]["content"])
            self.assertIsNone(err)

    def test_graded_cell_coverage_accepts_unique_bare_cell_and_rejects_wrong_cell(self):
        from sb import load_dataset

        task = next(t for t in load_dataset(self.dataset_dir) if t["id"] == self.train_cell)
        missing, extra = build_sft_clean.graded_cell_coverage(task, canon_cell(1, "A1"))
        self.assertEqual(missing, set())
        self.assertEqual(extra, set())
        missing, extra = build_sft_clean.graded_cell_coverage(task, canon_cell(1, "B2"))
        self.assertEqual(missing, {("Sheet1", "A1")})
        self.assertEqual(extra, {("", "B2")})

        created_sheet_task = dict(task, answer_sheet="Created")
        missing, extra = build_sft_clean.graded_cell_coverage(
            created_sheet_task, canon_cell(1, "A1", "Created")
        )
        self.assertEqual(missing, set())
        self.assertEqual(extra, set())

    def test_task_diverse_records_put_unique_tasks_before_repeat_accepts(self):
        per_task = {
            tid: [
                {"id": tid, "completion": f"{tid}-z"},
                {"id": tid, "completion": f"{tid}-a"},
            ]
            for tid in ("c1", "c2", "c3")
        }
        diverse = build_sft_clean.task_diverse_records(per_task, 2)
        self.assertEqual([r["id"] for r in diverse], ["c1", "c2", "c3", "c1", "c2", "c3"])
        self.assertEqual([r["completion"] for r in diverse[:3]], ["c1-a", "c2-a", "c3-a"])

    def test_builder_marks_single_class_dataset_not_ready_and_refuses_empty(self):
        traj_path = self.tmp / "sheet_only.jsonl"
        write_jsonl(traj_path, [traj(self.train_sheet, "sheet-level", canon_cell(1, "A1", "Sheet1"))])
        manifest = build_sft_clean.build(
            traj_path,
            out_dir=self.tmp / "out_sheet",
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
        )
        self.assertEqual(manifest["kept"], 1)
        self.assertEqual(manifest["sheet_level"], 1)
        self.assertEqual(manifest["cell_level"], 0)
        self.assertFalse(manifest["readiness"]["ready"])
        self.assertIn("no cell-level train tasks selected", manifest["readiness"]["reasons"])

        holdout_only = self.tmp / "holdout_only.jsonl"
        write_jsonl(holdout_only, [traj(self.holdout_sheet, "sheet-level", canon_cell(1, "A1", "Sheet1"))])
        with self.assertRaises(SystemExit):
            build_sft_clean.build(
                holdout_only,
                out_dir=self.tmp / "out_holdout",
                split_path=self.split_path,
                dataset_dir=self.dataset_dir,
            )

    def test_train_golden_build_is_zero_spend_and_training_ready(self):
        out_dir = self.tmp / "golden_out"
        manifest = build_sft_clean.build(
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            from_train_goldens=True,
            no_balance=True,
        )
        self.assertEqual(manifest["kept_task_count"], len(self.split["train_ids"]))
        self.assertEqual(manifest["parameters"]["balance_classes"], False)
        self.assertEqual(manifest["inputs"]["source"], "train_golden_workbooks")
        self.assertEqual(manifest["inputs"]["golden_extraction"], {})
        self.assertEqual(manifest["tokens"], {"in_tokens": 0, "out_tokens": 0})
        self.assertTrue(manifest["readiness"]["ready"])
        self.assertEqual(manifest["holdout_records_included"], 0)
        self.assertTrue(set(manifest["kept_task_ids"]) <= set(self.split["train_ids"]))
        self.assertFalse(set(manifest["kept_task_ids"]) & set(self.split["holdout_ids"]))

        records = [json.loads(l) for l in (out_dir / "sft_train.jsonl").read_text().splitlines()]
        self.assertEqual(len(records), manifest["kept"])
        self.assertTrue(all(r["provenance"] == "train_golden_workbook" for r in records))
        self.assertTrue(all(r["path"] == "train-golden" for r in records))
        for record in records:
            canon, err = build_sft_clean.canonical_completion(record["completion"])
            self.assertIsNone(err)
            self.assertEqual(canon, record["completion"])

        validated_manifest, _split, rows = fw.validate_assets(
            out_dir / "fireworks_sft.jsonl",
            out_dir / "manifest.json",
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            sft_path=out_dir / "sft_train.jsonl",
        )
        self.assertEqual(validated_manifest["kept"], len(rows))

    def test_trainer_validates_and_builds_free_tier_command(self):
        traj_path = self.tmp / "trajectories.jsonl"
        write_jsonl(
            traj_path,
            [
                traj(self.train_sheet, "sheet-level", canon_cell(1, "A1", "Sheet1")),
                traj(self.train_cell, "cell-level", canon_cell(1, "A1")),
            ],
        )
        out_dir = self.tmp / "out"
        build_sft_clean.build(
            traj_path,
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
        )
        with self.assertRaises(ValueError) as not_ready:
            fw.validate_assets(
                out_dir / "fireworks_sft.jsonl",
                out_dir / "manifest.json",
                split_path=self.split_path,
                dataset_dir=self.dataset_dir,
                sft_path=out_dir / "sft_train.jsonl",
            )
        self.assertIn("not training-ready", str(not_ready.exception))
        manifest, split, rows = fw.validate_assets(
            out_dir / "fireworks_sft.jsonl",
            out_dir / "manifest.json",
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            sft_path=out_dir / "sft_train.jsonl",
            allow_unbalanced=True,
        )
        self.assertEqual(manifest["kept"], 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(split["split_hash"], self.split["split_hash"])

        args = argparse.Namespace(
            base_model=fw.DEFAULT_BASE_MODEL,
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
        cmd = fw.build_command(args, out_dir / "fireworks_sft.jsonl", python="/venv/python")
        self.assertEqual(cmd[:3], ["/venv/python", "-m", "examples.sft.train_sft_serverless"])
        self.assertIn("--training-tier", cmd)
        self.assertEqual(cmd[cmd.index("--training-tier") + 1], "free")
        self.assertEqual(cmd[cmd.index("--base-model") + 1], "accounts/fireworks/models/glm-5p3-flash")
        self.assertEqual(cmd[cmd.index("--dataset") + 1], str((out_dir / "fireworks_sft.jsonl").resolve()))

    def test_trainer_rejects_tampered_assets_and_guards_execute(self):
        traj_path = self.tmp / "trajectories.jsonl"
        write_jsonl(traj_path, [traj(self.train_cell, "cell-level", canon_cell(1, "A1"))])
        out_dir = self.tmp / "out"
        build_sft_clean.build(
            traj_path,
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
        )
        fw_path = out_dir / "fireworks_sft.jsonl"
        manifest_path = out_dir / "manifest.json"
        original = manifest_path.read_text()

        tampered = json.loads(original)
        tampered["split"]["split_hash"] = "sha256:" + "0" * 64
        manifest_path.write_text(json.dumps(tampered))
        with self.assertRaises(ValueError):
            fw.validate_assets(fw_path, manifest_path, split_path=self.split_path, dataset_dir=self.dataset_dir)
        manifest_path.write_text(original)

        fw_path.write_text(fw_path.read_text() + fw_path.read_text())
        with self.assertRaises(ValueError):
            fw.validate_assets(fw_path, manifest_path, split_path=self.split_path, dataset_dir=self.dataset_dir)

        original_fw = fw_path.read_text().splitlines()[0]
        original_sft = (out_dir / "sft_train.jsonl").read_text().splitlines()[0]
        fw_row = json.loads(original_fw)
        sft_record = json.loads(original_sft)
        fw_row["messages"][1]["content"] += "\nstale prompt"
        sft_record["prompt"] += "\nstale prompt"
        fw_path.write_text(json.dumps(fw_row) + "\n")
        (out_dir / "sft_train.jsonl").write_text(json.dumps(sft_record) + "\n")
        stale_manifest = json.loads(original)
        stale_manifest["outputs"]["fireworks_jsonl"]["sha256"] = build_sft_clean.sha256_file(fw_path)
        stale_manifest["outputs"]["sft_train_jsonl"]["sha256"] = build_sft_clean.sha256_file(out_dir / "sft_train.jsonl")
        manifest_path.write_text(json.dumps(stale_manifest))
        with self.assertRaises(ValueError) as stale_input:
            fw.validate_assets(
                fw_path,
                manifest_path,
                split_path=self.split_path,
                dataset_dir=self.dataset_dir,
                sft_path=out_dir / "sft_train.jsonl",
                allow_unbalanced=True,
            )
        self.assertIn("training input differs", str(stale_input.exception))

    def test_values_readback_keeps_unchanged_graded_cells(self):
        import sample_data

        payload = json.loads(sample_data._values_from_written({
            "Sheet!A1": 0,
            "Sheet!B2": 4,
            "Sheet!C3": datetime.time(12, 34, 56),
        }))
        self.assertEqual(
            payload,
            {"cells": [
                {"cell": "A1", "value": 0, "sheet": "Sheet"},
                {"cell": "B2", "value": 4, "sheet": "Sheet"},
                {"cell": "C3", "value": "12:34", "sheet": "Sheet"},
            ]},
        )

    def test_sample_data_build_sft_refuses_ids_outside_split(self):
        import sample_data
        from sb import load_dataset

        task = next(t for t in load_dataset(self.dataset_dir) if t["id"] == self.train_cell)
        self.assertTrue(sample_data._golden_accept(task, canon_cell(1, "A1")))
        self.assertFalse(sample_data._golden_accept(task, canon_cell(2, "A1")))

        train_traj = self.tmp / "sample_train.jsonl"
        write_jsonl(train_traj, [traj(self.train_cell, "cell-level", canon_cell(1, "A1"))])
        manifest = sample_data.build_sft(
            train_traj,
            self.tmp / "sample_sft_train",
            2,
            split=self.split,
            split_file=str(self.split_path),
        )
        self.assertEqual(manifest["split"]["split_hash"], self.split["split_hash"])
        self.assertEqual(manifest["kept"], 1)

        holdout_traj = self.tmp / "sample_holdout.jsonl"
        write_jsonl(holdout_traj, [traj(self.holdout_cell, "cell-level", canon_cell(1, "A1"))])
        with self.assertRaises(SystemExit):
            sample_data.build_sft(
                holdout_traj,
                self.tmp / "sample_sft_holdout",
                2,
                split=self.split,
                split_file=str(self.split_path),
            )

    def test_trainer_dry_run_and_execute_guards(self):
        traj_path = self.tmp / "trajectories.jsonl"
        write_jsonl(traj_path, [traj(self.train_cell, "cell-level", canon_cell(1, "A1"))])
        out_dir = self.tmp / "out"
        build_sft_clean.build(
            traj_path,
            out_dir=out_dir,
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
        )
        base = [
            "--sft", str(out_dir / "sft_train.jsonl"),
            "--fireworks-data", str(out_dir / "fireworks_sft.jsonl"),
            "--manifest", str(out_dir / "manifest.json"),
            "--split", str(self.split_path),
            "--dataset-dir", str(self.dataset_dir),
            "--log-path", str(self.tmp / "logs"),
        ]
        with self.assertRaises(SystemExit) as not_ready:
            fw.main(base)
        self.assertIn("not training-ready", str(not_ready.exception))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fw.main(base + ["--allow-unbalanced"]), 0)
        with self.assertRaises(SystemExit):
            fw.main(base + ["--allow-unbalanced", "--base-model", "accounts/fireworks/models/not-free"])
        cookbook = self.tmp / "cookbook"
        entry = cookbook / "training" / "examples" / "sft" / "train_sft_serverless.py"
        entry.parent.mkdir(parents=True)
        entry.write_text("# stub\n")
        with self.assertRaises(SystemExit) as missing_output:
            fw.main(base + ["--allow-unbalanced", "--cookbook-dir", str(cookbook), "--execute"])
        self.assertIn("--output-model-id", str(missing_output.exception))
        with self.assertRaises(SystemExit) as bad_output:
            fw.main(base + [
                "--allow-unbalanced",
                "--cookbook-dir", str(cookbook),
                "--output-model-id", "accounts/me/models/bad",
                "--execute",
            ])
        self.assertIn("output-model-id", str(bad_output.exception))
        env = {k: v for k, v in os.environ.items() if k != "FIREWORKS_API_KEY"}
        with mock.patch.object(fw, "_load_env", lambda: None):
            with mock.patch.dict(os.environ, env, clear=True):
                with self.assertRaises(SystemExit) as ctx:
                    fw.main(base + [
                        "--allow-unbalanced",
                        "--cookbook-dir", str(cookbook),
                        "--output-model-id", "sb-clean-test",
                        "--execute",
                    ])
                self.assertIn("FIREWORKS_API_KEY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
