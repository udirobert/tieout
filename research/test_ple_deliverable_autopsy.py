#!/usr/bin/env python3
"""Positive-control tests for the offline PLE deliverable autopsy scanner."""

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

from openpyxl import Workbook

import ple_deliverable_autopsy as autopsy


WIND_SHEETS = [
    ("DeckZones", "deck zone", [
        "zone_id", "deck_code", "G_prime_used_kip_per_in", "capacity_asd_plf",
        "area_sf", "cost_usd",
    ]),
    ("ChordSchedule", "chord and collector line", [
        "chord_id", "section_code", "length_ft", "cost_usd",
    ]),
    ("Piers", "pier", [
        "pier_id", "panel", "line", "s0_ft", "s1_ft", "width_ft",
        "thickness_in", "top_z_ft", "k_kip_per_in", "embeds", "tiedown",
    ]),
    ("ShearWalls", "wind scenario per wall line", [
        "scenario", "line", "line_load_plf", "reaction_kips",
    ]),
    ("Diaphragm", "wind scenario, wall line and report station", [
        "scenario", "line", "station_frac", "unit_shear_plf",
    ]),
    ("Chords", "wind scenario per chord and collector line", [
        "scenario", "chord_id", "force_kips",
    ]),
    ("Drift", "wind scenario per global axis", [
        "scenario", "direction", "deflection_in",
    ]),
    ("Convergence", "mesh refinement level", [
        "level", "mesh_size_ft", "elements", "max_unit_shear_plf",
        "key_reaction_kips",
    ]),
    ("Cost", "cost item", [
        "item", "quantity", "unit_cost_usd", "total_usd",
    ]),
]
REGISTER_COLUMNS = ["document", "clause", "requirement", "value", "units", "items"]


def wind_instruction():
  bullets = []
  for sheet, granularity, columns in WIND_SHEETS:
    bullets.append(
        f"* `{sheet}`: one row per {granularity} —\n  `{', '.join(columns)}`."
    )
  return """
Write **`output/submission.zip`** containing exactly these five files:

**1. `lateral_schedule.xlsx`** — nine worksheets.

""" + "\n".join(bullets) + """

**2. `diaphragm_plan.dxf`** — the plan view drawings.

**3. `constraint_register.xlsx`** — sheet `Register`, columns
`document, clause, requirement, value, units, items`: the requirements you applied.

**4. `calculations.pdf`** — the calculation package.

**5. `design_basis.md`** — the design basis narrative, carrying the two tables the
submittal specification defines.

The score is the mean over a held-out subset of the twelve wind scenarios.
"""


def workbook_bytes(
    sheets,
    zero_rows=False,
    omit_column=None,
    scenario_complete=False,
    duplicate_shearwall_key=False,
    blank_pier_id=False,
):
  workbook = Workbook()
  first = True
  for name, _granularity, columns in sheets:
    worksheet = workbook.active if first else workbook.create_sheet()
    first = False
    worksheet.title = name
    use_columns = [column for column in columns if column != omit_column]
    worksheet.append(use_columns)
    row_count = 12 if scenario_complete and "scenario" in use_columns else 1
    first_row = None
    for row_index in range(1, row_count + 1):
      row = []
      for column in use_columns:
        if column == "scenario":
          row.append(f"W{row_index:02d}")
        elif column == "pier_id" and blank_pier_id and name == "Piers":
          row.append(None)
        elif column in {"zone_id", "chord_id", "pier_id", "line", "direction", "item", "panel"}:
          row.append(f"{column}-1")
        elif column in {"tiedown"}:
          row.append("yes")
        elif column in {"deck_code", "section_code"}:
          row.append("CODE-1")
        else:
          row.append(0 if zero_rows else 12.5)
      if first_row is None:
        first_row = list(row)
      worksheet.append(row)
    if duplicate_shearwall_key and name == "ShearWalls" and first_row is not None:
      worksheet.append(first_row)
  stream = io.BytesIO()
  workbook.save(stream)
  return stream.getvalue()


