"""Offline v2.30 worker controls. No generated commands or model calls are run."""

import asyncio
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_ple_harness_v2 import (
    LoggingAgentSession, RESEARCH_DIR, _FakeAgentMsg, _fake_reply, serve,
)

DATA = RESEARCH_DIR / "data/ple-glm-pilot-20261219"
STUB = 'raise SystemExit("submission stub was never replaced: no model was authored.")'


class OfflineSession(LoggingAgentSession):
  def __init__(self, folder):
    super().__init__()
    self.workdir = folder
    self.left = 3200

  def time_left(self):
    return self.left

  async def exec(self, command, timeout_sec=120):
    # Only the harness-authored lint script, never the captured tool commands.
    if not command.startswith("CHECK_FIRST_OUTPUT=1 ") or timeout_sec != 10:
      raise AssertionError("unexpected exec")
    self.exec_calls.append(command)
    proc = await asyncio.to_thread(
        subprocess.run, ["/bin/sh", "-s"], input=command, text=True, cwd=self.workdir,
        capture_output=True, timeout=timeout_sec,
    )
    if proc.returncode:
      raise AssertionError(proc.stderr)
    return {"exit_code": 0, "output": proc.stdout}

  def events(self, name):
    rows = [json.loads(s[len("ple_trace "):]) for s in self.logs if s.startswith("ple_trace ")]
    return [r for r in rows if r["event"] == name]


