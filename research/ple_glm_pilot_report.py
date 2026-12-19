"""Read-only reconciliation of the pilot journal against the kit's results."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def report(root):
  # Prices in cents/million. Never count an unsettled reservation as an invoice.
  prices = {"zai-org/GLM-5.3-Flash": (15, 3, 50),
            "openai/gpt-oss-120b": (15, 10, 60)}
  totals = defaultdict(lambda: defaultdict(Counter))
  gross = estimate = hold = peak = 0
  pending = stopped = None
  tasks = {}
  for line in (root / "budget.jsonl").read_text().splitlines():
    row = json.loads(line)
    task, event = row["task"], row["event"]
    if event == "start":
      tasks[task] = {"status": "started"}
    elif event == "reserve":
      if pending or stopped:
        raise ValueError("Unexpected concurrent or post-stop reservation")
      pending = (task, row["model"])
      hold = row["units"]
      if hold != (55_000_000 if row["model"] == "zai-org/GLM-5.3-Flash" else 8_400_000):
        raise ValueError("Unexpected reservation amount")
    elif event == "settled":
      model = row["model"]
      if pending != (task, model):
        raise ValueError("Settlement without matching reservation")
      fresh, cached, output = prices[model]
      i, c, o = row["prompt"], row["cached"], row["completion"]
      if not 0 <= c <= i or not 0 <= i * fresh + o * output <= hold:
        raise ValueError("Usage outside reservation")
      totals[task][model].update(calls=1, input=i, cache=c, output=o,
                                 tools=row["tools"], truncated=int(row["cut"]))
      gross += i * fresh + o * output
      estimate += (i - c) * fresh + c * cached + o * output
      pending, hold = None, 0
    elif event == "stop":
      stopped = row["reason"]
    elif event == "finished":
      tasks[task].update(status="finished", usable=row["usable"])
    else:
      raise ValueError(f"Unrecognized event {event}")
    peak = max(peak, gross + hold)
    if (gross + hold != row["authorized_units"] or peak > 500_000_000
        or estimate != row["estimated_units"]):
      raise ValueError("Budget reconciliation failed")

  for task, state in tasks.items():
    run = root / task
    state["usage"] = totals[task]
    if not (run / "results.json").exists():
      continue
    result = json.loads((run / "results.json").read_text())
    trial, = result["tasks"]
    if trial["id"] != task or not result["no_export"]:
      raise ValueError("Unexpected task or export mode")
    state.update(measured=trial["measured"], kind=trial["kind"],
                 reward=trial["reward"] if trial["measured"] else None,
                 seconds=trial["seconds"])
    model_totals = totals[task]["zai-org/GLM-5.3-Flash"]
    state["proxy_minus_kit_tokens"] = {
        k: model_totals[k] - trial["tokens"][k] for k in ("input", "cache", "output")
    }
    folder = run / trial["trial"]
    agent = folder / "agent/plan-verify.txt"
    if agent.exists():
      log = agent.read_text(errors="replace")
      state["verifier_verdicts"] = log.count('"event":"verifier_verdict"')
    if task == "data-hall-mep-routing" and (folder / "verifier/artifacts.json").exists():
      gates = json.loads((folder / "verifier/artifacts.json").read_text())["report"]
      metrics = json.loads((folder / "verifier/metrics.json").read_text())
      state["exec_status"] = metrics.get("exec_status")
      state["schema_pass"] = (gates.get("gate_0") or {}).get("passed")
      state["clashes"] = gates.get("clash_count")
      state["connectivity_pass"] = (gates.get("gates") or {}).get(
          "gate_2_connectivity", {}).get("passed")
  return {"tasks": tasks, "stop": stopped, "settled_estimate_usd": estimate / 1e8,
          "settled_uncached_usd": gross / 1e8, "outstanding_reserve_usd": hold / 1e8,
          "peak_including_reserve_usd": peak / 1e8}


if __name__ == "__main__":
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("pilot", type=Path)
  print(json.dumps(report(parser.parse_args().pilot), indent=2))
