"""Offline tests for the cascade train-validation cohort builder."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

import build_cascade_validation_cohort as cohort_builder
import sb_split


LONG_VALUE = "x" * 9000


def write_workbook(path: Path, value) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws["A1"] = value
    wb.save(path)


class CascadeValidationCohortTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.dataset_dir = self.tmp / "dataset"
        self.dataset_dir.mkdir(parents=True)
        items = []
        self.book_paths = {}
        for index in range(12):
            tid = f"task{index:02d}"
            spreadsheet_path = f"spreadsheet/{tid}"
            folder = self.dataset_dir / spreadsheet_path
            folder.mkdir(parents=True)
            init = folder / f"1_{tid}_init.xlsx"
            golden = folder / f"1_{tid}_golden.xlsx"
            write_workbook(init, 0)
            write_workbook(golden, 1)
            self.book_paths[tid] = (init, golden)
            items.append(
                {
                    "id": tid,
                    "instruction": "Set A1 to the required value.",
                    "instruction_type": "Sheet-Level Manipulation",
                    "spreadsheet_path": spreadsheet_path,
                    "answer_position": "A1",
                    "answer_sheet": "Sheet1",
                    "data_position": "A1",
                }
            )
        (self.dataset_dir / "dataset.json").write_text(json.dumps(items, indent=2))
        self.split = sb_split.build_split_file(self.dataset_dir, seed=11)
        self.split_path = sb_split.write_split(self.split, self.tmp / "split.json")

        # Make a deterministic subset of train tasks too large for the values
        # contract after the metadata-only split has been frozen.
        self.long_ids = list(self.split["train_ids"][:4])
        for tid in self.long_ids:
            init, golden = self.book_paths[tid]
            write_workbook(init, 0)
            write_workbook(golden, LONG_VALUE)
        self.target_ids = sorted(self.long_ids)
        self.compact_train_ids = [
            tid for tid in self.split["train_ids"] if tid not in set(self.long_ids)
        ]
        self.values_manifest_path = self.tmp / "values_manifest.json"
        self.codegen_manifest_path = self.tmp / "codegen_manifest.json"
        self._write_manifests()

    def tearDown(self):
        self._tmp.cleanup()

    def _split_metadata(self):
        return {
            "part": "train",
            "split_hash": self.split["split_hash"],
            "train_count": self.split["train_count"],
            "holdout_count": self.split["holdout_count"],
        }

    def _write_export(self, name: str, ids: list[str]) -> dict:
        directory = self.tmp / name
        directory.mkdir(exist_ok=True)
        sft_path = directory / "sft_train.jsonl"
        fireworks_path = directory / "fireworks_sft.jsonl"
        sft_path.write_text("".join(json.dumps({"id": tid}) + "\n" for tid in ids))
        fireworks_path.write_text("".join(json.dumps({"messages": []}) + "\n" for _tid in ids))
        return {
            "sft_train_jsonl": {
                "path": str(sft_path.relative_to(self.tmp)),
                "records": len(ids),
                "sha256": sb_split.sha256_file(sft_path),
            },
            "fireworks_jsonl": {
                "path": str(fireworks_path.relative_to(self.tmp)),
                "records": len(ids),
                "sha256": sb_split.sha256_file(fireworks_path),
            },
        }

    def _write_manifests(self, *, values_ids=None, codegen_ids=None):
        dataset_sha = sb_split.sha256_file(self.dataset_dir / "dataset.json")
        values_ids = list(self.compact_train_ids) if values_ids is None else list(values_ids)
        codegen_ids = list(self.target_ids[:1]) if codegen_ids is None else list(codegen_ids)
        values = {
            "split": self._split_metadata(),
            "dataset": {"dataset_json_sha256": dataset_sha},
            "holdout_records_included": 0,
            "kept_task_ids": values_ids,
            "outputs": self._write_export("values_export", values_ids),
        }
        codegen = {
            "split": self._split_metadata(),
            "dataset": {"dataset_json_sha256": dataset_sha},
            "holdout_records_included": 0,
            "kept": len(codegen_ids),
            "kept_task_ids": codegen_ids,
            "outputs": self._write_export("codegen_export", codegen_ids),
            "target_selection": {
                "target_group": "values-excluded",
                "eligible_ids": list(self.target_ids),
            },
        }
        self.values_manifest_path.write_text(json.dumps(values, indent=2))
        self.codegen_manifest_path.write_text(json.dumps(codegen, indent=2))

    def build(self):
        return cohort_builder.build_cohort(
            split_path=self.split_path,
            dataset_dir=self.dataset_dir,
            values_manifest_path=self.values_manifest_path,
            codegen_manifest_path=self.codegen_manifest_path,
        )

    def test_builds_double_sft_absent_validation_cohort(self):
        result = self.build()
        expected_validation = self.target_ids[1:]
        self.assertEqual(result["schema"], cohort_builder.SCHEMA)
        self.assertEqual(result["selection"]["validation_ids"], expected_validation)
        self.assertEqual(result["selection"]["validation_task_count"], len(expected_validation))
        self.assertEqual(result["selection"]["kind_counts"], {"sheet-level": len(expected_validation)})
        self.assertEqual(result["selection"]["graded_cells_total"], len(expected_validation))
        checks = result["contamination_checks"]
        self.assertEqual(checks["validation_intersect_values_sft_ids"], [])
        self.assertEqual(checks["validation_intersect_codegen_sft_ids"], [])
        self.assertEqual(checks["validation_intersect_holdout_ids"], [])
        self.assertTrue(checks["target_selection_matches_codegen_manifest"])
        self.assertTrue(checks["values_training_complement_matches_canonical_exclusions"])
        self.assertEqual(len(result["cohort_sha256"]), 64)
        self.assertEqual(
            {row["values_exclusion_reason"] for row in result["tasks"]},
            {"too_long"},
        )

    def test_write_refuses_differing_existing_artifact(self):
        result = self.build()
        out_dir = self.tmp / "cohort"
        path = cohort_builder.write_cohort(result, out_dir)
        self.assertTrue(path.exists())
        self.assertEqual(cohort_builder.write_cohort(result, out_dir), path)
        changed = dict(result, cohort_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
            cohort_builder.write_cohort(changed, out_dir)

    def test_codegen_training_outside_target_fails_closed(self):
        self._write_manifests(codegen_ids=[self.compact_train_ids[0]])
        with self.assertRaisesRegex(ValueError, "outside the values-excluded target"):
            self.build()

    def test_values_manifest_must_match_recomputed_exclusion_complement(self):
        contaminated = list(self.compact_train_ids) + [self.target_ids[1]]
        self._write_manifests(values_ids=contaminated)
        with self.assertRaisesRegex(ValueError, "training complement"):
            self.build()

    def test_export_hash_or_task_mismatch_fails_closed(self):
        sft_path = self.tmp / "values_export" / "sft_train.jsonl"
        sft_path.write_text(sft_path.read_text() + json.dumps({"id": "extra"}) + "\n")
        with self.assertRaisesRegex(ValueError, "export hash mismatch"):
            self.build()


if __name__ == "__main__":
    unittest.main()
