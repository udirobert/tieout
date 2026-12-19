"""Unit tests for Harness Architecture v2 in ple-harness/serve.py.

`openai` and `websockets` are not installed on this machine, so both are
stubbed before `serve` is imported — the harness only touches them at
import time (`AsyncOpenAI` construction, exception classes, MCPClient
base) and the tests never hit the network.
"""

import asyncio
import base64
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest.mock import patch

RESEARCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = RESEARCH_DIR.parent
SERVE_CANDIDATES = [
    Path(os.environ["PLE_HARNESS_SERVE"]) if os.environ.get("PLE_HARNESS_SERVE") else None,
    Path.home() / "Dev" / "research" / "ple-harness" / "serve.py",
]
SERVE_CANDIDATES = [p for p in SERVE_CANDIDATES if p is not None]
SERVE_PATH = next((p for p in SERVE_CANDIDATES if p.exists()), SERVE_CANDIDATES[0])
PROBE_PATH = str(RESEARCH_DIR / "ple_probe_report.py")
RUNS = RESEARCH_DIR / "ple-runs"

SERVE_AVAILABLE = SERVE_PATH.exists()
SERVE_SKIP_REASON = "ple-harness checkout not available; set PLE_HARNESS_SERVE to its serve.py"

os.environ.setdefault("MODEL_NAME", "gemini-3-pro")
os.environ.setdefault("OPENAI_API_KEY", "test")


def _stub_modules():
  openai = types.ModuleType("openai")

  class APIError(Exception):
    status_code = None

  class AsyncOpenAI:
    def __init__(self, **kwargs):
      self.kwargs = kwargs

  openai.APIError = APIError
  openai.AsyncOpenAI = AsyncOpenAI
  sys.modules.setdefault("openai", openai)

  taskbridge = types.ModuleType("taskbridge")

  class TaskError(Exception):
    pass

  class MCPError(Exception):
    pass

  class MCPClient:
    def __init__(self, session, url, client=None):
      self.session = session

    async def initialize(self):
      pass

    async def list_tools(self):
      return []

    async def call_tool(self, name, arguments):
      return {}

  def run(handler, port=None):
    raise SystemExit("stub")

  taskbridge.TaskError = TaskError
  taskbridge.MCPError = MCPError
  taskbridge.MCPClient = MCPClient
  taskbridge.run = run
  sys.modules["taskbridge"] = taskbridge


_stub_modules()
if SERVE_AVAILABLE:
  spec = importlib.util.spec_from_file_location("ple_serve", str(SERVE_PATH))
  serve = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(serve)
else:
  serve = None

probe_spec = importlib.util.spec_from_file_location("ple_probe", PROBE_PATH)
probe = importlib.util.module_from_spec(probe_spec)
probe_spec.loader.exec_module(probe)

FIG_PATH = str(RESEARCH_DIR / "ple_figures.py")
fig_spec = importlib.util.spec_from_file_location("ple_figures", FIG_PATH)
figures = importlib.util.module_from_spec(fig_spec)
fig_spec.loader.exec_module(figures)

COVER_PATH = str(RESEARCH_DIR / "ple_cover.py")
cover_spec = importlib.util.spec_from_file_location("ple_cover", COVER_PATH)
cover = importlib.util.module_from_spec(cover_spec)
cover_spec.loader.exec_module(cover)

WATCH_PATH = str(RESEARCH_DIR / "ple_budget_watch.py")
watch_spec = importlib.util.spec_from_file_location("ple_budget_watch", WATCH_PATH)
watch = importlib.util.module_from_spec(watch_spec)
watch_spec.loader.exec_module(watch)

DISK_WATCH_PATH = str(RESEARCH_DIR / "ple_disk_watch.py")
disk_watch_spec = importlib.util.spec_from_file_location(
    "ple_disk_watch", DISK_WATCH_PATH
)
disk_watch = importlib.util.module_from_spec(disk_watch_spec)
disk_watch_spec.loader.exec_module(disk_watch)

ENDPOINT_PROBE_PATH = str(RESEARCH_DIR / "ple_endpoint_probe.py")
endpoint_probe_spec = importlib.util.spec_from_file_location(
    "ple_endpoint_probe", ENDPOINT_PROBE_PATH
)
endpoint_probe = importlib.util.module_from_spec(endpoint_probe_spec)
endpoint_probe_spec.loader.exec_module(endpoint_probe)

PROXY_USAGE_PATH = str(RESEARCH_DIR / "ple_proxy_usage_logger.py")
proxy_usage_spec = importlib.util.spec_from_file_location(
    "ple_proxy_usage_logger", PROXY_USAGE_PATH
)
proxy_usage = importlib.util.module_from_spec(proxy_usage_spec)
proxy_usage_spec.loader.exec_module(proxy_usage)


class TestPleFigures(unittest.TestCase):

  DATA = RESEARCH_DIR / "data"

  def test_valid_svg_generation(self):
    with tempfile.TemporaryDirectory() as tmp:
      figures.main([
          "--ledger", str(self.DATA / "ple-ledger.json"),
          "--catalog", str(self.DATA / "ple-dev-catalog.json"),
          "--out-dir", tmp,
      ])
      for name in (
          "fig1-harness-v2-architecture.svg",
          "fig2-score-vs-cost-pareto.svg",
          "fig3-dev-task-coverage.svg",
      ):
        p = Path(tmp) / name
        self.assertTrue(p.stat().st_size > 1000)
        ET.fromstring(p.read_text())
      self.assertTrue((Path(tmp) / "summary.md").exists())

  def test_measured_tasks_join_real_ledger(self):
    with tempfile.TemporaryDirectory() as tmp:
      figures.main([
          "--ledger", str(self.DATA / "ple-ledger.json"),
          "--catalog", str(self.DATA / "ple-dev-catalog.json"),
          "--out-dir", tmp,
      ])
      fig3 = (Path(tmp) / "fig3-dev-task-coverage.svg").read_text()
      self.assertIn(
          "Measured: 29/29 | Hiddenmix8 measured: 8/8 |"
          " Holdout-5 measured: 5/5",
          fig3,
      )
      self.assertIn("coverage and local judge variance", fig3)
      self.assertIn("Bars are means across three local judge samples", fig3)
      self.assertIn("0.387 [0.31-0.55]", fig3)
      summary = (Path(tmp) / "summary.md").read_text()
      self.assertIn("fire-test-validation-memo", summary)
      self.assertIn("wind-diaphragm-shear", summary)
      for tid in ("fire-test-validation-memo", "wind-diaphragm-shear"):
        line = next(l for l in summary.splitlines() if l.startswith(f"| {tid}"))
        self.assertNotIn("| — |", line)
        self.assertIn("| ok |", line)
      fire = next(
          l for l in summary.splitlines()
          if l.startswith("| fire-test-validation-memo")
      )
      self.assertIn("0.7452", fire)
      self.assertIn("| hiddenmix8 |", fire)
      self.assertIn("conservative uncached attempt cost:", summary)
      fig2 = (Path(tmp) / "fig2-score-vs-cost-pareto.svg").read_text()
      self.assertIn("gptoss-v2-t0", fig2)
      self.assertIn("Neon / Hermes", fig2)
      self.assertIn("Projected Gemini 4 Neon cost", fig2)

  def test_cover_svg_generation(self):
    with tempfile.TemporaryDirectory() as tmp:
      out = Path(tmp) / "cover.svg"
      cover.main(["--out", str(out)])
      content = out.read_text()
      root = ET.fromstring(content)
      self.assertEqual(root.attrib["width"], "1200")
      self.assertEqual(root.attrib["height"], "630")
      self.assertIn("plan-verify", content)
      self.assertIn("29/29", content)
      self.assertIn("0.328–0.344", content)

  def test_empty_ledger_resilience(self):
    with tempfile.TemporaryDirectory() as tmp:
      empty = Path(tmp) / "empty.json"
      empty.write_text("[]")
      figures.main([
          "--ledger", str(empty),
          "--catalog", str(self.DATA / "ple-dev-catalog.json"),
          "--out-dir", tmp,
      ])
      fig2 = (Path(tmp) / "fig2-score-vs-cost-pareto.svg").read_text()
      ET.fromstring(fig2)
      fig3 = (Path(tmp) / "fig3-dev-task-coverage.svg").read_text()
      self.assertIn("Measured: 0/29", fig3)


class FakeSession:
  """Minimal stand-in for taskbridge.Session used by run_tool tests."""

  def __init__(self, files=None):
    self.files = dict(files or {})
    self.exec_calls = []

  async def read_file(self, path):
    if path not in self.files:
      raise serve.taskbridge.TaskError(f"no such file {path}")
    data = self.files[path]
    return data if isinstance(data, bytes) else data.encode()

  async def write_file(self, path, content):
    self.files[path] = content
    return len(content.encode() if isinstance(content, str) else content)

  async def exec(self, command, timeout_sec=120):
    self.exec_calls.append((command, timeout_sec))
    return {"exit_code": 0, "output": "ok"}

  async def log(self, text):
    pass

  def time_left(self):
    return None


def call(session, name, args, **kw):
  fn = {"name": name, "arguments": json.dumps(args)}
  return asyncio.run(serve.run_tool(session, fn, **kw))


class TestVision(unittest.TestCase):

  def test_vision_models(self):
    self.assertTrue(serve.supports_vision("gemini-3-pro", env_override=""))
    self.assertTrue(serve.supports_vision("claude-opus-4", env_override=""))
    self.assertTrue(serve.supports_vision("gpt-5.2", env_override=""))
    self.assertTrue(
        serve.supports_vision("deepseek-ai/DeepSeek-V4.1-Flash", env_override="")
    )
    self.assertTrue(
        serve.supports_vision("zai-org/GLM-5.3-Flash", env_override="")
    )
    self.assertTrue(serve.supports_vision("zai-org/GLM-5.4", env_override=""))

  def test_text_models(self):
    self.assertFalse(serve.supports_vision("gpt-oss-120b", env_override=""))
    self.assertFalse(serve.supports_vision("glm-5.2", env_override=""))
    self.assertFalse(serve.supports_vision("deepseek-v4", env_override=""))
    self.assertFalse(
        serve.supports_vision("deepseek-ai/DeepSeek-V4-Flash-0731", env_override="")
    )
    self.assertFalse(serve.supports_vision("mystery-model", env_override=""))

  def test_env_override(self):
    for yes in ("1", "true", "yes"):
      self.assertTrue(serve.supports_vision("gpt-oss-120b", env_override=yes))
    for no in ("0", "false", "no"):
      self.assertFalse(serve.supports_vision("gemini-3-pro", env_override=no))


class TestPlanExtraction(unittest.TestCase):

  PLAN = (
      "plan text\n```archetype\nrubric_memo\nbogus\nchecks_design_opt\n```\n"
      "```deliverables\n/output/memo.docx\n- /app/files/out.xlsx\n"
      "rel/path.pdf\n```\n```objective\nminimize installed cost, USD\n```"
  )

  def test_archetypes(self):
    self.assertEqual(
        serve.archetypes(self.PLAN), ["rubric_memo", "checks_design_opt"]
    )
    self.assertEqual(serve.archetypes("no blocks"), [])

  def test_archetypes_plural_and_bullets(self):
    plan = (
        "plan\n```archetypes\n- checks_design_opt\n* rubric_memo\n"
        "bogus_label\n```\n"
    )
    self.assertEqual(
        serve.archetypes(plan), ["checks_design_opt", "rubric_memo"]
    )

  def test_zip_member_paths_deduped(self):
    plan = (
        "plan\n```deliverables\n"
        "/app/files/output/submission.zip:lateral_schedule.xlsx\n"
        "- /app/files/output/submission.zip!calculations.pdf\n"
        "output/report.docx\n```\n"
    )
    paths = serve.deliverable_paths(plan, "/app/files")
    self.assertEqual(
        paths,
        ["/app/files/output/submission.zip", "/app/files/output/report.docx"],
    )

  def test_scratch_paths_are_not_declared_deliverables(self):
    plan = (
        "plan\n```deliverables\n"
        "/tmp/ple_work/evidence.json\n"
        "/app/files/frontier/submission/model.ifc\n```\n"
    )
    self.assertEqual(
        serve.deliverable_paths(plan, "/app/files/frontier"),
        ["/app/files/frontier/submission/model.ifc"],
    )

  def test_objective(self):
    self.assertEqual(
        serve.objective(self.PLAN), "minimize installed cost, USD"
    )
    self.assertEqual(serve.objective("none here"), "none")

  def test_headed_bare_fences_are_accepted(self):
    plan = """plan text
### archetype
```
rubric_memo
```
### deliverables
```
/filesystem/reply.docx
```
### criteria
```
1. first requirement
   a. nested evidence detail
2. second requirement
```
### objective
```
none
```
"""
    self.assertEqual(serve.archetypes(plan), ["rubric_memo"])
    self.assertEqual(
        serve.deliverable_paths(plan, "/filesystem"),
        ["/filesystem/reply.docx"],
    )
    self.assertEqual(serve.objective(plan), "none")

  def test_deliverable_paths(self):
    self.assertEqual(
        serve.deliverable_paths(self.PLAN, workdir="/app"),
        ["/output/memo.docx", "/app/files/out.xlsx", "/app/rel/path.pdf"],
    )
    self.assertEqual(serve.deliverable_paths("nothing"), [])

  def test_path_candidates(self):
    self.assertEqual(
        serve.path_candidates("/output/x.zip", "/app"),
        ["/output/x.zip", "/app/output/x.zip"],
    )
    self.assertEqual(
        serve.path_candidates("/app/out.zip", "/app"), ["/app/out.zip"]
    )


class TestReadFile(unittest.TestCase):

  def test_offset_limit_numbering(self):
    text = "\n".join(f"line{i}" for i in range(1, 21))
    session = FakeSession({"/f.txt": text})
    out = call(session, "read_file", {"path": "/f.txt", "offset": 5, "limit": 3})
    self.assertIn("     5\tline5", out)
    self.assertIn("     7\tline7", out)
    self.assertNotIn("line8", out)
    self.assertIn("[lines 5-7 of 20]", out)

  def test_default_limit(self):
    text = "\n".join("x" for _ in range(500))
    session = FakeSession({"/f.txt": text})
    out = call(session, "read_file", {"path": "/f.txt"})
    self.assertIn("   400\tx", out)
    self.assertIn("[lines 1-400 of 500]", out)

  def test_binary_detection(self):
    session = FakeSession({"/f.bin": b"\x89PNG\r\n\x1a\n\x00\xffbinary"})
    out = call(session, "read_file", {"path": "/f.bin"})
    self.assertIn("is a binary file", out)

  def test_empty_file(self):
    session = FakeSession({"/e.txt": ""})
    out = call(session, "read_file", {"path": "/e.txt"})
    self.assertEqual(out, "/e.txt is empty")

  def test_offset_past_eof(self):
    session = FakeSession({"/f.txt": "a\nb\nc"})
    out = call(session, "read_file", {"path": "/f.txt", "offset": 10})
    self.assertIn("has 3 lines", out)
    self.assertIn("past end", out)


