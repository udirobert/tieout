#!/usr/bin/env python3
"""Offline PLE deliverable-contract and artifact autopsy scanner.

This scanner uses only harvested run files. It does not call models, start
containers, or inspect live evaluations. It separates three questions:

1. What did the instruction visibly ask for?
2. What artifact content was durably captured?
3. Does the captured artifact satisfy surface structure, and does it show
   deterministic placeholder/stub risk patterns?

Passing these checks is not evidence of correct engineering; it only means the
artifact is concrete enough to audit.
"""

import argparse
import collections
import hashlib
import io
import json
import math
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

try:
  from openpyxl import load_workbook
except ImportError:  # pragma: no cover - dependency is present in research venv
  load_workbook = None

try:
  from pdfminer.high_level import extract_text as pdf_extract_text
except ImportError:  # pragma: no cover
  pdf_extract_text = None


ROOT = Path(__file__).resolve().parent
DEFAULT_RUNS = ROOT / "ple-runs"
DEFAULT_OUT = ROOT / "out" / "ple-deliverable-autopsy.json"
DEFAULT_MARKDOWN = ROOT / "out" / "ple-deliverable-autopsy.md"

ARCHIVE_MEMBER_RE = re.compile(
    r"\*\*\d+\.\s*`(?P<path>[^`]+?\.(?P<ext>xlsx|dxf|pdf|md|docx|csv|txt|json))`\*\*",
    re.IGNORECASE,
)
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20,
}
PLACEHOLDER_WORDS_RE = re.compile(
    r"\b(?:placeholder|tbd|to be determined|dummy|lorem ipsum|not implemented)\b",
    re.I,
)
NEGATED_PLACEHOLDER_RE = re.compile(
    r"(?:\b(?:no|without|avoid(?:ing)?|never|prohibit(?:ed|s)?|forbid(?:den|s)?|must\s+not|shall\s+not|do\s+not|does\s+not)\b[\w\s,/()\-]{0,60}\b(?:placeholder|dummy|tbd|to\s+be\s+determined)\b)"
    r"|(?:\b(?:placeholder|dummy|tbd|to\s+be\s+determined)\b[\w\s,/()\-]{0,40}\b(?:prohibited|forbidden|not\s+allowed)\b)",
    re.I,
)
TEMPLATE_VALUES = {"a1", "tbd", "placeholder", "dummy", "test", "example"}


def explicit_placeholder_wording(text):
  scrubbed = NEGATED_PLACEHOLDER_RE.sub(" ", text or "")
  return bool(PLACEHOLDER_WORDS_RE.search(scrubbed))
DXF_ENTITY_TYPES = {
    "ARC", "CIRCLE", "DIMENSION", "ELLIPSE", "HATCH", "INSERT", "LINE",
    "LWPOLYLINE", "MTEXT", "POINT", "POLYLINE", "SOLID", "SPLINE", "TEXT",
}


def utcnow():
  return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_json(path, default=None):
  try:
    with open(path) as handle:
      return json.load(handle)
  except (OSError, ValueError, TypeError):
    return default


def write_json(path, data):
  path.parent.mkdir(parents=True, exist_ok=True)
  tmp = str(path) + ".tmp"
  with open(tmp, "w") as handle:
    json.dump(data, handle, indent=2, allow_nan=True)
    handle.write("\n")
  os.replace(tmp, path)


def portable_path(path):
  try:
    return str(Path(path).resolve().relative_to(ROOT.parent.resolve()))
  except ValueError:
    return str(path)


def sha1_bytes(data):
  return hashlib.sha1(data).hexdigest()


def git_blob_sha1_bytes(data):
  return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def compact_space(text):
  return re.sub(r"\s+", " ", str(text or "")).strip()


def split_columns(text):
  columns = []
  for part in str(text or "").split(","):
    column = part.strip().strip(" .")
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", column):
      columns.append(column)
  return columns


def load_instruction(trajectory_path):
  data = read_json(trajectory_path)
  if not isinstance(data, dict):
    return None
  for step in data.get("steps") or []:
    if step.get("source") == "user" and step.get("message"):
      return step["message"]
  return None


def extract_workbook_spec(member_path, block):
  spec = {
      "file": member_path,
      "sheet_count": None,
      "sheets": [],
      "extraction_notes": [],
  }
  count_match = re.search(
      r"(?:exactly\s+)?(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+worksheets?",
      block[:500],
      re.I,
  )
  if count_match:
    token = count_match.group(1).lower()
    spec["sheet_count"] = NUMBER_WORDS.get(token, int(token) if token.isdigit() else None)

  numbered_inline = re.search(
      r"sheet\s+`([^`]+)`,\s*columns\s+`([^`]+)`", block, re.I | re.S
  )
  if numbered_inline:
    spec["sheets"].append({
        "name": numbered_inline.group(1),
        "columns": split_columns(numbered_inline.group(2)),
        "row_granularity": None,
    })

  # Workbook sheet bullets are often line-wrapped. Split only at bullet starts,
  # then use the first backtick-delimited comma list inside each bullet as the
  # schema row. This intentionally ignores explanatory single-field backticks.
  for bullet in re.split(r"\n\s*[*-]\s+", "\n" + block):
    bullet = bullet.strip()
    match = re.match(r"`([^`]+)`\s*[:—-](.*)", bullet, re.S)
    if not match:
      continue
    sheet_name, body = match.group(1), match.group(2)
    ticks = re.findall(r"`([^`]+)`", body)
    column_text = next((tick for tick in ticks if "," in tick), None)
    columns = split_columns(column_text or "")
    if not columns:
      continue
    granularity = re.search(r"one row per\s+([^—.`]+)", body, re.I)
    row_granularity = compact_space(granularity.group(1)) if granularity else None
    if not any(sheet["name"] == sheet_name for sheet in spec["sheets"]):
      spec["sheets"].append({
          "name": sheet_name,
          "columns": columns,
          "row_granularity": row_granularity,
      })

  if spec["sheet_count"] and len(spec["sheets"]) != spec["sheet_count"]:
    spec["extraction_notes"].append(
        f"sheet count says {spec['sheet_count']} but {len(spec['sheets'])} schemas extracted"
    )
  return spec


