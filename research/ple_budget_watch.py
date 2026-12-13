#!/usr/bin/env python3
"""Provider-agnostic live budget watcher for PLE eval runs.

Monitors a running `eval/run.py` process (by PID/PGID) and terminates its
process group when estimated spend reaches a hard dollar cap. Cost combines:

- exact per-call usage written by Harness v2.6+ inside the live serve
  container and read through Docker (`cost_source=exact_usage_log`); exported
  `plan-verify.txt` usage frames are a postmortem/older-harness fallback
- completed-trial usage read from `result.json`/`results.json` plus a
  conservative Docker-egress estimate only until the first exact usage event
  is available (provider-agnostic fallback for older harnesses)

Stdlib only; no paid API calls are ever made by this watcher.
"""

import argparse
import glob
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone


def compute_cost_usd(
    input_tokens,
    output_tokens,
    cached_tokens,
    input_price,
    output_price,
    cached_price=None,
):
  """Cost in USD for the given token counts and per-million prices."""
  cached_p = input_price if cached_price is None else cached_price
  cached = min(max(0, int(cached_tokens or 0)), max(0, int(input_tokens or 0)))
  uncached = max(0, int(input_tokens or 0) - cached)
  return (
      uncached * input_price
      + cached * cached_p
      + max(0, int(output_tokens or 0)) * output_price
  ) / 1_000_000.0


def completed_usage(run_dir):
  """Sums token usage across completed trials in a run directory.

  Args:
    run_dir: PLE eval run directory.

  Returns:
    `(input_tok, output_tok, cached_tok, n_completed_trials)`. Falls back to
    `results.json` task token sums when no per-trial `result.json` exists.
  """
  run_dir = str(run_dir)
  pattern = os.path.join(
      run_dir, "attempt1", "jobs", "dev", "*", "result.json"
  )
  input_tok = output_tok = cached_tok = n = 0
  seen = set()
  for path in sorted(glob.glob(pattern)):
    trial = os.path.dirname(path)
    if trial in seen:
      continue
    seen.add(trial)
    try:
      with open(path) as fh:
        data = json.load(fh)
    except (OSError, ValueError):
      continue
    agent = data.get("agent_result") or {}
    try:
      input_tok += int(agent.get("n_input_tokens") or 0)
      output_tok += int(agent.get("n_output_tokens") or 0)
      cached_tok += int(agent.get("n_cache_tokens") or 0)
      n += 1
    except (TypeError, ValueError):
      continue
  if n:
    return input_tok, output_tok, cached_tok, n
  results_path = os.path.join(run_dir, "results.json")
  try:
    with open(results_path) as fh:
      data = json.load(fh)
  except (OSError, ValueError):
    return 0, 0, 0, 0
  for task in data.get("tasks", []):
    tokens = task.get("tokens") or {}
    try:
      input_tok += int(tokens.get("input") or 0)
      output_tok += int(tokens.get("output") or 0)
      cached_tok += int(
          tokens.get("cache") or tokens.get("cached_input") or 0
      )
      n += 1
    except (TypeError, ValueError):
      continue
  return input_tok, output_tok, cached_tok, n


def parse_egress_bytes(log_text):
  """Sums `bytes_up`/`bytes_down` across `"closed"` egress log frames."""
  up = down = 0
  for line in (log_text or "").splitlines():
    line = line.strip()
    if not line.startswith("{"):
      continue
    try:
      obj = json.loads(line)
    except ValueError:
      continue
    if obj.get("kind") != "closed":
      continue
    try:
      up += int(obj.get("bytes_up") or 0)
      down += int(obj.get("bytes_down") or 0)
    except (TypeError, ValueError):
      continue
  return up, down