class TestEditFile(unittest.TestCase):

  def test_unique_replace(self):
    session = FakeSession({"/f.txt": "alpha beta gamma"})
    out = call(
        session, "edit_file",
        {"path": "/f.txt", "old_text": "beta", "new_text": "BETA"},
    )
    self.assertIn("replaced 1 occurrence", out)
    self.assertEqual(session.files["/f.txt"], "alpha BETA gamma")

  def test_ambiguous_requires_replace_all(self):
    session = FakeSession({"/f.txt": "a a a"})
    out = call(
        session, "edit_file",
        {"path": "/f.txt", "old_text": "a", "new_text": "b"},
    )
    self.assertIn("appears 3 times", out)
    self.assertEqual(session.files["/f.txt"], "a a a")

  def test_replace_all(self):
    session = FakeSession({"/f.txt": "a a a"})
    out = call(
        session, "edit_file",
        {"path": "/f.txt", "old_text": "a", "new_text": "b",
         "replace_all": True},
    )
    self.assertIn("replaced 3 occurrence", out)
    self.assertEqual(session.files["/f.txt"], "b b b")

  def test_missing_old_text(self):
    session = FakeSession({"/f.txt": "hello"})
    out = call(
        session, "edit_file",
        {"path": "/f.txt", "old_text": "nope", "new_text": "x"},
    )
    self.assertIn("old_text not found", out)


PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


class TestViewImage(unittest.TestCase):

  def test_png_and_jpeg(self):
    pending = []
    session = FakeSession({"/a.png": PNG, "/b.jpg": JPEG})
    out = call(
        session, "view_image", {"path": "/a.png", "label": "p1"},
        pending_images=pending,
    )
    self.assertIn("loaded image /a.png (image/png", out)
    call(session, "view_image", {"path": "/b.jpg"}, pending_images=pending)
    urls = [b for b in pending if b["type"] == "image_url"]
    self.assertEqual(len(urls), 2)
    self.assertTrue(
        urls[0]["image_url"]["url"].startswith("data:image/png;base64,")
    )
    self.assertTrue(
        urls[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    )
    self.assertEqual(pending[0]["text"], "Image: /a.png (p1)")

  def test_text_only_model_refuses(self):
    original = serve.SUPPORTS_VISION
    serve.SUPPORTS_VISION = False
    try:
      session = FakeSession({"/a.png": PNG})
      out = call(
          session, "view_image", {"path": "/a.png"},
          pending_images=[],
      )
      self.assertIn("images are not supported", out)
    finally:
      serve.SUPPORTS_VISION = original

  def test_bad_magic(self):
    session = FakeSession({"/x.png": b"not an image"})
    out = call(session, "view_image", {"path": "/x.png"},
               pending_images=[])
    self.assertIn("not a supported PNG/JPEG/GIF/WEBP", out)

  def test_oversize(self):
    big = PNG + b"\x00" * (serve.MAX_IMAGE_BYTES + 1)
    session = FakeSession({"/big.png": big})
    out = call(session, "view_image", {"path": "/big.png"},
               pending_images=[])
    self.assertIn("(limit", out)
    self.assertIn("error:", out)

  def test_prune_old_images_keeps_newest(self):
    def img_msg(tag):
      return {
          "role": "user",
          "content": [
              {"type": "text", "text": "attached"},
              {"type": "image_url", "image_url": {"url": f"data:{tag}"}},
          ],
      }
    messages = [
        {"role": "system", "content": "s"},
        img_msg("a"), img_msg("b"), img_msg("c"),
        {"role": "assistant", "content": "ok"},
    ]
    dropped = serve.prune_old_images(messages, keep=2)
    self.assertEqual(dropped, 1)
    self.assertEqual(
        messages[1]["content"][1]["type"], "text",
    )
    self.assertIn("prior image dropped", messages[1]["content"][1]["text"])
    self.assertEqual(messages[2]["content"][1]["type"], "image_url")
    self.assertEqual(messages[3]["content"][1]["type"], "image_url")

  def test_marked_multimodal(self):
    messages = [
        {"role": "system", "content": "sys"},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "t"},
                {"type": "image_url", "image_url": {"url": "data:x"}},
            ],
        },
    ]
    original = serve.CACHE_MARK
    serve.CACHE_MARK = True
    try:
      marked = serve.marked(messages)
    finally:
      serve.CACHE_MARK = original
    last = marked[-1]["content"]
    self.assertIsInstance(last, list)
    self.assertEqual(
        last[-1]["cache_control"], {"type": "ephemeral"}
    )
    self.assertNotIn("cache_control", last[0])
    self.assertNotIn("cache_control", marked[-1])
    # original conversation untouched
    self.assertNotIn("cache_control", messages[-1]["content"][-1])


class TestReadOnlyMCPGuard(unittest.TestCase):

  def setUp(self):
    serve.MCP.clear()

    class FakeServer:
      name = "apps"

      async def call(self, name, arguments):
        return f"called {name}", []

    for name in (
        "send_email", "update_ticket", "create_record",
        "list_emails", "get_document", "search_files",
    ):
      serve.MCP[f"apps__{name}"] = (FakeServer(), {"name": name})

  def tearDown(self):
    serve.MCP.clear()

  def test_mutating_blocked(self):
    session = FakeSession()
    for name in ("apps__send_email", "apps__update_ticket",
                 "apps__create_record"):
      out = call(
          session, "mcp_call",
          {"tool": name, "arguments": {}}, read_only=True,
      )
      self.assertIn("read-only phase cannot invoke mutating MCP tool", out)

  def test_readonly_allowed(self):
    session = FakeSession()
    for name in ("apps__list_emails", "apps__get_document",
                 "apps__search_files"):
      out = call(
          session, "mcp_call",
          {"tool": name, "arguments": {}}, read_only=True,
      )
      self.assertIn("called", out)

  def test_worker_phase_unblocked(self):
    session = FakeSession()
    out = call(
        session, "mcp_call",
        {"tool": "apps__send_email", "arguments": {}}, read_only=False,
    )
    self.assertIn("called", out)


def run_lint(
    tmp, paths, index_total=None, index_entries=None, expected_criteria=0,
    expected_zip_members=None, expected_xlsx_specs=None,
):
  env = dict(os.environ)
  env["CHECK_PATHS_B64"] = base64.b64encode(
      json.dumps(paths).encode()
  ).decode()
  env["CHECK_WORKROOT_B64"] = base64.b64encode(
      os.path.normpath(tmp).encode()
  ).decode()
  env["CHECK_EXPECTED_CRITERIA"] = str(expected_criteria)
  env["CHECK_ZIP_MEMBERS_B64"] = base64.b64encode(
      json.dumps(list(expected_zip_members or [])).encode()
  ).decode()
  env["CHECK_XLSX_SPECS_B64"] = base64.b64encode(
      json.dumps(dict(expected_xlsx_specs or {})).encode()
  ).decode()
  if index_total is not None or index_entries is not None:
    idx = Path(tmp) / "workspace_index.json"
    data = {"total_files": index_total or len(index_entries or [])}
    if index_entries is not None:
      data["files"] = index_entries
    idx.write_text(json.dumps(data))
    env["CHECK_INDEX_B64"] = base64.b64encode(str(idx).encode()).decode()
  result = subprocess.run(
      [sys.executable, "-c", serve.FORMAT_LINT_SCRIPT],
      capture_output=True, text=True, env=env, cwd=tmp, check=False,
  )
  assert result.returncode == 0, result.stderr
  return [
      json.loads(line[len("ARTIFACT_GAP "):])
      for line in result.stdout.splitlines()
      if line.startswith("ARTIFACT_GAP ")
  ]


def make_docx(path, document_xml="<document><body><p/></body></document>"):
  with zipfile.ZipFile(path, "w") as z:
    z.writestr("word/document.xml", document_xml)


def make_xlsx(path, rows=True):
  with zipfile.ZipFile(path, "w") as z:
    z.writestr("xl/workbook.xml", "<workbook><sheets/></workbook>")
    z.writestr(
        "xl/worksheets/sheet1.xml",
        "<worksheet><sheetData><row><c><v>1</v></c></row></sheetData></worksheet>"
        if rows else "<worksheet><sheetData/></worksheet>",
    )


def column_label(index):
  label = ""
  while index:
    index, remainder = divmod(index - 1, 26)
    label = chr(ord("A") + remainder) + label
  return label


def make_multisheet_xlsx(path, sheets):
  """Creates a minimal valid workbook; sheets is {name: [header, rows...]}."""
  with zipfile.ZipFile(path, "w") as z:
    sheet_entries = []
    rel_entries = []
    for index, name in enumerate(sheets, 1):
      sheet_entries.append(f'<sheet name="{name}" r:id="rId{index}"/>')
      rel_entries.append(
          f'<Relationship Id="rId{index}" Target="worksheets/sheet{index}.xml"/>'
      )
    z.writestr(
        "xl/workbook.xml",
        '<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>" + "".join(sheet_entries) + "</sheets></workbook>",
    )
    z.writestr(
        "xl/_rels/workbook.xml.rels",
        "<Relationships>" + "".join(rel_entries) + "</Relationships>",
    )
    for index, (_name, rows) in enumerate(sheets.items(), 1):
      row_xml = []
      for row_index, row in enumerate(rows, 1):
        cells = []
        for col_index, value in enumerate(row, 1):
          ref = f"{column_label(col_index)}{row_index}"
          cells.append(
              f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'
          )
        row_xml.append("<row>" + "".join(cells) + "</row>")
      z.writestr(
          f"xl/worksheets/sheet{index}.xml",
          "<worksheet><sheetData>" + "".join(row_xml) + "</sheetData></worksheet>",
      )


DXF = b"0\nSECTION\n2\nENTITIES\n0\nLINE\n0\nLINE\n0\nENDSEC\n0\nEOF\n"
TEMPLATE_DXF = b"0\nSECTION\n2\nENTITIES\n0\nLINE\n0\nENDSEC\n0\nEOF\n"


def make_pdf_text(text):
  stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
  return (
      "%PDF-1.4\n"
      "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
      "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
      "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
      "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
      "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
      f"5 0 obj << /Length {len(stream)} >> stream\n"
      f"{stream}\n"
      "endstream\nendobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
  ).encode()


class TestSubstantiveArtifactPrompts(unittest.TestCase):

  def test_prompts_require_grading_aware_substantive_deliverables(self):
    self.assertIn("grading/scoring section", serve.PLANNER)
    self.assertIn("copied blank templates", serve.PLANNER)
    self.assertIn("zero-filled schedules", serve.PLANNER)
    self.assertIn("authoritative serialization skeleton", serve.PLANNER)
    self.assertIn("not task deliverables or scored requirements", serve.PLANNER)
    self.assertIn("numbered chunks", serve.WORKER)
    self.assertIn("authoritative serialization skeleton", serve.WORKER)
    self.assertIn("DUMMY", serve.WORKER)
    self.assertIn("copied-blank rows/drawings", serve.WORKER)
    self.assertIn("grader's evidence bundle", serve.WORKER)
    self.assertIn("engineering evidence brief rather than a process log", serve.WORKER)
    self.assertIn("explicit negative and scope findings", serve.WORKER)
    self.assertIn("Do not narrate ledger repairs", serve.WORKER)
    self.assertIn("Do not confuse required population", serve.VERIFIER)
    self.assertIn("thin calculation PDFs", serve.VERIFIER)