def simple_pdf(text):
  content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
  objects = [
      b"<< /Type /Catalog /Pages 2 0 R >>",
      b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
      b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
      b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
      b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
  ]
  output = b"%PDF-1.3\n"
  offsets = []
  for number, obj in enumerate(objects, 1):
    offsets.append(len(output))
    output += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
  xref = len(output)
  output += f"xref\n0 {len(objects) + 1}\n".encode() + b"0000000000 65535 f \n"
  for offset in offsets:
    output += f"{offset:010d} 00000 n \n".encode()
  output += (
      f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
  )
  return output


def simple_dxf(entity_count=12):
  lines = ["  0", "SECTION", "  2", "ENTITIES"]
  for _index in range(entity_count):
    lines.extend(["  0", "LINE", "  8", "DIAPHRAGM"])
  lines.extend(["  0", "ENDSEC", "  0", "EOF"])
  return ("\n".join(lines) + "\n").encode()


def markdown_with_two_tables():
  return b"""# Design basis

| A | B |
|---|---|
| 1 | 2 |

| C | D |
|---|---|
| 3 | 4 |
"""


def docx_bytes(text):
  document = (
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
  )
  return zip_bytes({
      "[Content_Types].xml": b"<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\"/>",
      "word/document.xml": document.encode(),
  })


def zip_bytes(members):
  stream = io.BytesIO()
  with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
    for name, data in members.items():
      archive.writestr(name, data)
  return stream.getvalue()


def valid_wind_zip(zero_rows=False, omit_column=None, missing_member=None, **workbook_kwargs):
  members = {
      "lateral_schedule.xlsx": workbook_bytes(
          WIND_SHEETS, zero_rows=zero_rows, omit_column=omit_column,
          **workbook_kwargs
      ),
      "diaphragm_plan.dxf": simple_dxf(),
      "constraint_register.xlsx": workbook_bytes([
          ("Register", "requirement", REGISTER_COLUMNS)
      ]),
      "calculations.pdf": simple_pdf("calculation " + "x" * 1200),
      "design_basis.md": markdown_with_two_tables(),
  }
  if missing_member:
    members.pop(missing_member)
  return zip_bytes(members)


def write_json(path, value):
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(value))


def codes(checks, code):
  return [check for check in checks if check.get("code") == code]


class TestPlaceholderWording(unittest.TestCase):

  def test_negated_placeholder_requirement_is_not_a_stub(self):
    requirement = (
        "Schedules in one workbook, one worksheet per schedule, template "
        "headings, no blank or placeholder cells"
    )
    self.assertFalse(autopsy.explicit_placeholder_wording(requirement))
    self.assertFalse(autopsy.explicit_placeholder_wording("Placeholder values are prohibited."))
    self.assertTrue(autopsy.explicit_placeholder_wording("placeholder"))
    self.assertTrue(
        autopsy.explicit_placeholder_wording(
            "No blank or placeholder cells; TBD populate this row."
        )
    )


