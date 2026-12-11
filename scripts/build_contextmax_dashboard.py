"""Build a static, self-contained Contextmaxxing evidence page.

Reads a frozen main-scale artifact directory (corpus, ground truth, baselines,
whole-package run) and writes one HTML file with no external assets. It is a
renderer, not a second source of truth: every number is read from the run.

  python3 scripts/build_contextmax_dashboard.py \
    --root /tmp/contextmax-main-v2 \
    --run run-high18-framed \
    --out contextmax/dashboard/index.html
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CROSS_FAMILIES = (
    "credit_note_offset",
    "contract_amendment",
    "fx_settlement",
    "installment_partial",
    "cross_entity_on_behalf",
    "prior_close_carryforward",
    "intercompany_netting",
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _esc(value) -> str:
    return html.escape(str(value))


def _amount(value) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def _match_key(match_set) -> frozenset:
    return frozenset((m["doc_id"], m["role"]) for m in match_set or [])


def _fmt_match(match_set) -> str:
    parts = []
    for m in match_set or []:
        parts.append(
            f"<code>{_esc(m['doc_id'])}</code> {_esc(m['role'])} "
            f"{_amount(float(m.get('amount', 0)))}"
        )
    return "<br>".join(parts)


def _doc_rows(pkg: dict, doc_id: str) -> list[dict]:
    for d in pkg["docs"]:
        if d["doc_id"] == doc_id:
            return d["rows"]
    return []


def _pick_example(pkg, gt, baselines, verified):
    a2 = {d["bank_line_id"]: d for d in baselines["A2_retrieval_top10"]}
    w = {d["bank_line_id"]: d for d in verified["dispositions"]}
    gtq = gt["dispositions"]
    for bid in pkg["queue"]:
        truth = gtq.get(bid)
        if not truth or truth.get("family") not in CROSS_FAMILIES:
            continue
        proposal = w.get(bid)
        if not proposal or proposal.get("status") != truth["status"]:
            continue
        if _match_key(proposal.get("match_set")) != _match_key(truth["match_set"]):
            continue
        if bid in a2 and _match_key(a2[bid].get("match_set")) == _match_key(
            truth["match_set"]
        ):
            continue
        return bid
    return None


def _bank_line(pkg: dict, bid: str) -> dict:
    for line in pkg.get("bank_lines", []):
        if line.get("id") == bid:
            rows = _doc_rows(pkg, line["doc_id"])
            text = next(
                (r["text"] for r in rows if r.get("row_ref") == line["row_ref"]),
                "",
            )
            return {"bank_line_id": bid, "text": text, "row": line}
    return {"bank_line_id": bid, "text": "(bank line not found)", "row": {}}


def _render(root: Path, run_dir: Path) -> str:
    pkg = _load(root / "corpus.json")
    gt = _load(root / "ground_truth.json")
    baselines = _load(root / "baselines.json")
    baseline_scores = _load(root / "baseline_scores.json")
    result = _load(run_dir / "result.json")
    verified = _load(run_dir / "verified.json")
    m = pkg["manifest"]

    example_id = _pick_example(pkg, gt, baselines, verified)
    example = ""
    if example_id:
        truth = gt["dispositions"][example_id]
        proposal = next(
            d for d in verified["dispositions"] if d["bank_line_id"] == example_id
        )
        line = _bank_line(pkg, example_id)
        a2 = next(
            (
                d
                for d in baselines["A2_retrieval_top10"]
                if d["bank_line_id"] == example_id
            ),
            None,
        )
        evidence = []
        for ev in proposal.get("evidence", []):
            rows = _doc_rows(pkg, ev["doc_id"])
            cited = next(
                (r for r in rows if r.get("row_ref") == ev.get("row_ref")), None
            )
            evidence.append(
                "<tr>"
                f"<td><code>{_esc(ev['doc_id'])}</code><br>{_esc(ev.get('row_ref', ''))}</td>"
                f"<td class='quote'>{_esc(ev.get('quote', ''))}</td>"
                f"<td>{_esc((cited or {}).get('text', ''))}</td>"
                "</tr>"
            )
        example = f"""