def parse_count_token(token):
  token = str(token or "").lower()
  if token.isdigit():
    return int(token)
  return NUMBER_WORDS.get(token)


def extract_entity_counts(text):
  counts = {}
  wind = re.search(
      r"(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
      r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|\d+)"
      r"\s+wind\s+scenarios",
      text,
      re.I,
  )
  if wind:
    counts["wind_scenarios"] = parse_count_token(wind.group(1))
  return counts


def infer_row_key_columns(sheet):
  """Infer auditable row-identity columns only from explicit granularity text.

  This deliberately uses simple high-confidence phrases rather than trying to
  parse arbitrary prose. Absence of a key means "not deterministically
  auditable", not that any key shape is acceptable.
  """
  granularity = str(sheet.get("row_granularity") or "").lower()
  columns = [str(column) for column in sheet.get("columns") or []]
  lower_columns = {column.lower(): column for column in columns}
  keys = []

  def add(column):
    if column in lower_columns and lower_columns[column] not in keys:
      keys.append(lower_columns[column])

  if "wind scenario" in granularity:
    add("scenario")
  if "wall line" in granularity:
    add("line")
  if "report station" in granularity:
    add("station_frac")
  if "chord" in granularity:
    add("chord_id")
  if "pier" in granularity:
    add("pier_id")
  if "deck zone" in granularity:
    add("zone_id")
  if "global axis" in granularity:
    add("direction")
  if "mesh refinement level" in granularity:
    add("level")
  if "cost item" in granularity:
    add("item")
  return keys


def annotate_workbook_row_contracts(workbook_specs, entity_counts):
  scenario_count = entity_counts.get("wind_scenarios")
  for spec in workbook_specs or []:
    for sheet in spec.get("sheets") or []:
      key_columns = infer_row_key_columns(sheet)
      if key_columns:
        sheet["row_key_columns"] = key_columns
      granularity = str(sheet.get("row_granularity") or "").lower()
      columns = {str(column).lower() for column in sheet.get("columns") or []}
      if (
          scenario_count
          and "wind scenario" in granularity
          and "scenario" in columns
      ):
        sheet["expected_distinct_values"] = {"scenario": scenario_count}


def extract_contract(instruction):
  text = instruction or ""
  archive_paths = []
  for match in re.finditer(r"[`*]*([`*\s]?(?:/filesystem/)?\S*output/submission\.zip)[`*,.\s]*", text, re.I):
    value = match.group(1).strip("`* ,.;\n")
    if value and value not in archive_paths:
      archive_paths.append(value)
  archive_path = archive_paths[0] if archive_paths else None

  member_matches = list(ARCHIVE_MEMBER_RE.finditer(text))
  members = []
  workbook_specs = []
  markdown_requirements = []
  for index, match in enumerate(member_matches):
    end = member_matches[index + 1].start() if index + 1 < len(member_matches) else len(text)
    block = text[match.end():end]
    path = match.group("path")
    ext = match.group("ext").lower()
    member = {"path": path, "kind": ext, "ordinal": index + 1}
    members.append(member)
    if ext == "xlsx":
      workbook_specs.append(extract_workbook_spec(path, block))
    if ext == "md":
      table_match = re.search(
          r"(one|two|three|four|five|\d+)\s+tables?", block, re.I
      )
      if table_match:
        token = table_match.group(1).lower()
        markdown_requirements.append({
            "file": path,
            "required_tables": NUMBER_WORDS.get(token, int(token) if token.isdigit() else None),
        })

  exact_archive = bool(
      archive_path
      and members
      and re.search(r"containing\s+exactly", text, re.I)
  )
  entity_counts = extract_entity_counts(text)
  annotate_workbook_row_contracts(workbook_specs, entity_counts)

  single_file = None
  save_match = re.search(
      r"\bsave\s+it\s+as\s+((?:/filesystem/)?[^\s`]+?\.(?:docx|pdf|xlsx|md|txt))\b",
      text,
      re.I,
  )
  if save_match:
    single_file = save_match.group(1).rstrip(".,;")
  elif not archive_path:
    explicit_file = re.search(
        r"((?:/filesystem/)[^\s`]+?\.(?:docx|pdf|xlsx|md|txt))\b", text, re.I
    )
    if explicit_file:
      single_file = explicit_file.group(1).rstrip(".,;")

  output_directory = bool(re.search(
      r"under\s+`output/`|save\s+the\s+files[^.]{0,160}`output/`|reviewed[^.]{0,160}`output/`",
      text,
      re.I,
  ))
  type_hints = set()
  if re.search(r"\bword\s+(?:memo|letter)\b", text, re.I):
    type_hints.add("docx")
  for extension in ("xlsx", "pdf", "dxf", "md", "csv", "txt"):
    if re.search(r"\." + extension + r"\b", text, re.I):
      type_hints.add(extension)

  if archive_path and exact_archive:
    mode = "zip_exact"
    status = "exact_archive_contract"
  elif single_file:
    mode = "single_file"
    status = "single_file_contract"
  elif output_directory:
    mode = "output_directory"
    status = "output_directory_contract"
  elif archive_path:
    mode = "zip_archive"
    status = "archive_contract_without_member_schema"
  elif output_directory or type_hints:
    mode = "workspace_output"
    status = "weak_output_contract"
  else:
    mode = "unknown"
    status = "no_extractable_contract"

  return {
      "status": status,
      "output_mode": mode,
      "archive_path": archive_path,
      "archive_paths_seen": archive_paths,
      "exact_archive": exact_archive,
      "archive_members": members,
      "workbook_specs": workbook_specs,
      "markdown_requirements": markdown_requirements,
      "single_file_path": single_file,
      "output_directory": output_directory,
      "file_type_hints": sorted(type_hints),
      "entity_counts": entity_counts,
      "final_message_reviewed": bool(re.search(r"\bfinal message\b", text, re.I)),
      "instruction_chars": len(text),
  }