class TestContractExtraction(unittest.TestCase):

  def test_wind_exact_archive_contract_extracts_member_and_workbook_schemas(self):
    contract = autopsy.extract_contract(wind_instruction())
    self.assertEqual(contract["status"], "exact_archive_contract")
    self.assertEqual(contract["output_mode"], "zip_exact")
    self.assertTrue(contract["exact_archive"])
    self.assertEqual(
        [member["path"] for member in contract["archive_members"]],
        [
            "lateral_schedule.xlsx", "diaphragm_plan.dxf",
            "constraint_register.xlsx", "calculations.pdf", "design_basis.md",
        ],
    )
    lateral = contract["workbook_specs"][0]
    self.assertEqual(lateral["file"], "lateral_schedule.xlsx")
    self.assertEqual(lateral["sheet_count"], 9)
    self.assertEqual(len(lateral["sheets"]), 9)
    piers = next(sheet for sheet in lateral["sheets"] if sheet["name"] == "Piers")
    self.assertIn("tiedown", piers["columns"])
    self.assertEqual(piers["row_key_columns"], ["pier_id"])
    shear_walls = next(sheet for sheet in lateral["sheets"] if sheet["name"] == "ShearWalls")
    self.assertEqual(shear_walls["row_key_columns"], ["scenario", "line"])
    self.assertEqual(shear_walls["expected_distinct_values"], {"scenario": 12})
    self.assertEqual(contract["entity_counts"], {"wind_scenarios": 12})
    register = contract["workbook_specs"][1]
    self.assertEqual(register["sheets"][0]["name"], "Register")
    self.assertEqual(register["sheets"][0]["columns"], REGISTER_COLUMNS)
    self.assertEqual(contract["markdown_requirements"][0]["required_tables"], 2)

  def test_fire_output_directory_contract_extracts_docx_hint(self):
    instruction = """Give it to me as a Word memo. Add a short paragraph I can send Bianca today.

## Where to put your answer

Save the files that make up your answer under `output/` in this workspace.
What gets reviewed when you finish is `output/`, any file you create or change
elsewhere in this workspace, and your final message.
"""
    contract = autopsy.extract_contract(instruction)
    self.assertEqual(contract["status"], "output_directory_contract")
    self.assertEqual(contract["output_mode"], "output_directory")
    self.assertTrue(contract["output_directory"])
    self.assertIn("docx", contract["file_type_hints"])
    self.assertTrue(contract["final_message_reviewed"])

  def test_backfeed_single_file_contract_extracts_absolute_docx_path(self):
    instruction = """Draft our reply to her as a Word letter. Save it as /filesystem/Halbray_Backfeed_Reply.docx.

Then open one work package for the site in OpenProject.
"""
    contract = autopsy.extract_contract(instruction)
    self.assertEqual(contract["status"], "single_file_contract")
    self.assertEqual(contract["output_mode"], "single_file")
    self.assertEqual(contract["single_file_path"], "/filesystem/Halbray_Backfeed_Reply.docx")
    self.assertIn("docx", contract["file_type_hints"])