class DeliveryReplay(unittest.IsolatedAsyncioTestCase):
  def setUp(self):
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.session = OfflineSession(folder.name)
    self.file = Path(folder.name, "output/solution.py")
    self.file.parent.mkdir()
    self.file.write_text(STUB)
    self.paths = ["/output/solution.py"]
    self.guard = serve.DeliveryWindow(self.paths, 3200, 1260)
    self.messages = serve.conversation("worker", self.session, "project")

  async def test_first_output_is_not_just_existence(self):
    for content in ("", STUB, "import sys\npass", "def invalid(", "print(42)"):
      self.file.write_text(content)
      self.assertIs(await serve.first_output(self.session, self.paths), content == "print(42)")
    self.assertIsNone(await serve.first_output(self.session, [str(self.file.parent)]))
    self.file.unlink()
    self.assertIs(await serve.first_output(self.session, self.paths), False)

  async def test_midpoint_and_successful_early_delivery(self):
    self.session.left = 2231
    await self.guard.check(self.session, self.messages, 1260)
    self.assertFalse(self.session.exec_calls)
    self.session.left = 2230
    await self.guard.check(self.session, self.messages, 1260)
    self.assertIn("switch to construction", self.messages[-1]["content"])
    self.file.write_text("print(42)")
    guard = serve.DeliveryWindow(self.paths, None, 0)
    self.session.left = None
    for _ in range(60):
      guard.record([{"function": {"name": "bash"}}])
      await guard.check(self.session, self.messages, 0)
    self.assertEqual(len(self.session.exec_calls), 2)
    self.assertEqual(len(self.messages), 3)
    self.assertEqual(guard.focus_until, 0)

  async def test_probe_error_and_wrap_up_do_not_restrict_tools(self):
    self.guard.turns = 40
    self.session.left = 1300
    await self.guard.check(self.session, self.messages, 1260)
    self.assertFalse(self.session.exec_calls)
    self.session.left = 1900
    with patch.object(self.session, "exec", side_effect=serve.taskbridge.TaskError("offline")):
      await self.guard.check(self.session, self.messages, 1260)
    self.assertEqual(self.session.events("delivery_checkpoint")[0]["output"], "unknown")
    self.assertEqual(self.guard.focus_until, 0)
    self.assertEqual(len(self.messages), 2)

  async def test_image_burst_and_productive_transition(self):
    for _ in range(6):
      self.guard.record([{"function": {"name": "view_image"}}] * 2)
      await self.guard.check(self.session, self.messages, 1260)
    self.assertIn("Exploration checkpoint", self.messages[-1]["content"])
    self.file.write_text("print(42)")
    self.session.left = 2200
    await self.guard.check(self.session, self.messages, 1260)
    self.assertEqual(self.guard.focus_until, 0)
    self.assertEqual(len(self.messages), 3)
    self.assertEqual(self.session.events("delivery_checkpoint")[-1]["output"], "present")

  async def test_pilot_sequence(self):
    replay = json.loads((DATA / "control-replay.json").read_text())
    journal = [json.loads(line) for line in (DATA / "budget.jsonl").read_text().splitlines()]
    responses = [r for r in journal if r["event"] == "settled"]
    worker = replay["worker"]
    start = responses[worker[0]["call"] - 2]["ts"]
    offered = []
    executed = []

    async def create(**kwargs):
      record = worker[len(offered)]
      response = responses[record["call"] - 1]
      self.session.left = 3200 - (response["ts"] - start)
      offered.append([t["function"]["name"] for t in kwargs["tools"]])
      self.assertEqual(len(record["tools"]), response["tools"])
      calls = [
          {"id": f"{record['call']}-{i}", "function": {"name": name, "arguments": "{}"}}
          for i, name in enumerate(record["tools"])
      ]
      return _fake_reply(_FakeAgentMsg(tool_calls=calls, content=None if calls else "end"),
                         prompt_tokens=response["prompt"])

    async def tool(session, fn, images, read_only):
      executed.append(fn["name"])
      return "observation"

    with patch.object(serve.client, "chat", create=True) as chat, \
         patch.object(serve, "run_tool", tool), \
         patch.object(serve, "USAGE_LOG_PATH", str(self.file.parent / "usage")):
      chat.completions.create = create
      await serve.agent(self.session, self.messages, serve.TOOLS, 1260, final=True,
                        usage={"delivery": self.guard})
    events = self.session.events("delivery_checkpoint")
    self.assertEqual([(r["stage"], r["turns"], r["output"]) for r in events],
                     [("exploration", 24, "absent"), ("build", 40, "absent")])
    self.assertEqual(len(self.session.exec_calls), 3)
    self.assertEqual(self.session.events("delivery_recheck")[0]["turns"], 43)
    self.assertEqual([n for n, names in enumerate(offered) if "view_image" not in names],
                     [40, 41, 42])
    self.assertTrue(all("write_file" in names and "bash" in names for names in offered))
    # The recorded tool sequence requests images on both calls 54 and 56.
    self.assertEqual(executed.count("view_image"), 32)
    print("Pilot checkpoints:", [(worker[e["turns"] - 1]["call"], e["views"],
                                   responses[worker[e["turns"] - 1]["call"] - 1]["ts"] - start)
                                  for e in events])

  async def test_ineffective_image_pruning_trims_once_and_measures_again(self):
    replay = json.loads((DATA / "control-replay.json").read_text())
    for before, after in replay["compaction_pairs"]:
      messages = [{"role": "tool", "tool_call_id": str(i), "content": "A" * 3000}
                  for i in range(25)]
      signed = {"role": "assistant", "provider": {"signature": "intact"}}
      messages.insert(0, signed)
      pending = await serve.measure_compaction(self.session, messages, (before, "images"), after)
      self.assertEqual(pending, (after, "fallback"))
      self.assertEqual(len([m for m in messages[1:] if len(m["content"]) < 3000]), 16)
      self.assertEqual([m["tool_call_id"] for m in messages[1:]], list(map(str, range(25))))
      self.assertIs(messages[0], signed)
      self.assertTrue(all(len(m["content"]) == 3000 for m in messages[-4:]))
      self.assertIsNone(await serve.measure_compaction(self.session, messages, pending, after + 2))
    self.assertEqual(len(self.session.events("compaction_fallback")), 8)
    self.assertEqual(self.session.events("compaction_result")[-1]["net_reduction"], -2)
    self.assertIsNone(await serve.measure_compaction(self.session, messages, (200000, "tools"), 170000))
    self.assertEqual(len(self.session.events("compaction_fallback")), 8)

  async def test_measurement_uses_actual_next_calls(self):
    tokens = iter([120000, 122000, 80000])
    seen = []
    self.messages.extend(
        {"role": "tool", "tool_call_id": str(i), "content": "x" * 4000}
        for i in range(10)
    )
    for _ in range(2):
      self.messages.append({"role": "user", "content": [{"type": "image_url"}]})

    async def create(**kwargs):
      seen.append(len(kwargs["messages"][2]["content"]))
      calls = [{"id": "step", "function": {"name": "bash", "arguments": "{}"}}]
      msg = _FakeAgentMsg(tool_calls=calls) if len(seen) < 3 else _FakeAgentMsg(content="end")
      return _fake_reply(msg, prompt_tokens=next(tokens))

    with patch.object(serve.client, "chat", create=True) as chat, \
         patch.object(serve, "run_tool", return_value="ok"), \
         patch.object(serve, "USAGE_LOG_PATH", str(self.file.parent / "usage")):
      chat.completions.create = create
      await serve.agent(self.session, self.messages, [], 1260)
    self.assertEqual(seen[:2], [4000, 4000])
    self.assertLess(seen[2], 1000)
    self.assertEqual([(r["stage"], r["net_reduction"])
                      for r in self.session.events("compaction_result")],
                     [("images", -2000), ("fallback", 42000)])


if __name__ == "__main__":
  unittest.main()
