"""Compliance checks for the PLE Stage-1 writeup and media assets."""

import re
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WRITEUP = ROOT / "docs" / "submission" / "ple-stage1-writeup.md"
FIGURES = ROOT / "research" / "data" / "ple-figures"
WORD_RE = re.compile(r"\b[\w’'-]+\b")


def png_size(path):
  data = path.read_bytes()[:24]
  if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
    raise AssertionError(f"{path} is not a PNG with an IHDR header")
  return struct.unpack(">II", data[16:24])


class TestPleWriteup(unittest.TestCase):

  @classmethod
  def setUpClass(cls):
    cls.text = WRITEUP.read_text()
    cls.narrative = cls.text.split("## 6.")[0]

  def test_word_cap_and_tbd_state(self):
    count = len(WORD_RE.findall(self.narrative))
    self.assertLessEqual(count, 2000)
    self.assertLessEqual(len(self.narrative.split()), 2000)
    self.assertLessEqual(self.text.count("[TBD"), 1)
    if self.text.count("[TBD"):
      self.assertIn("Submission Commit SHA", self.text)

  def test_required_sections_and_metadata(self):
    for needle in (
        "Executive Summary & System Architecture",
        "Failure Analysis Across the 29 Dev Tasks",
        "Engineering Reasoning",
        "Efficiency, Scaling & Pareto Discipline",
        "Cross-Model Generalizability",
        "Repository:** `https://github.com/udirobert/ple-harness`",
        "Generation/Judge Disclosure",
    ):
      self.assertIn(needle, self.text)

  def test_figure_references_resolve(self):
    for name in (
        "fig1-harness-v2-architecture",
        "fig2-score-vs-cost-pareto",
        "fig3-dev-task-coverage",
    ):
      ref = f"research/data/ple-figures/{name}.png"
      self.assertIn(ref, self.text)
      self.assertTrue((FIGURES / f"{name}.png").is_file())
      self.assertTrue((FIGURES / f"{name}.svg").is_file())

  def test_media_assets_are_well_formed(self):
    for svg in FIGURES.glob("*.svg"):
      ET.fromstring(svg.read_text())
    cover_x, cover_y = png_size(FIGURES / "cover.png")
    self.assertEqual((cover_x, cover_y), (1200, 630))
    expected_min = {
        "fig1-harness-v2-architecture.png": (1100, 535),
        "fig2-score-vs-cost-pareto.png": (1000, 580),
        "fig3-dev-task-coverage.png": (1100, 740),
    }
    for name, (min_x, min_y) in expected_min.items():
      width, height = png_size(FIGURES / name)
      self.assertGreaterEqual(width, min_x)
      self.assertGreaterEqual(height, min_y)


if __name__ == "__main__":
  unittest.main()