class TestFormatLint(unittest.TestCase):

  @staticmethod
  def minimal_ifc(extra_entities=""):
    return """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition[DesignTransferView]'),'2;1');
FILE_NAME('model.ifc','2026-01-01',(''),(''),'x','x','Nobody');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0000000000000000000000',$,'P',$,$,$,$,$,$);
#2=IFCSITE('0000000000000000000001',$,'S',$,$,$,$,$,$,$,$,$,$,$);
#3=IFCBUILDING('0000000000000000000002',$,'B',$,$,$,$,$,$,$,$,$);
#4=IFCBUILDINGSTOREY('0000000000000000000003',$,'ST',$,$,$,$,$,$,0.);
#5=IFCPROPERTYSET('0000000000000000000004',$,'DCD_Layout',$,(#6));
#6=IFCPROPERTYSINGLEVALUE('LayoutId',$,IFCLABEL('B'),$);
#7=IFCRELAGGREGATES('0000000000000000000005',$,$,$,#1,(#2));
#8=IFCRELDEFINESBYPROPERTIES('0000000000000000000006',$,$,$,(#3),#5);
#9=IFCEXTRUDEDAREASOLID($,$,$,10.);
""" + extra_entities + """ENDSEC;
END-ISO-10303-21;
"""

  def test_ifc_positive_control_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "model.ifc")
      with open(p, "w") as f:
        f.write(self.minimal_ifc())
      gaps = run_lint(tmp, [p])
      self.assertEqual(gaps, [])

  def test_ifc_lint_catches_v227_arity_and_guid_defects(self):
    bad = self.minimal_ifc(
        "#10=IFCPROPERTYSET('bad',$,'DCD_Layout','', $,(#6));\n"
        "#11=IFCRELAGGREGATES('bad','','',#1,(#2));\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "model.ifc")
      with open(p, "w") as f:
        f.write(bad)
      gaps = run_lint(tmp, [p])
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("IFC STEP structure invalid", reason)
      self.assertIn("wrong IFC entity arity", reason)
      self.assertIn("invalid IfcGloballyUniqueId", reason)

  def test_ifc_lint_catches_v228_duplicate_template_and_zero_depth(self):
    bad = self.minimal_ifc(
        "#5=IFCPROPERTYSET('0000000000000000000007',$,'DUPLICATE',$,(#6));\n"
        "#{storey_id+1}=IFCRELAGGREGATES('0000000000000000000008',$,$,$,#3,(#4));\n"
        "#12=IFCEXTRUDEDAREASOLID($,$,$,0);\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "model.ifc")
      with open(p, "w") as f:
        f.write(bad)
      gaps = run_lint(tmp, [p])
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("duplicate STEP entity ids #5", reason)
      self.assertIn("unexpanded template entity lines", reason)
      self.assertIn("zero-height IfcExtrudedAreaSolid", reason)

  def test_markdown_in_docx(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "memo.docx")
      with open(p, "w") as f:
        f.write("# Memo\nplain markdown")
      gaps = run_lint(tmp, [p])
      self.assertTrue(any("plain text" in g["reason"] for g in gaps))

  def test_malformed_xml_in_docx(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "memo.docx")
      make_docx(p, "<document><unclosed>")
      gaps = run_lint(tmp, [p])
      self.assertTrue(any("malformed XML" in g["reason"] for g in gaps))

  def test_namespaced_xlsx_rows_pass(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "book.xlsx")
      with zipfile.ZipFile(p, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook><sheets/></workbook>")
        z.writestr(
            "xl/worksheets/sheet1.xml",
            '<x:worksheet xmlns:x="http://x/"><x:sheetData>'
            "<x:row><x:c><x:v>1</x:v></x:c></x:row>"
            "</x:sheetData></x:worksheet>",
        )
      gaps = run_lint(tmp, [p])
      self.assertEqual(gaps, [])

  def test_empty_xlsx(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "book.xlsx")
      make_xlsx(p, rows=False)
      gaps = run_lint(tmp, [p])
      self.assertTrue(any("no worksheet rows" in g["reason"] for g in gaps))

  def test_corrupt_members_in_zip(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(p, "w") as z:
        z.writestr("report.pdf", b"plain text not a pdf")
        z.writestr("plan.dxf", b"just some prose, no markers")
        z.writestr("logo.png", b"PNG? no")
      gaps = run_lint(tmp, [p])
      reasons = {g["path"].split("!")[-1]: g["reason"] for g in gaps}
      self.assertIn("report.pdf", reasons)
      self.assertIn("plan.dxf", reasons)
      self.assertIn("logo.png", reasons)

  def test_exact_zip_member_contract_is_enforced(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(p, "w") as z:
        z.writestr("report.pdf", b"%PDF-1.7")
        z.writestr("extra.txt", "extra")
      gaps = run_lint(
          tmp, [p], expected_zip_members=["report.pdf", "plan.dxf"]
      )
      reasons = [g["reason"] for g in gaps]
      self.assertTrue(any("missing exact contract members" in r and "plan.dxf" in r for r in reasons))
      self.assertTrue(any("extra members outside exact contract" in r and "extra.txt" in r for r in reasons))

  def test_exact_zip_member_contract_positive_control_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(p, "w") as z:
        z.writestr("report.pdf", b"%PDF-1.7")
        z.writestr("plan.dxf", DXF)
      gaps = run_lint(
          tmp, [p], expected_zip_members=["report.pdf", "plan.dxf"]
      )
      self.assertEqual(gaps, [])

  def test_exact_zip_members_extracted_from_instruction(self):
    instruction = """Write **`output/submission.zip`** containing exactly these five files:

**1. `lateral_schedule.xlsx`** — workbook.
**2. `diaphragm_plan.dxf`** — drawing.
**3. `constraint_register.xlsx`** — register.
**4. `calculations.pdf`** — calculations.
**5. `design_basis.md`** — basis.
"""
    self.assertEqual(
        serve.exact_zip_members(instruction),
        [
            "lateral_schedule.xlsx", "diaphragm_plan.dxf",
            "constraint_register.xlsx", "calculations.pdf", "design_basis.md",
        ],
    )
    self.assertEqual(serve.exact_zip_members("write output/submission.zip"), [])

  def test_xlsx_exact_schema_positive_control_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "book.xlsx")
      make_multisheet_xlsx(book, {
          "DeckZones": [
              ["zone_id", "deck_code", "cost_usd"], ["z1", "d1", "10"]
          ],
          "Piers": [
              ["pier_id", "line", "tiedown"], ["p1", "W", "yes"]
          ],
      })
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("lateral_schedule.xlsx", fh.read())
      spec = {
          "lateral_schedule.xlsx": {
              "sheet_count": 2,
              "sheets": [
                  {"name": "DeckZones", "columns": ["zone_id", "deck_code", "cost_usd"]},
                  {"name": "Piers", "columns": ["pier_id", "line", "tiedown"]},
              ],
          }
      }
      gaps = run_lint(tmp, [sub], expected_xlsx_specs=spec)
      self.assertEqual(gaps, [])

  def test_xlsx_exact_schema_flags_missing_sheet_and_column(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "book.xlsx")
      make_multisheet_xlsx(book, {
          "Piers": [["pier_id", "line"], ["p1", "W"]],
      })
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("lateral_schedule.xlsx", fh.read())
      spec = {
          "lateral_schedule.xlsx": {
              "sheet_count": 2,
              "sheets": [
                  {"name": "DeckZones", "columns": ["zone_id"]},
                  {"name": "Piers", "columns": ["pier_id", "line", "tiedown"]},
              ],
          }
      }
      gaps = run_lint(tmp, [sub], expected_xlsx_specs=spec)
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("workbook has 1 sheets; exact contract expects 2", reason)
      self.assertIn("missing contracted worksheet DeckZones", reason)
      self.assertIn("missing contracted columns tiedown", reason)

  def test_xlsx_contracted_sheet_requires_data_rows(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "book.xlsx")
      make_multisheet_xlsx(book, {
          "DeckZones": [["zone_id", "deck_code", "cost_usd"]],
          "Piers": [["pier_id", "line", "tiedown"], ["p1", "W", "yes"]],
      })
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("lateral_schedule.xlsx", fh.read())
      spec = {
          "lateral_schedule.xlsx": {
              "sheet_count": 2,
              "sheets": [
                  {
                      "name": "DeckZones",
                      "columns": ["zone_id", "deck_code", "cost_usd"],
                      "row_granularity": "deck zone",
                      "row_key_columns": ["zone_id"],
                  },
                  {
                      "name": "Piers",
                      "columns": ["pier_id", "line", "tiedown"],
                      "row_granularity": "pier",
                      "row_key_columns": ["pier_id"],
                  },
              ],
          }
      }
      gaps = run_lint(tmp, [sub], expected_xlsx_specs=spec)
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("DeckZones: contracted worksheet has no data rows", reason)
      self.assertIn("one-row-per-deck zone", reason)
      self.assertNotIn("Piers: contracted worksheet has no data rows", reason)

  def test_exact_workbook_specs_extracted_from_instruction(self):
    instruction = """Write **`output/submission.zip`** containing exactly these three files:

**1. `lateral_schedule.xlsx`** — two worksheets.

* `DeckZones`: one row per deck zone —
  `zone_id, deck_code, cost_usd`.
* `Piers`: one row per pier — `pier_id, line, tiedown`.

**2. `constraint_register.xlsx`** — sheet `Register`, columns
`document, clause, requirement, value, units, items`.

**3. `calculations.pdf`** — calculation package.
"""
    specs = serve.exact_workbook_specs(instruction)
    self.assertEqual(specs["lateral_schedule.xlsx"]["sheet_count"], 2)
    self.assertEqual(
        specs["lateral_schedule.xlsx"]["sheets"],
        [
            {
                "name": "DeckZones",
                "columns": ["zone_id", "deck_code", "cost_usd"],
                "row_granularity": "deck zone",
                "row_key_columns": ["zone_id"],
            },
            {
                "name": "Piers",
                "columns": ["pier_id", "line", "tiedown"],
                "row_granularity": "pier",
                "row_key_columns": ["pier_id"],
            },
        ],
    )
    self.assertEqual(
        specs["constraint_register.xlsx"]["sheets"],
        [{
            "name": "Register",
            "columns": ["document", "clause", "requirement", "value", "units", "items"],
        }],
    )
    partial = instruction.replace("two worksheets", "three worksheets")
    self.assertIsNone(
        serve.exact_workbook_specs(partial)["lateral_schedule.xlsx"]["sheet_count"]
    )

  def test_xlsx_substantive_stub_content_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "book.xlsx")
      header = ["scenario", "line", "n1", "n2", "n3", "n4"]
      rows = [header] + [["DUMMY", 0, 0, 0, 0, 0] for _ in range(4)]
      make_multisheet_xlsx(book, {"ShearWalls": rows})
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("lateral_schedule.xlsx", fh.read())
      spec = {
          "lateral_schedule.xlsx": {
              "sheet_count": None,
              "sheets": [{
                  "name": "ShearWalls",
                  "columns": header,
                  "row_key_columns": ["scenario", "line"],
                  "expected_distinct_values": {"scenario": 2},
              }],
          }
      }
      gaps = run_lint(tmp, [sub], expected_xlsx_specs=spec)
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("has 1 distinct `scenario` value(s)", reason)
      self.assertIn("numeric cells are zero", reason)
      self.assertIn("explicit placeholder/template text", reason)
      self.assertIn("template-like cell values", reason)
      self.assertIn("violates one-row-per-granularity", reason)

  def test_xlsx_substantive_positive_control_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "book.xlsx")
      header = ["scenario", "line", "n1", "n2", "n3", "n4"]
      rows = [
          header,
          ["W01", "A", 10, 20, 30, 40],
          ["W01", "B", 11, 21, 31, 41],
          ["W02", "A", 12, 22, 32, 42],
          ["W02", "B", 13, 23, 33, 43],
      ]
      make_multisheet_xlsx(book, {"ShearWalls": rows})
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("lateral_schedule.xlsx", fh.read())
      spec = {
          "lateral_schedule.xlsx": {
              "sheet_count": None,
              "sheets": [{
                  "name": "ShearWalls",
                  "columns": header,
                  "row_key_columns": ["scenario", "line"],
                  "expected_distinct_values": {"scenario": 2},
              }],
          }
      }
      gaps = run_lint(tmp, [sub], expected_xlsx_specs=spec)
      self.assertEqual(gaps, [])

  def test_negated_placeholder_requirement_is_not_a_stub(self):
    requirement = (
        "Schedules in one workbook, one worksheet per schedule, template "
        "headings, no blank or placeholder cells"
    )
    self.assertFalse(serve.explicit_placeholder_wording(requirement))
    self.assertFalse(serve.explicit_placeholder_wording("Placeholder values are prohibited."))
    self.assertTrue(serve.explicit_placeholder_wording("placeholder"))
    self.assertTrue(serve.explicit_placeholder_wording("No blank or placeholder cells; TBD populate this row."))

  def test_workbook_requirement_prohibition_does_not_trigger_placeholder_flag(self):
    with tempfile.TemporaryDirectory() as tmp:
      book = os.path.join(tmp, "register.xlsx")
      rows = [
          ["document", "clause", "requirement", "value", "units", "items"],
          [
              "EOR", "43",
              "Schedules in one workbook, one worksheet per schedule, template headings, no blank or placeholder cells",
              "12", "scenarios", "all schedules",
          ],
          ["EOR", "44", "Wind speed", "127", "mph", "pressure table"],
      ]
      make_multisheet_xlsx(book, {"Register": rows})
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z, open(book, "rb") as fh:
        z.writestr("constraint_register.xlsx", fh.read())
      gaps = run_lint(tmp, [sub])
      reason = " ".join(g["reason"] for g in gaps)
      self.assertNotIn("explicit placeholder/template text", reason)

  def test_thin_calculation_markdown_and_template_dxf_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      sub = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(sub, "w") as z:
        z.writestr("calculations.pdf", make_pdf_text("stub"))
        z.writestr("design_basis.md", "# Governing Documents\nshort")
        z.writestr("diaphragm_plan.dxf", TEMPLATE_DXF)
      gaps = run_lint(tmp, [sub])
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("substantive calculation narrative is missing", reason)
      self.assertIn("narrative/design-basis Markdown", reason)
      self.assertIn("copied blank/template geometry", reason)

  def test_substantive_pdf_markdown_and_dxf_positive_control_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      sub = os.path.join(tmp, "submission.zip")
      long_text = "calculation check value 123 with units and citations " * 8
      long_md = "# Design basis\n" + ("Computed values, citations, conflicts, and resolutions are documented. " * 5)
      with zipfile.ZipFile(sub, "w") as z:
        z.writestr("calculations.pdf", make_pdf_text(long_text))
        z.writestr("design_basis.md", long_md)
        z.writestr("diaphragm_plan.dxf", DXF)
      gaps = run_lint(tmp, [sub])
      self.assertEqual(gaps, [])

  def test_real_wind_artifacts_discriminate_stub_from_substantive(self):
    v213 = (
        RUNS / "gptoss-v2.13-wind-control" / "artifacts" /
        "wind-diaphragm-shear" / "files" / "filesystem" /
        "final_batch4__structural_task5_wind_diaphragm_shear__blind" /
        "output" / "submission.zip"
    )
    glm = (
        RUNS / "glm-v2.2-t1" / "attempt1" / "jobs" / "dev" /
        "wind-diaphragm-shear__pEFEctq" / "deliverables" / "files" /
        "filesystem" / "final_batch4__structural_task5_wind_diaphragm_shear__blind" /
        "output" / "submission.zip"
    )
    trajectory = (
        RUNS / "gptoss-v2.13-wind-control" / "attempt1" / "jobs" / "dev" /
        "wind-diaphragm-shear__L4SSG7K" / "agent" / "trajectory.json"
    )
    if not (v213.exists() and glm.exists() and trajectory.exists()):
      self.skipTest("harvested wind control artifacts are not present")
    instruction = json.loads(trajectory.read_text())["steps"][0]["message"]
    expected_zip = serve.exact_zip_members(instruction)
    expected_xlsx = serve.exact_workbook_specs(instruction)
    with tempfile.TemporaryDirectory() as tmp:
      gaps = run_lint(
          tmp, [str(v213)], expected_zip_members=expected_zip,
          expected_xlsx_specs=expected_xlsx,
      )
      reason = " ".join(g["reason"] for g in gaps)
      self.assertIn("35/35 numeric cells are zero", reason)
      self.assertIn("exact instruction contract requires 12", reason)
      self.assertIn("copied blank/template geometry", reason)
      self.assertIn("substantive calculation narrative is missing", reason)
      glm_gaps = run_lint(
          tmp, [str(glm)], expected_zip_members=expected_zip,
          expected_xlsx_specs=expected_xlsx,
      )
      self.assertEqual(glm_gaps, [])

  def test_empty_zip(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "submission.zip")
      with zipfile.ZipFile(p, "w"):
        pass
      gaps = run_lint(tmp, [p])
      self.assertTrue(any("empty ZIP archive" in g["reason"] for g in gaps))

  def test_bad_python(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "solution.py")
      with open(p, "w") as f:
        f.write("def broken(:\n")
      gaps = run_lint(tmp, [p])
      self.assertTrue(any("syntax error" in g["reason"] for g in gaps))

  def test_scratch_tree(self):
    with tempfile.TemporaryDirectory() as tmp:
      outdir = os.path.join(tmp, "output")
      os.makedirs(os.path.join(outdir, "word"))
      with open(os.path.join(outdir, "[Content_Types].xml"), "w") as f:
        f.write("<Types/>")
      gaps = run_lint(tmp, [outdir])
      self.assertTrue(any("unpacked Office scratch" in g["reason"] for g in gaps))

  def test_valid_controls_pass(self):
    with tempfile.TemporaryDirectory() as tmp:
      docx = os.path.join(tmp, "memo.docx")
      xlsx = os.path.join(tmp, "book.xlsx")
      pdf = os.path.join(tmp, "report.pdf")
      dxf = os.path.join(tmp, "plan.dxf")
      py = os.path.join(tmp, "solution.py")
      sub = os.path.join(tmp, "submission.zip")
      make_docx(docx)
      make_xlsx(xlsx)
      with open(pdf, "wb") as f:
        f.write(b"%PDF-1.7 fake")
      with open(dxf, "wb") as f:
        f.write(DXF)
      with open(py, "w") as f:
        f.write("x = 1\n")
      with zipfile.ZipFile(sub, "w") as z:
        for src, arc in ((docx, "memo.docx"), (xlsx, "book.xlsx")):
          with open(src, "rb") as fh:
            z.writestr(arc, fh.read())
        z.writestr("report.pdf", b"%PDF-1.7")
        z.writestr("plan.dxf", DXF)
      gaps = run_lint(tmp, [docx, xlsx, pdf, dxf, py, sub])
      self.assertEqual(gaps, [])


def write_workspace_fixture(tmp, n=10, evidence=True, calc=True):
  extracted_dir = Path(tmp) / "extracted"
  extracted_dir.mkdir(exist_ok=True)
  entries = []
  for idx in range(1, n + 1):
    rel = f"doc{idx}.pdf"
    extracted = extracted_dir / f"doc{idx}.txt"
    extracted.write_text("wind speed 115 pressure 0.85 cost 310000")
    entries.append({"rel_path": rel, "extracted_path": str(extracted)})
  if evidence:
    Path(tmp, "evidence.json").write_text(json.dumps({
        "items": [{"document": f"doc{idx}.pdf"} for idx in range(1, n + 1)]
    }))
  if calc:
    Path(tmp, "calc_report.json").write_text("{}")
  return entries


def make_register_xlsx(path, rows):
  def col_name(num):
    out = ""
    while num:
      num, rem = divmod(num - 1, 26)
      out = chr(ord("A") + rem) + out
    return out

  row_xml = []
  for r_idx, row in enumerate(rows, 1):
    cells = []
    for c_idx, value in enumerate(row, 1):
      ref = f"{col_name(c_idx)}{r_idx}"
      cells.append(
          f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'
      )
    row_xml.append("<row>" + "".join(cells) + "</row>")
  with zipfile.ZipFile(path, "w") as z:
    z.writestr("xl/workbook.xml", "<workbook><sheets/></workbook>")
    z.writestr(
        "xl/worksheets/sheet1.xml",
        "<worksheet><sheetData>"
        + "".join(row_xml)
        + "</sheetData></worksheet>",
    )


class TestEvidenceAndRegisterAudit(unittest.TestCase):

  def _zip_with(self, tmp, name, data):
    p = os.path.join(tmp, "submission.zip")
    with zipfile.ZipFile(p, "w") as z:
      z.writestr(name, data)
    return p

  def test_missing_evidence_and_calc_report_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(tmp, [sub], index_entries=entries)
      reasons = [g["reason"] for g in gaps]
      self.assertTrue(any("evidence ledger is missing" in r for r in reasons))
      self.assertTrue(any("calculation report is missing" in r for r in reasons))

  def test_criterion_coverage_missing_entries_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp)
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=2
      )
      self.assertTrue(
          any("no criterion_id coverage entries" in g["reason"] for g in gaps)
      )

  def test_workspace_index_shaped_evidence_ledger_is_explicitly_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "total_files": 10,
          "files": [{"rel_path": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text("{}")
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=2
      )
      reasons = [g["reason"] for g in gaps]
      self.assertTrue(any("workspace-index/file-catalog shape" in r for r in reasons))
      self.assertTrue(any("no criterion_id coverage entries" in r for r in reasons))

  def test_criterion_coverage_fail_unknown_and_missing_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "checks": [
              {"criterion_id": "C001", "status": "pass"},
              {"criterion_id": "C002", "status": "unknown"},
          ],
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "checks": [{"criterion_id": "C004", "status": "fail"}]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=3
      )
      reasons = [g["reason"] for g in gaps]
      self.assertTrue(any("lack criterion coverage for C003" in r for r in reasons))
      self.assertTrue(any("mark criteria fail/unknown: C002" in r for r in reasons))
      self.assertTrue(any("out-of-range" in r for r in reasons))

  def test_criterion_coverage_passes_when_all_ids_pass(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "checks": [
              {
                  "criterion_id": "C001",
                  "status": "pass",
                  "source_citation": "doc1.pdf section 2: wind speed 115 mph",
                  "artifact_evidence": "report.pdf page 1",
                  "scenario": "all wind azimuths",
              },
              {
                  "criterion_id": "C002",
                  "status": "pass",
                  "source_citation": "doc2.pdf table 3: cost bound 171415 USD",
                  "artifact_evidence": "report.pdf page 2",
                  "scenario": "base design",
              },
          ],
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "checks": [{
              "criterion_id": "C001",
              "status": "pass",
              "description": "velocity pressure calculation",
              "value": 31.4,
              "units": "psf",
              "formula": "q=0.00256*Kz*Kzt*Kd*V^2",
          }]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=2
      )
      self.assertEqual(gaps, [])

  def test_spaced_source_filename_is_not_false_positive(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      spaced = Path(tmp) / "extracted" / "spaced.txt"
      spaced.write_text("design value 42")
      entries.append({
          "rel_path": "My Document.pdf",
          "extracted_path": str(spaced),
      })
      docs = [f"doc{i}.pdf" for i in range(1, 11)] + ["My Document.pdf"]
      Path(tmp, "evidence.json").write_text(json.dumps({
          "criteria_coverage": [{
              "criterion_id": "C001",
              "status": "pass",
              "source_citation": "My Document.pdf page 2: design value 42",
              "artifact_evidence": "report.pdf page 1",
              "scenario": "base",
          }],
          "items": [{"document": name} for name in docs],
      }))
      Path(tmp, "calc_report.json").write_text("{}")
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=1
      )
      self.assertEqual(gaps, [])

  def test_criterion_coverage_missing_cited_files_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "criteria_coverage": [
              {
                  "criterion_id": "C001",
                  "status": "pass",
                  "source_citation": "ghost-input.pdf section 2",
                  "artifact_evidence": "report.pdf page 1",
                  "scenario": "base",
              },
              {
                  "criterion_id": "C002",
                  "status": "pass",
                  "source_citation": "doc2.pdf table 3",
                  "artifact_evidence": "missing-schedule.xlsx sheet Piers",
                  "scenario": "base",
              },
          ],
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "calculations": [{
              "criterion_id": "C001",
              "status": "pass",
              "value": 31.4,
              "units": "psf",
              "formula": "q=0.00256*V^2",
          }]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=2
      )
      reasons = [g["reason"] for g in gaps]
      path_reasons = [r for r in reasons if "cite files/artifacts not present" in r]
      self.assertTrue(path_reasons)
      self.assertIn("ghost-input.pdf", path_reasons[0])
      self.assertIn("missing-schedule.xlsx", path_reasons[0])
      self.assertNotIn("report.pdf", path_reasons[0])
      self.assertNotIn("doc2.pdf", path_reasons[0])

  def test_placeholder_criterion_entries_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      coverage = [{
          "criterion_id": f"C{idx:03d}",
          "status": "pass",
          "source": "submission.zip",
          "details": "All required artifacts satisfied.",
      } for idx in range(1, 4)]
      Path(tmp, "evidence.json").write_text(json.dumps({
          "criteria_coverage": coverage,
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "calculations": [{
              "description": f"Placeholder calc for C{idx:03d}",
              "value": 0,
              "units": "",
              "criterion_id": f"C{idx:03d}",
              "status": "pass",
          } for idx in range(1, 4)]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=3
      )
      self.assertTrue(
          any(
              "placeholder/generic text or lack concrete" in g["reason"]
              and "C001" in g["reason"]
              for g in gaps
          )
      )

  def test_circular_criterion_coverage_entries_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      coverage = [{
          "criterion_id": f"C{idx:03d}",
          "scope": "all scenarios W01-W12 / deliverables",
          "source": "see constraint_register.xlsx",
          "deliverable_evidence": "output/submission.zip",
          "status": "pass",
      } for idx in range(1, 4)]
      Path(tmp, "evidence.json").write_text(json.dumps({
          "criteria_coverage": coverage,
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text("{}")
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=3
      )
      self.assertTrue(
          any(
              "lack concrete source-citation/artifact/quantitative evidence" in g["reason"]
              and "C001" in g["reason"]
              for g in gaps
          )
      )

  def test_circular_calculation_pass_entries_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "criteria_coverage": [{
              "criterion_id": f"C{idx:03d}",
              "status": "pass",
              "source_citation": f"doc{idx}.pdf section {idx}: requirement {idx}",
              "artifact_evidence": "report.pdf",
          } for idx in range(1, 4)],
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "calculations": [{
              "criterion_id": f"C{idx:03d}",
              "formula": "see calculations.pdf",
              "inputs": [],
              "computed_value": None,
              "required": "per EOR",
              "units": "-",
              "residual": None,
              "status": "pass",
          } for idx in range(1, 4)]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=3
      )
      self.assertTrue(
          any(
              "circular or lack formula, input, and computed-result evidence" in g["reason"]
              and "C001" in g["reason"]
              for g in gaps
          )
      )

  def test_zero_unitless_calculation_pass_entries_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=False)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "checks": [{
              "criterion_id": f"C{idx:03d}",
              "status": "pass",
              "source_citation": f"doc{idx}.pdf section {idx}: requirement {idx}",
              "artifact_evidence": "report.pdf",
          } for idx in range(1, 4)],
          "items": [{"document": f"doc{i}.pdf"} for i in range(1, 11)],
      }))
      Path(tmp, "calc_report.json").write_text(json.dumps({
          "calculations": [{
              "description": f"calculation for criterion {idx}",
              "value": 0,
              "units": "",
              "criterion_id": f"C{idx:03d}",
              "status": "pass",
          } for idx in range(1, 4)]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(
          tmp, [sub], index_entries=entries, expected_criteria=3
      )
      self.assertTrue(
          any("zero, unitless" in g["reason"] for g in gaps)
      )

  def test_low_evidence_document_coverage_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp, evidence=False, calc=True)
      Path(tmp, "evidence.json").write_text(json.dumps({
          "items": [{"document": "doc1.pdf"}, {"document": "doc2.pdf"}]
      }))
      sub = self._zip_with(tmp, "report.pdf", b"%PDF-1.7")
      gaps = run_lint(tmp, [sub], index_entries=entries)
      self.assertTrue(
          any("names only 2/10 project documents" in g["reason"] for g in gaps)
      )

  def test_numeric_register_mismatch_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp)
      rows = [["document", "requirement", "value"]]
      rows += [[f"doc{i}.pdf", "wind speed", "115"] for i in range(1, 5)]
      rows += [[f"doc{i}.pdf", "wind speed", "999"] for i in range(5, 9)]
      xlsx = os.path.join(tmp, "constraint_register.xlsx")
      make_register_xlsx(xlsx, rows)
      with open(xlsx, "rb") as fh:
        sub = self._zip_with(tmp, "constraint_register.xlsx", fh.read())
      gaps = run_lint(tmp, [sub], index_entries=entries)
      self.assertTrue(
          any("numeric values in 4/8 auditable register rows" in g["reason"] for g in gaps)
      )

  def test_numeric_register_match_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp)
      rows = [["document", "requirement", "value"]]
      rows += [[f"doc{i}.pdf", "wind speed", "115"] for i in range(1, 9)]
      xlsx = os.path.join(tmp, "constraint_register.xlsx")
      make_register_xlsx(xlsx, rows)
      with open(xlsx, "rb") as fh:
        sub = self._zip_with(tmp, "constraint_register.xlsx", fh.read())
      gaps = run_lint(tmp, [sub], index_entries=entries)
      self.assertEqual(gaps, [])

  def test_unknown_register_documents_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      entries = write_workspace_fixture(tmp)
      rows = ["document,requirement,value"]
      rows += [f"missing{i}.pdf,wind speed,115" for i in range(1, 7)]
      sub = self._zip_with(
          tmp, "constraint_register.csv", ("\n".join(rows) + "\n").encode()
      )
      gaps = run_lint(tmp, [sub], index_entries=entries)
      self.assertTrue(
          any("documents not present in the project workspace" in g["reason"] for g in gaps)
      )


