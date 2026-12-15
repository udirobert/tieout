#!/usr/bin/env python3
"""Materialize PLE substrate-tournament submission variants.

Copies stock or campaign harnesses into a staging directory and edits only the
submission metadata (`name`, `model_api`). This is local file staging only; it
starts no evaluator and spends no model credit. Stdlib only.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_ROOT = REPO_ROOT.parent


def external_path(env_var, *candidates):
  if os.environ.get(env_var):
    return Path(os.environ[env_var])
  for candidate in candidates:
    if candidate.exists():
      return candidate
  return candidates[0]


PLE = external_path(
    "PLE_REPO",
    EXTERNAL_ROOT / "ple",
    Path.home() / "Dev" / "ple",
)
CAMPAIGN = external_path(
    "PLE_HARNESS_REPO",
    EXTERNAL_ROOT / "ple-harness",
    Path.home() / "Dev" / "ple-harness",
    Path.home() / "Dev" / "products" / "ple-harness",
)
DEFAULT_OUT = Path(__file__).resolve().parent / "ple-substrates"

SOURCES = {
    "planverify": CAMPAIGN,
    "agy": PLE / "sample_submissions" / "agy-gemini",
    "hermes": PLE / "sample_submissions" / "hermes-opus",
    "pi": PLE / "sample_submissions" / "pi-opus",
}
STAGE_A = [
    ("planverify", "neon"),
    ("agy", "neon"),
    ("hermes", "neon"),
]
MODEL_IDS = {
    "neon": "google-cloud/gemini-4-neon",
    "carbon": "google-cloud/gemini-4-carbon",
    "hydrogen": "google-cloud/gemini-4-hydrogen",
    "opus": "google-cloud/claude-opus-5-5",
    "flash": "google-cloud/gemini-3.8-flash",
}
IGNORE = shutil.ignore_patterns(
    ".git", ".DS_Store", "__pycache__", "artifacts", "node_modules", "*.pyc"
)


def git_rev(path):
  try:
    out = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )
  except (OSError, subprocess.TimeoutExpired):
    return None
  return out.stdout.strip() if out.returncode == 0 else None


def edit_submission_yaml(path, name, model_api):
  text = path.read_text()
  text, n_name = re.subn(r"(?m)^name:\s*.*$", f"name: {name}", text, count=1)
  text, n_model = re.subn(
      r"(?m)^model_api:\s*.*$", f"model_api: {model_api}", text, count=1
  )
  if n_name != 1 or n_model != 1:
    raise ValueError(f"could not edit name/model_api in {path}")
  path.write_text(text)


def materialize(substrate, model, out_root=DEFAULT_OUT, force=False):
  if substrate not in SOURCES:
    raise ValueError(f"unknown substrate {substrate!r}; choices: {sorted(SOURCES)}")
  if model not in MODEL_IDS:
    raise ValueError(f"unknown model {model!r}; choices: {sorted(MODEL_IDS)}")
  src = SOURCES[substrate]
  if not (src / "submission.yaml").exists():
    raise ValueError(f"missing submission.yaml in {src}")
  name = f"{substrate}-{model}"
  dest = Path(out_root) / name
  if dest.exists():
    if not force:
      raise FileExistsError(f"{dest} exists (pass --force to refresh)")
    shutil.rmtree(dest)
  shutil.copytree(src, dest, ignore=IGNORE)
  edit_submission_yaml(dest / "submission.yaml", name, MODEL_IDS[model])
  return {
      "name": name,
      "substrate": substrate,
      "model": model,
      "model_api": MODEL_IDS[model],
      "source": str(src),
      "source_commit": git_rev(src),
      "path": str(dest),
  }


def materialize_many(pairs, out_root=DEFAULT_OUT, force=False):
  manifest = [materialize(s, m, out_root, force) for s, m in pairs]
  out_root = Path(out_root)
  out_root.mkdir(parents=True, exist_ok=True)
  manifest_path = out_root / "manifest.json"
  manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
  return manifest, manifest_path


def parse_pair(text):
  if ":" not in text:
    raise argparse.ArgumentTypeError("variant must be substrate:model, e.g. agy:neon")
  substrate, model = text.split(":", 1)
  return substrate, model


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT)
  parser.add_argument("--force", action="store_true", help="replace existing staged variants")
  parser.add_argument(
      "--variant",
      type=parse_pair,
      action="append",
      help="substrate:model; repeatable. Default is Stage A: planverify/agy/hermes on neon",
  )
  args = parser.parse_args(argv)
  pairs = args.variant or STAGE_A
  manifest, manifest_path = materialize_many(pairs, args.out_root, args.force)
  print(f"wrote {manifest_path}")
  for item in manifest:
    print(f"{item['name']}: {item['path']} <- {item['source']}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
