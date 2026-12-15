"""Unit tests for PLE substrate staging."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

PREP_PATH = str(Path(__file__).resolve().with_name("ple_prepare_substrates.py"))
spec = importlib.util.spec_from_file_location("ple_prepare_substrates", PREP_PATH)
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)


class PrepareSubstratesTest(unittest.TestCase):
  def test_stage_a_is_neon_three_way(self):
    self.assertEqual(
        prep.STAGE_A,
        [("planverify", "neon"), ("agy", "neon"), ("hermes", "neon")],
    )

  def test_materialize_edits_only_submission_metadata(self):
    with tempfile.TemporaryDirectory() as td:
      root = Path(td)
      src = root / "src"
      src.mkdir()
      (src / "submission.yaml").write_text(
          "name: old\nmodel_api: google-cloud/old\nserve: x\n"
      )
      (src / "serve.py").write_text("print('ok')\n")
      (src / "artifacts").mkdir()
      (src / "artifacts" / "do-not-copy").write_text("x")
      prep.SOURCES["fixture"] = src
      try:
        item = prep.materialize("fixture", "neon", root / "out")
      finally:
        del prep.SOURCES["fixture"]
      dest = Path(item["path"])
      self.assertEqual(item["name"], "fixture-neon")
      self.assertEqual(item["model_api"], "google-cloud/gemini-4-neon")
      self.assertTrue((dest / "serve.py").exists())
      self.assertFalse((dest / "artifacts").exists())
      yaml = (dest / "submission.yaml").read_text()
      self.assertIn("name: fixture-neon\n", yaml)
      self.assertIn("model_api: google-cloud/gemini-4-neon\n", yaml)
      self.assertIn("serve: x\n", yaml)

  @unittest.skipUnless(
      all((prep.SOURCES[s] / "submission.yaml").exists() for s, _m in prep.STAGE_A),
      "external PLE/ple-harness checkouts are not available",
  )
  def test_real_stage_a_materializes_and_manifests(self):
    with tempfile.TemporaryDirectory() as td:
      manifest, path = prep.materialize_many(prep.STAGE_A, Path(td))
      self.assertEqual(len(manifest), 3)
      self.assertTrue(path.exists())
      loaded = json.loads(path.read_text())
      self.assertEqual([x["name"] for x in loaded], [
          "planverify-neon", "agy-neon", "hermes-neon"
      ])
      for item in loaded:
        self.assertTrue((Path(item["path"]) / "submission.yaml").exists())


if __name__ == "__main__":
  unittest.main()