def make_xlsx_rows(path, n_rows):
  with zipfile.ZipFile(path, "w") as z:
    z.writestr("xl/workbook.xml", "<workbook><sheets/></workbook>")
    rows = "".join(
        "<row><c><v>1</v></c></row>" for _ in range(n_rows)
    )
    z.writestr(
        "xl/worksheets/sheet1.xml",
        f"<worksheet><sheetData>{rows}</sheetData></worksheet>",
    )


class TestRegisterSparsity(unittest.TestCase):

  def _zip_with(self, tmp, name, data):
    p = os.path.join(tmp, "submission.zip")
    with zipfile.ZipFile(p, "w") as z:
      z.writestr(name, data)
    return p

  def test_sparse_register_xlsx_in_zip_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      xlsx = os.path.join(tmp, "constraint_register.xlsx")
      make_xlsx_rows(xlsx, 4)  # header + 3 data rows
      with open(xlsx, "rb") as fh:
        sub = self._zip_with(tmp, "constraint_register.xlsx", fh.read())
      gaps = run_lint(tmp, [sub], index_total=26)
      self.assertTrue(
          any("only 3 data row(s) across 26" in g["reason"] for g in gaps)
      )

  def test_sparse_register_csv_in_zip_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      sub = self._zip_with(
          tmp, "constraint_register.csv", b"h1,h2\na,b\nc,d\n"
      )
      gaps = run_lint(tmp, [sub], index_total=26)
      self.assertTrue(
          any("only 2 data row(s) across 26" in g["reason"] for g in gaps)
      )

  def test_register_with_enough_rows_passes(self):
    with tempfile.TemporaryDirectory() as tmp:
      xlsx = os.path.join(tmp, "constraint_register.xlsx")
      make_xlsx_rows(xlsx, 11)  # header + 10 data rows
      with open(xlsx, "rb") as fh:
        sub = self._zip_with(tmp, "constraint_register.xlsx", fh.read())
      gaps = run_lint(tmp, [sub], index_total=26)
      self.assertEqual(gaps, [])

  def test_small_workspace_skips_check(self):
    with tempfile.TemporaryDirectory() as tmp:
      sub = self._zip_with(
          tmp, "constraint_register.csv", b"h1,h2\na,b\n"
      )
      gaps = run_lint(tmp, [sub], index_total=5)
      self.assertEqual(gaps, [])
      gaps = run_lint(tmp, [sub])
      self.assertEqual(gaps, [])

  def test_non_register_name_skipped(self):
    with tempfile.TemporaryDirectory() as tmp:
      sub = self._zip_with(tmp, "summary.csv", b"h1,h2\na,b\n")
      gaps = run_lint(tmp, [sub], index_total=26)
      self.assertEqual(gaps, [])

  def test_standalone_register_csv_flagged(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = os.path.join(tmp, "constraint_register.csv")
      with open(p, "w") as f:
        f.write("h1,h2\na,b\nc,d\n")
      gaps = run_lint(tmp, [p], index_total=26)
      self.assertTrue(
          any("only 2 data row(s) across 26" in g["reason"] for g in gaps)
      )


class TestProbeReport(unittest.TestCase):

  def test_checks_and_rubric_records(self):
    record = probe.scan(
        RUNS / "gptoss-budgeted-canary", 0.10, 0.50
    )
    tasks = {t["task_id"]: t for t in record["tasks"]}
    fire = tasks["fire-test-validation-memo"]
    wind = tasks["wind-diaphragm-shear"]
    self.assertIsNone(fire["checks"])  # rubric task
    self.assertIsNotNone(wind["checks"])
    self.assertEqual(wind["checks"]["measurement_source"], "evaluator")
    self.assertTrue(wind["checks"]["officially_measured"])
    self.assertTrue(wind["checks"]["parse_ok"])
    self.assertIsNone(wind["checks"]["installed_cost"])
    self.assertTrue(wind["checks"]["installed_cost_is_inf"])
    self.assertEqual(wind["checks"]["scenario_count"], 7)
    self.assertEqual(wind["checks"]["register"]["rows_filed"], 0)
    self.assertIn("verifier_rounds", wind["events"])

  def test_manual_deterministic_replay_is_diagnostic_not_official(self):
    record = probe.scan(RUNS / "glm-v2.3-t1b", None, None)
    tasks = {t["task_id"]: t for t in record["tasks"]}
    wind = tasks["wind-diaphragm-shear"]
    self.assertEqual(wind["status"], "evaluator: CancelledError")
    self.assertEqual(wind["score"], 0.0)
    self.assertIsNotNone(wind["checks"])
    self.assertEqual(
        wind["checks"]["measurement_source"], "manual_deterministic_replay"
    )
    self.assertFalse(wind["checks"]["officially_measured"])
    self.assertAlmostEqual(
        wind["checks"]["paper_reward"], 0.13650793650793652
    )
    self.assertEqual(wind["checks"]["register"]["precision"], 0.8064516129032258)

  def test_strict_json_with_infinity(self):
    record = probe.scan(
        RUNS / "gptoss-budgeted-canary", 0.10, 0.50
    )
    text = json.dumps(record, allow_nan=False)
    self.assertNotIn("Infinity", text)
    self.assertNotIn("NaN", text)

  def test_log_events_new_counters(self):
    with tempfile.TemporaryDirectory() as tmp:
      p = Path(tmp) / "plan-verify.txt"
      p.write_text(
          "harness: verifier: PASS — objective: 1.0\n"
          "harness: verifier: gap1\n"
          "context full: cut 3 old tool results\n"
          "proactive compact: prompt reached 100000 tokens\n"
          "error: read-only phase cannot invoke mutating MCP tool x\n"
          "harness: verifier:\n"
      )
      p.write_text(
          p.read_text()
          + "harness: verifier: 1. failed to pass check\n"
          + "harness: verifier: PASS — objective: 0.00003\n"
      )
      events = probe.log_events(p)
      self.assertEqual(events["verifier_pass_events"], 2)
      self.assertEqual(events["verifier_rounds"], 5)
      self.assertEqual(events["compaction_events"], 2)
      self.assertEqual(events["mcp_blocked_events"], 1)
      self.assertEqual(events["verifier_empty"], 1)


class TestImageAttachmentInAgent(unittest.TestCase):
  """The user-message image attachment + prune path inside agent()."""

  def test_attachment_message_shape(self):
    # simulate the post-tool-call attachment the agent appends
    pending = [
        {"type": "text", "text": "Image: /a.png"},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
    ]
    messages = [{"role": "system", "content": "s"}]
    messages.append({
        "role": "user",
        "content": [
            {"type": "text", "text": "Attached images from tool calls:"},
            *pending,
        ],
    })
    m = messages[-1]
    self.assertEqual(m["role"], "user")
    self.assertEqual(m["content"][0]["text"], "Attached images from tool calls:")
    self.assertEqual(m["content"][2]["type"], "image_url")
    self.assertEqual(serve.prune_old_images(messages), 0)


DOCX_NS = (
    '<w:document xmlns:w="http://x/"><w:body>'
    "<w:p><w:r><w:t>Hello memo</w:t></w:r></w:p>"
    "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc>"
    "<w:tc><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    "</w:body></w:document>"
)


def run_index(tmp, outdir):
  env = dict(os.environ)
  env["INDEX_WORKDIR_B64"] = base64.b64encode(
      os.path.normpath(tmp).encode()
  ).decode()
  env["INDEX_OUT_B64"] = base64.b64encode(outdir.encode()).decode()
  result = subprocess.run(
      [sys.executable, "-c", serve.WORKSPACE_INDEX_SCRIPT],
      capture_output=True, text=True, env=env, cwd=tmp, check=False,
  )
  assert result.returncode == 0, result.stderr
  return result.stdout


class TestWorkspaceIndex(unittest.TestCase):

  def _fixture(self, tmp):
    Path(tmp, "notes.md").write_text("# heading\nbody line\n")
    Path(tmp, "data.csv").write_text("a,b\n1,2\n")
    make_docx(os.path.join(tmp, "memo.docx"), DOCX_NS)
    Path(tmp, "plan.dxf").write_bytes(DXF)
    Path(tmp, "scan.pdf").write_bytes(
        b"%PDF-1.4\n1 0 obj <<>> endobj\ntrailer <<>>\n%%EOF\n"
    )
    os.makedirs(os.path.join(tmp, "output"))
    Path(tmp, "output", "draft.txt").write_text("must be skipped\n")

  def test_index_extracts_and_skips_output(self):
    with tempfile.TemporaryDirectory() as tmp:
      self._fixture(tmp)
      outdir = os.path.join(tmp, "ple_work")
      out = run_index(tmp, outdir)
      self.assertIn("INDEX_DIGEST_BEGIN", out)
      self.assertIn("INDEX_DIGEST_END", out)
      digest = out.split("INDEX_DIGEST_BEGIN")[1].split("INDEX_DIGEST_END")[0]
      self.assertIn("notes.md", digest)
      self.assertIn("data.csv", digest)
      self.assertIn("memo.docx", digest)
      self.assertIn("plan.dxf", digest)
      self.assertIn("scan.pdf", digest)
      self.assertNotIn("draft.txt", digest)
      index = json.loads(
          Path(outdir, "workspace_index.json").read_text()
      )
      paths = [f["rel_path"] for f in index["files"]]
      self.assertNotIn(os.path.join("output", "draft.txt"), paths)
      self.assertEqual(index["total_files"], len(index["files"]))
      docx_entry = next(
          f for f in index["files"] if f["rel_path"] == "memo.docx"
      )
      self.assertIn("1 paragraphs, 1 table rows", docx_entry["summary"])
      extracted = Path(docx_entry["extracted_path"]).read_text()
      self.assertIn("Hello memo", extracted)
      self.assertIn("A | B", extracted)
      md_entry = next(
          f for f in index["files"] if f["rel_path"] == "notes.md"
      )
      self.assertTrue(Path(md_entry["extracted_path"]).exists())
      self.assertIn("lines", md_entry["summary"])


class ExecSession(FakeSession):
  """FakeSession whose exec() returns a canned output string."""

  def __init__(self, output="", **kw):
    super().__init__(**kw)
    self.output = output

  async def exec(self, command, timeout_sec=120):
    self.exec_calls.append((command, timeout_sec))
    return {"exit_code": 0, "output": self.output}


class TestEvidenceStatus(unittest.TestCase):

  def test_evidence_present(self):
    session = ExecSession(
        output=(
            "/tmp/ple_work/evidence.json 1234\n"
            "/tmp/ple_work/calc_report.json 56\n"
        )
    )
    status = asyncio.run(serve.evidence_status(session))
    self.assertIn("present (1234 bytes)", status)
    self.assertIn("calc_report.json present (56 bytes)", status)

  def test_evidence_missing(self):
    session = ExecSession(
        output=(
            "/tmp/ple_work/evidence.json MISSING\n"
            "/tmp/ple_work/calc_report.json MISSING\n"
        )
    )
    status = asyncio.run(serve.evidence_status(session))
    self.assertIn("Evidence ledger status: MISSING", status)
    self.assertIn("skipped structured", status)


class LedgerTraceSession(FakeSession):
  """Fake session returning scripted ledger snapshots and capturing logs."""

  def __init__(self, rows):
    super().__init__()
    self.rows = rows
    self.logs = []

  async def exec(self, command, timeout_sec=120):
    self.exec_calls.append((command, timeout_sec))
    path = (
        "/tmp/ple_work/evidence.json"
        if "evidence.json" in command
        else "/tmp/ple_work/calc_report.json"
    )
    row = self.rows[path]
    return {
        "exit_code": 0,
        "output": "noise\nPLE_LEDGER_JSON " + json.dumps(row) + "\n",
    }

  async def log(self, text):
    self.logs.append(text)


class TestEvidenceLedgerTrace(unittest.TestCase):

  def test_snapshot_command_hashes_full_file_and_bounds_excerpt(self):
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp, "evidence.json")
      raw = b'{"criteria_coverage":"' + b"a" * 13000 + b'"}'
      path.write_bytes(raw)
      command = serve.ledger_snapshot_command(str(path))
      script = command.split("python3 - <<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
      result = subprocess.run(
          [sys.executable, "-c", script],
          capture_output=True, text=True, check=False,
      )
      self.assertEqual(result.returncode, 0, result.stderr)
      row = json.loads(
          result.stdout.split("PLE_LEDGER_JSON ", 1)[1].strip()
      )
      self.assertEqual(row["bytes"], len(raw))
      self.assertEqual(row["sha256"], hashlib.sha256(raw).hexdigest())
      self.assertEqual(row["excerpt_bytes"], serve.LEDGER_TRACE_EXCERPT_BYTES)
      self.assertEqual(len(row["text"]), serve.LEDGER_TRACE_EXCERPT_BYTES)

  @staticmethod
  def rows():
    return {
        "/tmp/ple_work/evidence.json": {
            "path": "/tmp/ple_work/evidence.json",
            "bytes": 20,
            "sha256": "evidence-sha",
            "excerpt_bytes": 20,
            "text": '{"criteria_coverage":[]}',
        },
        "/tmp/ple_work/calc_report.json": {
            "path": "/tmp/ple_work/calc_report.json",
            "bytes": 13000,
            "sha256": "calc-sha",
            "excerpt_bytes": 12000,
            "text": '{"calculations":[]}',
        },
    }

  def test_trace_emits_hash_deduped_bounded_snapshots(self):
    rows = self.rows()
    session = LedgerTraceSession(rows)
    seen = {}
    count = asyncio.run(serve.trace_evidence_ledgers(session, 0, seen))
    self.assertEqual(count, 2)
    self.assertEqual(len(session.logs), 2)
    payloads = [
        json.loads(line.split("ple_trace ", 1)[1]) for line in session.logs
    ]
    self.assertEqual(payloads[0]["event"], "evidence_ledger")
    self.assertEqual(payloads[0]["path"], "/tmp/ple_work/evidence.json")
    self.assertEqual(payloads[0]["sha256"], "evidence-sha")
    self.assertFalse(payloads[0]["truncated"])
    self.assertEqual(payloads[1]["path"], "/tmp/ple_work/calc_report.json")
    self.assertFalse(payloads[1]["truncated"])
    self.assertTrue(payloads[1]["content_truncated"])
    self.assertEqual(payloads[1]["ledger_bytes"], 13000)
    self.assertEqual(seen["/tmp/ple_work/evidence.json"], "evidence-sha")

    again = asyncio.run(serve.trace_evidence_ledgers(session, 1, seen))
    self.assertEqual(again, 0)
    self.assertEqual(len(session.logs), 2)

    rows["/tmp/ple_work/calc_report.json"]["sha256"] = "calc-sha-new"
    changed = asyncio.run(serve.trace_evidence_ledgers(session, 2, seen))
    self.assertEqual(changed, 1)
    self.assertEqual(len(session.logs), 3)

  def test_missing_or_invalid_snapshot_is_skipped(self):
    rows = self.rows()
    rows["/tmp/ple_work/evidence.json"] = {
        "path": "/tmp/ple_work/evidence.json",
        "error": "missing",
    }
    session = LedgerTraceSession(rows)
    count = asyncio.run(serve.trace_evidence_ledgers(session, 0, {}))
    self.assertEqual(count, 1)


class TestBudgetWatch(unittest.TestCase):

  def test_compute_cost_uncached(self):
    self.assertAlmostEqual(
        watch.compute_cost_usd(1_000_000, 500_000, 0, 0.10, 0.50),
        0.10 + 0.25,
    )

  def test_compute_cost_cached_default_conservative(self):
    # cached_price=None defaults to input price (conservative accounting)
    self.assertAlmostEqual(
        watch.compute_cost_usd(1_000_000, 0, 400_000, 0.10, 0.50),
        0.10,
    )
    self.assertAlmostEqual(
        watch.compute_cost_usd(1_000_000, 0, 400_000, 0.10, 0.50, 0.02),
        0.06 + 0.008,
    )

  def test_compute_cost_clamps(self):
    self.assertAlmostEqual(
        watch.compute_cost_usd(100, 50, 10_000, 0.10, 0.50, 0.02),
        (0 * 0.10 + 100 * 0.02 + 50 * 0.50) / 1_000_000,
    )
    self.assertEqual(watch.compute_cost_usd(0, 0, 0, 0.10, 0.50), 0.0)

  def test_completed_usage_trial_results(self):
    with tempfile.TemporaryDirectory() as tmp:
      trial = Path(tmp, "attempt1", "jobs", "dev", "task-a__x")
      trial.mkdir(parents=True)
      (trial / "result.json").write_text(json.dumps({
          "agent_result": {
              "n_input_tokens": 1000,
              "n_output_tokens": 200,
              "n_cache_tokens": 300,
          }
      }))
      self.assertEqual(
          watch.completed_usage(tmp), (1000, 200, 300, 1)
      )

  def test_completed_usage_results_fallback(self):
    with tempfile.TemporaryDirectory() as tmp:
      Path(tmp, "results.json").write_text(json.dumps({
          "tasks": [
              {"tokens": {"input": 500, "output": 50, "cached_input": 100}},
              {"tokens": {"input": 700, "output": 70, "cached_input": 0}},
          ]
      }))
      self.assertEqual(
          watch.completed_usage(tmp), (1200, 120, 100, 2)
      )

  def test_completed_usage_empty(self):
    with tempfile.TemporaryDirectory() as tmp:
      self.assertEqual(watch.completed_usage(tmp), (0, 0, 0, 0))

  def test_final_usage_cost_prefers_completed_trial_results(self):
    with tempfile.TemporaryDirectory() as tmp:
      trial = Path(tmp, "attempt1", "jobs", "dev", "task-a__x")
      trial.mkdir(parents=True)
      (trial / "result.json").write_text(json.dumps({
          "agent_result": {
              "n_input_tokens": 1000,
              "n_output_tokens": 200,
              "n_cache_tokens": 300,
          }
      }))
      (trial / "agent").mkdir()
      (trial / "agent" / "plan-verify.txt").write_text(
          'usage {"model":"m","input_tokens":9999,"output_tokens":999,"cache_read_tokens":0}\n'
      )
      cost, in_tok, out_tok, cached, n, events, source = watch.final_usage_cost(
          tmp, 0.10, 0.50
      )
      self.assertEqual((in_tok, out_tok, cached, n, events), (1000, 200, 300, 1, 0))
      self.assertEqual(source, "completed_trial_usage")
      self.assertAlmostEqual(cost, (700 * 0.10 + 300 * 0.10 + 200 * 0.50) / 1e6)

  def test_final_usage_cost_falls_back_to_exported_exact_frames(self):
    with tempfile.TemporaryDirectory() as tmp:
      trial = Path(tmp, "attempt1", "jobs", "dev", "task-a__x", "agent")
      trial.mkdir(parents=True)
      (trial / "plan-verify.txt").write_text(
          'harness: usage {"model":"m","input_tokens":1000,"output_tokens":200,"cache_read_tokens":300}\n'
      )
      cost, in_tok, out_tok, cached, n, events, source = watch.final_usage_cost(
          tmp, 0.10, 0.50
      )
      self.assertEqual((in_tok, out_tok, cached, n, events), (1000, 200, 300, 0, 1))
      self.assertEqual(source, "exact_usage_log")
      self.assertAlmostEqual(cost, (700 * 0.10 + 300 * 0.10 + 200 * 0.50) / 1e6)

  def test_eval_run_id_from_job_yaml(self):
    with tempfile.TemporaryDirectory() as tmp:
      attempt = Path(tmp, "attempt1")
      attempt.mkdir()
      (attempt / "job.yaml").write_text(
          "agents:\n"
          "  - kwargs:\n"
          "      harness: plan-verify\n"
          "      run: 8fb8fc7512af\n"
          "      deliverables: {}\n"
      )
      attempt2 = Path(tmp, "attempt2")
      attempt2.mkdir()
      (attempt2 / "job.yaml").write_text(
          "agents:\n  - kwargs:\n      run: abcdef123456\n"
      )
      self.assertEqual(watch.eval_run_id(tmp), "abcdef123456")

  def test_eval_run_id_missing(self):
    with tempfile.TemporaryDirectory() as tmp:
      self.assertIsNone(watch.eval_run_id(tmp))

  def test_parse_egress_bytes(self):
    log = "\n".join([
        json.dumps({"kind": "start", "bytes_up": 999}),
        json.dumps({"kind": "allowed", "bytes_up": 50, "bytes_down": 50}),
        json.dumps(
            {"kind": "closed", "bytes_up": 100, "bytes_down": 900}
        ),
        json.dumps(
            {"kind": "closed", "bytes_up": 40, "bytes_down": 60}
        ),
        "not json",
    ])
    self.assertEqual(watch.parse_egress_bytes(log), (140, 960))

  def test_parse_usage_events(self):
    log = (
        "harness: indexed workspace\n"
        'harness: usage {"model":"m","input_tokens":1000,"output_tokens":100,"cache_read_tokens":250}\n'
        'harness: usage {"model":"m","input_tokens":500,"output_tokens":50,"cache_read_tokens":0}\n'
        'harness: usage {\\"model\\":\\"m\\",\\"input_tokens\\":100,\\"output_tokens\\":10,\\"cache_read_tokens\\":20}\n'
        'harness: usage {"malformed"'
    )
    self.assertEqual(
        watch.parse_usage_events(log), (1600, 160, 270, 3)
    )

  def test_parse_usage_frames(self):
    log = (
        '{"model":"m","input_tokens":1000,"output_tokens":100,"cache_read_tokens":250}\n'
        '{"model":"m","prompt_tokens":500,"completion_tokens":50,"cached_tokens":20}\n'
        '{"malformed"\n'
    )
    self.assertEqual(watch.parse_usage_frames(log), (1500, 150, 270, 2))

  def test_live_usage_trial_logs(self):
    with tempfile.TemporaryDirectory() as tmp:
      for name, tokens in (("task-a__x", 1000), ("task-b__x", 500)):
        agent_dir = Path(tmp, "attempt1", "jobs", "dev", name, "agent")
        agent_dir.mkdir(parents=True)
        agent_dir.joinpath("plan-verify.txt").write_text(
            'harness: usage {"model":"m","input_tokens":'
            + str(tokens)
            + ',"output_tokens":10,"cache_read_tokens":20}\n'
        )
      self.assertEqual(watch.live_usage(tmp), (1500, 20, 40, 2))


class TestDiskWatch(unittest.TestCase):

  def test_parse_size_bytes_decimal_and_binary_units(self):
    self.assertEqual(disk_watch.parse_size_bytes("0B"), 0)
    self.assertEqual(disk_watch.parse_size_bytes("45.77GB"), 45_770_000_000)
    self.assertEqual(disk_watch.parse_size_bytes("1.5GiB"), int(1.5 * 1024**3))
    self.assertEqual(disk_watch.parse_size_bytes("104.4GB"), 104_400_000_000)
    self.assertEqual(disk_watch.parse_size_bytes("not-a-size"), 0)

  def test_parse_docker_df_rows(self):
    text = "\n".join([
        json.dumps({
            "Active": "4",
            "Reclaimable": "45.77GB (94%)",
            "Size": "48.51GB",
            "TotalCount": "15",
            "Type": "Images",
        }),
        json.dumps({
            "Active": "0",
            "Reclaimable": "54.29GB",
            "Size": "104.4GB",
            "TotalCount": "194",
            "Type": "Build Cache",
        }),
        "not json",
    ])
    rows = disk_watch.parse_docker_df(text)
    self.assertEqual(rows["images"]["active"], 4)
    self.assertEqual(rows["images"]["total_count"], 15)
    self.assertEqual(rows["images"]["size_bytes"], 48_510_000_000)
    self.assertEqual(rows["images"]["reclaimable_bytes"], 45_770_000_000)
    self.assertEqual(rows["build cache"]["size_bytes"], 104_400_000_000)
    self.assertIn("images_gib=", disk_watch.docker_summary(rows))
    self.assertIn("reclaim_build_cache_gib=", disk_watch.docker_summary(rows))

  def test_filesystem_stats_shape(self):
    stats = disk_watch.filesystem_stats("/")
    self.assertGreater(stats["free_bytes"], 0)
    self.assertGreater(stats["total_bytes"], stats["free_bytes"])
    self.assertGreaterEqual(stats["free_inodes"], 0)
    self.assertGreater(stats["total_inodes"], 0)

  def test_docker_summary_unavailable_is_explicit(self):
    self.assertEqual(disk_watch.docker_summary({}), "docker_df=unavailable")


class TestEndpointProbe(unittest.TestCase):

  def test_png_data_url_is_valid_png(self):
    url = endpoint_probe.png_data_url(width=4, height=3, rgb=(1, 2, 3))
    self.assertTrue(url.startswith("data:image/png;base64,"))
    raw = base64.b64decode(url.split(",", 1)[1])
    self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
    ihdr = raw.index(b"IHDR")
    width, height = struct.unpack(">II", raw[ihdr + 4:ihdr + 12])
    self.assertEqual((width, height), (4, 3))

  def test_payload_matches_harness_parameter_shape(self):
    body = endpoint_probe.payload(
        "model-x",
        [{"role": "user", "content": "hi"}],
        64,
        reasoning_effort="max",
        tools=[endpoint_probe.echo_tool()],
        tool_choice="auto",
    )
    self.assertEqual(body["model"], "model-x")
    self.assertEqual(body["max_completion_tokens"], 64)
    self.assertEqual(body["reasoning_effort"], "max")
    self.assertEqual(body["tool_choice"], "auto")
    self.assertEqual(body["tools"][0]["function"]["name"], "probe_echo")

  def test_summarize_response_extracts_usage_and_tool_calls(self):
    result = {
        "ok": True,
        "status": 200,
        "body": {
            "choices": [{
                "finish_reason": "tool_calls",
                "message": {
                    "content": "",
                    "tool_calls": [{"id": "call1"}],
                },
            }],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 20,
                "prompt_tokens_details": {"cached_tokens": 80},
            },
        },
    }
    summary = endpoint_probe.summarize_response(result)
    self.assertTrue(summary["ok"])
    self.assertEqual(summary["tool_calls"], 1)
    self.assertEqual(summary["input_tokens"], 100)
    self.assertEqual(summary["output_tokens"], 20)
    self.assertEqual(summary["cache_read_tokens"], 80)
    self.assertEqual(summary["finish_reason"], "tool_calls")

  def test_summarize_response_preserves_http_error(self):
    summary = endpoint_probe.summarize_response({
        "ok": False,
        "status": 400,
        "error": {"message": "unknown parameter"},
    })
    self.assertFalse(summary["ok"])
    self.assertEqual(summary["status"], 400)
    self.assertEqual(summary["error"]["message"], "unknown parameter")

  @staticmethod
  def _chat(message, finish="stop", usage=None):
    return {
        "ok": True,
        "status": 200,
        "body": {
            "choices": [{"finish_reason": finish, "message": message}],
            "usage": usage if usage is not None
                     else {"prompt_tokens": 10, "completion_tokens": 5},
        },
    }

  @staticmethod
  def _tool_turn(**call_overrides):
    call = {
        "id": "call_1",
        "type": "function",
        "function": {
            "name": "probe_echo",
            "arguments": json.dumps({"text": "PLE_PROBE"}),
        },
        "extra_content": {"google": {"thought_signature": "sig-marker"}},
    }
    call.update(call_overrides)
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [call],
        "provider_extension": {"trace": "x"},
    }

  def test_strict_roundtrip_replays_signed_turn_and_checks_receipt(self):
    text = self._chat({"role": "assistant", "content": "ENDPOINT_PROBE_OK"})
    tool = self._chat(self._tool_turn(), finish="tool_calls")
    tool["body"]["usage"] = {
        "prompt_tokens": "sig-marker",
        "completion_tokens_details": {"reasoning_tokens": 4},
    }
    ack = self._chat({"role": "assistant", "content": "ACK_123456abcdef"})
    red = self._chat({"role": "assistant", "content": "red"})
    with patch.object(
        endpoint_probe, "post_chat", side_effect=[text, tool, ack, red]
    ) as post, patch.object(
        endpoint_probe.secrets, "token_hex", return_value="123456abcdef"
    ):
      probes = endpoint_probe.run_probes(
          "http://probe", "key", "model",
          reasoning_effort="high", vision=True, tool_roundtrip=True,
      )
    self.assertEqual(post.call_count, 4)
    tool_body = post.call_args_list[1][0][2]
    followup = post.call_args_list[2][0][2]
    self.assertEqual(followup["messages"][1], self._tool_turn())
    tool_message = followup["messages"][2]
    self.assertEqual(tool_message["tool_call_id"], "call_1")
    self.assertEqual(
        json.loads(tool_message["content"]),
        {"text": "PLE_PROBE", "receipt": "ACK_123456abcdef"},
    )
    self.assertNotIn(
        "ACK_123456abcdef",
        json.dumps(followup["messages"][:2]),
    )
    for field in ("model", "tools", "tool_choice", "reasoning_effort",
                  "max_completion_tokens"):
      self.assertEqual(followup[field], tool_body[field])
    self.assertTrue(all(p["ok"] for p in probes.values()))
    self.assertIsNone(probes["tools"]["input_tokens"])
    self.assertEqual(probes["tools"]["reasoning_tokens"], 4)
    self.assertEqual(probes["tool_roundtrip"]["requested_effort"], "high")
    blob = json.dumps(probes)
    self.assertNotIn("sig-marker", blob)
    self.assertNotIn("ACK_123456abcdef", blob)
    self.assertNotIn("provider_extension", blob)

  def test_default_mode_keeps_two_requests_and_legacy_shape(self):
    text = self._chat({"role": "assistant", "content": "anything"})
    tool = self._chat(self._tool_turn(), finish="tool_calls")
    with patch.object(
        endpoint_probe, "post_chat", side_effect=[text, tool]
    ) as post:
      probes = endpoint_probe.run_probes("http://probe", "key", "model")
    self.assertEqual(post.call_count, 2)
    self.assertIn("content_excerpt", probes["text"])
    self.assertIn("content_excerpt", probes["tools"])

  def test_strict_bad_tool_calls_skip_replay_and_vision(self):
    text = self._chat({"role": "assistant", "content": "ENDPOINT_PROBE_OK"})
    red = self._chat({"role": "assistant", "content": "red"})
    cases = {
        "wrong_name": self._chat(
            self._tool_turn(
                function={"name": "other", "arguments": '{"text": "PLE_PROBE"}'}
            ),
            finish="tool_calls",
        ),
        "malformed_args": self._chat(
            self._tool_turn(
                function={"name": "probe_echo", "arguments": '{"text":'}
            ),
            finish="tool_calls",
        ),
        "wrong_args": self._chat(
            self._tool_turn(
                function={"name": "probe_echo", "arguments": '{"text": "NOPE"}'}
            ),
            finish="tool_calls",
        ),
        "missing_id": self._chat(
            self._tool_turn(id=None), finish="tool_calls"
        ),
        "multiple_calls": self._chat(
            dict(self._tool_turn(),
                 tool_calls=self._tool_turn()["tool_calls"] * 2),
            finish="tool_calls",
        ),
        "length": self._chat(
            {"role": "assistant", "content": None, "tool_calls": []},
            finish="length",
        ),
        "missing_choices": {"ok": True, "status": 200, "body": {"choices": []}},
    }
    for name, bad_tool in cases.items():
      with self.subTest(case=name), patch.object(
          endpoint_probe, "post_chat", side_effect=[text, bad_tool, red]
      ) as post:
        probes = endpoint_probe.run_probes(
            "http://probe", "key", "model", vision=True, tool_roundtrip=True
        )
      self.assertEqual(post.call_count, 2)
      self.assertFalse(probes["tools"]["ok"])
      self.assertNotIn("tool_roundtrip", probes)
      self.assertNotIn("vision", probes)

  def test_strict_bad_roundtrip_reply_skips_vision(self):
    text = self._chat({"role": "assistant", "content": "ENDPOINT_PROBE_OK"})
    tool = self._chat(self._tool_turn(), finish="tool_calls")
    red = self._chat({"role": "assistant", "content": "red"})
    cases = {
        "wrong_ack": self._chat({"role": "assistant", "content": "ACK_wrong"}),
        "repeat_tool_call": self._chat(self._tool_turn(), finish="tool_calls"),
        "http_400_secret": {
            "ok": False,
            "status": 400,
            "error": {"message": "bad tool result: ACK_123456abcdef"},
        },
    }
    for name, bad_ack in cases.items():
      with self.subTest(case=name), patch.object(
          endpoint_probe, "post_chat",
          side_effect=[text, tool, bad_ack, red],
      ) as post, patch.object(
          endpoint_probe.secrets, "token_hex", return_value="123456abcdef"
      ):
        probes = endpoint_probe.run_probes(
            "http://probe", "key", "model", vision=True, tool_roundtrip=True
        )
      self.assertEqual(post.call_count, 3)
      self.assertFalse(probes["tool_roundtrip"]["ok"])
      self.assertNotIn("vision", probes)
      self.assertNotIn("ACK_123456abcdef", json.dumps(probes))
      self.assertNotIn("bad tool result", json.dumps(probes))

  def test_strict_text_token_limit_stops_and_cli_exits_1(self):
    length = self._chat(
        {"role": "assistant", "content": "ENDPOINT"}, finish="length"
    )
    with patch.object(
        endpoint_probe, "post_chat", side_effect=[length]
    ) as post:
      probes = endpoint_probe.run_probes(
          "http://probe", "key", "model", vision=True, tool_roundtrip=True
      )
    self.assertEqual(post.call_count, 1)
    self.assertEqual(probes["text"]["error"], "inconclusive_token_limit")
    self.assertEqual(list(probes), ["text"])
    with patch.dict(os.environ, {"PROBE_KEY": "v"}), patch.object(
        endpoint_probe, "post_chat", return_value=length
    ) as post, patch("builtins.print") as printer:
      code = endpoint_probe.main([
          "--base-url", "http://probe", "--api-key-env", "PROBE_KEY",
          "--model", "m", "--vision", "--tool-roundtrip",
      ])
    self.assertEqual(code, 1)
    self.assertEqual(post.call_count, 1)
    printer.assert_called_once()

  def test_strict_wrong_vision_color_fails(self):
    text = self._chat({"role": "assistant", "content": "ENDPOINT_PROBE_OK"})
    tool = self._chat(self._tool_turn(), finish="tool_calls")
    ack = self._chat({"role": "assistant", "content": "ACK_123456abcdef"})
    blue = self._chat({"role": "assistant", "content": "blue"})
    with patch.object(
        endpoint_probe, "post_chat", side_effect=[text, tool, ack, blue]
    ), patch.object(
        endpoint_probe.secrets, "token_hex", return_value="123456abcdef"
    ):
      probes = endpoint_probe.run_probes(
          "http://probe", "key", "model", vision=True, tool_roundtrip=True
      )
    self.assertFalse(probes["vision"]["ok"])
    self.assertEqual(probes["vision"]["error"], "unexpected_answer")


