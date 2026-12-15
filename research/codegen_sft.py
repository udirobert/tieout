"""Canonical train-only codegen SFT utilities for SpreadsheetBench.

The codegen arm is intended for tasks whose all-graded-cell values answer is
too large for the direct-values contract. Sampling and building are restricted
to frozen train IDs. Train goldens may verify accepted scripts under the same
owner-approved train-only supervision rule as the values arm; holdout tasks and
holdout goldens remain forbidden.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HARNESS = REPO / "harness"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import openpyxl

import sb_split
from build_sft_clean import expected_kind, golden_completion
from executor import _check_code, run_snippet
from parsing import parse_code
from prompts import CODEGEN_SYSTEM, build_codegen_prompt
from sb import answer_cells, load_answer_values, load_dataset, values_equal
from serializer import serialize_task_workbook
from verifier import postcheck_soffice, sanity_check

CODEGEN_INPUT_CONTRACT = "codegen-openpyxl-script-v1"
CODEGEN_OUTPUT_CONTRACT = "python-fence-openpyxl-script-v1"
DEFAULT_MAX_SCRIPT_CHARS = 24000
SUMMARY_MARKER = "SUMMARY_JSON="


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def graded_refs(task: dict) -> list[str]:
    wb = openpyxl.load_workbook(task["init_xlsx"])
    refs = []
    for sheet, coord in answer_cells(task, wb):
        ws = wb[sheet] if sheet and sheet in wb.sheetnames else wb.active
        refs.append(f"{sheet or ws.title}!{coord}")
    return refs


def graded_cell_count(task: dict) -> int:
    wb = openpyxl.load_workbook(task["init_xlsx"])
    return len(list(answer_cells(task, wb)))


def canonical_codegen_input(task: dict) -> tuple[str, str]:
    """Render the frozen codegen contract without mutable skill fragments.

    The legacy harness passes mutable category-skill fragments in both the
    system and user prompt. This contract uses the static `CODEGEN_SYSTEM` and
    suppresses the user-prompt copy, so overlay edits cannot silently change
    training inputs. The legacy harness behavior remains byte-compatible.
    """
    workbook_text = serialize_task_workbook(task, include_init_values=False)
    refs = graded_refs(task)
    return (
        CODEGEN_SYSTEM,
        build_codegen_prompt(task, workbook_text, refs, include_skill=False),
    )


def canonical_script_completion(raw, max_chars: int = DEFAULT_MAX_SCRIPT_CHARS):
    """Return (canonical_fenced_script, code, None) or (None, None, reason)."""
    if not isinstance(raw, str):
        return None, None, "not_string"
    try:
        code = parse_code(raw)
    except Exception:  # noqa: BLE001 — non-code responses are rejected uniformly
        return None, None, "parse_error"
    code = code.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not code:
        return None, None, "empty_script"
    blocked = _check_code(code)
    if blocked:
        return None, None, "unsafe_or_invalid_script"
    if "INIT_XLSX" not in code or "OUT_XLSX" not in code:
        return None, None, "missing_required_workbook_refs"
    if code.count(SUMMARY_MARKER) == 0:
        return None, None, "missing_summary_marker"
    canonical = f"```python\n{code}\n```"
    if len(canonical) > max_chars:
        return None, None, "too_long"
    return canonical, code, None


def script_from_completion(canonical: str):
    """Return (code, None) or (None, reason) for a canonical fenced completion."""
    parsed, code, error = canonical_script_completion(canonical)
    if error:
        return None, error
    if parsed != canonical:
        return None, "not_canonical"
    return code, None


def output_graded_values(task: dict, output_xlsx) -> tuple[list[str], dict[str, object]]:
    wb = openpyxl.load_workbook(output_xlsx, data_only=True)
    refs = []
    values = {}
    for sheet, coord in answer_cells(task, wb):
        ws = wb[sheet] if sheet and sheet in wb.sheetnames else wb.active
        ref = f"{sheet or ws.title}!{coord}"
        refs.append(ref)
        values[ref] = ws[coord].value
    return refs, values


def golden_output_mismatches(task: dict, output_xlsx) -> list[tuple[str, str]]:
    """Return graded cells whose output value differs from the train golden."""
    golden = load_answer_values(task["golden_xlsx"], task)
    predicted = load_answer_values(str(output_xlsx), task)
    return [key for key, gold in golden.items() if not values_equal(gold, predicted.get(key))]


def execute_and_verify_script(task: dict, code: str, work_dir) -> tuple[dict | None, str | None]:
    """Execute a script in the sandbox and verify it against a train golden.

    Returns (metadata, None) on exact acceptance or (None, reason). The caller
    is responsible for ensuring the task belongs to the frozen train split.
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(task["id"]))
    out_path = work_dir / f"{safe_id}.xlsx"
    out_path.unlink(missing_ok=True)
    result = run_snippet(code, task["init_xlsx"], str(out_path))
    if not result.get("ok"):
        return None, "executor_" + str(result.get("error") or "failed")[:180]
    summary_lines = [
        line for line in str(result.get("stdout") or "").splitlines()
        if SUMMARY_MARKER in line
    ]
    if len(summary_lines) != 1:
        return None, "summary_line_count"
    summary = result.get("summary")
    if not isinstance(summary, dict) or summary.get("status") != "ok":
        return None, "summary_not_ok"
    try:
        refs, written = output_graded_values(task, out_path)
    except Exception:  # noqa: BLE001 — unreadable output is a rejected sample
        return None, "output_read_error"
    ok, reason = sanity_check(refs, written)
    if not ok:
        return None, "sanity_" + reason[:180]
    ok, reason = postcheck_soffice(task, out_path)
    if not ok:
        return None, "postcheck_" + reason[:180]
    try:
        mismatches = golden_output_mismatches(task, out_path)
    except Exception:  # noqa: BLE001 — unreadable train golden/output is a rejected sample
        return None, "golden_render_error"
    if mismatches:
        return None, "golden_mismatch"
    return {
        "graded_cells": len(refs),
        "output_sha256": sha256_file(out_path),
        "script_chars": len(code),
    }, None