def add_check(checks, domain, severity, code, status, details):
  checks.append({
      "domain": domain,
      "severity": severity,
      "code": code,
      "status": status,
      "details": details,
  })


def header_values(row):
  values = [str(value).strip() if value is not None else "" for value in row]
  while values and values[-1] == "":
    values.pop()
  return values


def cell_key(value):
  if value is None:
    return ""
  if isinstance(value, bool):
    return str(value).lower()
  if isinstance(value, (int, float)) and math.isfinite(value):
    number = float(value)
    if number.is_integer():
      return str(int(number))
    return str(number)
  return compact_space(value).lower()


def analyze_xlsx_bytes(data, filename, workbook_spec=None):
  checks = []
  metrics = {
      "sheets": [],
      "sheet_count": 0,
      "data_rows_total": 0,
      "numeric_cells": 0,
      "zero_numeric_cells": 0,
      "nonempty_data_cells": 0,
      "template_like_cells": 0,
      "placeholder_text_cells": 0,
  }
  if load_workbook is None:
    add_check(checks, "surface", "info", "xlsx_parser_unavailable", "unknown",
              "openpyxl is not installed")
    return checks, metrics
  try:
    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
  except Exception as exc:
    add_check(checks, "surface", "hard", "xlsx_open_failed", "fail",
              f"{filename} does not open as a workbook: {type(exc).__name__}")
    return checks, metrics

  metrics["sheet_count"] = len(workbook.sheetnames)
  spec = workbook_spec or {}
  expected_count = spec.get("sheet_count")
  if expected_count is not None:
    status = "pass" if len(workbook.sheetnames) == expected_count else "fail"
    add_check(checks, "surface", "hard", "xlsx_sheet_count", status,
              f"{filename} has {len(workbook.sheetnames)} sheets; expected {expected_count}")

  specs_by_name = {sheet.get("name"): sheet for sheet in spec.get("sheets") or []}
  for sheet_name in specs_by_name:
    if sheet_name not in workbook.sheetnames:
      add_check(checks, "surface", "hard", "xlsx_sheet_missing", "fail",
                f"{filename} missing sheet {sheet_name}")

  template_like_cells = 0
  placeholder_text_cells = 0
  for worksheet in workbook.worksheets:
    rows_iter = worksheet.iter_rows(values_only=True)
    try:
      header = header_values(next(rows_iter))
    except StopIteration:
      header = []
    data_rows = 0
    sheet_metrics = {
        "name": worksheet.title,
        "header": header,
        "data_rows": 0,
        "numeric_cells": 0,
        "zero_numeric_cells": 0,
    }
    expected = specs_by_name.get(worksheet.title)
    header_index = {
        str(column).strip().lower(): index for index, column in enumerate(header)
    }
    if expected and expected.get("columns"):
      expected_columns = expected["columns"]
      missing = [column for column in expected_columns if column not in header]
      extra = [column for column in header if column not in expected_columns]
      if missing:
        add_check(checks, "surface", "hard", "xlsx_columns_missing", "fail",
                  f"{filename}/{worksheet.title} missing columns {missing}")
      elif header[:len(expected_columns)] == expected_columns and not extra:
        add_check(checks, "surface", "hard", "xlsx_columns_exact", "pass",
                  f"{filename}/{worksheet.title} columns match contract")
      else:
        details = []
        if extra:
          details.append(f"extra columns {extra}")
        if header[:len(expected_columns)] != expected_columns:
          details.append("column order differs")
        add_check(checks, "surface", "soft", "xlsx_columns_shape", "fail",
                  f"{filename}/{worksheet.title} " + "; ".join(details))

    expected_distinct = (expected or {}).get("expected_distinct_values") or {}
    distinct_indexes = {}
    distinct_values = {}
    for column in expected_distinct:
      index = header_index.get(str(column).lower())
      if index is not None:
        distinct_indexes[column] = index
        distinct_values[column] = set()
    row_key_columns = (expected or {}).get("row_key_columns") or []
    row_key_indexes = [
        (column, header_index.get(str(column).lower()))
        for column in row_key_columns
    ]
    row_key_indexes = [
        (column, index) for column, index in row_key_indexes if index is not None
    ]
    row_keys_seen = set()
    duplicate_row_keys = []
    duplicate_row_key_count = 0
    blank_row_key_rows = 0

    for row in rows_iter:
      if row is None:
        continue
      values = list(row)
      if not any(value not in (None, "") for value in values):
        continue
      data_rows += 1
      metrics["nonempty_data_cells"] += sum(
          1 for value in values if value not in (None, "")
      )
      for column, index in distinct_indexes.items():
        value = values[index] if index < len(values) else None
        key = cell_key(value)
        if key:
          distinct_values[column].add(key)
      if row_key_indexes:
        key_values = []
        blank_key = False
        for _column, index in row_key_indexes:
          value = values[index] if index < len(values) else None
          key = cell_key(value)
          key_values.append(key)
          if not key:
            blank_key = True
        if blank_key:
          blank_row_key_rows += 1
        else:
          row_key = tuple(key_values)
          if row_key in row_keys_seen:
            duplicate_row_key_count += 1
            if len(duplicate_row_keys) < 5:
              duplicate_row_keys.append("|".join(key_values))
          else:
            row_keys_seen.add(row_key)
      for value in values:
        if isinstance(value, bool):
          continue
        if isinstance(value, (int, float)) and math.isfinite(value):
          metrics["numeric_cells"] += 1
          sheet_metrics["numeric_cells"] += 1
          if float(value) == 0.0:
            metrics["zero_numeric_cells"] += 1
            sheet_metrics["zero_numeric_cells"] += 1
        elif isinstance(value, str):
          compact = value.strip().lower()
          if compact in TEMPLATE_VALUES:
            template_like_cells += 1
          if explicit_placeholder_wording(value):
            placeholder_text_cells += 1
    sheet_metrics["data_rows"] = data_rows
    if distinct_values:
      sheet_metrics["distinct_values"] = {
          column: {
              "count": len(values),
              "sample": sorted(values)[:12],
          }
          for column, values in distinct_values.items()
      }
    if row_key_columns:
      sheet_metrics["row_key"] = {
          "columns": row_key_columns,
          "duplicate_rows": duplicate_row_key_count,
          "duplicate_examples": duplicate_row_keys,
          "blank_key_rows": blank_row_key_rows,
      }
    metrics["data_rows_total"] += data_rows

    for column, expected_number in expected_distinct.items():
      if column not in distinct_values:
        continue
      actual = len(distinct_values[column])
      status = "pass" if actual == expected_number else "fail"
      add_check(
          checks, "content", "hard", "xlsx_distinct_value_count", status,
          f"{filename}/{worksheet.title} has {actual} distinct `{column}` value(s); "
          f"the instruction states {expected_number}",
      )

    if row_key_columns and row_key_indexes:
      if duplicate_row_key_count or blank_row_key_rows:
        detail_bits = []
        if duplicate_row_key_count:
          detail_bits.append(
              f"{duplicate_row_key_count} duplicate row key(s) "
              f"{duplicate_row_keys}"
          )
        if blank_row_key_rows:
          detail_bits.append(f"{blank_row_key_rows} row(s) with blank key values")
        add_check(
            checks, "content", "hard", "xlsx_row_key_violation", "fail",
            f"{filename}/{worksheet.title} violates one-row-per-granularity: "
            + "; ".join(detail_bits),
        )
      elif data_rows:
        add_check(
            checks, "content", "soft", "xlsx_row_key_unique", "pass",
            f"{filename}/{worksheet.title} row keys {row_key_columns} are populated and unique",
        )

    metrics["sheets"].append(sheet_metrics)

    if expected and data_rows <= 1:
      add_check(checks, "content", "soft", "xlsx_sheet_thin_rows", "fail",
                f"{filename}/{worksheet.title} has only {data_rows} data row(s)")

  metrics["template_like_cells"] = template_like_cells
  metrics["placeholder_text_cells"] = placeholder_text_cells
  numeric = metrics["numeric_cells"]
  if numeric >= 8 and metrics["zero_numeric_cells"] / numeric >= 0.75:
    add_check(checks, "content", "hard", "zero_dominant_numeric_content", "fail",
              f"{filename}: {metrics['zero_numeric_cells']}/{numeric} numeric cells are zero")
  if template_like_cells >= 4:
    add_check(checks, "content", "soft", "template_like_cell_values", "fail",
              f"{filename}: {template_like_cells} template-like cell values")
  if placeholder_text_cells:
    add_check(checks, "content", "hard", "placeholder_text_in_workbook", "fail",
              f"{filename}: {placeholder_text_cells} explicit placeholder text cell(s)")
  return checks, metrics