class TestProxyUsageLogger(unittest.TestCase):

  def test_usage_payload_extracts_dict_usage(self):
    response = {
        "usage": {
            "prompt_tokens": 120,
            "completion_tokens": 30,
            "prompt_tokens_details": {"cached_tokens": 96},
        }
    }
    record = proxy_usage.usage_payload("judge-model", response, 10.0, 12.5)
    self.assertEqual(record["model"], "judge-model")
    self.assertEqual(record["input_tokens"], 120)
    self.assertEqual(record["output_tokens"], 30)
    self.assertEqual(record["cache_read_tokens"], 96)
    self.assertEqual(record["latency_sec"], 2.5)
    self.assertNotIn("messages", record)
    self.assertNotIn("api_key", record)

  def test_usage_payload_extracts_object_usage(self):
    usage = types.SimpleNamespace(
        prompt_tokens=10,
        completion_tokens=2,
        prompt_tokens_details=types.SimpleNamespace(cached_tokens=7),
    )
    response = types.SimpleNamespace(usage=usage)
    record = proxy_usage.usage_payload("m", response)
    self.assertEqual(
        (record["input_tokens"], record["output_tokens"], record["cache_read_tokens"]),
        (10, 2, 7),
    )

  def test_append_usage_writes_sanitized_jsonl(self):
    with tempfile.TemporaryDirectory() as tmp:
      path = str(Path(tmp) / "usage.jsonl")
      record = proxy_usage.usage_payload(
          "judge",
          {"usage": {"prompt_tokens": 1, "completion_tokens": 2}},
      )
      proxy_usage.append_usage(path, record)
      rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
      self.assertEqual(len(rows), 1)
      self.assertEqual(rows[0]["input_tokens"], 1)
      self.assertNotIn("messages", rows[0])


