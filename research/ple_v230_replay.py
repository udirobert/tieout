"""Offline regression controls for the experimental v2.30 artifact lint.

Set PLE_HARNESS_SERVE to the experimental checkout's serve.py. Only the
workbook archive is read from git; no submitted code or native IFC is run.
"""

import io
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from test_ple_harness_v2 import RESEARCH_DIR, SERVE_PATH, run_lint, serve

TREE = "939e0fbf102ee582ca9f841b15618e8704cc5508"
DATA = RESEARCH_DIR / "data"
V228 = DATA / "ple-dc-gptoss-v228-68970ea"


class ValidationReplay(unittest.TestCase):

  def setUp(self):
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.root = Path(folder.name)

  def lint(self, name, data):
    path = self.root / name
    path.write_bytes(data)
    gaps = run_lint(str(self.root), [str(path)])
    return serve.split_artifact_gaps([gap["reason"] for gap in gaps])

  def test_exported_workbook_is_not_rejected_for_uncached_formulas(self):
    git = ["git", "-C", str(SERVE_PATH.parent)]
    files = subprocess.check_output(
        git + ["ls-tree", "-r", "--name-only", TREE, "mv-conveyance-study/"],
        text=True,
    )
    archive, = [n for n in files.splitlines() if n.endswith("/submission.zip")]
    data = subprocess.check_output(git + ["show", TREE + ":" + archive])
    with zipfile.ZipFile(io.BytesIO(data)) as package:
      book = package.read("conveyance_study.xlsx")
    for name, raw in (("submission.zip", data), ("study.xlsx", book)):
      with self.subTest(name=name):
        structural, advisory = self.lint(name, raw)
        self.assertEqual(structural, [])
        self.assertIn("553 without stored results, 0 cached errors", " ".join(advisory))

  def test_zero_and_blank_string_are_not_missing_numeric_results(self):
    for extra, expected in (
        ("", None),
        ('<c r="D1" t="e"><f>1/0</f><v>#DIV/0!</v></c>', "1 cached errors"),
        ('<c r="D1"><f>2+3</f></c>', "1 without stored results"),
    ):
      with self.subTest(extra=extra):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as book:
          book.writestr("xl/workbook.xml", "<workbook><sheets/></workbook>")
          book.writestr(
              "xl/worksheets/sheet1.xml",
              '<worksheet xmlns="urn:test"><sheetData><row>'
              '<c r="A1"><f>1-1</f><v>0</v></c>'
              '<c r="B1" t="str"><f>""</f><v/></c>'
              '<c r="C1"><v>1</v></c>' + extra +
              "</row></sheetData></worksheet>",
          )
        hard, soft = self.lint("sample.xlsx", raw.getvalue())
        self.assertFalse(hard)
        if expected:
          self.assertIn(expected, " ".join(soft))
        else:
          self.assertFalse(soft)

  def test_ifc_captured_controls(self):
    self.assertEqual(self.lint("clean.ifc", (V228 / "example.ifc").read_bytes()), ([], []))
    for folder, defect in (
        (DATA / "ple-dc-gptoss-v227-ccd790e", "wrong IFC entity arity"),
        (V228, "requires 2D coordinate tuples"),
    ):
      with self.subTest(folder=folder.name):
        hard, _ = self.lint("bad.ifc", (folder / "model.ifc").read_bytes())
        self.assertIn(defect, " ".join(hard))

  def test_executable_submission_stub(self):
    failure = b'raise SystemExit("submission stub was never replaced: no model was authored.")\n'
    hard, soft = self.lint("solution.py", b"import sys\n" + failure)
    self.assertIn("unreplaced Python submission stub", " ".join(hard))
    self.assertEqual(soft, [])
    for source in (b"# " + failure, b"if not ok:\n    " + failure, b"raise SystemExit(0)\n"):
      with self.subTest(source=source):
        self.assertEqual(self.lint("solution.py", source), ([], []))

  def test_isolated_point_lists(self):
    canonical = (V228 / "example.ifc").read_text()
    for dim, points, valid in (
        (2, "((1.,2.),(-3.0E-3,4.))", True),
        (3, "((1.,2.,3.),(4.,5.,6.))", True),
        (2, "(((1.,2.),(3.,4.)))", False),
        (3, "((1.,2.),(3.,4.))", False),
    ):
      with self.subTest(points=points, dim=dim):
        entity = f"#{101}=IFCCARTESIANPOINTLIST{dim}D({points});\n"
        sample = canonical.replace("DATA;\n", "DATA;\n" + entity, 1)
        self.assertNotEqual(sample, canonical)
        hard, soft = self.lint("points.ifc", sample.encode())
        self.assertFalse(soft)
        if valid:
          self.assertFalse(hard)
        else:
          self.assertIn(f"requires {dim}D coordinate tuples", " ".join(hard))


if __name__ == "__main__":
  unittest.main()
