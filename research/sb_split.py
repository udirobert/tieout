"""Freeze and verify the SpreadsheetBench train/holdout task split.

The split is task-level and stratified by instruction_type. The split file
records the IDs, stratum counts, seed, and a canonical hash. Every downstream
step verifies the file against the dataset and its hash before consuming it so
held-out tasks cannot drift into sampling, SFT, or prompt search.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT / "data" / "spreadsheetbench_verified_400"
DEFAULT_SPLIT = ROOT / "data" / "splits" / "sb_verified_300_100_v1.json"
DEFAULT_SEED = 20261214
DEFAULT_HOLDOUT_FRACTION = 0.25
STRATA_KEY = "instruction_type"


def _canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_task_types(dataset_dir=DEFAULT_DATASET) -> dict[str, str]:
    dataset_dir = Path(dataset_dir)
    data = json.loads((dataset_dir / "dataset.json").read_text())
    out: dict[str, str] = {}
    for item in data:
        tid = str(item["id"])
        if tid in out:
            raise ValueError(f"duplicate task id in dataset: {tid}")
        out[tid] = str(item.get(STRATA_KEY) or "")
    if not out:
        raise ValueError(f"empty dataset: {dataset_dir}")
    return out


def allocate_holdout(strata_sizes: dict[str, int], holdout_fraction: float) -> dict[str, int]:
    if not (0.0 < holdout_fraction < 1.0):
        raise ValueError("holdout_fraction must be between 0 and 1")
    raw = {k: v * holdout_fraction for k, v in strata_sizes.items()}
    alloc = {k: math.floor(x) for k, x in raw.items()}
    target = int(round(sum(strata_sizes.values()) * holdout_fraction))
    remaining = target - sum(alloc.values())
    order = sorted(strata_sizes, key=lambda k: (-(raw[k] - alloc[k]), k))
    for key in order[:max(0, remaining)]:
        alloc[key] += 1
    if remaining < 0:
        raise ValueError("holdout allocation over-allocated")
    for key, value in alloc.items():
        if value > strata_sizes[key]:
            raise ValueError(f"holdout allocation exceeds stratum size for {key}")
    return alloc


def _split_hash(seed: int, holdout_fraction: float, strata: dict, train_ids: list[str], holdout_ids: list[str]) -> str:
    payload = {
        "seed": seed,
        "holdout_fraction": holdout_fraction,
        "strata": strata,
        "train_ids": train_ids,
        "holdout_ids": holdout_ids,
    }
    return "sha256:" + _sha256_text(_canonical_json(payload))


def compute_split(
    task_types: dict[str, str],
    seed: int = DEFAULT_SEED,
    holdout_fraction: float = DEFAULT_HOLDOUT_FRACTION,
    name: str = "spreadsheetbench-verified-300-100-v1",
    dataset_json_sha256: str | None = None,
) -> dict:
    strata_ids: dict[str, list[str]] = {}
    for tid, stratum in task_types.items():
        strata_ids.setdefault(stratum, []).append(tid)
    sizes = {stratum: len(ids) for stratum, ids in strata_ids.items()}
    alloc = allocate_holdout(sizes, holdout_fraction)

    train_ids: list[str] = []
    holdout_ids: list[str] = []
    strata: dict[str, dict[str, int]] = {}
    for stratum in sorted(strata_ids):
        ids = sorted(strata_ids[stratum])
        random.Random(f"{seed}:{stratum}").shuffle(ids)
        holdout = ids[: alloc[stratum]]
        train = ids[alloc[stratum]:]
        holdout_ids.extend(holdout)
        train_ids.extend(train)
        strata[stratum] = {
            "total": len(ids),
            "train": len(train),
            "holdout": len(holdout),
        }
    train_ids.sort()
    holdout_ids.sort()

    manifest = {
        "name": name,
        "protocol": (
            "task-level stratified split; held-out ids never used for sampling, "
            "SFT, RL rewards, or prompt search"
        ),
        "source": {
            "dataset": "KAKA22/SpreadsheetBench verified_400 (CC-BY-SA-4.0)",
            "strata_key": STRATA_KEY,
            "dataset_json_sha256": dataset_json_sha256,
        },
        "seed": seed,
        "holdout_fraction": holdout_fraction,
        "task_count": len(task_types),
        "train_count": len(train_ids),
        "holdout_count": len(holdout_ids),
        "strata": strata,
        "train_ids": train_ids,
        "holdout_ids": holdout_ids,
        "split_hash": _split_hash(seed, holdout_fraction, strata, train_ids, holdout_ids),
    }
    return manifest


def build_split_file(
    dataset_dir=DEFAULT_DATASET,
    seed: int = DEFAULT_SEED,
    holdout_fraction: float = DEFAULT_HOLDOUT_FRACTION,
    name: str = "spreadsheetbench-verified-300-100-v1",
) -> dict:
    dataset_dir = Path(dataset_dir)
    task_types = load_task_types(dataset_dir)
    return compute_split(
        task_types,
        seed=seed,
        holdout_fraction=holdout_fraction,
        name=name,
        dataset_json_sha256=sha256_file(dataset_dir / "dataset.json"),
    )


def verify_split(split: dict, dataset_dir=DEFAULT_DATASET) -> dict:
    for key in ("seed", "holdout_fraction", "train_ids", "holdout_ids", "split_hash", "strata"):
        if key not in split:
            raise ValueError(f"split file missing key: {key}")
    expected = build_split_file(
        dataset_dir,
        seed=int(split["seed"]),
        holdout_fraction=float(split["holdout_fraction"]),
        name=str(split.get("name") or "spreadsheetbench-verified-300-100-v1"),
    )
    for key in (
        "seed",
        "holdout_fraction",
        "task_count",
        "train_count",
        "holdout_count",
        "strata",
        "train_ids",
        "holdout_ids",
        "split_hash",
    ):
        if split.get(key) != expected.get(key):
            raise ValueError(f"split verification failed on {key}: file does not match dataset/seed/hash")
    src = split.get("source") or {}
    if src.get("dataset_json_sha256") not in (None, expected["source"]["dataset_json_sha256"]):
        raise ValueError("split verification failed: dataset.json sha256 mismatch")
    if set(split["train_ids"]) & set(split["holdout_ids"]):
        raise ValueError("split verification failed: train/holdout overlap")
    all_ids = set(expected["train_ids"]) | set(expected["holdout_ids"])
    if set(split["train_ids"]) | set(split["holdout_ids"]) != all_ids:
        raise ValueError("split verification failed: split does not partition the dataset")
    expected_hash = _split_hash(
        int(split["seed"]),
        float(split["holdout_fraction"]),
        split["strata"],
        list(split["train_ids"]),
        list(split["holdout_ids"]),
    )
    if split["split_hash"] != expected_hash:
        raise ValueError("split verification failed: split_hash does not match contents")
    return split


def load_verified_split(split_path=DEFAULT_SPLIT, dataset_dir=DEFAULT_DATASET) -> dict:
    split = json.loads(Path(split_path).read_text())
    return verify_split(split, dataset_dir)


def write_split(split: dict, out_path=DEFAULT_SPLIT, overwrite: bool = False) -> Path:
    out_path = Path(out_path)
    rendered = json.dumps(split, indent=2, sort_keys=True) + "\n"
    if out_path.exists():
        existing = out_path.read_text()
        if existing == rendered:
            return out_path
        if not overwrite:
            raise SystemExit(f"refusing to overwrite existing split with different contents: {out_path}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered)
    return out_path


def filter_train_tasks(tasks: list[dict], split: dict, requested_ids=None) -> list[dict]:
    train_ids = {str(tid) for tid in split["train_ids"]}
    holdout_ids = {str(tid) for tid in split["holdout_ids"]}
    if requested_ids:
        requested = {str(tid) for tid in requested_ids}
        held = sorted(requested & holdout_ids)
        if held:
            raise ValueError(f"refusing held-out task ids: {','.join(held)}")
        unknown = sorted(requested - train_ids - holdout_ids)
        if unknown:
            raise ValueError(f"unknown task ids: {','.join(unknown)}")
        train_ids &= requested
    return [task for task in tasks if str(task["id"]) in train_ids]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--out", type=Path, default=DEFAULT_SPLIT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--holdout-fraction", type=float, default=DEFAULT_HOLDOUT_FRACTION)
    parser.add_argument("--name", default="spreadsheetbench-verified-300-100-v1")
    parser.add_argument("--write", action="store_true", help="write the split file if missing")
    parser.add_argument("--overwrite", action="store_true", help="allow replacing a differing split file")
    parser.add_argument("--check", action="store_true", help="verify the existing split file only")
    args = parser.parse_args(argv)

    if args.check:
        split = load_verified_split(args.out, args.dataset_dir)
        print(
            f"OK {split['name']} train={split['train_count']} holdout={split['holdout_count']} "
            f"hash={split['split_hash']}"
        )
        return 0

    expected = build_split_file(
        args.dataset_dir, seed=args.seed, holdout_fraction=args.holdout_fraction, name=args.name
    )
    if args.write:
        path = write_split(expected, args.out, overwrite=args.overwrite)
        loaded = load_verified_split(path, args.dataset_dir)
        print(
            f"wrote {path} train={loaded['train_count']} holdout={loaded['holdout_count']} "
            f"hash={loaded['split_hash']}"
        )
        print(json.dumps(loaded["strata"], indent=2, sort_keys=True))
        return 0

    existing = load_verified_split(args.out, args.dataset_dir)
    print(
        f"OK {existing['name']} train={existing['train_count']} holdout={existing['holdout_count']} "
        f"hash={existing['split_hash']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
