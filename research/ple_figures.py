"""Generate Stage-1 SVG figures for the PLE campaign (stdlib only).

Reads the experiment ledger (ple_probe_report output) and the dev-task
catalog, then writes three publication-grade SVG figures plus a small
Markdown summary into --out-dir.
"""

import argparse
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

FONT = "font-family='Helvetica,Arial,sans-serif'"
DATA_DIR = Path(__file__).resolve().parent / "data"

C_TEXT = "#1a2332"
C_MUTED = "#64748b"
C_ACCENT = "#2563eb"
C_PANEL = "#f8fafc"
C_BORDER = "#cbd5e1"
C_OK = "#059669"
C_WARN = "#d97706"
C_BAD = "#dc2626"

ROLE_LABEL = {
    "hiddenmix8": "H8",
    "canary_6": "CANARY-6",
    "holdout_5": "HOLDOUT-5",
    "dev_pool": "DEV",
}
ROLE_COLOR = {
    "hiddenmix8": "#7c3aed",
    "canary_6": "#7c3aed",
    "holdout_5": "#0e7490",
    "dev_pool": "#475569",
}
CONTRACT_ORDER = [
    "rubric:mcp+workspace",
    "checks:submission.zip",
    "checks:solution.py",
    "rubric:workspace_only",
    "checks:model.ifc",
]

REFERENCE_BASELINES = [
    ("Neon / Hermes", 18.13, 0.525),
    ("Neon / Claude Code", 10.71, 0.519),
    ("Neon / agy", 10.13, 0.507),
    ("Opus 5.5 / OpenHands", 14.87, 0.486),
    ("Carbon / agy", 7.16, 0.468),
    ("Hydrogen / Hermes", 7.74, 0.437),
    ("Hydrogen / Claude Code", 4.79, 0.430),
    ("gpt-oss 120B (ref)", 0.14, 0.046),
]
PRIZE_FLOOR = 0.138
RUN_COLORS = ["#dc2626", "#059669", "#7c3aed", "#d97706", "#0891b2"]


def esc(text):
  return (
      str(text)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
      .replace('"', "&quot;")
  )


def text(x, y, content, size=12, fill=C_TEXT, anchor="start", weight="normal",
         style=""):
  return (
      f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{fill}'"
      f" text-anchor='{anchor}' font-weight='{weight}' {FONT}{style}>"
      f"{esc(content)}</text>"
  )


def rect(x, y, w, h, fill, stroke=C_BORDER, rx=8, extra=""):
  return (
      f"<rect x='{x:.1f}' y='{y:.1f}' width='{w:.1f}' height='{h:.1f}'"
      f" rx='{rx}' fill='{fill}' stroke='{stroke}' stroke-width='1.2' {extra}/>"
  )


def line(x1, y1, x2, y2, stroke=C_MUTED, width=1.4, dash="", marker=""):
  d = f" stroke-dasharray='{dash}'" if dash else ""
  m = f" marker-end='url(#{marker})'" if marker else ""
  return (
      f"<line x1='{x1:.1f}' y1='{y1:.1f}' x2='{x2:.1f}' y2='{y2:.1f}'"
      f" stroke='{stroke}' stroke-width='{width}'{d}{m}/>"
  )


def svg(width, height, body):
  return (
      f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}'"
      f" height='{height}' viewBox='0 0 {width} {height}'>\n"
      "<defs>"
      "<marker id='arrow' markerWidth='8' markerHeight='8' refX='7' refY='4'"
      " orient='auto'><path d='M0,0 L8,4 L0,8 z' fill='#475569'/></marker>"
      "<marker id='arrow-r' markerWidth='8' markerHeight='8' refX='7' refY='4'"
      " orient='auto'><path d='M0,0 L8,4 L0,8 z' fill='#b45309'/></marker>"
      "</defs>\n"
      f"<rect width='{width}' height='{height}' fill='#ffffff'/>\n"
      + "\n".join(body)
      + "\n</svg>\n"
  )