class TestPerModelPricing(unittest.TestCase):

  def test_default_prices_lookup(self):
    self.assertEqual(
        probe.default_prices("google-cloud/gpt-oss-120b"), (0.10, 0.50)
    )
    self.assertEqual(
        probe.default_prices("google-cloud/glm-5.2"), (1.40, 4.40)
    )
    self.assertEqual(
        probe.default_prices(
            "openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017"
        ),
        (0.30, 1.20),
    )
    self.assertEqual(
        probe.default_prices("openai-compatible/zai-org/GLM-5.3-Flash"),
        (0.15, 0.50),
    )
    self.assertEqual(probe.default_prices(None), (None, None))
    self.assertEqual(probe.default_prices("unknown-model"), (None, None))

  def test_frontier_prices_and_cache_multipliers_match_sandbase_snapshot(self):
    self.assertEqual(
        probe.default_prices("google-cloud/gemini-4-neon"), (3.00, 15.00)
    )
    self.assertEqual(
        probe.default_prices("google-cloud/gemini-4-carbon"), (4.00, 20.00)
    )
    self.assertEqual(
        probe.default_prices("google-cloud/claude-opus-5-5"), (4.00, 20.00)
    )
    self.assertEqual(
        probe.default_cache_read_multiplier("google-cloud/gemini-4-neon"), 0.05
    )
    self.assertEqual(
        probe.default_cache_read_multiplier("google-cloud/glm-5.2"), 0.10
    )
    self.assertEqual(
        probe.default_cache_read_multiplier(
            "openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017"
        ),
        0.02,
    )
    self.assertEqual(
        probe.default_cache_read_multiplier(
            "openai-compatible/zai-org/GLM-5.3-Flash"
        ),
        0.20,
    )
    self.assertEqual(
        probe.default_cache_read_multiplier("google-cloud/gpt-oss-120b"), None
    )

  def test_stage2_price_table_covers_official_models(self):
    self.assertEqual(len(probe.OFFICIAL_STAGE2_PRICES), 11)
    self.assertEqual(
        probe.OFFICIAL_STAGE2_PRICES["google-cloud/gemini-4-hydrogen"],
        {"input": 1.50, "output": 7.50, "cached_input": 0.075},
    )
    self.assertIsNone(
        probe.OFFICIAL_STAGE2_PRICES["google-cloud/gpt-oss-120b"]["cached_input"]
    )

  def test_stage2_projection_uses_cache_rate_when_available(self):
    hydrogen = probe.OFFICIAL_STAGE2_PRICES["google-cloud/gemini-4-hydrogen"]
    self.assertAlmostEqual(
        probe.official_stage2_cost(1_000_000, 900_000, 100_000, hydrogen),
        0.9675,
    )
    gptoss = probe.OFFICIAL_STAGE2_PRICES["google-cloud/gpt-oss-120b"]
    self.assertAlmostEqual(
        probe.official_stage2_cost(1_000_000, 900_000, 100_000, gptoss),
        0.126,
    )

  def test_scan_includes_stage2_projection_for_every_official_model(self):
    rec = probe.scan(RUNS / "gptoss-v2.13-wind-control", None, None)
    task = rec["tasks"][0]
    projections = task["stage2_cost_projection_usd"]
    self.assertEqual(len(projections), 11)
    self.assertIn("google-cloud/gemini-4-hydrogen", projections)
    self.assertIn("organizer-fixed", rec["stage2_cost_projection_meta"]["source"])
    tokens = task["tokens"]
    expected_gptoss = round(
        tokens["input"] * 0.09 / 1_000_000
        + tokens["output"] * 0.36 / 1_000_000,
        6,
    )
    self.assertAlmostEqual(
        projections["google-cloud/gpt-oss-120b"], expected_gptoss
    )

  def test_scan_uses_defaults_when_cli_omitted(self):
    gptoss = probe.scan(
        RUNS / "gptoss-budgeted-canary", None, None
    )
    glm = probe.scan(RUNS / "glm-v2.2-t1", None, None)
    g_cost = gptoss["tasks"][0]["estimated_cost_usd"]
    g_tok = gptoss["tasks"][0]["tokens"]["input"]
    self.assertAlmostEqual(
        g_cost["input_if_no_cache_discount"],
        round(g_tok * 0.10 / 1_000_000, 6),
    )
    l_cost = glm["tasks"][0]["estimated_cost_usd"]
    l_tok = glm["tasks"][0]["tokens"]["input"]
    self.assertAlmostEqual(
        l_cost["input_if_no_cache_discount"],
        round(l_tok * 1.40 / 1_000_000, 6),
    )

  def test_cli_prices_override_defaults(self):
    rec = probe.scan(RUNS / "gptoss-budgeted-canary", 0.10, 0.50)
    cost = rec["tasks"][0]["estimated_cost_usd"]
    tok = rec["tasks"][0]["tokens"]["input"]
    self.assertAlmostEqual(
        cost["input_if_no_cache_discount"],
        round(tok * 0.10 / 1_000_000, 6),
    )

  def test_budget_watch_prices_override_model_defaults_for_nebius_route(self):
    self.assertEqual(
        probe.budget_watch_prices(RUNS / "nebius-gptoss-v2.16-wind-control"),
        (0.15, 0.6, None),
    )
    rec = probe.scan(RUNS / "nebius-gptoss-v2.16-wind-control", None, None)
    cost = rec["tasks"][0]["estimated_cost_usd"]
    tokens = rec["tasks"][0]["tokens"]
    self.assertAlmostEqual(
        cost["input_if_no_cache_discount"],
        round(tokens["input"] * 0.15 / 1_000_000, 6),
    )
    self.assertAlmostEqual(cost["total_if_no_cache_discount"], 0.330269)