def analyze_pdf_bytes(data, filename):
  checks = []
  metrics = {"text_chars": 0, "extract_ok": False}
  if not data.startswith(b"%PDF"):
    add_check(checks, "surface", "hard", "pdf_magic_invalid", "fail",
              f"{filename} does not start with %PDF")
    return checks, metrics
  add_check(checks, "surface", "hard", "pdf_magic_valid", "pass",
            f"{filename} has a PDF header")
  if pdf_extract_text is None:
    return checks, metrics
  try:
    text = pdf_extract_text(io.BytesIO(data)) or ""
    metrics["text_chars"] = len(text.strip())
    metrics["extract_ok"] = True
  except Exception as exc:
    add_check(checks, "surface", "hard", "pdf_text_extract_failed", "fail",
              f"{filename}: {type(exc).__name__}")
    return checks, metrics
  threshold = 1000 if re.search(r"calc|report|package", filename, re.I) else 300
  if metrics["text_chars"] < threshold:
    severity = "hard" if re.search(r"calc|report|package", filename, re.I) else "soft"
    add_check(checks, "content", severity, "thin_pdf_text", "fail",
              f"{filename} yielded only {metrics['text_chars']} text characters")
  else:
    add_check(checks, "content", "soft", "pdf_text_present", "pass",
              f"{filename} yielded {metrics['text_chars']} text characters")
  return checks, metrics


def analyze_dxf_bytes(data, filename):
  checks = []
  text = data.decode("utf-8", errors="replace")
  metrics = {"entity_count": 0, "entity_counts": {}}
  if "SECTION" not in text or "EOF" not in text:
    add_check(checks, "surface", "hard", "dxf_structure_invalid", "fail",
              f"{filename} lacks recognizable DXF SECTION/EOF structure")
    return checks, metrics
  add_check(checks, "surface", "hard", "dxf_structure_valid", "pass",
            f"{filename} has recognizable DXF structure")
  section = re.search(r"\bENTITIES\b(.*?)\bENDSEC\b", text, re.S)
  if not section:
    add_check(checks, "surface", "hard", "dxf_entities_section_missing", "fail",
              f"{filename} has no ENTITIES section")
    return checks, metrics
  lines = [line.strip() for line in section.group(1).splitlines()]
  counts = {entity: lines.count(entity) for entity in sorted(DXF_ENTITY_TYPES)}
  counts = {entity: count for entity, count in counts.items() if count}
  metrics["entity_counts"] = counts
  metrics["entity_count"] = sum(counts.values())
  if not counts:
    add_check(checks, "content", "hard", "empty_dxf_entities", "fail",
              f"{filename} contains no drawable entities")
  elif metrics["entity_count"] < 10:
    add_check(checks, "content", "soft", "thin_dxf_entities", "fail",
              f"{filename} contains only {metrics['entity_count']} drawable entities")
  else:
    add_check(checks, "content", "soft", "dxf_entities_present", "pass",
              f"{filename} contains {metrics['entity_count']} drawable entities")
  return checks, metrics


