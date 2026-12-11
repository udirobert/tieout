"""Reproducible CLI for the Contextmaxxing whole-package comparison.

  generate   build a seeded close package
  baselines  score A0/A1/A2 retrieval arms
  analyze    run one whole-package Savant arm, verify it, score it
  score      score an existing dispositions file
  report     combine arms and apply the go/no-go rule
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from . import baselines as baseline_arms
from .corpus import build, write_package
from .pack import load
from .savant import (
    SAVANT_MODEL,
    SavantError,
    call,
    message_text,
    parse_json,
)
from .schema import SYSTEM_PROMPT, WHOLE_PACKAGE_SCHEMA, user_prompt
from .score import compare, score
from .verify import verify


def _load_gt(package: Path) -> dict:
    return json.loads((package / "ground_truth.json").read_text(encoding="utf-8"))


def _json_write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _raw_dispositions(raw: dict | list) -> list[dict]:
    if isinstance(raw, list):
        return raw
    return list(raw.get("dispositions") or [])


def _repair_note(rejected: list[dict]) -> str:
    lines = [
        "A previous answer for the bank lines below failed deterministic "
        "verification and must be corrected. Keep the same package and return "
        "one corrected disposition for each listed ID, and no other bank lines. "
        "Every disposition, including cleared and exception lines, must cite the "
        "exact bank statement row text.",
        "",
        "Rejected lines and issues:",
    ]
    for r in rejected:
        lines.append(f"- {r['bank_line_id']}: {'; '.join(r['issues'][:6])}")
    return "\n".join(lines) + "\n\n"


def _sum_usage(calls: list[dict]) -> dict:
    total: dict = {}
    for call in calls:
        usage = call.get("usage") or {}
        for key, value in usage.items():
            if isinstance(value, dict):
                bucket = total.setdefault(key, {})
                for sub, n in value.items():
                    if isinstance(n, (int, float)):
                        bucket[sub] = bucket.get(sub, 0) + n
            elif isinstance(value, (int, float)):
                total[key] = total.get(key, 0) + value
    return total


def cmd_generate(args: argparse.Namespace) -> None:
    pkg = build(args.scale, args.seed, args.instances)
    write_package(pkg, args.out)
    m = pkg["manifest"]
    print(
        f"{pkg['package_id']}: {m['docs']} docs, {m['bank_lines']} bank lines, "
        f"{m['open_items']} open items, queue {m['queue']}, "
        f"{m['chars']} chars, ~{m['estimated_tokens_3_6cp']} tokens"
    )
    print(f"pack sha256 {m['pack_sha256']}")


def cmd_baselines(args: argparse.Namespace) -> None:
    pkg, idx = load(args.package)
    gt = _load_gt(args.package)
    arms = baseline_arms.run_all(pkg, idx)
    scores = {}
    for name, disps in arms.items():
        scores[name] = score(name, pkg, idx, gt, disps)
        v = verify(pkg, {"dispositions": disps}, drop_invalid=False)
        scores[f"{name}_verified"] = score(
            f"{name}_verified", pkg, idx, gt, v["valid"]
        )
    _json_write(args.out / "baselines.json", arms)
    _json_write(args.out / "baseline_scores.json", scores)
    for name, s in scores.items():
        print(
            f"{name}: exact {s['exact_set_correct']}/{s['queue']} "
            f"cross-doc {s['positives']['cross_doc_caught']}/{s['positives']['cross_doc']} "
            f"controls {s['controls']['correct']}/{s['controls']['total']} "
            f"verifier {s['verifier']['valid']} ok / {s['verifier']['rejected']} rejected"
        )


def cmd_analyze(args: argparse.Namespace) -> None:
    pkg, idx = load(args.package)
    gt = _load_gt(args.package)
    text = idx.pack_text
    queue_ids = list(pkg["queue"])
    size = args.batch_size if args.batch_size and args.batch_size > 0 else len(queue_ids)
    batches = [
        queue_ids[i : i + size] for i in range(0, len(queue_ids), size)
    ]
    if args.dry_run:
        print(f"pack {pkg['package_id']} {len(text)} chars")
        print(f"queue {len(queue_ids)} in {len(batches)} batch(es) of up to {size}")
        print(f"messages: ['system', 'user']")
        print(text[: args.preview_chars])
        print("...")
        print(text[-args.preview_chars :])
        return

    args.out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    calls = []
    dispositions: list[dict] = []
    coverage: list[str] = []
    assistant_chars = 0
    first_result = None
    for number, batch in enumerate(batches, 1):
        batch_dir = args.out / "batches" / f"{number:02d}"
        if args.reuse:
            result = json.loads((batch_dir / "response.json").read_text(encoding="utf-8"))
            parsed = json.loads((batch_dir / "parsed.json").read_text(encoding="utf-8"))
            assistant = (batch_dir / "assistant.txt").read_text(encoding="utf-8")
        else:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt(text, batch)},
            ]
            result = call(
                messages,
                schema=WHOLE_PACKAGE_SCHEMA,
                schema_name="tieout_whole_package_close",
                model=args.model,
                reasoning_effort=args.effort,
                max_tokens=args.max_tokens,
                stream=not args.no_stream,
                env_file=args.env_file,
                timeout_s=args.timeout,
            )
            assistant = message_text(result)
            parsed = parse_json(result)
            batch_dir.mkdir(parents=True, exist_ok=True)
            _json_write(batch_dir / "response.json", result)
            _json_write(batch_dir / "parsed.json", parsed)
            (batch_dir / "assistant.txt").write_text(assistant, encoding="utf-8")
        batch_disps = list(parsed.get("dispositions") or [])
        dispositions.extend(batch_disps)
        note = str(parsed.get("coverage_notes") or "")
        if note:
            coverage.append(note)
        usage = (result.get("response") or {}).get("usage") or {}
        calls.append(
            {
                "number": number,
                "bank_line_ids": batch,
                "latency_s": result.get("latency_s"),
                "usage": usage,
                "dispositions": len(batch_disps),
                "request": result.get("request"),
            }
        )
        assistant_chars += len(assistant)
        if first_result is None:
            first_result = result
        print(
            f"batch {number}/{len(batches)}: {len(batch_disps)} dispositions, "
            f"usage {usage.get('total_tokens')}"
        )

    repairs: list[dict] = []
    for round_no in range(1, (args.repair_rounds or 0) + 1):
        check = verify(pkg, {"dispositions": dispositions}, drop_invalid=False)
        rejected = check["rejected"]
        if not rejected:
            break
        ids = [r["bank_line_id"] for r in rejected]
        repair_dir = args.out / "batches" / f"repair-{round_no:02d}"
        if args.reuse and (repair_dir / "parsed.json").exists():
            result = json.loads((repair_dir / "response.json").read_text(encoding="utf-8"))
            repair_parsed = json.loads((repair_dir / "parsed.json").read_text(encoding="utf-8"))
            if not (repair_dir / "assistant.txt").exists():
                (repair_dir / "assistant.txt").write_text(
                    message_text(result), encoding="utf-8"
                )
        else:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": _repair_note(rejected) + user_prompt(text, ids),
                },
            ]
            result = call(
                messages,
                schema=WHOLE_PACKAGE_SCHEMA,
                schema_name="tieout_whole_package_close",
                model=args.model,
                reasoning_effort=args.effort,
                max_tokens=args.max_tokens,
                stream=not args.no_stream,
                env_file=args.env_file,
                timeout_s=args.timeout,
            )
            repair_parsed = parse_json(result)
            repair_dir.mkdir(parents=True, exist_ok=True)
            _json_write(repair_dir / "response.json", result)
            _json_write(repair_dir / "parsed.json", repair_parsed)
            (repair_dir / "assistant.txt").write_text(
                message_text(result), encoding="utf-8"
            )
        repaired = {
            d.get("bank_line_id"): d
            for d in repair_parsed.get("dispositions") or []
            if d.get("bank_line_id")
        }
        dispositions = [repaired.get(d.get("bank_line_id"), d) for d in dispositions]
        usage_r = (result.get("response") or {}).get("usage") or {}
        repairs.append(
            {
                "number": f"repair-{round_no:02d}",
                "bank_line_ids": ids,
                "issues": {r["bank_line_id"]: r["issues"][:10] for r in rejected},
                "latency_s": result.get("latency_s"),
                "usage": usage_r,
                "dispositions": len(repaired),
                "request": result.get("request"),
            }
        )
        print(
            f"repair {round_no}: {len(repaired)} dispositions for "
            f"{len(ids)} rejected lines, usage {usage_r.get('total_tokens')}"
        )

    parsed = {
        "dispositions": dispositions,
        "coverage_notes": " | ".join(coverage),
    }
    _json_write(args.out / "parsed.json", parsed)
    (args.out / "assistant.txt").write_text(
        "\n\n".join(
            (args.out / "batches" / f"{c['number']:02d}" / "assistant.txt").read_text(
                encoding="utf-8"
            )
            for c in calls
        ),
        encoding="utf-8",
    )
    if first_result is not None:
        _json_write(args.out / "response.json", first_result)
    _json_write(args.out / "calls.json", calls)
    _json_write(args.out / "repairs.json", repairs)

    v = verify(pkg, parsed, drop_invalid=False)
    verified = {
        "dispositions": v["valid"],
        "coverage_notes": parsed.get("coverage_notes", ""),
    }
    _json_write(args.out / "verified.json", verified)

    raw_score = score(args.label, pkg, idx, gt, _raw_dispositions(parsed), run_verifier=False)
    verified_score = score(
        f"{args.label}_verified", pkg, idx, gt, _raw_dispositions(verified),
        run_verifier=True,
    )
    usage = _sum_usage(calls + repairs)
    cost_usd = None
    if args.usd_per_mtok_in is not None and args.usd_per_mtok_out is not None:
        cost_usd = round(
            usage.get("prompt_tokens", 0) / 1_000_000 * args.usd_per_mtok_in
            + usage.get("completion_tokens", 0) / 1_000_000 * args.usd_per_mtok_out,
            6,
        )
    run = {
        "label": args.label,
        "package": str(args.package),
        "package_id": pkg.get("package_id"),
        "manifest": pkg.get("manifest"),
        "model": args.model,
        "reasoning_effort": args.effort,
        "max_tokens": args.max_tokens,
        "stream": not args.no_stream,
        "batch_size": size,
        "batches": len(batches),
        "request": (first_result or {}).get("request"),
        "calls": calls,
        "repairs": repairs,
        "latency_s": round(
            sum(c.get("latency_s") or 0 for c in calls + repairs), 2
        ),
        "wall_s": (
            round(sum(c.get("latency_s") or 0 for c in calls + repairs), 2)
            if args.reuse
            else round(time.monotonic() - started, 2)
        ),
        "usage": usage,
        "pricing": {
            "usd_per_mtok_in": args.usd_per_mtok_in,
            "usd_per_mtok_out": args.usd_per_mtok_out,
        },
        "cost_usd": cost_usd,
        "assistant_chars": assistant_chars,
        "coverage_notes": parsed.get("coverage_notes", ""),
        "verification": {
            "valid": len(v["valid"]),
            "rejected": len(v["rejected"]),
            "citation_checks": v["citation_checks"],
            "citation_valid": v["citation_valid"],
            "citation_validity": v["citation_validity_rate"],
            "rejections": [
                {"bank_line_id": r["bank_line_id"], "issues": r["issues"][:10]}
                for r in v["rejected"]
            ],
        },
        "scores": {"raw": raw_score, "verified": verified_score},
    }
    _json_write(args.out / "result.json", run)
    s = verified_score
    print(
        f"{args.label}: exact {s['exact_set_correct']}/{s['queue']} "
        f"cross-doc {s['positives']['cross_doc_caught']}/{s['positives']['cross_doc']} "
        f"subset {s['positives']['exact_subset_caught']}/{s['positives']['exact_subset']} "
        f"exceptions {s['exceptions']['caught']}/{s['exceptions']['total']} "
        f"controls {s['controls']['correct']}/{s['controls']['total']} "
        f"verifier {len(v['valid'])} ok / {len(v['rejected'])} rejected"
    )
    print(f"latency {run['latency_s']}s usage {usage}")


def cmd_score(args: argparse.Namespace) -> None:
    pkg, idx = load(args.package)
    gt = _load_gt(args.package)
    raw = json.loads(args.dispositions.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "parsed" in raw:
        raw = raw["parsed"]
    disps = _raw_dispositions(raw)
    v = verify(pkg, raw, drop_invalid=False)
    raw_score = score(args.label, pkg, idx, gt, disps, run_verifier=False)
    verified_score = score(
        f"{args.label}_verified", pkg, idx, gt, v["valid"], run_verifier=True
    )
    out = {
        "label": args.label,
        "verification": {
            "valid": len(v["valid"]),
            "rejected": len(v["rejected"]),
            "citation_checks": v["citation_checks"],
            "citation_valid": v["citation_valid"],
            "citation_validity": v["citation_validity_rate"],
            "rejections": [
                {"bank_line_id": r["bank_line_id"], "issues": r["issues"][:10]}
                for r in v["rejected"]
            ],
        },
        "scores": {"raw": raw_score, "verified": verified_score},
    }
    _json_write(args.out, out)
    print(json.dumps(out["verification"], indent=2))
    print(json.dumps(out["scores"]["verified"], indent=2))


def cmd_report(args: argparse.Namespace) -> None:
    baseline_scores = json.loads(args.baselines.read_text(encoding="utf-8"))
    arm_scores = dict(baseline_scores)
    runs = []
    for path in args.runs:
        run = json.loads(path.read_text(encoding="utf-8"))
        runs.append(run)
        label = run["label"]
        if not label.startswith("W_"):
            label = f"W_{label}"
        arm_scores[label] = run["scores"]["verified"]
    comparison = compare(arm_scores)
    whole = [k for k in arm_scores if k.startswith("W_")]
    decision = _decision(arm_scores, comparison, whole)
    report = {
        "package": str(args.package),
        "arms": arm_scores,
        "comparison": comparison,
        "runs": runs,
        "decision": decision,
    }
    _json_write(args.out / "report.json", report)
    _json_write(args.out / "comparison.json", comparison)
    (args.out / "report.md").write_text(_markdown(report), encoding="utf-8")
    print(_markdown(report))


def _decision(arm_scores: dict, comparison: dict, whole: list[str]) -> dict:
    if not whole:
        return {"status": "NO-GO", "reasons": ["no whole-package arm scored"]}
    reasons = []
    passed = []
    for label in whole:
        s = arm_scores[label]
        c = comparison.get(label, {})
        checks = {
            "all queue lines exact": s["exact_set_correct"] == s["queue"],
            "all cross-document positives caught": (
                s["positives"]["cross_doc_caught"] == s["positives"]["cross_doc"]
            ),
            "exact-subset positive caught": (
                s["positives"]["exact_subset_caught"] == s["positives"]["exact_subset"]
            ),
            "all exceptions caught": (
                s["exceptions"]["caught"] == s["exceptions"]["total"]
            ),
            "zero control escapes": len(s["controls"]["escapes"]) == 0,
            "zero verifier rejections": s["verifier"]["rejected"] == 0,
            "all citations valid": s["verifier"]["citation_validity"] == 1.0,
            "novel cross-document catch vs every baseline": bool(
                c.get("novel", {}).get("cross_doc")
            ),
        }
        if all(checks.values()):
            passed.append(label)
        else:
            fails = [k for k, ok in checks.items() if not ok]
            reasons.append(f"{label}: " + "; ".join(fails))
    if passed:
        return {
            "status": "GO",
            "passing_arms": passed,
            "rule": (
                "whole-package + verifier must be exact on every queue line, catch "
                "every planted exception and control, have zero rejected citations, "
                "and contribute at least one novel cross-document catch"
            ),
        }
    return {"status": "NO-GO", "reasons": reasons}


def _markdown(report: dict) -> str:
    lines = [
        "# Contextmaxxing comparison",
        "",
        f"Package: `{report['package']}`",
        "",
        "| Arm | Exact | Cross-doc | Subset | Retry | Exceptions | Controls | Citations | Rejected |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, s in report["arms"].items():
        v = s.get("verifier", {})
        lines.append(
            f"| {label} | {s['exact_set_correct']}/{s['queue']} "
            f"| {s['positives']['cross_doc_caught']}/{s['positives']['cross_doc']} "
            f"| {s['positives']['exact_subset_caught']}/{s['positives']['exact_subset']} "
            f"| {s['positives']['retry_exact']}/{s['positives']['retry']} "
            f"| {s['exceptions']['caught']}/{s['exceptions']['total']} "
            f"| {s['controls']['correct']}/{s['controls']['total']} "
            f"| {v.get('citation_valid', '')}/{v.get('citation_checks', '')} "
            f"| {v.get('rejected', '')} |"
        )
    lines += ["", "## Novel catches", ""]
    for label, c in report["comparison"].items():
        if not isinstance(c, dict) or "novel" not in c:
            continue
        n = c["novel"]
        lines.append(
            f"- **{label}**: cross-doc {n['cross_doc']}, exceptions {n['exceptions']}, "
            f"subset {n['subset']}"
        )
    lines += ["", "## Runs", ""]
    for run in report["runs"]:
        lines.append(
            f"- `{run['label']}`: model `{run['model']}`, effort `{run['reasoning_effort']}`, "
            f"latency {run['latency_s']}s, usage `{run.get('usage')}`"
        )
    d = report["decision"]
    lines += ["", "## Decision", "", f"**{d['status']}**"]
    for r in d.get("reasons", []):
        lines.append(f"- {r}")
    if d.get("passing_arms"):
        lines.append(f"- passing arms: {', '.join(d['passing_arms'])}")
    lines.append("")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)

    g = sub.add_parser("generate", help="build a seeded close package")
    g.add_argument("--scale", default="pilot")
    g.add_argument("--seed", type=int, default=20261211)
    g.add_argument("--instances", type=int, default=None)
    g.add_argument("--out", type=Path, required=True)
    g.set_defaults(func=cmd_generate)

    b = sub.add_parser("baselines", help="score deterministic baseline arms")
    b.add_argument("--package", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.set_defaults(func=cmd_baselines)

    a = sub.add_parser("analyze", help="run one whole-package Savant arm")
    a.add_argument("--package", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--label", default="W_savant")
    a.add_argument("--model", default=SAVANT_MODEL)
    a.add_argument("--effort", choices=["low", "high", "max"], default="high")
    a.add_argument(
        "--batch-size",
        type=int,
        default=0,
        help="queue IDs per call; 0 sends the full queue in one call (the full pack is sent every call)",
    )
    a.add_argument("--max-tokens", type=int, default=64_000)
    a.add_argument("--timeout", type=float, default=2400.0)
    a.add_argument(
        "--repair-rounds",
        type=int,
        default=0,
        help="re-ask only verifier-rejected lines, up to N rounds, with the whole pack",
    )
    a.add_argument("--env-file", default=".env")
    a.add_argument("--usd-per-mtok-in", type=float, default=None)
    a.add_argument("--usd-per-mtok-out", type=float, default=None)
    a.add_argument("--no-stream", action="store_true")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument(
        "--reuse",
        action="store_true",
        help="load existing batches/NN artifacts instead of calling the model",
    )
    a.add_argument("--preview-chars", type=int, default=1200)
    a.set_defaults(func=cmd_analyze)

    s = sub.add_parser("score", help="score an existing dispositions file")
    s.add_argument("--package", type=Path, required=True)
    s.add_argument("--dispositions", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--label", default="arm")
    s.set_defaults(func=cmd_score)

    r = sub.add_parser("report", help="combine arms and apply the go/no-go rule")
    r.add_argument("--package", type=Path, required=True)
    r.add_argument("--baselines", type=Path, required=True)
    r.add_argument("--runs", type=Path, nargs="+", required=True)
    r.add_argument("--out", type=Path, required=True)
    r.set_defaults(func=cmd_report)
    return ap


def main() -> None:
    args = build_parser().parse_args()
    try:
        args.func(args)
    except SavantError as exc:
        raise SystemExit(f"Savant error: {exc}") from exc


if __name__ == "__main__":
    main()