def box(x, y, w, h, title, lines, fill=C_PANEL, title_fill=C_TEXT,
        title_size=13, line_size=10.5):
  out = [rect(x, y, w, h, fill)]
  out.append(text(x + w / 2, y + 20, title, size=title_size,
                  fill=title_fill, anchor="middle", weight="bold"))
  for i, ln in enumerate(lines):
    out.append(text(x + w / 2, y + 38 + i * 14, ln, size=line_size,
                    fill=C_MUTED, anchor="middle"))
  return out


def fig1():
  b = []
  b.append(text(550, 30, "Harness Architecture v2.24 — plan · work · verify",
                size=17, weight="bold", anchor="middle"))
  # input -> planner -> worker -> gates -> output
  b += box(20, 70, 190, 90, "Task Input", [
      "instruction", "project files", "MCP servers"], fill="#eef2ff")
  b += box(255, 70, 220, 90, "Planner (read-only)", [
      "MCP write guard",
      "archetype · deliverables",
      "criteria · objective"], fill="#eef2ff")
  b += box(20, 220, 190, 90, "/tmp/ple_work/", [
      "evidence.json", "calc_report.json", "rendered *.png",
      "outside output/"], fill="#fef3c7", title_fill="#92400e")
  b += box(255, 220, 220, 110, "Worker", [
      "4 disciplined phases",
      "edit_file · bounded read_file",
      "gated view_image",
      "proactive compaction",
      "COMPACT_AT_TOKENS · prune<=2"], fill="#eef2ff")
  b += box(540, 220, 250, 120, "Gate A — Tier-1 Lint ($0)", [
      "missing_files + /output alias",
      "exact ZIP/XLSX contracts + package checks",
      "scratch-tree detection",
      "bounded repairs · structural lockout",
      "semantic/ledger gaps advisory",
      "criterion coverage + cited-file existence"], fill="#ecfdf5", title_fill=C_OK)
  b += box(540, 70, 250, 112, "Gate B — Adversarial Verifier", [
      "read-only + MCP guard",
      "3-5 doc coverage sampling",
      "physics/cost recomputation",
      "C### criterion dispositions",
      "unknown ≠ pass · anti-stall exit"], fill="#ecfdf5", title_fill=C_OK)
  b += box(850, 80, 220, 80, "Clean Deliverables", [
      "exported from output/",
      "evidence-brief final message"], fill="#f0fdf4", title_fill=C_OK)
  # forward flow
  b.append(line(210, 115, 255, 115, marker="arrow"))
  b.append(line(475, 115, 540, 115, marker="arrow"))
  b.append(line(365, 160, 365, 220, marker="arrow"))  # planner -> worker
  b.append(line(475, 265, 540, 265, marker="arrow"))  # worker -> lint
  b.append(line(665, 220, 665, 170, marker="arrow"))  # lint ok -> verifier
  b.append(line(790, 120, 850, 120, marker="arrow"))  # verifier pass -> deliverables
  b.append(text(820, 112, "PASS", size=10, fill=C_OK, anchor="middle",
                weight="bold"))
  # /tmp/ple_work <-> worker (read/write) and -> verifier (read-only audit)
  b.append(line(210, 252, 255, 252, stroke="#b45309", dash="4,3",
                marker="arrow-r"))
  b.append(line(255, 298, 210, 298, stroke="#b45309", dash="4,3",
                marker="arrow-r"))
  b.append(text(232, 243, "r/w", size=8.5, fill="#92400e", anchor="middle"))
  b.append(
      "<path d='M 60 220 L 60 55 L 545 55 L 545 66' fill='none'"
      " stroke='#64748b' stroke-width='1.3' stroke-dasharray='4,3'"
      " marker-end='url(#arrow)'/>"
  )
  b.append(text(300, 48, "evidence audit (read-only)", size=9.5,
                fill=C_MUTED, anchor="middle"))
  # feedback: lint gap -> worker (down arrow back)
  b.append(line(620, 300, 475, 310, stroke="#b45309", dash="5,4",
                marker="arrow-r"))
  b.append(text(545, 322, "lint gap → repair", size=10, fill="#b45309",
                anchor="middle"))
  # verifier gap -> bounded repair back to the worker (bottom channel)
  b.append(
      "<path d='M 540 150 L 500 150 L 500 355 L 365 355 L 365 333'"
      " fill='none' stroke='#b45309' stroke-width='1.4'"
      " stroke-dasharray='5,4' marker-end='url(#arrow-r)'/>"
  )
  b.append(text(432, 372, "verifier gap → bounded repair"
                " (MAX_FIX_ROUNDS=4)", size=10, fill="#b45309",
                anchor="middle"))
  # opt rounds note, clear of the lint->verifier arrow
  b.append(text(960, 195, "PASS + objective → optimize"
                " (MAX_OPT_ROUNDS=2)", size=9.5, fill=C_MUTED,
                anchor="middle"))
  # legend
  b.append(rect(20, 400, 1060, 105, "#ffffff", stroke=C_BORDER))
  b.append(text(40, 425, "Read-only phases (planner, verifier) cannot invoke"
                " mutating MCP tools — the harness refuses names matching the"
                " mutating regex.", size=11, fill=C_TEXT))
  b.append(text(40, 445, "Compaction: measured prompt_tokens >= "
                "COMPACT_AT_TOKENS triggers image pruning (keep 1) then"
                " shorten() once >=8 tool results; repair prompts compact at"
                " 60% threshold.", size=11, fill=C_TEXT))
  b.append(text(40, 465, "Coverage contract: stable C### IDs; Gate A audits concrete,"
                " non-placeholder coverage and Gate B must dispose every criterion —"
                " missing/fail/unknown invalidates PASS.", size=11, fill=C_TEXT))
  b.append(text(40, 485, "Verdict/trace control: malformed verdicts get one same-context"
                " retry; structured ple_trace events capture roles plus hash-deduped"
                " evidence-ledger SHA256/excerpts.", size=11, fill=C_TEXT))
  return svg(1100, 535, b)


