"""Fireworks serverless LoRA launcher for the train-only codegen SFT arm.

Dry run by default. Validation is contract-aware: frozen split provenance,
exact canonical codegen input re-rendering, canonical fenced-script output,
manifest/file hashes, and target-group coverage. Execution correctness is
established by `build_codegen_sft.py`; this launcher also requires the builder's
recorded codegen verification module hash to match the current checkout before
launching. `--execute` launches a free-tier run only with an explicit output
model id, cookbook checkout, and Fireworks key.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import codegen_sft
import sb_split
import train_lora_fireworks as values_trainer
from build_codegen_sft import DEFAULT_OUT_DIR
from sb import load_dataset
from sb_split import DEFAULT_DATASET, DEFAULT_SPLIT

DEFAULT_BASE_MODEL = values_trainer.DEFAULT_BASE_MODEL
FREE_TIER_MODELS = values_trainer.FREE_TIER_MODELS
OUTPUT_MODEL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def validate_assets(
    fireworks_data,
    manifest_path,
    split_path=DEFAULT_SPLIT,
    dataset_dir=DEFAULT_DATASET,
    sft_path=None,
    allow_unready: bool = False,
):
    fireworks_data = Path(fireworks_data)
    manifest = json.loads(Path(manifest_path).read_text())
    split = sb_split.load_verified_split(split_path, dataset_dir)

    split_meta = manifest.get("split") or {}
    if split_meta.get("split_hash") != split["split_hash"]:
        raise ValueError("manifest split_hash does not match the verified frozen split")
    if split_meta.get("part") != "train":
        raise ValueError("manifest is not built from the train split part")
    if manifest.get("holdout_records_included") != 0:
        raise ValueError("manifest reports held-out records in the SFT set")
    if split_meta.get("file_sha256") not in (None, codegen_sft.sha256_file(split_path)):
        raise ValueError("manifest split file_sha256 does not match the split file on disk")
    dataset_sha = (manifest.get("dataset") or {}).get("dataset_json_sha256")
    if dataset_sha != split["source"]["dataset_json_sha256"]:
        raise ValueError("manifest dataset_json_sha256 does not match the verified dataset")

    train_ids = {str(tid) for tid in split["train_ids"]}
    holdout_ids = {str(tid) for tid in split["holdout_ids"]}
    kept_ids = {str(tid) for tid in manifest.get("kept_task_ids") or []}
    leaked = kept_ids & holdout_ids
    if leaked:
        raise ValueError(f"held-out task ids present in SFT manifest: {','.join(sorted(leaked))}")
    if not kept_ids <= train_ids:
        raise ValueError("SFT manifest contains task ids outside the train split")

    outputs = manifest.get("outputs") or {}
    fw_meta = outputs.get("fireworks_jsonl") or {}
    if not fw_meta:
        raise ValueError("manifest missing outputs.fireworks_jsonl")
    if fw_meta.get("sha256") != codegen_sft.sha256_file(fireworks_data):
        raise ValueError("fireworks_sft.jsonl sha256 does not match the manifest")
    if sft_path is not None:
        if not Path(sft_path).exists():
            raise ValueError(f"sft_train.jsonl not found: {sft_path}")
        sft_meta = outputs.get("sft_train_jsonl") or {}
        if sft_meta.get("sha256") != codegen_sft.sha256_file(sft_path):
            raise ValueError("sft_train.jsonl sha256 does not match the manifest")

    contract = manifest.get("contract") or {}
    if contract.get("input_contract") != codegen_sft.CODEGEN_INPUT_CONTRACT:
        raise ValueError(f"manifest input contract is not {codegen_sft.CODEGEN_INPUT_CONTRACT}")
    if contract.get("output_contract") != codegen_sft.CODEGEN_OUTPUT_CONTRACT:
        raise ValueError(f"manifest output contract is not {codegen_sft.CODEGEN_OUTPUT_CONTRACT}")
    if contract.get("codegen_sft_sha256") != codegen_sft.sha256_file(ROOT / "codegen_sft.py"):
        raise ValueError("codegen verification module changed since the dataset was built")
    if (manifest.get("inputs") or {}).get("source") != "verified_codegen_rejection_sampling":
        raise ValueError("manifest data source is not verified codegen rejection sampling")
    readiness = manifest.get("readiness") or {}
    if not allow_unready and not readiness.get("ready"):
        reasons = readiness.get("reasons") or ["manifest missing readiness assessment"]
        raise ValueError("codegen SFT dataset is not training-ready: " + "; ".join(reasons))

    rows = []
    for lineno, line in enumerate(fireworks_data.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"line {lineno}: invalid JSON: {exc}") from exc
        messages = row.get("messages") if isinstance(row, dict) else None
        if not isinstance(messages, list) or [m.get("role") for m in messages] != [
            "system",
            "user",
            "assistant",
        ]:
            raise ValueError(f"line {lineno}: expected system/user/assistant messages")
        if any(not isinstance(m.get("content"), str) or not m["content"].strip() for m in messages):
            raise ValueError(f"line {lineno}: empty message content")
        user_prompt = messages[1]["content"]
        if "SUMMARY_JSON" not in user_prompt or "INIT_XLSX" not in user_prompt:
            raise ValueError(f"line {lineno}: user prompt is not the canonical codegen contract")
        if "Reply with JSON only" in user_prompt:
            raise ValueError(f"line {lineno}: user prompt is a values prompt, not codegen")
        code, error = codegen_sft.script_from_completion(messages[2]["content"])
        if error:
            raise ValueError(f"line {lineno}: assistant completion failed codegen contract gate: {error}")
        if len(messages[2]["content"]) > int(contract.get("max_script_chars") or codegen_sft.DEFAULT_MAX_SCRIPT_CHARS):
            raise ValueError(f"line {lineno}: assistant completion exceeds max_script_chars")
        rows.append(row)

    expected = int(manifest.get("kept") or 0)
    if len(rows) != expected:
        raise ValueError(f"fireworks dataset has {len(rows)} rows but manifest kept={expected}")
    if not rows:
        raise ValueError("fireworks dataset is empty")

    if sft_path is not None and Path(sft_path).exists():
        tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
        sft_records = []
        for lineno, line in enumerate(Path(sft_path).read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                sft_records.append(json.loads(line))
            except ValueError as exc:
                raise ValueError(f"sft_train.jsonl line {lineno}: invalid JSON: {exc}") from exc
        if len(sft_records) != len(rows):
            raise ValueError("sft_train.jsonl and fireworks_sft.jsonl row counts differ")
        target_group = (manifest.get("target_selection") or {}).get("target_group")
        for index, (record, row) in enumerate(zip(sft_records, rows), 1):
            tid = str(record.get("id", ""))
            if tid not in train_ids:
                raise ValueError(f"sft row {index}: task id {tid!r} is outside the train split")
            if record.get("input_contract") != codegen_sft.CODEGEN_INPUT_CONTRACT:
                raise ValueError(f"sft row {index}: record input contract is not canonical codegen")
            if record.get("output_contract") != codegen_sft.CODEGEN_OUTPUT_CONTRACT:
                raise ValueError(f"sft row {index}: record output contract is not canonical codegen")
            if target_group and record.get("target_group") != target_group:
                raise ValueError(f"sft row {index}: record target group differs from the manifest")
            if record.get("completion") != row["messages"][2]["content"]:
                raise ValueError(f"sft row {index}: completion differs from the Fireworks assistant message")
            try:
                system, prompt = codegen_sft.canonical_codegen_input(tasks_by_id[tid])
            except Exception as exc:  # noqa: BLE001 — validation reports input-render failure uniformly
                raise ValueError(f"sft row {index}: could not re-render the canonical codegen input: {exc}") from exc
            if (
                record.get("system") != system
                or record.get("prompt") != prompt
                or row["messages"][0]["content"] != system
                or row["messages"][1]["content"] != prompt
            ):
                raise ValueError(f"sft row {index}: training input differs from the current canonical codegen render")
            code, error = codegen_sft.script_from_completion(record.get("completion"))
            if error:
                raise ValueError(f"sft row {index}: completion is not canonical codegen: {error}")
            if record.get("script_sha256") != codegen_sft.sha256_text(code):
                raise ValueError(f"sft row {index}: script hash does not match the canonical script")
    return manifest, split, rows


def build_command(args, fireworks_data, python: str | None = None) -> list[str]:
    return values_trainer.build_command(args, fireworks_data, python=python)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sft", default=str(DEFAULT_OUT_DIR / "sft_train.jsonl"))
    parser.add_argument("--fireworks-data", default=str(DEFAULT_OUT_DIR / "fireworks_sft.jsonl"))
    parser.add_argument("--manifest", default=str(DEFAULT_OUT_DIR / "manifest.json"))
    parser.add_argument("--split", default=str(DEFAULT_SPLIT))
    parser.add_argument("--dataset-dir", default=str(DEFAULT_DATASET))
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--tokenizer-model", default="")
    parser.add_argument("--lora-rank", type=int, default=16)
    parser.add_argument("--max-seq-len", type=int, default=32768)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--output-model-id", default="")
    parser.add_argument("--log-path", default=str(ROOT / "data" / "sft" / "fireworks_logs" / "sb-codegen-values-excluded-v1"))
    parser.add_argument("--cookbook-dir", default="", help="checkout root of fw-ai-external/cookbook")
    parser.add_argument("--python", default="", help="python with fireworks-ai[training]>=1.2.44 installed")
    parser.add_argument("--allow-unready", action="store_true", help="override the target-group coverage/readiness gate")
    parser.add_argument("--execute", action="store_true", help="actually launch the Fireworks training run")
    args = parser.parse_args(argv)

    if args.base_model not in FREE_TIER_MODELS:
        raise SystemExit(
            f"base model {args.base_model} is not a free-tier model; expected one of {FREE_TIER_MODELS}"
        )
    if not (0 < args.lora_rank):
        raise SystemExit("lora-rank must be positive; serverless training is LoRA only")
    if args.output_model_id and not OUTPUT_MODEL_ID_RE.fullmatch(args.output_model_id):
        raise SystemExit("output-model-id must be 1-63 chars of lowercase letters, digits, and hyphens")

    try:
        manifest, split, rows = validate_assets(
            args.fireworks_data,
            args.manifest,
            split_path=args.split,
            dataset_dir=args.dataset_dir,
            sft_path=args.sft,
            allow_unready=args.allow_unready,
        )
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    cmd = build_command(args, args.fireworks_data)

    if not args.execute:
        print("Fireworks codegen SFT plan (dry run, no network calls):")
        print(f"  base model: {args.base_model} (tier=free)")
        print(
            f"  dataset: {Path(args.fireworks_data).resolve()} "
            f"({len(rows)} rows, sha256 {codegen_sft.sha256_file(args.fireworks_data)[:16]}...)"
        )
        print(
            f"  split: {split['name']} hash={split['split_hash']} "
            f"train={split['train_count']} holdout={split['holdout_count']} (holdout excluded)"
        )
        print(
            f"  kept: {manifest['kept']} (cell={manifest['cell_level']}, sheet={manifest['sheet_level']}) "
            f"from {manifest['kept_task_count']} train tasks"
        )
        print(f"  data source: {(manifest.get('inputs') or {}).get('source', 'unknown')}")
        readiness = manifest.get("readiness") or {}
        print(f"  readiness: ready={readiness.get('ready')} reasons={readiness.get('reasons') or []}")
        if args.allow_unready:
            print("  warning: --allow-unready overrides the target-group readiness gate")
        print("  command:")
        print("    " + shlex.join(cmd))
        print(
            "  note: free tier covers training tokens only; sampling, evaluation, "
            "inference/serving, and deployments are billed separately."
        )
        print("  pass --execute after sampling data, the Fireworks key, and cookbook checkout exist.")
        return 0

    if not args.cookbook_dir:
        raise SystemExit("--cookbook-dir is required with --execute")
    if not args.output_model_id:
        raise SystemExit("--output-model-id is required with --execute so the final checkpoint is promoted")
    cookbook = Path(args.cookbook_dir).expanduser().resolve()
    training_root = cookbook / "training"
    entry = training_root / "examples" / "sft" / "train_sft_serverless.py"
    if not entry.exists():
        raise SystemExit(f"cookbook checkout not found (missing {entry})")

    values_trainer._load_env()
    if not os.environ.get("FIREWORKS_API_KEY"):
        raise SystemExit("FIREWORKS_API_KEY is not set in the environment or repo .env")

    python = args.python
    if not python:
        candidates = (
            training_root / ".venv" / "bin" / "python",
            cookbook / ".venv" / "bin" / "python",
        )
        candidate = next((path for path in candidates if path.exists()), None)
        if candidate is None:
            raise SystemExit(
                "cookbook venv python not found at "
                + " or ".join(str(path) for path in candidates)
                + "; pass --python or create the venv"
            )
        python = str(candidate)
    cmd = build_command(args, args.fireworks_data, python=python)
    env = dict(os.environ)
    env["FIREWORKS_TRAINING_TIER"] = "free"
    print("launching: " + shlex.join(cmd))
    proc = subprocess.run(cmd, cwd=str(training_root), env=env, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