def parse_usage_events(log_text):
  """Sums per-call harness usage lines in one `plan-verify.txt` log."""
  input_tok = output_tok = cached_tok = n = 0
  for line in (log_text or "").splitlines():
    line = line.strip()
    if not line.startswith("harness: usage {"):
      continue
    payload = line[len("harness: usage "):]
    try:
      obj = json.loads(payload)
    except ValueError:
      try:
        obj = json.loads(payload.replace('\\"', '"'))
      except ValueError:
        continue
    try:
      input_tok += int(
          obj.get("input_tokens") or obj.get("prompt_tokens") or 0
      )
      output_tok += int(
          obj.get("output_tokens") or obj.get("completion_tokens") or 0
      )
      cached_tok += int(
          obj.get("cache_read_tokens") or obj.get("cached_tokens") or 0
      )
      n += 1
    except (TypeError, ValueError):
      continue
  return input_tok, output_tok, cached_tok, n


def parse_usage_frames(log_text):
  """Sums bare per-call JSON usage frames written inside a serve container."""
  input_tok = output_tok = cached_tok = n = 0
  for line in (log_text or "").splitlines():
    line = line.strip()
    if not line.startswith("{"):
      continue
    try:
      obj = json.loads(line)
    except ValueError:
      continue
    try:
      input_tok += int(
          obj.get("input_tokens") or obj.get("prompt_tokens") or 0
      )
      output_tok += int(
          obj.get("output_tokens") or obj.get("completion_tokens") or 0
      )
      cached_tok += int(
          obj.get("cache_read_tokens") or obj.get("cached_tokens") or 0
      )
      n += 1
    except (TypeError, ValueError):
      continue
  return input_tok, output_tok, cached_tok, n


def live_usage(run_dir):
  """Sums exact per-call usage mirrored into live trial harness logs."""
  pattern = os.path.join(
      str(run_dir), "attempt1", "jobs", "dev", "*", "agent",
      "plan-verify.txt",
  )
  input_tok = output_tok = cached_tok = n = 0
  for path in sorted(glob.glob(pattern)):
    try:
      with open(path, errors="replace") as fh:
        text = fh.read()
    except OSError:
      continue
    i, o, c, count = parse_usage_events(text)
    input_tok += i
    output_tok += o
    cached_tok += c
    n += count
  return input_tok, output_tok, cached_tok, n


def eval_run_id(run_dir):
  """Reads the latest eval-generated serve-stack run label from job files."""
  for path in sorted(
      glob.glob(os.path.join(str(run_dir), "attempt*", "job.yaml")),
      reverse=True,
  ):
    try:
      with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    except OSError:
      continue
    match = re.search(r"(?m)^\s+run:\s*([0-9a-f]{6,64})\s*$", text)
    if match:
      return match.group(1)
  return None


def active_container_usage(run_id=None):
  """Sums in-flight exact usage files from running serve containers."""
  command = ["docker", "ps", "--filter", "name=plebench-serve"]
  if run_id:
    command += ["--filter", f"label=plebench.run={run_id}"]
  command += ["--format", "{{.Names}}"]
  try:
    ps = subprocess.run(
        command,
        capture_output=True, text=True, timeout=10, check=False,
    )
  except (OSError, subprocess.SubprocessError):
    return 0, 0, 0, 0
  input_tok = output_tok = cached_tok = n = 0
  for name in ps.stdout.split():
    try:
      cat = subprocess.run(
          [
              "docker", "exec", name, "sh", "-c",
              "cat /tmp/ple_harness_usage.jsonl 2>/dev/null || true",
          ],
          capture_output=True, text=True, timeout=10, check=False,
      )
    except (OSError, subprocess.SubprocessError):
      continue
    i, o, c, count = parse_usage_frames(cat.stdout or "")
    input_tok += i
    output_tok += o
    cached_tok += c
    n += count
  return input_tok, output_tok, cached_tok, n