def load_ledger(path):
  try:
    return json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return []


def load_canary_ids(path):
  try:
    data = json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return set()
  return {
      item.get("id") for item in data.get("tasks") or [] if item.get("id")
  }


def load_variance(path):
  """Loads optional per-task local-judge min/mean/max statistics."""
  try:
    data = json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return {}
  return {
      item["id"]: item
      for item in data.get("tasks") or []
      if item.get("id")
      and isinstance(item.get("sample_mean"), (int, float))
      and isinstance(item.get("sample_min"), (int, float))
      and isinstance(item.get("sample_max"), (int, float))
  }


def effective_role(task, canary_ids):
  if task.get("id") in canary_ids:
    return "hiddenmix8"
  return task.get("canary_role") or "dev_pool"


def official_stage2_task_cost(task, _run):
  """Returns the task token envelope projected at Gemini 4 Neon's fixed price."""
  projections = task.get("stage2_cost_projection_usd") or {}
  cost = projections.get("google-cloud/gemini-4-neon")
  if isinstance(cost, (int, float)):
    return cost
  return (task.get("estimated_cost_usd") or {}).get(
      "total_if_no_cache_discount"
  )


RUN_LABELS = {
    "gptoss-v2-t0": ("gptoss-v2-t0 probe", "start", 10, 12),
    "glm-v2.2-t1": ("GLM fire probe", "start", 10, 12),
    "nebius-deepseek-v2.19-wind-validation": (
        "DeepSeek wind validation", "end", -10, -7,
    ),
    "nebius-deepseek-v222-dev28-retry": (
        "DeepSeek 28-task artifact run", "end", -10, 4,
    ),
}