class TestArtifactAnalysis(unittest.TestCase):

  def test_exact_zip_surface_passes_and_hash_is_git_blob_hash(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip()
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, metrics = autopsy.analyze_zip(path, contract)
      self.assertTrue(codes(checks, "zip_member_set_exact")[0]["status"] == "pass")
      self.assertTrue(codes(checks, "xlsx_columns_exact"))
      self.assertEqual(autopsy.summarize_checks(checks, "surface"), "valid")
      self.assertEqual(metrics["member_count"], 5)
      self.assertEqual(autopsy.git_blob_sha1_bytes(payload), autopsy.hashlib.sha1(
          b"blob " + str(len(payload)).encode() + b"\0" + payload
      ).hexdigest())

  def test_missing_exact_member_is_hard_surface_failure(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(missing_member="calculations.pdf")
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, _metrics = autopsy.analyze_zip(path, contract)
      missing = codes(checks, "zip_members_missing")
      self.assertEqual(missing[0]["status"], "fail")
      self.assertIn("calculations.pdf", missing[0]["details"])
      self.assertEqual(autopsy.summarize_checks(checks, "surface"), "defects")

  def test_missing_required_workbook_column_is_hard_surface_failure(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(omit_column="tiedown")
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, _metrics = autopsy.analyze_zip(path, contract)
      missing = codes(checks, "xlsx_columns_missing")
      self.assertTrue(missing)
      self.assertIn("tiedown", missing[0]["details"])
      self.assertEqual(autopsy.summarize_checks(checks, "surface"), "defects")

  def test_scenario_count_deficiency_is_hard_content_failure(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip()
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, metrics = autopsy.analyze_zip(path, contract)
      count_checks = codes(checks, "xlsx_distinct_value_count")
      failures = [check for check in count_checks if check["status"] == "fail"]
      self.assertEqual(len(failures), 4)
      self.assertTrue(all(check["severity"] == "hard" for check in failures))
      self.assertIn("1 distinct `scenario`", failures[0]["details"])
      shear = next(
          sheet for sheet in metrics["members"]["lateral_schedule.xlsx"]["xlsx"]["sheets"]
          if sheet["name"] == "ShearWalls"
      )
      self.assertEqual(shear["distinct_values"]["scenario"]["count"], 1)

  def test_complete_scenario_coverage_passes_distinct_count_checks(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(scenario_complete=True)
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, metrics = autopsy.analyze_zip(path, contract)
      count_checks = codes(checks, "xlsx_distinct_value_count")
      self.assertEqual(len(count_checks), 4)
      self.assertTrue(all(check["status"] == "pass" for check in count_checks))
      shear = next(
          sheet for sheet in metrics["members"]["lateral_schedule.xlsx"]["xlsx"]["sheets"]
          if sheet["name"] == "ShearWalls"
      )
      self.assertEqual(shear["distinct_values"]["scenario"]["count"], 12)

  def test_duplicate_row_key_violates_one_row_per_granularity(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(scenario_complete=True, duplicate_shearwall_key=True)
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, _metrics = autopsy.analyze_zip(path, contract)
      violations = [
          check for check in codes(checks, "xlsx_row_key_violation")
          if "ShearWalls" in check["details"]
      ]
      self.assertTrue(violations)
      self.assertEqual(violations[0]["severity"], "hard")
      self.assertIn("duplicate row key", violations[0]["details"])

  def test_blank_row_key_violates_one_row_per_granularity(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(blank_pier_id=True)
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, _metrics = autopsy.analyze_zip(path, contract)
      violations = [
          check for check in codes(checks, "xlsx_row_key_violation")
          if "Piers" in check["details"]
      ]
      self.assertTrue(violations)
      self.assertEqual(violations[0]["severity"], "hard")
      self.assertIn("blank key", violations[0]["details"])

  def test_zero_dominant_workbook_is_hard_content_failure_even_when_surface_valid(self):
    contract = autopsy.extract_contract(wind_instruction())
    payload = valid_wind_zip(zero_rows=True)
    with tempfile.TemporaryDirectory() as tmp:
      path = Path(tmp) / "submission.zip"
      path.write_bytes(payload)
      checks, _metrics = autopsy.analyze_zip(path, contract)
      zero = codes(checks, "zero_dominant_numeric_content")
      self.assertEqual(zero[0]["severity"], "hard")
      self.assertEqual(zero[0]["status"], "fail")
      self.assertEqual(autopsy.summarize_checks(checks, "surface"), "valid")
      self.assertEqual(autopsy.summarize_checks(checks, "content"), "high_risk")

  def test_thin_calculation_pdf_is_hard_content_failure(self):
    checks, metrics = autopsy.analyze_pdf_bytes(simple_pdf("tiny"), "calculations.pdf")
    thin = codes(checks, "thin_pdf_text")
    self.assertEqual(thin[0]["severity"], "hard")
    self.assertEqual(metrics["text_chars"], len("tiny"))

  def test_markdown_required_tables_are_checked(self):
    checks, metrics = autopsy.analyze_markdown_bytes(
        markdown_with_two_tables(), "design_basis.md", {"required_tables": 2}
    )
    self.assertEqual(codes(checks, "markdown_required_tables")[0]["status"], "pass")
    self.assertEqual(metrics["table_count"], 2)

  def test_output_file_set_finds_and_validates_word_deliverable(self):
    contract = {
        "file_type_hints": ["docx"],
    }
    with tempfile.TemporaryDirectory() as tmp:
      files_root = Path(tmp) / "files"
      docx_rel = "app/files/output/memo.docx"
      txt_rel = "app/files/output/note.txt"
      (files_root / docx_rel).parent.mkdir(parents=True, exist_ok=True)
      (files_root / docx_rel).write_bytes(docx_bytes("A substantive memo " + "x" * 600))
      (files_root / txt_rel).write_text("short note")
      entries = [
          {"capture_path": docx_rel, "relative_path": docx_rel, "exists": True},
          {"capture_path": txt_rel, "relative_path": txt_rel, "exists": True},
      ]
      checks, metrics = autopsy.analyze_file_set(entries, files_root, contract)
      self.assertTrue(codes(checks, "docx_container_valid"))
      self.assertFalse(codes(checks, "word_deliverable_missing"))
      self.assertEqual(len(metrics["files"]), 2)

  def test_output_file_set_without_word_deliverable_is_hard_surface_failure(self):
    contract = {"file_type_hints": ["docx"]}
    with tempfile.TemporaryDirectory() as tmp:
      files_root = Path(tmp) / "files"
      txt_rel = "app/files/output/note.txt"
      (files_root / txt_rel).parent.mkdir(parents=True, exist_ok=True)
      (files_root / txt_rel).write_text("short note")
      entries = [{"capture_path": txt_rel, "relative_path": txt_rel, "exists": True}]
      checks, _metrics = autopsy.analyze_file_set(entries, files_root, contract)
      missing = codes(checks, "word_deliverable_missing")
      self.assertEqual(missing[0]["severity"], "hard")
      self.assertEqual(missing[0]["status"], "fail")


class TestCorpusScan(unittest.TestCase):

  def make_trial_fixture(self, root, zero_rows=True):
    root = Path(root)
    run = root / "run-x"
    task = "wind-diaphragm-shear"
    trial = run / "attempt1" / "jobs" / "dev" / f"{task}__abc123"
    instruction = wind_instruction()
    write_json(trial / "agent" / "trajectory.json", {
        "steps": [{"source": "user", "message": instruction}]
    })
    capture_path = "filesystem/project/output/submission.zip"
    payload = valid_wind_zip(zero_rows=zero_rows)
    write_json(trial / "deliverables" / "capture.json", {
        "files": {capture_path: {"bytes": len(payload), "mode": "644"}},
        "deleted": [],
        "skipped": [],
    })
    write_json(trial / "result.json", {
        "config": {"agent": {"model_name": "google-cloud/gpt-oss-120b"}},
        "verifier_result": {"rewards": {"reward": 0.0}},
    })
    write_json(trial / "verifier" / "metrics.json", {
        "parse_ok": True,
        "combined_score": 0.0,
        "register": {"rows_filed": 0, "recall_hard": 0.0},
    })
    artifact_path = run / "artifacts" / task / "files" / capture_path
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_bytes(payload)
    write_json(run / "artifacts" / "manifest.json", {
        "tasks": {task: {"files": {capture_path: autopsy.git_blob_sha1_bytes(payload)}}}
    })
    return run

  def test_scan_integrates_contract_artifact_hash_surface_and_content(self):
    with tempfile.TemporaryDirectory() as tmp:
      self.make_trial_fixture(tmp)
      trials = autopsy.scan(tmp)
      self.assertEqual(len(trials), 1)
      record = trials[0]
      artifact = record["artifact"]
      self.assertEqual(record["contract"]["status"], "exact_archive_contract")
      self.assertEqual(artifact["status"], "analyzed_zip")
      self.assertTrue(artifact["content_available"])
      self.assertTrue(artifact["hash_verified"])
      self.assertEqual(artifact["surface_status"], "valid")
      self.assertEqual(artifact["content_status"], "high_risk")
      self.assertEqual(record["outcome"]["reward"], 0.0)

  def test_scan_uses_trial_deliverables_files_when_export_tree_is_absent(self):
    with tempfile.TemporaryDirectory() as tmp:
      run = self.make_trial_fixture(tmp)
      task = "wind-diaphragm-shear"
      capture_path = "filesystem/project/output/submission.zip"
      export_path = run / "artifacts" / task / "files" / capture_path
      payload = export_path.read_bytes()
      export_path.unlink()
      trial = run / "attempt1" / "jobs" / "dev" / f"{task}__abc123"
      trial_path = trial / "deliverables" / "files" / capture_path
      trial_path.parent.mkdir(parents=True, exist_ok=True)
      trial_path.write_bytes(payload)
      trials = autopsy.scan(tmp)
      artifact = trials[0]["artifact"]
      self.assertEqual(artifact["status"], "analyzed_zip")
      self.assertTrue(artifact["content_available"])
      self.assertIn("deliverables/files", artifact["files_root"])

  def test_scan_marks_capture_without_content_as_observability_gap(self):
    with tempfile.TemporaryDirectory() as tmp:
      run = self.make_trial_fixture(tmp)
      artifact = run / "artifacts" / "wind-diaphragm-shear" / "files"
      for path in artifact.rglob("*"):
        if path.is_file():
          path.unlink()
      trials = autopsy.scan(tmp)
      artifact_record = trials[0]["artifact"]
      self.assertEqual(artifact_record["status"], "content_unavailable")
      self.assertFalse(artifact_record["content_available"])
      self.assertEqual(artifact_record["surface_status"], "unmeasured")


if __name__ == "__main__":
  unittest.main()