def active_egress_bytes(run_id=None):
  """Sums live egress bytes across running `plebench-egress` containers."""
  command = ["docker", "ps", "--filter", "name=plebench-egress"]
  if run_id:
    command += ["--filter", f"label=plebench.run={run_id}"]
  command += ["--format", "{{.Names}}"]
  try:
    ps = subprocess.run(
        command,
        capture_output=True, text=True, timeout=10, check=False,
    )
  except (OSError, subprocess.SubprocessError):
    return 0, 0
  up = down = 0
  for name in ps.stdout.split():
    try:
      logs = subprocess.run(
          ["docker", "logs", name],
          capture_output=True, text=True, timeout=15, check=False,
      )
    except (OSError, subprocess.SubprocessError):
      continue
    u, d = parse_egress_bytes((logs.stdout or "") + "\n" + (logs.stderr or ""))
    up += u
    down += d
  return up, down


def final_usage_cost(
    run_dir,
    input_price,
    output_price,
    cached_price=None,
):
  """Computes authoritative post-exit usage/cost for watcher reconciliation.

  Completed trial `result.json` usage is authoritative. Exported exact usage
  frames are only a fallback for cancelled/unmeasured trials that never wrote
  result usage.
  """
  in_tok, out_tok, cached_tok, n_trials = completed_usage(run_dir)
  if n_trials:
    cost = compute_cost_usd(
        in_tok, out_tok, cached_tok,
        input_price, output_price, cached_price,
    )
    return cost, in_tok, out_tok, cached_tok, n_trials, 0, "completed_trial_usage"
  live_in, live_out, live_cached, live_events = live_usage(run_dir)
  cost = compute_cost_usd(
      live_in, live_out, live_cached,
      input_price, output_price, cached_price,
  )
  source = "exact_usage_log" if live_events else "no_completed_usage"
  return cost, live_in, live_out, live_cached, n_trials, live_events, source


def _utcnow():
  return datetime.now(timezone.utc).isoformat()


def _log(path, message):
  with open(path, "a") as fh:
    fh.write(f"{_utcnow()} {message}\n")


def _terminate(pid, log):
  """Escalates SIGINT -> SIGTERM -> SIGKILL on the watched process group."""
  for sig, wait in (
      (signal.SIGINT, 15), (signal.SIGTERM, 15), (signal.SIGKILL, 0),
  ):
    try:
      os.killpg(pid, sig)
    except (ProcessLookupError, PermissionError):
      try:
        os.kill(pid, sig)
      except (ProcessLookupError, PermissionError):
        return
    _log(log, f"sent {signal.Signals(sig).name} to pgid/pid {pid}")
    if wait:
      deadline = time.monotonic() + wait
      while time.monotonic() < deadline:
        try:
          os.kill(pid, 0)
        except ProcessLookupError:
          return
        time.sleep(1)