def run_points(ledger):
  """Derives cost per measured outcome and mean measured score per run."""
  points = []
  for i, run in enumerate(ledger):
    tasks = run.get("tasks") or []
    measured = [
        t for t in tasks
        if isinstance(t.get("score"), (int, float))
        and t.get("status") == "ok"
    ]
    if not measured:
      continue
    mean_score = sum(t["score"] for t in measured) / len(measured)
    costs = [official_stage2_task_cost(t, run) for t in tasks]
    total_cost = sum(c for c in costs if isinstance(c, (int, float)))
    mean_cost = total_cost / len(measured)
    name = Path(run.get("run_dir") or f"run{i}").name
    points.append((name, mean_cost, mean_score, len(measured)))
  return points


def fig2(ledger):
  W, H = 1000, 580
  L, R, T, B = 80, 30, 50, 70
  pw, ph = W - L - R, H - T - B
  xmin, xmax = math.log10(0.05), math.log10(30.0)
  ymin, ymax = 0.0, 0.60

  def X(cost):
    c = max(0.05, min(30.0, cost))
    return L + (math.log10(c) - xmin) / (xmax - xmin) * pw

  def Y(score):
    s = max(0.0, min(0.60, score))
    return T + (1 - (s - ymin) / (ymax - ymin)) * ph

  b = [text(500, 28, "Score vs Cost — PLE reference baselines + measured runs",
            size=16, weight="bold", anchor="middle")]
  # axes
  b.append(line(L, T + ph, L + pw, T + ph, stroke=C_TEXT))
  b.append(line(L, T, L, T + ph, stroke=C_TEXT))
  for tick in (0.05, 0.10, 0.50, 1.0, 5.0, 10.0, 30.0):
    x = X(tick)
    b.append(line(x, T + ph, x, T + ph + 5, stroke=C_TEXT))
    b.append(text(x, T + ph + 18, f"${tick:.2f}", size=10, fill=C_MUTED,
                  anchor="middle"))
  for tick in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
    y = Y(tick)
    b.append(line(L - 5, y, L, y, stroke=C_TEXT))
    b.append(text(L - 10, y + 4, f"{tick:.2f}", size=10, fill=C_MUTED,
                  anchor="end"))
  b.append(text(L + pw / 2, H - 22, "Projected Gemini 4 Neon cost per measured task outcome"
                " (same token envelope; log scale, includes failed/cancelled attempts)", size=11, anchor="middle"))
  b.append(text(22, T + ph / 2, "Mean task score", size=11, anchor="middle",
                style=" transform='rotate(-90 22 " + str(T + ph / 2) + ")'"))
  # prize floor
  yf = Y(PRIZE_FLOOR)
  b.append(line(L, yf, L + pw, yf, stroke=C_BAD, dash="6,4"))
  b.append(text(L + 8, yf - 6, "Stage 2 Prize Floor (0.138)", size=10.5,
                fill=C_BAD, anchor="start", weight="bold"))
  # pareto frontier over reference points
  refs = sorted(REFERENCE_BASELINES, key=lambda p: p[1])
  frontier = []
  best = -1
  for name, cost, score in refs:
    if score > best:
      frontier.append((cost, score))
      best = score
  pts = []
  prev_y = Y(0)
  for cost, score in frontier:
    x, y = X(cost), Y(score)
    pts.append(f"{x:.1f},{prev_y:.1f} {x:.1f},{y:.1f}")
    prev_y = y
  b.append(
      f"<polyline points='{' '.join(pts)}' fill='none' stroke='#94a3b8'"
      " stroke-width='1.6' stroke-dasharray='2,3'/>"
  )
  # reference markers (hollow slate); right-edge labels anchor `end` and
  # tightly clustered labels are nudged apart so none overlap
  labels = []
  for name, cost, score in REFERENCE_BASELINES:
    x, y = X(cost), Y(score)
    b.append(
        f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5.5' fill='#ffffff'"
        f" stroke='#64748b' stroke-width='1.8'/>"
    )
    right_edge = x > L + pw * 0.72
    labels.append({
        "name": name,
        "y": y - 7,
        "x": x - 8 if right_edge else x + 8,
        "anchor": "end" if right_edge else "start",
    })
  # de-collision: rightmost labels first, push down while overlapping a
  # previously placed label's horizontal extent
  est_w = lambda s: len(s) * 5.0
  for lb in labels:
    w = est_w(lb["name"])
    lb["x0"], lb["x1"] = (
        (lb["x"] - w, lb["x"]) if lb["anchor"] == "end"
        else (lb["x"], lb["x"] + w)
    )
  placed = []
  for lb in sorted(labels, key=lambda d: -d["x1"]):
    while any(
        abs(lb["y"] - p["y"]) < 11 and lb["x0"] < p["x1"] and p["x0"] < lb["x1"]
        for p in placed
    ):
      lb["y"] += 11
    placed.append(lb)
  for lb in labels:
    b.append(text(lb["x"], lb["y"], lb["name"], size=9.5, fill=C_MUTED,
                  anchor=lb["anchor"]))
  # measured runs (filled, colored); label only the decision-relevant
  # milestones so cheap probe points do not collapse into unreadable overlap.
  runs = run_points(ledger)
  for i, (name, cost, score, n) in enumerate(runs):
    x, y = X(cost), Y(score)
    color = RUN_COLORS[i % len(RUN_COLORS)]
    b.append(
        f"<rect x='{x - 6:.1f}' y='{y - 6:.1f}' width='12' height='12'"
        f" fill='{color}' stroke='#ffffff' stroke-width='1.5'/>"
    )
    label_spec = RUN_LABELS.get(name)
    if label_spec:
      label, anchor, dx, dy = label_spec
      b.append(text(x + dx, y + dy, f"{label} (n={n})", size=10,
                    fill=color, anchor=anchor, weight="bold"))
  # legend
  lx, ly = L + 20, T + 18
  b.append(rect(lx - 10, ly - 14, 470, 46, "#ffffff", stroke=C_BORDER, rx=6))
  b.append(
      f"<circle cx='{lx + 5}' cy='{ly}' r='5' fill='#ffffff'"
      f" stroke='#64748b' stroke-width='1.8'/>"
  )
  b.append(text(lx + 16, ly + 4, "public hidden-test reference baseline"
               " (docs/PLE-STRATEGY.local.md)", size=10, fill=C_MUTED))
  b.append(
      f"<rect x='{lx - 1}' y='{ly + 12}' width='12' height='12'"
      f" fill='{RUN_COLORS[0]}'/>"
  )
  b.append(text(lx + 16, ly + 22, "local measured run; x is the Neon envelope"
               " projection, not open-model invoice cost", size=10, fill=C_MUTED))
  return svg(W, H, b)