def analyze_markdown_bytes(data, filename, requirement=None):
  checks = []
  text = data.decode("utf-8", errors="replace")
  metrics = {"chars": len(text), "table_count": 0}
  separator_rows = re.findall(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$", text, re.M)
  metrics["table_count"] = len(separator_rows)
  required = (requirement or {}).get("required_tables")
  if required is not None:
    status = "pass" if metrics["table_count"] >= required else "fail"
    severity = "hard" if status == "fail" else "soft"
    add_check(checks, "content", severity, "markdown_required_tables", status,
              f"{filename} has {metrics['table_count']} markdown table(s); expected at least {required}")
  if explicit_placeholder_wording(text):
    add_check(checks, "content", "hard", "placeholder_text_in_markdown", "fail",
              f"{filename} contains explicit placeholder wording")
  return checks, metrics


def analyze_zip(path, contract):
  checks = []
  metrics = {"members": {}, "member_count": 0, "archive_bytes": path.stat().st_size}
  try:
    archive = zipfile.ZipFile(path)
    names = archive.namelist()
    add_check(checks, "surface", "hard", "zip_open", "pass",
              f"{path.name} opens as a zip archive")
  except Exception as exc:
    add_check(checks, "surface", "hard", "zip_open", "fail",
              f"{path.name} does not open as zip: {type(exc).__name__}")
    return checks, metrics

  metrics["member_count"] = len(names)
  expected_members = [member["path"] for member in contract.get("archive_members") or []]
  if contract.get("exact_archive") and expected_members:
    missing = [name for name in expected_members if name not in names]
    extra = [name for name in names if name not in expected_members]
    if missing:
      add_check(checks, "surface", "hard", "zip_members_missing", "fail",
                f"missing required members {missing}")
    if extra:
      add_check(checks, "surface", "hard", "zip_members_extra", "fail",
                f"extra members in exact archive {extra}")
    if not missing and not extra:
      add_check(checks, "surface", "hard", "zip_member_set_exact", "pass",
                f"archive contains exactly the {len(expected_members)} contracted members")

  specs_by_file = {spec["file"]: spec for spec in contract.get("workbook_specs") or []}
  markdown_by_file = {req["file"]: req for req in contract.get("markdown_requirements") or []}
  for name in names:
    try:
      data = archive.read(name)
    except Exception as exc:
      add_check(checks, "surface", "hard", "zip_member_read_failed", "fail",
                f"{name}: {type(exc).__name__}")
      continue
    member_metrics = {"bytes": len(data), "sha1": sha1_bytes(data)}
    lower = name.lower()
    if not data:
      add_check(checks, "surface", "hard", "artifact_member_empty", "fail",
                f"{name} is zero bytes")
    else:
      add_check(checks, "surface", "hard", "artifact_member_nonempty", "pass",
                f"{name} is {len(data)} bytes")

    if lower.endswith(".xlsx"):
      if not zipfile.is_zipfile(io.BytesIO(data)):
        add_check(checks, "surface", "hard", "xlsx_container_invalid", "fail",
                  f"{name} is not an OOXML zip container")
      else:
        subchecks, xlsx_metrics = analyze_xlsx_bytes(data, name, specs_by_file.get(name))
        checks.extend(subchecks)
        member_metrics["xlsx"] = xlsx_metrics
    elif lower.endswith(".pdf"):
      subchecks, pdf_metrics = analyze_pdf_bytes(data, name)
      checks.extend(subchecks)
      member_metrics["pdf"] = pdf_metrics
    elif lower.endswith(".dxf"):
      subchecks, dxf_metrics = analyze_dxf_bytes(data, name)
      checks.extend(subchecks)
      member_metrics["dxf"] = dxf_metrics
    elif lower.endswith(".md"):
      subchecks, md_metrics = analyze_markdown_bytes(data, name, markdown_by_file.get(name))
      checks.extend(subchecks)
      member_metrics["markdown"] = md_metrics
    metrics["members"][name] = member_metrics
  return checks, metrics


def analyze_docx_bytes(data, filename):
  checks = []
  metrics = {"text_chars": 0}
  if not zipfile.is_zipfile(io.BytesIO(data)):
    add_check(checks, "surface", "hard", "docx_container_invalid", "fail",
              f"{filename} is not an OOXML zip container")
    return checks, metrics
  try:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
      document = archive.read("word/document.xml").decode("utf-8", errors="replace")
    text = re.sub(r"<[^>]+>", " ", document)
    metrics["text_chars"] = len(compact_space(text))
    add_check(checks, "surface", "hard", "docx_container_valid", "pass",
              f"{filename} is a readable Word document")
  except Exception as exc:
    add_check(checks, "surface", "hard", "docx_container_invalid", "fail",
              f"{filename}: {type(exc).__name__}")
    return checks, metrics
  if metrics["text_chars"] < 500:
    add_check(checks, "content", "soft", "thin_docx_text", "fail",
              f"{filename} contains only {metrics['text_chars']} text characters")
  else:
    add_check(checks, "content", "soft", "docx_text_present", "pass",
              f"{filename} contains {metrics['text_chars']} text characters")
  return checks, metrics


def analyze_file_set(entries, files_root, contract):
  checks = []
  metrics = {"files": []}
  existing = [entry for entry in entries if entry.get("exists")]
  missing = [entry for entry in entries if not entry.get("exists")]
  if missing:
    add_check(checks, "provenance", "soft", "file_set_incomplete", "unknown",
              f"{len(missing)}/{len(entries)} captured file(s) are not available locally")
  add_check(checks, "surface", "info", "file_set_inventory", "pass",
            f"{len(existing)} captured file(s) available for analysis")

  docx_entries = [
      entry for entry in existing
      if entry.get("capture_path", "").lower().endswith(".docx")
  ]
  if "docx" in set(contract.get("file_type_hints") or []) and not docx_entries:
    add_check(checks, "surface", "hard", "word_deliverable_missing", "fail",
              "instruction calls for a Word deliverable but no captured .docx is available")
  for entry in existing:
    local_path = files_root / entry["relative_path"]
    item = {
        "capture_path": entry["capture_path"],
        "bytes": local_path.stat().st_size,
    }
    if entry in docx_entries:
      subchecks, docx_metrics = analyze_docx_bytes(
          local_path.read_bytes(), Path(entry["capture_path"]).name
      )
      checks.extend(subchecks)
      item["docx"] = docx_metrics
    metrics["files"].append(item)
  return checks, metrics


def choose_target(capture_paths, files_root):
  entries = []
  for capture_path in capture_paths:
    rel = capture_path.lstrip("/")
    candidate = files_root / rel
    entries.append({
        "capture_path": capture_path,
        "relative_path": rel,
        "local_path": candidate,
        "exists": candidate.is_file(),
        "bytes": candidate.stat().st_size if candidate.is_file() else None,
    })
  existing = [entry for entry in entries if entry["exists"]]
  zip_entries = [entry for entry in entries if entry["capture_path"].lower().endswith(".zip")]
  if zip_entries:
    return "zip", zip_entries[0], entries
  if len(entries) == 1:
    return "single_file", entries[0], entries
  return "file_set", existing[0] if existing else (entries[0] if entries else None), entries


def summarize_checks(checks, domain):
  subset = [check for check in checks if check.get("domain") == domain]
  if any(check["status"] == "fail" and check["severity"] == "hard" for check in subset):
    return "high_risk" if domain == "content" else "defects"
  if any(check["status"] == "fail" for check in subset):
    return "medium_risk" if domain == "content" else "warnings"
  if subset:
    return "low_risk" if domain == "content" else "valid"
  return "unmeasured"


def choose_files_root(run_dir, task, capture_paths, trial_dir=None):
  """Choose the harvested file root with the most capture-path coverage."""
  export_root = run_dir / "artifacts" / task / "files"
  candidates = [export_root]
  if trial_dir is not None:
    candidates.append(Path(trial_dir) / "deliverables" / "files")

  def coverage(root):
    return sum(
        1 for capture_path in capture_paths
        if (root / capture_path.lstrip("/")).is_file()
    )

  return max(candidates, key=lambda root: (coverage(root), root == export_root))


def analyze_artifact(run_dir, task, contract, capture, trial_dir=None):
  capture_files = capture.get("files") or {}
  capture_paths = list(capture_files)
  files_root = choose_files_root(run_dir, task, capture_paths, trial_dir)
  target_kind, target, entries = choose_target(capture_paths, files_root)
  result = {
      "status": "no_capture",
      "target_kind": target_kind,
      "capture_paths": capture_paths,
      "capture_bytes": sum((capture_files.get(path) or {}).get("bytes") or 0 for path in capture_files),
      "files_root": portable_path(files_root),
      "entries": [],
      "checks": [],
      "metrics": {},
      "content_available": False,
      "hash_verified": None,
      "surface_status": "unmeasured",
      "content_status": "unmeasured",
  }
  manifest = read_json(run_dir / "artifacts" / "manifest.json") or {}
  manifest_files = (((manifest.get("tasks") or {}).get(task) or {}).get("files") or {})

  portable_entries = []
  for entry in entries:
    item = dict(entry)
    local_path = Path(entry["local_path"])
    expected_git_hash = manifest_files.get(entry["capture_path"].lstrip("/")) or manifest_files.get(entry["capture_path"])
    item["expected_git_blob_sha1"] = expected_git_hash
    if entry["exists"]:
      data = local_path.read_bytes()
      item["sha1"] = sha1_bytes(data)
      item["git_blob_sha1"] = git_blob_sha1_bytes(data)
      item["hash_matches_manifest"] = (
          item["git_blob_sha1"] == expected_git_hash
          if expected_git_hash is not None else None
      )
    else:
      item["hash_matches_manifest"] = None
    item["local_path"] = portable_path(local_path)
    portable_entries.append(item)
  entries = portable_entries
  result["entries"] = entries

  if not capture_paths:
    result["checks"].append({
        "domain": "provenance", "severity": "info", "code": "capture_missing",
        "status": "unknown", "details": "no deliverables/capture.json file list",
    })
    return result

  existing = [entry for entry in entries if entry.get("exists")]
  result["content_available"] = bool(existing)
  if not existing:
    result["status"] = "content_unavailable"
    result["checks"].append({
        "domain": "provenance", "severity": "info", "code": "artifact_content_unavailable",
        "status": "unknown",
        "details": "capture metadata exists, but artifact content was not harvested locally",
    })
    return result

  if any(entry.get("hash_matches_manifest") is False for entry in existing):
    result["checks"].append({
        "domain": "provenance", "severity": "hard", "code": "artifact_hash_mismatch",
        "status": "fail", "details": "at least one artifact hash differs from manifest",
    })
  elif any(entry.get("hash_matches_manifest") for entry in existing):
    result["hash_verified"] = True
    result["checks"].append({
        "domain": "provenance", "severity": "info", "code": "artifact_hash_verified",
        "status": "pass", "details": "artifact content hash matches the kit manifest git blob hash",
    })

  primary = target if target and target.get("exists") else existing[0]
  primary_path = files_root / primary["relative_path"]

  checks = result["checks"]
  metrics = {}
  suffix = primary_path.suffix.lower()
  if target_kind == "file_set":
    artifact_checks, metrics = analyze_file_set(entries, files_root, contract)
    result["status"] = "analyzed_file_set"
  elif suffix == ".zip":
    artifact_checks, metrics = analyze_zip(primary_path, contract)
    result["status"] = "analyzed_zip"
  elif suffix == ".docx":
    artifact_checks, metrics = analyze_docx_bytes(primary_path.read_bytes(), primary_path.name)
    result["status"] = "analyzed_file"
  else:
    artifact_checks = []
    metrics = {"bytes": primary_path.stat().st_size}
    result["status"] = "inventoried_file"
  checks.extend(artifact_checks)
  result["metrics"] = metrics
  result["surface_status"] = summarize_checks(checks, "surface")
  result["content_status"] = summarize_checks(checks, "content")
  return result


def outcome_summary(trial_dir):
  metrics = read_json(trial_dir / "verifier" / "metrics.json") or {}
  grade = read_json(trial_dir / "verifier" / "grade.json") or {}
  reward_json = read_json(trial_dir / "verifier" / "reward.json") or {}
  result = read_json(trial_dir / "result.json") or {}
  verifier_result = result.get("verifier_result") or {}
  rewards = verifier_result.get("rewards") or {}
  reward = verifier_result.get("reward", rewards.get("reward"))
  if reward is None:
    reward = reward_json.get("reward")
  if reward is None:
    try:
      reward = float((trial_dir / "verifier" / "reward.txt").read_text().strip())
    except (OSError, ValueError):
      reward = None
  grades = grade.get("grades") or []
  return {
      "reward": reward,
      "parse_ok": metrics.get("parse_ok"),
      "combined_score": metrics.get("combined_score", grade.get("combined_score")),
      "feasible_all_scenarios": metrics.get("feasible_all_scenarios"),
      "rows_filed": ((metrics.get("register") or {}).get("rows_filed")),
      "recall_hard": ((metrics.get("register") or {}).get("recall_hard")),
      "criteria_passed": metrics.get("criteria_passed", sum(1 for row in grades if row.get("passed"))),
      "criteria_total": metrics.get("criteria_total", len(grades) or None),
      "weighted_points": grade.get("weighted_points"),
      "possible_weighted_points": grade.get("possible_weighted_points"),
      "grading_method": grade.get("grading_method"),
  }


def scan_trial(run_dir, trial_dir):
  task = trial_dir.name.split("__")[0]
  trajectory_path = trial_dir / "agent" / "trajectory.json"
  instruction = load_instruction(trajectory_path)
  contract = extract_contract(instruction or "")
  capture = read_json(trial_dir / "deliverables" / "capture.json") or {}
  result_json = read_json(trial_dir / "result.json") or {}
  agent_config = ((result_json.get("config") or {}).get("agent") or {})
  artifact = analyze_artifact(run_dir, task, contract, capture, trial_dir)
  record = {
      "run": run_dir.name,
      "task": task,
      "trial": trial_dir.name,
      "model": agent_config.get("model_name"),
      "instruction_available": bool(instruction),
      "capture_available": bool(capture),
      "contract": contract,
      "capture": {
          "files": capture.get("files") or {},
          "baseline": capture.get("baseline"),
          "error": capture.get("error"),
      },
      "artifact": artifact,
      "outcome": outcome_summary(trial_dir),
  }
  return record


def scan(root=DEFAULT_RUNS):
  root = Path(root)
  trials = []
  for run_dir in sorted(path for path in root.iterdir() if path.is_dir()):
    jobs_dir = run_dir / "attempt1" / "jobs" / "dev"
    if not jobs_dir.exists():
      continue
    for trial_dir in sorted(path for path in jobs_dir.glob("*__*") if path.is_dir()):
      trials.append(scan_trial(run_dir, trial_dir))
  return trials


def status_counts(records, getter):
  counts = collections.Counter()
  for record in records:
    counts[getter(record) or "unknown"] += 1
  return dict(sorted(counts.items()))


def corpus_summary(records):
  hard_failure_trials = 0
  for record in records:
    checks = ((record.get("artifact") or {}).get("checks") or [])
    if any(check.get("domain") == "content" and check.get("status") == "fail" and check.get("severity") == "hard" for check in checks):
      hard_failure_trials += 1
  return {
      "trials_scanned": len(records),
      "trials_with_instruction": sum(1 for record in records if record.get("instruction_available")),
      "trials_with_capture": sum(1 for record in records if record.get("capture_available")),
      "trials_with_artifact_content": sum(1 for record in records if (record.get("artifact") or {}).get("content_available")),
      "artifact_content_bytes": sum(
          entry.get("bytes") or 0
          for record in records
          for entry in ((record.get("artifact") or {}).get("entries") or [])
          if entry.get("exists")
      ),
      "trials_with_hard_content_failures": hard_failure_trials,
      "contract_statuses": status_counts(records, lambda row: (row.get("contract") or {}).get("status")),
      "artifact_statuses": status_counts(records, lambda row: (row.get("artifact") or {}).get("status")),
      "surface_statuses": status_counts(records, lambda row: (row.get("artifact") or {}).get("surface_status")),
      "content_statuses": status_counts(records, lambda row: (row.get("artifact") or {}).get("content_status")),
  }


def first_failures(checks, domain=None, limit=4):
  rows = []
  seen_codes = set()
  ordered = sorted(
      checks or [],
      key=lambda check: (
          check.get("severity") != "hard",
          check.get("domain") != "content",
          check.get("code") or "",
      ),
  )
  for check in ordered:
    if check.get("status") != "fail":
      continue
    if domain and check.get("domain") != domain:
      continue
    if check.get("code") in seen_codes:
      continue
    seen_codes.add(check.get("code"))
    rows.append(f"{check.get('code')}: {check.get('details')}")
    if len(rows) >= limit:
      break
  return rows


def render_markdown(corpus):
  summary = corpus["summary"]
  lines = [
      "# PLE deliverable/artifact autopsy report",
      "",
      f"Generated: `{corpus['generated_at']}` — offline scan only; no model calls.",
      "",
      "## Scope and caveats",
      "",
      "- Surface validity is not engineering correctness. Exact zip members and schemas can pass while the engineering content is still placeholder or wrong.",
      "- Most legacy artifacts were not durably harvested locally; `content_unavailable` is an observability limitation, not a model defect.",
      "- Deterministic content flags are auditability risk signals. They can prove visible placeholder/stub patterns, but absence of a flag is not proof of correct design.",
      "- Placeholder wording is ignored when the text explicitly prohibits placeholder/dummy content (for example a quoted requirement such as `no blank or placeholder cells`); direct placeholder/TBD/dummy content outside that prohibition remains flagged.",
      "- Row checks are emitted only when the instruction gives both a one-row-per granularity and an explicit countable entity (for example twelve wind scenarios), or when duplicate/blank row keys directly violate the stated granularity.",
      "- The scanner reads harvested instructions, capture metadata, manifest hashes, artifact files, and verifier outcome JSON. It does not inspect live containers or graders.",
      "",
      "## Summary",
      "",
      f"- Trials scanned: **{summary['trials_scanned']}**",
      f"- Trials with captured instructions: **{summary['trials_with_instruction']}**",
      f"- Trials with deliverable capture metadata: **{summary['trials_with_capture']}**",
      f"- Trials with artifact content available locally: **{summary['trials_with_artifact_content']}**",
      f"- Trials with hard deterministic content failures: **{summary['trials_with_hard_content_failures']}**",
      "",
      "### Contract statuses",
      "",
  ]
  for key, value in summary["contract_statuses"].items():
    lines.append(f"- `{key}`: **{value}**")
  lines.extend(["", "### Artifact statuses", ""])
  for key, value in summary["artifact_statuses"].items():
    lines.append(f"- `{key}`: **{value}**")
  lines.extend(["", "### Surface/content statuses among analyzed artifacts", ""])
  for key, value in summary["surface_statuses"].items():
    lines.append(f"- surface `{key}`: **{value}**")
  for key, value in summary["content_statuses"].items():
    lines.append(f"- content `{key}`: **{value}**")

  lines.extend([
      "",
      "## Trial table",
      "",
      "| run | task | contract | artifact | surface | content | reward |",
      "|---|---|---|---|---|---|---:|",
  ])
  for record in corpus["trials"]:
    artifact = record.get("artifact") or {}
    outcome = record.get("outcome") or {}
    reward = outcome.get("reward")
    reward_text = "none" if reward is None else f"{reward:.6g}"
    lines.append(
        f"| {record['run']} | {record['task']} | {(record.get('contract') or {}).get('status')} "
        f"| {artifact.get('status')} | {artifact.get('surface_status') or 'unmeasured'} "
        f"| {artifact.get('content_status') or 'unmeasured'} | {reward_text} |"
    )

  analyzed = [
      record for record in corpus["trials"]
      if (record.get("artifact") or {}).get("content_available")
  ]
  lines.extend(["", "## Analyzed artifact details", ""])
  if not analyzed:
    lines.append("No artifact content is available locally for deep analysis.")
  for record in analyzed:
    artifact = record["artifact"]
    lines.append(f"### `{record['run']}` / `{record['task']}`")
    lines.append("")
    lines.append(
        f"- status `{artifact.get('status')}`, surface `{artifact.get('surface_status')}`, "
        f"content `{artifact.get('content_status')}`, hash verified `{artifact.get('hash_verified')}`"
    )
    outcome = record.get("outcome") or {}
    outcome_bits = []
    if outcome.get("reward") is not None:
      outcome_bits.append(f"reward {outcome.get('reward')}")
    if outcome.get("criteria_total") is not None:
      outcome_bits.append(
          f"rubric criteria {outcome.get('criteria_passed')}/{outcome.get('criteria_total')}"
      )
    if outcome.get("weighted_points") is not None:
      outcome_bits.append(
          f"weighted {outcome.get('weighted_points')}/{outcome.get('possible_weighted_points')}"
      )
    if outcome_bits:
      lines.append("- outcome: " + "; ".join(outcome_bits))
    failures = first_failures(artifact.get("checks"), limit=8)
    if failures:
      lines.append("- failures/warnings:")
      for failure in failures:
        lines.append(f"  - {failure}")
    passes = [check for check in artifact.get("checks") or [] if check.get("status") == "pass"][:5]
    if passes:
      lines.append("- passing surface/provenance checks include: " + "; ".join(check["code"] for check in passes))
    lines.append("")

  lines.extend([
      "## Instrumentation implication",
      "",
      "Artifact-content availability remains the main legacy-corpus limitation, but targeted trial-file recovery substantially improves coverage even when no artifact export tree exists. Future runs should preserve the actual deliverable files, not only final messages, trajectories, byte counts, and manifest hashes. Once content is available, this scanner separates surface contract compliance from deterministic placeholder/stub risk without invoking a model or judging engineering correctness.",
  ])
  return "\n".join(lines) + "\n"


def build_corpus(root=DEFAULT_RUNS):
  trials = scan(root)
  return {
      "schema_version": "ple-deliverable-autopsy-v2",
      "generated_at": utcnow(),
      "source_root": portable_path(root),
      "summary": corpus_summary(trials),
      "trials": trials,
  }


def write_outputs(corpus, out=DEFAULT_OUT, markdown=DEFAULT_MARKDOWN):
  write_json(out, corpus)
  Path(markdown).parent.mkdir(parents=True, exist_ok=True)
  Path(markdown).write_text(render_markdown(corpus))
  return [out, markdown]


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
  parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
  parser.add_argument("--markdown", type=Path, default=DEFAULT_MARKDOWN)
  args = parser.parse_args(argv)
  corpus = build_corpus(args.runs)
  paths = write_outputs(corpus, args.out, args.markdown)
  summary = corpus["summary"]
  print(
      f"scanned {summary['trials_scanned']} trials; "
      f"artifact content available for {summary['trials_with_artifact_content']}; "
      f"hard content failures in {summary['trials_with_hard_content_failures']}"
  )
  for path in paths:
    print(f"wrote {path}")


if __name__ == "__main__":
  main()