def values_exclusion_by_id(tasks_by_id: dict[str, dict], train_ids: set[str]) -> dict[str, str]:
    exclusions = {}
    for tid in sorted(train_ids):
        _completion, error = golden_completion(tasks_by_id[tid])
        if error:
            exclusions[tid] = error
    return exclusions


def graded_change_count(task: dict) -> int:
    """Count graded cells whose train-golden value differs from the init workbook."""
    initial = load_answer_values(task["init_xlsx"], task)
    golden = load_answer_values(task["golden_xlsx"], task)
    return sum(0 if values_equal(gold, initial.get(key)) else 1 for key, gold in golden.items())


def select_codegen_tasks(
    split_path=sb_split.DEFAULT_SPLIT,
    dataset_dir=sb_split.DEFAULT_DATASET,
    *,
    target_group: str = "values-excluded",
    ids: str | None = None,
    large_cell_threshold: int = 100,
) -> tuple[list[dict], dict]:
    """Select frozen train tasks for codegen sampling.

    `values-excluded` is the complement of the existing direct-values train
    arm. `large-or-excluded` adds train tasks with more than 100 graded cells.
    Explicit IDs must be inside both the train split and the selected group.
    """
    split = sb_split.load_verified_split(split_path, dataset_dir)
    task_types = sb_split.load_task_types(dataset_dir)
    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    train_ids = [str(tid) for tid in split["train_ids"]]
    train_set = set(train_ids)
    exclusions = values_exclusion_by_id(tasks_by_id, train_set)

    if target_group == "values-excluded":
        eligible = [tid for tid in train_ids if tid in exclusions]
    elif target_group == "large-or-excluded":
        eligible = [
            tid for tid in train_ids
            if tid in exclusions or graded_cell_count(tasks_by_id[tid]) > large_cell_threshold
        ]
    elif target_group == "sheet":
        eligible = [tid for tid in train_ids if expected_kind(task_types.get(tid, "")) == "sheet-level"]
    elif target_group == "all-train":
        eligible = list(train_ids)
    else:
        raise ValueError(
            "target_group must be values-excluded, large-or-excluded, sheet, or all-train"
        )

    unchanged_ids = [
        tid for tid in eligible if graded_change_count(tasks_by_id[tid]) == 0
    ]
    if unchanged_ids:
        unchanged = set(unchanged_ids)
        eligible = [tid for tid in eligible if tid not in unchanged]

    eligible_set = set(eligible)
    if ids:
        requested = [tid.strip() for tid in ids.split(",") if tid.strip()]
        outside_train = sorted(set(requested) - train_set)
        if outside_train:
            raise ValueError(f"ids outside the frozen train split: {','.join(outside_train)}")
        outside_group = sorted(set(requested) - eligible_set)
        if outside_group:
            raise ValueError(
                f"ids outside target group {target_group}: {','.join(outside_group)}"
            )
        selected_ids = [tid for tid in eligible if tid in set(requested)]
    else:
        selected_ids = eligible

    tasks = [tasks_by_id[tid] for tid in selected_ids]
    metadata = {
        "target_group": target_group,
        "large_cell_threshold": large_cell_threshold,
        "split_hash": split["split_hash"],
        "train_count": len(train_ids),
        "eligible_count": len(eligible),
        "selected_count": len(tasks),
        "selected_ids": selected_ids,
        "values_exclusions": dict(sorted(exclusions.items())),
        "unchanged_excluded_ids": unchanged_ids,
        "kind_counts": dict(Counter(expected_kind(task_types.get(tid, "")) for tid in selected_ids)),
    }
    return tasks, metadata