def latest_scores(ledger):
  """Latest measured score/status per task_id across ledger runs."""
  out = {}
  for run in ledger:
    for t in run.get("tasks") or []:
      tid = t.get("task_id") or t.get("id")
      if tid is None:
        continue
      if t.get("status") == "ok" or tid not in out:
        out[tid] = {
            "score": t.get("score"),
            "status": t.get("status"),
            "run": Path(run.get("run_dir") or "").name,
        }
  return out


def fig3(catalog, ledger, canary_ids=None, variance=None):
  canary_ids = set(canary_ids or ())
  variance = variance or {}
  W, H = 1100, 740
  tasks = catalog.get("tasks") or []
  scores = latest_scores(ledger)
  by_contract = {}
  for t in tasks:
    by_contract.setdefault(t.get("deliverable_contract"), []).append(t)
  b = [text(550, 28, "PLE dev set — 29 tasks, coverage and local judge"
            " variance", size=16, weight="bold", anchor="middle")]
  y = 52
  measured = canary_measured = 0
  holdout_total = holdout_unmeasured = 0
  score_max = 1.0
  for contract in CONTRACT_ORDER:
    group = by_contract.get(contract) or []
    b.append(text(30, y + 12, f"{contract} [{len(group)}]", size=12,
                  weight="bold", fill=C_ACCENT))
    y += 20
    for t in group:
      row_h = 16
      tid = t.get("id")
      rec = scores.get(tid)
      measured_flag = rec and isinstance(rec.get("score"), (int, float)) \
          and rec.get("status") == "ok"
      role = effective_role(t, canary_ids)
      if measured_flag:
        measured += 1
        if role == "hiddenmix8":
          canary_measured += 1
      if t.get("canary_role") == "holdout_5":
        holdout_total += 1
        if not measured_flag:
          holdout_unmeasured += 1
      b.append(text(60, y + 12, tid, size=10.5, fill=C_TEXT))
      rc = ROLE_COLOR.get(role, "#475569")
      b.append(rect(380, y, 74, row_h - 2, "#ffffff", stroke=rc, rx=8))
      b.append(text(417, y + 11, ROLE_LABEL.get(role, "DEV"), size=8.5,
                    fill=rc, anchor="middle", weight="bold"))
      b.append(text(465, y + 11, (t.get("domain") or "").replace(" engineering", ""),
                    size=9.5, fill=C_MUTED))
      bar_x, bar_w = 640, 300
      b.append(rect(bar_x, y + 1, bar_w, row_h - 4, "#f1f5f9",
                    stroke="#e2e8f0", rx=3))
      if measured_flag:
        var = variance.get(tid)
        s = var["sample_mean"] if var else rec["score"]
        frac = max(0.0, min(1.0, s / score_max))
        color = C_OK if s >= PRIZE_FLOOR else (C_WARN if s > 0 else C_BAD)
        if frac > 0:
          b.append(rect(bar_x, y + 1, max(2, bar_w * frac), row_h - 4, color,
                        stroke="none", rx=3))
        if var:
          x0 = bar_x + bar_w * max(0.0, min(1.0, var["sample_min"]))
          x1 = bar_x + bar_w * max(0.0, min(1.0, var["sample_max"]))
          ymid = y + 12
          b.append(line(x0, ymid, x1, ymid, stroke="#0f172a", width=1.1))
          b.append(line(x0, ymid - 3, x0, ymid + 2, stroke="#0f172a", width=1.1))
          b.append(line(x1, ymid - 3, x1, ymid + 2, stroke="#0f172a", width=1.1))
          label = (
              f"{s:.3f} [{var['sample_min']:.2f}-{var['sample_max']:.2f}]"
          )
        else:
          label = f"{s:.3f}"
        b.append(text(bar_x + bar_w + 10, y + 11, label, size=10,
                      fill=color))
      else:
        b.append(text(bar_x + bar_w / 2, y + 11, "unmeasured", size=9.5,
                      fill="#94a3b8", anchor="middle"))
      y += row_h
    y += 8
  canary_total = len(canary_ids) or 8
  holdout_measured = holdout_total - holdout_unmeasured
  b.append(text(550, H - 38,
                "Bars are means across three local judge samples where available;"
                " whiskers are min-max. Deterministic checks reproduced exactly.",
                size=10.5, anchor="middle", fill=C_MUTED))
  b.append(text(550, H - 18,
                f"Measured: {measured}/29 | Hiddenmix8 measured:"
                f" {canary_measured}/{canary_total} | Holdout-5 measured:"
                f" {holdout_measured}/5",
                size=12, anchor="middle", weight="bold", fill=C_TEXT))
  return svg(W, H, b)


