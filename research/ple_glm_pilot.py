"""Single-use, runner-only GLM pilot. Real paid calls require --run-approved-pilot.

Both roles share one serialized, write-ahead budget. Never restart against a
fresh ledger to recover a failed task. This is not part of the submission.
"""

import argparse
import http.client
import json
import os
import secrets
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
  from dotenv import dotenv_values
except ImportError:
  dotenv_values = None  # Only needed by the runner, not offline budget tests.

KIT = Path("/root/ple")
ROOT = Path("/root/ple-glm-pilot-20261219")
REV = "cff3e546812e6528c2671ee3a513136254361d78"
TASKS = Path("/root/.cache/plebench/tasks") / REV / "tasks"
GLM = "zai-org/GLM-5.3-Flash"
JUDGE = "openai/gpt-oss-120b"
ROUTING = "data-hall-mep-routing"
FIRE = "fire-test-validation-memo"
CAP = 500_000_000  # hundredths of a microdollar; $0.15/M = 15 units/token.
# Conservative upper bounds above each model's entire context, priced as
# output. No cache savings credited toward the authorization.
PRICES = {GLM: (1_100_000, 15, 3, 50), JUDGE: (140_000, 15, 10, 60)}


def upstream(key, body):
  conn = http.client.HTTPSConnection("api.tokenfactory.nebius.com", timeout=1800)
  try:
    conn.request("POST", "/v1/chat/completions", json.dumps(body).encode(),
                 {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    response = conn.getresponse()
    if response.status != 200:
      return response.status, None
    return 200, json.loads(response.read())
  finally:
    conn.close()


class Gate:
  def __init__(self, journal, call):
    self.journal = journal
    self.call = call
    self.lock = threading.Lock()
    self.charged = self.estimate = self.stalls = 0
    self.task = None
    self.stopped = None

  def log(self, event, **fields):
    record = dict(ts=int(time.time()), event=event, task=self.task,
                  authorized_units=self.charged, estimated_units=self.estimate, **fields)
    self.journal.write(json.dumps(record) + "\n")
    self.journal.flush()
    os.fsync(self.journal.fileno())

  def stop(self, why):
    self.stopped = why
    self.log("stop", reason=why)
    return 403, {"error": {"message": why}}

  def request(self, model, body):
    with self.lock:
      if self.stopped:
        return 403, {"error": {"message": "pilot stopped"}}
      if (ROOT / "STOP").exists():
        return self.stop("manual stop")
      if (self.task not in (ROUTING, FIRE) or model not in PRICES
          or (model == JUDGE and self.task != FIRE)
          or not isinstance(body, dict) or body.get("model") != model
          or body.get("stream") or body.get("n", 1) != 1 or "best_of" in body):
        return self.stop("unexpected request")
      context, fresh, cached, output = PRICES[model]
      reserve = context * output
      if self.charged + reserve > CAP:
        return self.stop("insufficient budget for maximum request")
      self.charged += reserve
      self.log("reserve", model=model, units=reserve)
      try:
        status, reply = self.call(body)
        if status != 200:
          return self.stop(f"upstream HTTP {status}")
        usage = reply["usage"]
        prompt = usage["prompt_tokens"]
        completion = usage["completion_tokens"]
        hits = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        if (any(type(x) is not int for x in (prompt, completion, hits))
            or not 0 <= hits <= prompt or prompt <= 0 or completion < 0
            or prompt + completion > context
            or usage.get("total_tokens", prompt + completion) != prompt + completion):
          return self.stop("unreconciled usage")
        choice, = reply["choices"]
        calls = len(choice["message"].get("tool_calls") or [])
        cut = choice["finish_reason"] == "length"
        if model == GLM:
          self.stalls = self.stalls + 1 if cut and not calls else 0
        charge = prompt * fresh + completion * output
        self.charged += charge - reserve
        self.estimate += charge - hits * (fresh - cached)
        self.log("settled", model=model, prompt=prompt, cached=hits,
                 completion=completion, tools=calls, cut=cut)
        if self.stalls >= 2:
          return self.stop("two consecutive truncated turns without tools")
        return 200, reply
      except Exception as exc:
        # The upstream may have billed a timed-out call. Keep its entire reserve.
        return self.stop("unresolved " + type(exc).__name__)


class Handler(BaseHTTPRequestHandler):
  def log_message(self, *args):
    pass

  def do_POST(self):
    role = self.server.roles.get(self.headers.get("Authorization"))
    if self.path != "/v1/chat/completions" or not role:
      self.send_error(403)
      return
    try:
      size = int(self.headers.get("Content-Length", "0"))
      if not 0 < size <= 32 * 1024 * 1024:
        raise ValueError
      body = json.loads(self.rfile.read(size))
    except ValueError:
      self.send_error(400)
      return
    status, reply = self.server.gate.request(role, body)
    raw = json.dumps(reply).encode()
    self.send_response(status)
    self.send_header("Content-Type", "application/json")
    self.send_header("Content-Length", str(len(raw)))
    self.end_headers()
    try:
      self.wfile.write(raw)
    except OSError:
      # Cancellation cannot release a reservation or undo settled usage.
      pass


def evaluate(task, env):
  out = ROOT / task
  with (ROOT / (task + ".log")).open("x") as log:
    result = subprocess.run([
        str(KIT / ".venv/bin/python"), "-u", "eval/ple_regrade_prebuilt.py",
        str(ROOT / "entry"), "--tasks-dir", str(TASKS), "--tasks", task,
        "--trials", "1", "--attempts", "1", "--no-export", "--out", str(out),
        "--model-base-url", "http://localhost:4003/v1",
    ], env=env, cwd=KIT, stdout=log, stderr=subprocess.STDOUT)
  if result.returncode:
    return False
  summary = json.loads((out / "results.json").read_text())
  row, = summary["tasks"]
  if (row["id"] != task or row["status"] != "ok" or not row["measured"]
      or not summary["complete"] or not summary["no_export"]):
    return False
  files = out / "artifacts" / task / "files"
  if task == ROUTING:
    report = json.loads((out / row["trial"] / "verifier/artifacts.json").read_text())
    return ((report.get("report", {}).get("gate_0") or {}).get("passed") is True and
            any(p.stat().st_size for p in files.rglob("solution.py")))
  return any(p.is_file() and p.stat().st_size for p in files.rglob("*"))


def run():
  if dotenv_values is None:
    raise SystemExit("Run with the PLE kit environment (python-dotenv required)")
  os.umask(0o077)
  key = dotenv_values("/root/.ple-nebius-direct.env")["NEBIUS_API_KEY"]
  if not key:
    raise ValueError("missing provider configuration")
  env = {k: os.environ[k] for k in ("HOME", "PATH", "LANG") if k in os.environ}
  env.update(PYTHONPATH=str(KIT), MODEL_API_KEY=secrets.token_hex(24),
             JUDGE_API_KEY=secrets.token_hex(24), JUDGE_MODEL=JUDGE,
             JUDGE_BASE_URL="http://localhost:4003/v1")
  with ThreadingHTTPServer(("172.17.0.1", 4003), Handler) as server, \
      (ROOT / "budget.jsonl").open("x") as journal:
    gate = Gate(journal, lambda body: upstream(key, body))
    server.gate = gate
    server.roles = {"Bearer " + env["MODEL_API_KEY"]: GLM,
                    "Bearer " + env["JUDGE_API_KEY"]: JUDGE}
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
      for task in (ROUTING, FIRE):
        if shutil.disk_usage(ROOT).free < 45 * 1024**3 or (ROOT / "STOP").exists():
          gate.stop("preflight stop")
          break
        with gate.lock:
          gate.task = task
          gate.stalls = 0
          gate.log("start")
        ok = evaluate(task, env)
        with gate.lock:
          gate.log("finished", usable=ok, stopped=gate.stopped)
          gate.task = None
          if not ok or gate.stopped:
            break
    finally:
      server.shutdown()


if __name__ == "__main__":
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--run-approved-pilot", action="store_true", required=True)
  parser.parse_args()
  run()