def _plan(archetype=None, objective="none"):
  parts = ["plan"]
  if archetype:
    parts.append(f"```archetype\n{archetype}\n```")
  parts.append(f"```objective\n{objective}\n```")
  return "\n".join(parts)


class TestAllowsOptimization(unittest.TestCase):

  def test_rubric_memo_with_objective_blocked(self):
    self.assertFalse(
        serve.allows_optimization(
            _plan("rubric_memo", "|E| = |S - D|, normalized edit distance")
        )
    )

  def test_rubric_mcp_with_objective_blocked(self):
    self.assertFalse(
        serve.allows_optimization(
            _plan("rubric_mcp", "maximize records updated")
        )
    )

  def test_none_variants_blocked(self):
    for obj in ("none", "none (validation only)", "n/a"):
      self.assertFalse(
          serve.allows_optimization(_plan("checks_design_opt", obj)), obj
      )

  def test_design_opt_objective_allowed(self):
    self.assertTrue(
        serve.allows_optimization(
            _plan("checks_design_opt", "minimize installed cost, USD")
        )
    )

  def test_no_archetype_block_with_objective_allowed(self):
    self.assertTrue(
        serve.allows_optimization(_plan(None, "minimize installed cost"))
    )


class TestVerificationContract(unittest.TestCase):

  def test_plan_criteria_extraction(self):
    plan = """plan
```criteria
- exact deliverable path output/submission.zip
1. cost must remain below the governing cap
* independently recompute shear agreement
```
```objective
none
```"""
    self.assertEqual(
        serve.plan_criteria(plan),
        [
            "exact deliverable path output/submission.zip",
            "cost must remain below the governing cap",
            "independently recompute shear agreement",
        ],
    )

  def test_plan_criteria_nested_continuation_lines_join_parent(self):
    plan = """plan
### criteria
```
1. first requirement
   a. nested evidence detail
   b. second nested detail
2. second requirement
```
"""
    self.assertEqual(
        serve.plan_criteria(plan),
        [
            "first requirement a. nested evidence detail b. second nested detail",
            "second requirement",
        ],
    )

  def test_valid_dispositions_satisfy_contract(self):
    verdict = """PASS — objective: $296,862 installed cost
CRITERION_DISPOSITIONS
C001 | pass | submission.zip exists and parses
C002 | pass | independently recomputed cost $296,862 < $310,000 cap
C003 | pass | shear residual 2.1% < 7.5% tolerance
"""
    self.assertEqual(serve.verification_contract_gaps(verdict, 3), [])
    self.assertEqual(
        serve.criterion_dispositions(verdict),
        [(1, "pass"), (2, "pass"), (3, "pass")],
    )

  def test_missing_unknown_duplicate_and_extra_rows_rejected(self):
    verdict = """PASS
C001 | pass | ok
C001 | pass | duplicate
C002 | unknown | not checked
C004 | pass | out of range
"""
    gaps = serve.verification_contract_gaps(verdict, 3)
    self.assertTrue(any("missing criterion dispositions: 3" in g for g in gaps))
    self.assertTrue(any("unexpected criterion numbers: 4" in g for g in gaps))
    self.assertTrue(any("duplicate criterion numbers: 1" in g for g in gaps))
    self.assertTrue(any("criteria left unknown inside PASS: 2" in g for g in gaps))

  def test_t1b_positive_control_pass_without_matrix_is_rejected(self):
    # T1b's verifier narrated a confident no-gap pass while deterministic
    # replay found missing constraint coverage. A leading PASS alone must not
    # satisfy the new coverage contract.
    verdict = """PASS
The submission is intact and the reviewer found no gaps — a clean PASS across
all five verification stages. constraint_register.xlsx has 56 rows, all clauses
verified to exist in cited non-superseded documents, precision 1.000.
"""
    gaps = serve.verification_contract_gaps(verdict, 3)
    self.assertEqual(gaps, ["missing C-numbered criterion dispositions"])

  def test_legacy_plan_without_criteria_does_not_create_contract_gaps(self):
    self.assertEqual(serve.verification_contract_gaps("PASS", 0), [])


class SolveSession(FakeSession):
  """Minimal session surface for offline solve() control-flow tests."""

  def __init__(self):
    super().__init__()
    self.workdir = "/filesystem/task"
    self.instruction = "Build the required deliverable."
    self.deadline = None
    self.final_message = "worker summary"
    self.logs = []

  async def log(self, text):
    self.logs.append(text)