<section>
<h2>One tie retrieval never returned</h2>
<p class="lede">Line <code>{_esc(example_id)}</code> is a
{_esc(truth['family'].replace('_', ' '))}. Retrieval top-10 did not return the
full tie; the whole-package pass tied it to
{len(proposal.get('match_set') or [])} documents, and every quoted span resolved
verbatim through the verifier.</p>
<div class="grid2">
<div class="card">
<h3>Bank line</h3>
<p class="quote">{_esc(line.get('text', ''))}</p>
<p class="muted">amount {_amount(float(truth['amount']))} {_esc(truth['currency'])},
entity {_esc(truth['entity'])}</p>
<h3>Retrieval top-10 proposed</h3>
<p>{_fmt_match((a2 or {}).get('match_set')) or '<span class="muted">nothing</span>'}</p>
</div>
<div class="card">
<h3>Whole package proposed &middot; verifier accepted</h3>
<p>{_fmt_match(proposal.get('match_set'))}</p>
<p class="muted">{_esc(proposal.get('reason', ''))}</p>
</div>
</div>
<h3>Citations checked against the cited rows</h3>
<table class="evidence">
<thead><tr><th>citation</th><th>model's exact quote</th><th>source row</th></tr></thead>
<tbody>{''.join(evidence)}</tbody>
</table>
</section>
"""

    control_id = next(
        (
            v["bank_line_id"]
            for k, v in gt["controls"].items()
            if k.startswith("duplicate_invoice")
        ),
        None,
    )
    control = ""
    if control_id:
        disposition = next(
            (
                d
                for d in verified["dispositions"]
                if d["bank_line_id"] == control_id
            ),
            None,
        )
        if disposition:
            control = f"""
