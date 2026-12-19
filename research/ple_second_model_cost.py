"""Reprice the exact frozen 29-task token mix. Offline scenarios, not invoices."""

import json
import subprocess
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
REPO = Path.home() / "Dev/research/ple-harness"
TREE = "939e0fbf102ee582ca9f841b15618e8704cc5508"
REVISION = "cff3e546812e6528c2671ee3a513136254361d78"
PILOT = {"data-hall-mep-routing", "fire-test-validation-memo"}
# Nebius public serverless catalog, 2026-12-19: input/cache-read/output USD/M.
RATES = {
    "zai-org/GLM-5.3-Flash": ("0.15", "0.03", "0.50"),
    "openai/gpt-oss-120b": ("0.15", "0.10", "0.60"),
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": ("0.30", "0.006", "1.20"),
}


def frozen_rows():
  manifest = json.loads(subprocess.check_output(
      ["git", "-C", str(REPO), "show", TREE + ":manifest.json"]
  ))["tasks"]
  rows = {}
  for run in json.loads((DATA / "ple-ledger.json").read_text()):
    if (run["tasks_revision"] != REVISION or
        run["model"] != "openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017"):
      continue
    for row in run["tasks"]:
      task = row["task_id"]
      if task not in manifest or Path(row["trial"]).name != manifest[task]["trial"]:
        continue
      if (task in rows or row["kind"] != "ok" or
          row["reward"] != manifest[task]["reward"]):
        raise ValueError(f"Ambiguous or mismatched trial for {task}")
      tokens = row["tokens"]
      if not (0 <= tokens["cached_input"] <= tokens["input"] and tokens["output"] >= 0):
        raise ValueError(f"Bad token accounting for {task}")
      rows[task] = tokens
  if len(rows) != 29 or rows.keys() != manifest.keys():
    raise ValueError("Incomplete frozen export")
  return rows


def scenarios(rows, tasks):
  total, cached, output = (
      sum(rows[t][key] for t in tasks) for key in ("input", "cached_input", "output")
  )
  costs = {}
  for model, prices in RATES.items():
    fresh, read, generated = map(Decimal, prices)
    # Cache sensitivity changes only the split of a fixed input volume.
    costs[model] = {
        name: str(round(((total - hits) * fresh + hits * read + output * generated)
                        / 1_000_000, 6))
        for name, hits in (("observed_mix", cached), ("half_hits", cached // 2),
                           ("no_hits", 0))
    }
  return {"tasks": len(tasks), "input": total, "cached": cached,
          "output": output, "generation_usd": costs}


if __name__ == "__main__":
  rows = frozen_rows()
  canary = json.loads((DATA / "ple-canary-hiddenmix8.json").read_text())
  subset = {task["id"] for task in canary["tasks"]}
  if len(subset) != 8 or not PILOT <= subset <= rows.keys():
    raise ValueError("Unexpected pilot/canary composition")
  print(json.dumps({
      "artifact_tree": TREE,
      "pilot": scenarios(rows, PILOT),
      "hiddenmix8": scenarios(rows, subset),
      "full": scenarios(rows, rows.keys()),
  }, indent=2))