class TestSolveVerificationContract(unittest.TestCase):

  def test_solve_retries_malformed_pass_and_requires_full_dispositions(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []
    lint_calls = []
    review_prompts = []

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      calls.append((len(calls) + 1, messages, final, read_only))
      number = len(calls)
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if number == 3:
        review_prompts.append(messages[-1]["content"])
        return "PASS\nConfident narrative pass with no criterion matrix."
      if number == 4:
        review_prompts.append(messages[-1]["content"])
        return (
            "PASS\n"
            "C001 | pass | submission.zip exists and parses\n"
            "C002 | pass | independently recomputed cost is below cap\n"
        )
      raise AssertionError("solve should stop after the valid PASS")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      lint_calls.append((paths, expected_criteria, list(expected_zip_members or []), dict(expected_xlsx_specs or {})))
      return []

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    session.instruction = """Write **`output/submission.zip`** containing exactly these three files:

**1. `book.xlsx`** — one worksheet.

* `Register`: one row per item — `document, clause`.

**2. `report.pdf`** — calculation report.
**3. `design_basis.md`** — design basis.
"""
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "worker summary")
    self.assertEqual(len(calls), 4)
    worker_prompt = calls[1][1][-1]["content"]
    self.assertIn("Existing Deliverables Before Worker Phase", worker_prompt)
    self.assertIn("/output/submission.zip", worker_prompt)
    self.assertIn("preserve valid content", worker_prompt)
    self.assertEqual(len(review_prompts), 2)
    self.assertIn("C001: exact deliverable path", review_prompts[0])
    self.assertIn("C002: cost must remain", review_prompts[0])
    self.assertTrue(lint_calls)
    self.assertTrue(all(call[1] == 2 for call in lint_calls))
    self.assertTrue(all(
        call[2] == ["book.xlsx", "report.pdf", "design_basis.md"]
        for call in lint_calls
    ))
    self.assertTrue(all(
        call[3].get("book.xlsx", {}).get("sheets")
        == [{
            "name": "Register",
            "columns": ["document", "clause"],
            "row_granularity": "item",
        }]
        for call in lint_calls
    ))
    self.assertTrue(
        any("incomplete coverage contract" in line for line in session.logs)
    )

  def test_solve_format_retries_verbose_verdict_before_worker_repair(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      number = len(calls) + 1
      calls.append({
          "number": number,
          "conversation_id": id(messages),
          "snapshot": [dict(message) for message in messages],
          "final": final,
          "read_only": read_only,
      })
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if number == 3:
        return (
            "## Audit Complete\n"
            "I verified every claim independently and found the package sound."
        )
      if number == 4:
        return (
            "PASS\n"
            "C001 | pass | submission.zip exists and parses\n"
            "C002 | pass | independently recomputed cost is below cap\n"
        )
      raise AssertionError("solve should stop after the corrected PASS")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      return []

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "worker summary")
    self.assertEqual(len(calls), 4)
    self.assertEqual(calls[2]["conversation_id"], calls[3]["conversation_id"])
    self.assertTrue(calls[3]["read_only"])
    self.assertFalse(calls[3]["final"])
    self.assertEqual(
        calls[3]["snapshot"][-1]["content"], serve.VERDICT_FORMAT_REPAIR
    )
    self.assertTrue(
        any("requesting format correction" in line for line in session.logs)
    )
    self.assertTrue(
        any('"format_retry":true' in line for line in session.logs)
    )

  def test_split_artifact_gaps_distinguishes_structural_from_advisory(self):
    gaps = [
        "/filesystem/task/output/submission.zip: ZIP archive missing exact contract members: x.pdf",
        "/filesystem/task/output/constraint_register.xlsx: numeric values in 7/10 auditable register rows do not appear in the cited source documents",
        "/tmp/ple_work/evidence.json: pass coverage entries use placeholder text",
        "/tmp/ple_work/calc_report.json: calculation rows are zero",
    ]
    structural, advisory = serve.split_artifact_gaps(gaps)
    self.assertEqual(structural, [gaps[0]])
    self.assertEqual(advisory, gaps[1:])

  def test_advisory_gaps_do_not_starve_verifier(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []
    review_prompts = []
    lint_rounds = []
    ledger_gap = (
        serve.WORK_DIR
        + "/evidence.json: pass coverage entries use placeholder/generic text"
    )
    semantic_gap = (
        "/filesystem/task/output/constraint_register.xlsx: numeric values in "
        "7/10 auditable register rows do not appear in the cited source documents"
    )

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      number = len(calls) + 1
      calls.append({
          "number": number,
          "final": final,
          "read_only": read_only,
          "snapshot": [dict(message) for message in messages],
      })
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if number == 3:
        review_prompts.append(messages[-1]["content"])
        return (
            "PASS\n"
            "C001 | pass | submission.zip exists and parses\n"
            "C002 | pass | independently recomputed cost is below cap\n"
        )
      raise AssertionError("valid PASS should stop the control loop")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      lint_rounds.append(len(lint_rounds) + 1)
      return [f"{ledger_gap} (round {len(lint_rounds)})", semantic_gap]

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "worker summary")
    self.assertEqual(len(calls), 3)
    self.assertTrue(calls[-1]["read_only"])
    self.assertEqual(len(review_prompts), 1)
    self.assertIn("Unresolved Deterministic Audit/Quality Gaps", review_prompts[0])
    self.assertIn("Do not trust the worker's ledgers", review_prompts[0])
    self.assertIn(ledger_gap, review_prompts[0])
    self.assertIn(semantic_gap, review_prompts[0])
    self.assertTrue(
        any("verifier will audit deliverables independently" in line for line in session.logs)
    )

  def test_advisory_gaps_verify_without_deterministic_repair(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []
    review_prompts = []
    semantic_gap = (
        "/filesystem/task/output/constraint_register.xlsx: numeric values in "
        "7/10 auditable register rows do not appear in the cited source documents"
    )

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      number = len(calls) + 1
      calls.append({"number": number, "final": final, "read_only": read_only})
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if number == 3:
        review_prompts.append(messages[-1]["content"])
        return (
            "PASS\n"
            "C001 | pass | submission.zip exists and parses\n"
            "C002 | pass | independently recomputed cost is below cap\n"
        )
      raise AssertionError("valid PASS should stop the control loop")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      return [semantic_gap]

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "worker summary")
    self.assertEqual(len(calls), 3)
    self.assertTrue(calls[-1]["read_only"])
    self.assertEqual(len(review_prompts), 1)
    self.assertIn(semantic_gap, review_prompts[0])
    self.assertFalse(any(call["final"] for call in calls[2:]))

  def test_persistent_structural_gaps_stop_after_repair_cap(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []
    lint_rounds = []
    hard_gap = (
        "/filesystem/task/output/submission.zip: ZIP archive missing exact "
        "contract members: calculations.pdf"
    )
    advisory_gap = (
        "/tmp/ple_work/evidence.json: pass coverage entries use "
        "placeholder/generic text"
    )

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      number = len(calls) + 1
      calls.append({
          "number": number,
          "final": final,
          "read_only": read_only,
          "snapshot": [dict(message) for message in messages],
      })
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if 3 <= number <= 6:
        return f"repair summary {number}"
      raise AssertionError("hard artifact gaps should stop before verifier")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      lint_rounds.append(len(lint_rounds) + 1)
      return [f"{hard_gap} (round {len(lint_rounds)})", advisory_gap]

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "repair summary 6")
    self.assertEqual(len(calls), 6)
    self.assertTrue(
        any("stopping before verifier" in line for line in session.logs)
    )
    self.assertTrue(
        any("deterministic_artifact_lockout" in line for line in session.logs)
    )
    repair_prompts = [
        call["snapshot"][-1]["content"]
        for call in calls
        if call["final"] and call["number"] > 2
    ]
    self.assertTrue(repair_prompts)
    self.assertTrue(all(hard_gap in prompt for prompt in repair_prompts))
    self.assertTrue(all(advisory_gap not in prompt for prompt in repair_prompts))

  def test_uncorrectable_verbose_verdict_is_inconclusive_not_worker_repair(self):
    plan = """plan text
```archetype
checks_design_opt
```
```deliverables
/output/submission.zip
```
```criteria
exact deliverable path and strict ZIP parseability
cost must remain below the governing cap
```
```objective
none
```"""
    calls = []

    async def fake_agent(session, messages, tools, until, final=False,
                         read_only=False, usage=None):
      number = len(calls) + 1
      calls.append({
          "number": number,
          "conversation_id": id(messages),
          "final": final,
          "read_only": read_only,
      })
      if number == 1:
        return plan
      if number == 2:
        return "worker summary"
      if number in (3, 4):
        return "## Audit Complete\nA long narrative with no protocol verdict."
      if number == 5:
        return (
            "PASS\n"
            "C001 | pass | submission.zip exists and parses\n"
            "C002 | pass | independently recomputed cost is below cap\n"
        )
      raise AssertionError("solve should stop after the fresh PASS")

    async def fake_connect(session):
      return ""

    async def fake_preindex(session):
      return ""

    async def fake_missing(session, paths, workdir):
      return []

    async def fake_lint(
          session, paths, workdir, expected_criteria=0,
          expected_zip_members=None, expected_xlsx_specs=None,
      ):
      return []

    async def fake_evidence(session):
      return ""

    saved = (
        serve.agent,
        serve.connect_mcp,
        serve.preindex_workspace,
        serve.missing_files,
        serve.artifact_format_gaps,
        serve.evidence_status,
    )
    serve.agent = fake_agent
    serve.connect_mcp = fake_connect
    serve.preindex_workspace = fake_preindex
    serve.missing_files = fake_missing
    serve.artifact_format_gaps = fake_lint
    serve.evidence_status = fake_evidence
    session = SolveSession()
    try:
      result = asyncio.run(serve.solve(session))
    finally:
      (
          serve.agent,
          serve.connect_mcp,
          serve.preindex_workspace,
          serve.missing_files,
          serve.artifact_format_gaps,
          serve.evidence_status,
      ) = saved

    self.assertEqual(result, "worker summary")
    self.assertEqual(len(calls), 5)
    self.assertEqual(calls[2]["conversation_id"], calls[3]["conversation_id"])
    self.assertNotEqual(calls[3]["conversation_id"], calls[4]["conversation_id"])
    self.assertTrue(calls[4]["read_only"])
    self.assertFalse(calls[4]["final"])
    self.assertTrue(
        any("treating as inconclusive" in line for line in session.logs)
    )


class TestVerifierPass(unittest.TestCase):

  def test_plain_and_emphasis_pass(self):
    self.assertTrue(serve.is_verifier_pass("PASS"))
    self.assertTrue(serve.is_verifier_pass("**PASS — objective: 123**"))
    self.assertTrue(serve.is_verifier_pass("pass — all constraints met"))

  def test_heading_above_pass(self):
    self.assertTrue(serve.is_verifier_pass("## Audit Complete\n\nPASS"))

  def test_rejects(self):
    self.assertFalse(serve.is_verifier_pass(""))
    self.assertFalse(serve.is_verifier_pass("   \n"))
    self.assertFalse(
        serve.is_verifier_pass("## Audit Complete\n\nPASS\n1. missing sheet")
    )
    self.assertFalse(serve.is_verifier_pass("1. failed to pass check"))
    self.assertFalse(serve.is_verifier_pass("## Gaps\n\nFAIL\n1. thing"))

  def test_gap_verdict_shape(self):
    self.assertTrue(serve.is_gap_verdict("1. Missing worksheet"))
    self.assertTrue(
        serve.is_gap_verdict(
            "**FAIL – critical engineering gaps**\n\n1. Missing worksheet"
        )
    )
    self.assertTrue(serve.is_gap_verdict("Gaps identified\n\n1. Bad cost total"))
    self.assertTrue(serve.is_gap_verdict("- Missing worksheet"))
    self.assertTrue(serve.is_gap_verdict("**1. Missing worksheet**"))
    self.assertFalse(
        serve.is_gap_verdict("## Audit Complete\nI verified every claim independently.")
    )
    self.assertFalse(
        serve.is_gap_verdict("Based on my complete audit, the memo is sound.")
    )
    self.assertFalse(serve.is_gap_verdict(""))


class _FakeAgentMsg:

  def __init__(self, tool_calls=None, content=None):
    self.tool_calls = tool_calls
    self.content = content

  def model_dump(self, exclude_none=True):
    d = {"role": "assistant"}
    if self.tool_calls:
      d["tool_calls"] = self.tool_calls
    if self.content:
      d["content"] = self.content
    return d


def _fake_reply(msg, prompt_tokens=120_000, cached_tokens=0):
  return types.SimpleNamespace(
      usage=types.SimpleNamespace(
          prompt_tokens=prompt_tokens,
          completion_tokens=10,
          prompt_tokens_details=(
              types.SimpleNamespace(cached_tokens=cached_tokens)
              if cached_tokens
              else None
          ),
      ),
      choices=[
          types.SimpleNamespace(message=msg, finish_reason="stop")
      ],
  )


class AgentSession(FakeSession):

  async def usage(self, *args, **kwargs):
    pass


class LoggingAgentSession(AgentSession):

  def __init__(self):
    super().__init__()
    self.logs = []

  async def log(self, text):
    self.logs.append(text)


class TestReasoningEffortAndEntrypoints(unittest.TestCase):

  def _run_agent_capture(self, effort):
    captured = []

    async def fake_create(**kwargs):
      captured.append(kwargs)
      return _fake_reply(_FakeAgentMsg(content="done"), prompt_tokens=10)

    saved_client = serve.client
    saved_effort = serve.EFFORT
    serve.EFFORT = effort
    serve.client = types.SimpleNamespace(
        chat=types.SimpleNamespace(
            completions=types.SimpleNamespace(create=fake_create)
        )
    )
    try:
      out = asyncio.run(
          serve.agent(
              AgentSession(), [{"role": "user", "content": "go"}], [], 0
          )
      )
    finally:
      serve.client = saved_client
      serve.EFFORT = saved_effort
    self.assertEqual(out, "done")
    self.assertEqual(len(captured), 1)
    return captured[0]

  def test_reasoning_effort_is_omitted_by_default(self):
    kwargs = self._run_agent_capture(None)
    self.assertNotIn("reasoning_effort", kwargs)

  def test_reasoning_effort_explicit_override_is_forwarded(self):
    kwargs = self._run_agent_capture("xhigh")
    self.assertEqual(kwargs["reasoning_effort"], "xhigh")

  def test_root_harness_compatibility_entrypoint_exists(self):
    harness = SERVE_PATH.with_name("harness.py")
    self.assertTrue(harness.exists())
    source = harness.read_text()
    self.assertIn("serve.py", source)
    self.assertIn("runpy.run_path", source)


class TestExactUsageLogging(unittest.TestCase):

  def test_agent_mirrors_usage_frame_to_harness_log(self):
    async def fake_create(**kwargs):
      return _fake_reply(
          _FakeAgentMsg(content="done"),
          prompt_tokens=1000,
          cached_tokens=250,
      )

    saved = serve.client
    serve.client = types.SimpleNamespace(
        chat=types.SimpleNamespace(
            completions=types.SimpleNamespace(create=fake_create)
        )
    )
    try:
      session = LoggingAgentSession()
      out = asyncio.run(
          serve.agent(session, [{"role": "user", "content": "go"}], [], 0)
      )
    finally:
      serve.client = saved
    self.assertEqual(out, "done")
    usage_lines = [
        line for line in session.logs if line.startswith("usage ")
    ]
    self.assertEqual(len(usage_lines), 1)
    payload = json.loads(usage_lines[0][len("usage "):])
    self.assertEqual(payload["input_tokens"], 1000)
    self.assertEqual(payload["output_tokens"], 10)
    self.assertEqual(payload["cache_read_tokens"], 250)


class TestTraceLogging(unittest.TestCase):

  def test_trace_frame_is_structured_and_bounded(self):
    line = serve.trace_frame(
        "verifier_verdict", "x" * (serve.TRACE_TEXT_CHARS + 50),
        round=2,
    )
    self.assertTrue(line.startswith("ple_trace "))
    payload = json.loads(line[len("ple_trace "):])
    self.assertEqual(payload["event"], "verifier_verdict")
    self.assertEqual(payload["round"], 2)
    self.assertTrue(payload["truncated"])
    self.assertEqual(len(payload["text"]), serve.TRACE_TEXT_CHARS)
    self.assertLess(len(line), 20000)

  def test_trace_frame_caps_newline_heavy_serialized_line(self):
    line = serve.trace_frame(
        "evidence_ledger", "\n" * (serve.TRACE_TEXT_CHARS + 50)
    )
    payload = json.loads(line[len("ple_trace "):])
    self.assertLessEqual(len(line), serve.TRACE_LINE_CHARS)
    self.assertLess(len(payload["text"]), serve.TRACE_TEXT_CHARS)
    self.assertTrue(payload["truncated"])
    self.assertEqual(payload["chars"], serve.TRACE_TEXT_CHARS + 50)


class TestCompactCooldown(unittest.TestCase):

  def test_shorten_fires_once_per_cooldown(self):
    calls = {"shorten": [], "create": 0}

    async def fake_create(**kwargs):
      calls["create"] += 1
      if calls["create"] <= 15:
        return _fake_reply(_FakeAgentMsg(tool_calls=[{
            "id": f"call-{calls['create']}",
            "function": {"name": "bash", "arguments": "{}"},
        }]))
      return _fake_reply(_FakeAgentMsg(content="done"))

    async def fake_run_tool(session, fn, pending_images=None, read_only=False):
      return "result"

    async def fake_shorten(session, messages):
      calls["shorten"].append(calls["create"])
      return True

    saved = (
        serve.COMPACT_AT_TOKENS,
        serve.COMPACT_COOLDOWN_TURNS,
        serve.run_tool,
        serve.shorten,
        serve.client,
    )
    serve.COMPACT_AT_TOKENS = 100_000
    serve.COMPACT_COOLDOWN_TURNS = 12
    serve.run_tool = fake_run_tool
    serve.shorten = fake_shorten
    serve.client = types.SimpleNamespace(
        chat=types.SimpleNamespace(
            completions=types.SimpleNamespace(create=fake_create)
        )
    )
    try:
      out = asyncio.run(
          serve.agent(
              AgentSession(),
              [{"role": "user", "content": "go"}],
              [],
              0,
          )
      )
    finally:
      (
          serve.COMPACT_AT_TOKENS,
          serve.COMPACT_COOLDOWN_TURNS,
          serve.run_tool,
          serve.shorten,
          serve.client,
      ) = saved
    self.assertEqual(out, "done")
    # prompt stays >= COMPACT_AT_TOKENS every turn, yet shorten() fires at
    # most once inside the 12-turn cooldown window
    self.assertEqual(len(calls["shorten"]), 1)


SERVE_INDEPENDENT_TESTS = {
    "TestPleFigures",
    "TestProbeReport",
    "TestBudgetWatch",
    "TestDiskWatch",
    "TestEndpointProbe",
    "TestProxyUsageLogger",
    "TestPerModelPricing",
}

if not SERVE_AVAILABLE:
  for _name, _obj in list(globals().items()):
    if (
        isinstance(_obj, type)
        and issubclass(_obj, unittest.TestCase)
        and _name not in SERVE_INDEPENDENT_TESTS
    ):
      globals()[_name] = unittest.skip(SERVE_SKIP_REASON)(_obj)


if __name__ == "__main__":
  unittest.main()