<section>
<h2>A benign control the model did not flag</h2>
<p class="lede">A duplicate invoice control at <code>{_esc(control_id)}</code>.
The verifier independently refuses to let one invoice settle two bank lines, and
the whole-package pass cleared this line instead of reporting a false exception.</p>
<p>{_fmt_match(disposition.get('match_set'))}</p>
<p class="muted">{_esc(disposition.get('reason', ''))}</p>
</section>
"""

    s = result["scores"]["verified"]
    v = result["verification"]
    usage = result.get("usage") or {}
    pass_prompt = (
        ((result.get("calls") or [{}])[0].get("usage") or {}).get("prompt_tokens")
        or usage.get("prompt_tokens", 0)
    )
    repairs = result.get("repairs") or []
    first_pass = run_dir / "first_pass.json"
    first_rejected = 0
    if first_pass.exists():
        first_rejected = _load(first_pass)["verification"]["rejected"]
    repair_sentence = ""
    call_phrase = f"{result['batches']} calls"
    if repairs:
        call_phrase += f" + {len(repairs)} repair"
    if repairs:
        repair_sentence = (
            f"<p class=\"lede\">First pass rejected {first_rejected} line"
            f"{'s' if first_rejected != 1 else ''} for a missing citation; "
            f"{len(repairs)} repair call{'s' if len(repairs) != 1 else ''} "
            "re-sent the whole package for only those IDs with the verifier's "
            "issues, and the verifier accepted the corrected dispositions.</p>"
        )
    rows = []
    verified_keys = [k for k in baseline_scores if k.endswith("_verified")]
    arm_order = {
        "A0_rules_verified": 0,
        "A1_per_document_verified": 1,
        "A2_retrieval_top5_verified": 2,
        "A2_retrieval_top10_verified": 3,
    }
    verified_keys.sort(key=lambda k: arm_order.get(k, 99))
    for label in verified_keys or list(baseline_scores):
        score = baseline_scores[label]
        shown = label[: -len("_verified")] if label.endswith("_verified") else label
        rows.append(
            (shown, score["exact_set_correct"], score["positives"]["cross_doc_caught"],
             score["positives"]["cross_doc"], score["controls"]["correct"],
             score["controls"]["total"], "")
        )
    rows.append(
        ("W whole-package + verifier", s["exact_set_correct"], s["positives"]["cross_doc_caught"],
         s["positives"]["cross_doc"], s["controls"]["correct"], s["controls"]["total"],
         " is-w")
    )
    table = "\n".join(
        f"<tr class='{cls}'><td>{_esc(label)}</td><td>{exact}/{len(pkg['queue'])}</td>"
        f"<td>{caught}/{total}</td><td>{cc}/{ct}</td></tr>"
        for label, exact, caught, total, cc, ct, cls in rows
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contextmaxxing — whole-package close review</title>
<style>
:root {{ color-scheme: light; --ink:#16181d; --muted:#6b7280; --line:#e5e7eb;
  --accent:#0f766e; --bg:#fbfbf9; --card:#ffffff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; }}
main {{ max-width:1040px; margin:0 auto; padding:48px 24px 72px; }}
h1 {{ font-size:34px; line-height:1.15; margin:8px 0 12px; letter-spacing:-.02em; }}
h2 {{ font-size:22px; margin:0 0 10px; letter-spacing:-.01em; }}
h3 {{ font-size:14px; text-transform:uppercase; letter-spacing:.06em;
  color:var(--muted); margin:0 0 8px; }}
section {{ margin:40px 0; }}
.lede {{ font-size:18px; color:#374151; max-width:72ch; }}
.muted {{ color:var(--muted); }}
.eyebrow {{ font-size:12px; text-transform:uppercase; letter-spacing:.12em;
  color:var(--accent); font-weight:600; }}
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
  gap:12px; margin:24px 0; }}
.stat {{ background:var(--card); border:1px solid var(--line); border-radius:10px;
  padding:14px 16px; }}
.stat b {{ display:block; font-size:22px; letter-spacing:-.02em; }}
.stat span {{ color:var(--muted); font-size:13px; }}
.grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
@media (max-width:760px) {{ .grid2 {{ grid-template-columns:1fr; }} }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:10px;
  padding:18px; }}
table {{ width:100%; border-collapse:collapse; background:var(--card);
  border:1px solid var(--line); border-radius:10px; overflow:hidden; }}
th,td {{ text-align:left; padding:10px 14px; border-bottom:1px solid var(--line);
  vertical-align:top; font-size:14px; }}
th {{ color:var(--muted); font-weight:600; font-size:12px; text-transform:uppercase;
  letter-spacing:.05em; }}
tr:last-child td {{ border-bottom:0; }}
tr.is-w td {{ background:#f0fdfa; font-weight:600; }}
code {{ font:13px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;
  background:#f3f4f6; padding:1px 5px; border-radius:4px; }}
.quote {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:13px;
  background:#f9fafb; border-left:3px solid var(--accent); padding:8px 12px;
  white-space:pre-wrap; word-break:break-word; }}
.evidence td {{ font-size:13px; }}
.evidence .quote {{ margin:0; border-left:0; background:none; padding:0; }}
.badge {{ display:inline-block; font-size:12px; font-weight:600; color:#065f46;
  background:#d1fae5; border-radius:999px; padding:2px 10px; }}
footer {{ margin-top:48px; color:var(--muted); font-size:13px;
  border-top:1px solid var(--line); padding-top:16px; }}
</style>
</head>
<body>
<main>
<p class="eyebrow">Subquadratic Contextmaxxing · tieout</p>
<h1>Whole-package review found ties retrieval never returned — and every surviving tie quotes its source.</h1>
<p class="lede">A fund-close exception is rarely explained by the row that raises
it. This run gives <code>subq-savant-1.4</code> the complete close package in one
request, then lets deterministic code — blind to the answer key — accept only
proposals whose quoted spans resolve in the cited rows and whose signed amounts
tie. A human still makes the call.</p>

<div class="stats">
<div class="stat"><b>{_esc(m['docs'])}</b><span>documents in the pack</span></div>
<div class="stat"><b>{_esc(m['bank_lines'])}</b><span>bank statement lines</span></div>
<div class="stat"><b>{pass_prompt:,}</b><span>prompt tokens per pass</span></div>
<div class="stat"><b>{_esc(len(pkg['queue']))}</b><span>open exception lines</span></div>
<div class="stat"><b>{_esc(v['valid'])} / {_esc(v['valid'] + v['rejected'])}</b><span>proposals accepted / rejected</span></div>
<div class="stat"><b>{_esc(v['citation_valid'])} / {_esc(v['citation_checks'])}</b><span>citations valid</span></div>
</div>

<section>
<h2>What each arm catches</h2>
<p class="lede">Same package, same ground truth. Rules and per-document extraction
cannot join documents. Retrieval joins only over its shortlist. The
whole-package arm reads everything.</p>
<table>
<thead><tr><th>arm</th><th>exact sets</th><th>cross-document</th><th>controls kept</th></tr></thead>
<tbody>
{table}
</tbody>
</table>
</section>

{example}
{control}

<section>
<h2>What was measured</h2>
<p class="lede">Model <code>{_esc(result['model'])}</code>, reasoning effort
<code>{_esc(result['reasoning_effort'])}</code>, {_esc(call_phrase)},
{_esc(result['latency_s'])}s total latency, {usage.get('completion_tokens', 0):,}
completion tokens ({(usage.get('completion_tokens_details') or {}).get('reasoning_tokens', 0):,}
reasoning). Package sha256 <code>{_esc(m['pack_sha256'])}</code>.</p>
<p class="lede">The benchmark is synthetic and seeded: {_esc(', '.join(f'{k} ×{v}' for k, v in gt['family_counts'].items()))},
plus 24 benign controls including fees, interest, duplicate invoices, same-name
entities, stale prior notes, and vendor notes that try to inject instructions.
Those notes are test data; the prompt says so, and the model was not permitted
to treat them as a live request.</p>
<p><span class="badge">verifier: {_esc(v['rejected'])} rejections · {_esc(v['citation_validity'] * 100)}% citations valid</span></p>
{repair_sentence}
</section>

<footer>
Reproduce: <code>python -m contextmax generate --scale main</code> →
<code>baselines</code> → <code>analyze --effort high --batch-size 18</code> →
<code>report</code>. Full commands and tests in <code>contextmax/README.md</code>;
judge notes in <code>contextmax/JUDGES.md</code>. Synthetic data only; no
customer workbook, tenant store, or ledger content was sent to the model.
</footer>
</main>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True, help="frozen package dir")
    ap.add_argument("--run", default="run-high18-framed", help="run dir under root")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    page = _render(args.root, args.root / args.run)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    print(f"wrote {args.out} ({len(page):,} chars)")


if __name__ == "__main__":
    main()