def main(argv=None):
  parser = argparse.ArgumentParser(
      description=(
          "Provider-agnostic live budget watcher for PLE eval runs: "
          "terminates the watched process group when estimated spend "
          "reaches --cap-usd."
      )
  )
  parser.add_argument(
      "--pid", type=int, required=True,
      help="process/PGID to monitor and terminate on cap",
  )
  parser.add_argument(
      "--run-dir", type=str, required=True,
      help="PLE eval run directory (e.g. /home/linuxuser/ple/runs/x)",
  )
  parser.add_argument(
      "--cap-usd", type=float, required=True, help="hard dollar cap",
  )
  parser.add_argument(
      "--input-price-per-million", type=float, required=True,
  )
  parser.add_argument(
      "--output-price-per-million", type=float, required=True,
  )
  parser.add_argument(
      "--cached-input-price-per-million", type=float, default=None,
      help=(
          "defaults to --input-price-per-million for conservative "
          "accounting"
      ),
  )
  parser.add_argument(
      "--log", type=str, required=True,
      help="append-only UTC timestamped log file",
  )
  parser.add_argument("--poll-sec", type=int, default=30)
  parser.add_argument(
      "--bytes-per-token", type=float, default=3.5,
      help="conservative egress JSON bytes to tokens conversion",
  )
  parser.add_argument(
      "--no-egress", action="store_true",
      help="disable live docker egress estimation",
  )
  args = parser.parse_args(argv)

  _log(
      args.log,
      f"watcher start pid={args.pid} cap={args.cap_usd} "
      f"in_price={args.input_price_per_million} "
      f"out_price={args.output_price_per_million} "
      f"cached_price={args.cached_input_price_per_million} "
      f"run_dir={args.run_dir}",
  )
  while True:
    try:
      os.kill(args.pid, 0)
    except ProcessLookupError:
      cost, in_tok, out_tok, cached_tok, n_trials, usage_events, source = (
          final_usage_cost(
              args.run_dir,
              args.input_price_per_million,
              args.output_price_per_million,
              args.cached_input_price_per_million,
          )
      )
      _log(
          args.log,
          f"final_reconciliation total_usd={cost:.6f} completed_trials={n_trials} "
          f"in={in_tok} cached={cached_tok} out={out_tok} "
          f"usage_events={usage_events} cost_source={source}",
      )
      _log(args.log, f"watched pid {args.pid} exited — watcher done")
      return 0
    in_tok, out_tok, cached_tok, n_trials = completed_usage(args.run_dir)
    live_in, live_out, live_cached, live_events = live_usage(args.run_dir)
    run_id = eval_run_id(args.run_dir)
    active_in, active_out, active_cached, active_events = (
        active_container_usage(run_id)
    )
    egress_up = egress_down = 0
    inflight_usd = 0.0
    usage_events = active_events or live_events
    if active_events:
      cost_source = "exact_usage_log"
      completed_usd = compute_cost_usd(
          in_tok, out_tok, cached_tok,
          args.input_price_per_million,
          args.output_price_per_million,
          args.cached_input_price_per_million,
      )
      inflight_usd = compute_cost_usd(
          active_in, active_out, active_cached,
          args.input_price_per_million,
          args.output_price_per_million,
          args.cached_input_price_per_million,
      )
      in_tok += active_in
      out_tok += active_out
      cached_tok += active_cached
    elif live_events:
      cost_source = "exact_usage_log"
      in_tok, out_tok, cached_tok = live_in, live_out, live_cached
      completed_usd = compute_cost_usd(
          in_tok, out_tok, cached_tok,
          args.input_price_per_million,
          args.output_price_per_million,
          args.cached_input_price_per_million,
      )
    else:
      cost_source = "trial_usage_plus_egress"
      completed_usd = compute_cost_usd(
          in_tok, out_tok, cached_tok,
          args.input_price_per_million,
          args.output_price_per_million,
          args.cached_input_price_per_million,
      )
      if not args.no_egress:
        egress_up, egress_down = active_egress_bytes(run_id)
        inflight_usd = compute_cost_usd(
            int(egress_up / args.bytes_per_token),
            int(egress_down / args.bytes_per_token),
            0,
            args.input_price_per_million,
            args.output_price_per_million,
            args.cached_input_price_per_million,
        )
    total_usd = completed_usd + inflight_usd
    _log(
        args.log,
        f"total_usd={total_usd:.6f} completed_usd={completed_usd:.6f} "
        f"inflight_usd={inflight_usd:.6f} completed_trials={n_trials} "
        f"in={in_tok} cached={cached_tok} out={out_tok} "
        f"egress_up={egress_up} egress_down={egress_down} "
        f"usage_events={usage_events} cost_source={cost_source}",
    )
    if total_usd >= args.cap_usd:
      _log(
          args.log,
          f"cap reached: {total_usd:.6f} >= {args.cap_usd} — "
          f"terminating pid {args.pid}",
      )
      _terminate(args.pid, args.log)
      return 2
    time.sleep(args.poll_sec)


if __name__ == "__main__":
  sys.exit(main())