def compact_status(value, limit=96):
  text_value = " ".join(str(value or "unmeasured").split())
  if len(text_value) > limit:
    return text_value[: limit - 1].rstrip() + "…"
  return text_value


def summary_md(catalog, ledger, out_dir, canary_ids=None):
  canary_ids = set(canary_ids or ())
  tasks = catalog.get("tasks") or []
  scores = latest_scores(ledger)
  lines = [
      "# PLE Stage-1 summary",
      "",
      "| task_id | contract | role | latest score | status |",
      "|---|---|---|---|---|",
  ]
  for t in tasks:
    rec = scores.get(t["id"]) or {}
    score = rec.get("score")
    measured_score = (
        isinstance(score, (int, float)) and rec.get("status") == "ok"
    )
    lines.append(
        f"| {t['id']} | {t['deliverable_contract']} | {effective_role(t, canary_ids)} |"
        f" {f'{score:.4f}' if measured_score else '—'} |"
        f" {compact_status(rec.get('status'))} |"
    )
  all_tasks = [
      task
      for run in ledger
      for task in run.get("tasks") or []
  ]
  total_cost = sum(
      (task.get("estimated_cost_usd") or {}).get("total_if_no_cache_discount") or 0
      for task in all_tasks
  )
  cache_cost = sum(
      (task.get("estimated_cost_usd") or {}).get("total_if_cached_input_at_cache_rate") or 0
      for task in all_tasks
  )
  stage2_cost = sum(
      official_stage2_task_cost(task, run) or 0
      for run in ledger
      for task in run.get("tasks") or []
  )
  measured_count = sum(
      1 for task in all_tasks
      if task.get("status") == "ok" and isinstance(task.get("score"), (int, float))
  )
  lines += [
      "",
      f"- ledger runs: {len(ledger)}",
      f"- catalog tasks: {len(tasks)}",
      f"- measured task outcomes: {measured_count}",
      f"- conservative uncached attempt cost: ${total_cost:.2f}",
      f"- cache-rate attempt cost where known: ${cache_cost:.2f}",
      f"- organizer-fixed Gemini 4 Neon projected attempt cost: ${stage2_cost:.2f}",
      (
          "- figures: fig1-harness-v2-architecture.svg,"
          " fig2-score-vs-cost-pareto.svg, fig3-dev-task-coverage.svg"
          " (PNG renderings share the same basenames)"
      ),
      "- cover: cover.svg plus cover.png generated by research/ple_cover.py",
  ]
  (Path(out_dir) / "summary.md").write_text("\n".join(lines) + "\n")


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument(
      "--ledger", default=str(DATA_DIR / "ple-ledger.json"))
  parser.add_argument(
      "--catalog", default=str(DATA_DIR / "ple-dev-catalog.json"))
  parser.add_argument(
      "--canary", default=str(DATA_DIR / "ple-canary-hiddenmix8.json"))
  parser.add_argument(
      "--variance",
      default=str(
          DATA_DIR
          / "ple-regrade-20261218"
          / "analysis"
          / "judged-variance.json"))
  parser.add_argument(
      "--out-dir", default=str(DATA_DIR / "ple-figures"))
  args = parser.parse_args(argv)
  ledger = load_ledger(args.ledger)
  try:
    catalog = json.loads(Path(args.catalog).read_text())
  except (OSError, ValueError):
    catalog = {"tasks": []}
  out = Path(args.out_dir)
  out.mkdir(parents=True, exist_ok=True)
  canary_ids = load_canary_ids(args.canary)
  variance = load_variance(args.variance)
  figures = {
      "fig1-harness-v2-architecture.svg": fig1(),
      "fig2-score-vs-cost-pareto.svg": fig2(ledger),
      "fig3-dev-task-coverage.svg": fig3(catalog, ledger, canary_ids, variance),
  }
  for name, content in figures.items():
    ET.fromstring(content)  # well-formedness gate
    (out / name).write_text(content)
  summary_md(catalog, ledger, out, canary_ids)
  for name in figures:
    print(f"wrote {out / name} ({(out / name).stat().st_size} bytes)")
  print(f"wrote {out / 'summary.md'}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
