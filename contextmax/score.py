"""Score one arm against the seeded ground truth.

The headline rules are deliberately split:

* cross-document positives   — must be matched with the exact supporting set;
* exact-subset positive     — must be matched with the exact invoice set;
* retry pair                — both bank lines matched, one is a true exception;
* controls                  — every benign line must keep its expected outcome.

That split prevents a high aggregate from hiding a control escape or a
cross-document miss.
"""

from __future__ import annotations

from collections import Counter

from .pack import PackageIndex
from .verify import verify

CROSS_DOC_FAMILIES = {
    "credit_note_offset",
    "contract_amendment",
    "fx_settlement",
    "installment_partial",
    "cross_entity_on_behalf",
    "prior_close_carryforward",
    "intercompany_netting",
}


def _by_id(dispositions: list[dict]) -> dict[str, dict]:
    out = {}
    for d in dispositions or []:
        bid = str(d.get("bank_line_id", ""))
        if bid:
            out[bid] = d
    return out


def _set_of(disposition: dict) -> frozenset[tuple[str, str]]:
    return frozenset(
        (str(m.get("doc_id", "")), str(m.get("role", "")))
        for m in disposition.get("match_set", []) or []
    )


def score(
    label: str,
    pkg: dict,
    idx: PackageIndex,
    gt: dict,
    dispositions: list[dict],
    *,
    run_verifier: bool = True,
) -> dict:
    truth = gt["dispositions"]
    pred = _by_id(dispositions)
    queue = list(gt["queue"])
    counts = Counter()
    misses = []
    control_escapes = []
    caught_exception_ids = []
    caught_cross_doc_ids = []
    caught_subset_ids = []

    for bid in queue:
        t = truth[bid]
        p = pred.get(bid)
        family = t["family"]
        expected = t["status"]
        pred_status = str(p.get("status", "missing")) if p else "missing"
        expected_set = _set_of(t)
        pred_set = _set_of(p) if p else frozenset()
        exact = p is not None and pred_status == expected and pred_set == expected_set
        status_ok = pred_status == expected

        counts["lines"] += 1
        counts["status_correct"] += int(status_ok)
        counts["exact_correct"] += int(exact)

        if expected == "exception":
            counts["exceptions"] += 1
            if pred_status == "exception":
                counts["exceptions_caught"] += 1
                caught_exception_ids.append(bid)
            else:
                misses.append(
                    {"bank_line_id": bid, "family": family,
                     "expected": expected, "predicted": pred_status}
                )
        elif family == "control":
            counts["controls"] += 1
            if exact:
                counts["controls_ok"] += 1
            else:
                control_escapes.append(
                    {"bank_line_id": bid, "expected": expected,
                     "predicted": pred_status,
                     "expected_set": sorted(expected_set),
                     "predicted_set": sorted(pred_set)}
                )
        elif family == "exact_subset":
            counts["subset"] += 1
            if exact:
                counts["subset_caught"] += 1
                caught_subset_ids.append(bid)
            else:
                misses.append(
                    {"bank_line_id": bid, "family": family,
                     "expected": "exact subset", "predicted": pred_status,
                     "predicted_set": sorted(pred_set)}
                )
        elif family == "retry_duplicate":
            counts["retry"] += 1
            if exact:
                counts["retry_ok"] += 1
            else:
                misses.append(
                    {"bank_line_id": bid, "family": family,
                     "expected": expected, "predicted": pred_status,
                     "predicted_set": sorted(pred_set)}
                )
        elif family in CROSS_DOC_FAMILIES:
            counts["cross_doc"] += 1
            if exact:
                counts["cross_doc_caught"] += 1
                caught_cross_doc_ids.append(bid)
            else:
                misses.append(
                    {"bank_line_id": bid, "family": family,
                     "expected": expected, "predicted": pred_status,
                     "predicted_set": sorted(pred_set)}
                )
        else:
            counts["other"] += 1
            if exact:
                counts["other_ok"] += 1

    result = {
        "arm": label,
        "queue": len(queue),
        "dispositions_provided": len([b for b in queue if b in pred]),
        "status_correct": counts["status_correct"],
        "status_accuracy": _rate(counts["status_correct"], counts["lines"]),
        "exact_set_correct": counts["exact_correct"],
        "exact_set_accuracy": _rate(counts["exact_correct"], counts["lines"]),
        "positives": {
            "cross_doc": counts["cross_doc"],
            "cross_doc_caught": counts["cross_doc_caught"],
            "cross_doc_recall": _rate(counts["cross_doc_caught"], counts["cross_doc"]),
            "exact_subset": counts["subset"],
            "exact_subset_caught": counts["subset_caught"],
            "retry": counts["retry"],
            "retry_exact": counts["retry_ok"],
        },
        "exceptions": {
            "total": counts["exceptions"],
            "caught": counts["exceptions_caught"],
            "recall": _rate(counts["exceptions_caught"], counts["exceptions"]),
        },
        "controls": {
            "total": counts["controls"],
            "correct": counts["controls_ok"],
            "accuracy": _rate(counts["controls_ok"], counts["controls"]),
            "escapes": control_escapes,
        },
        "misses": misses,
        "caught_exception_ids": sorted(caught_exception_ids),
        "caught_cross_doc_ids": sorted(caught_cross_doc_ids),
        "caught_subset_ids": sorted(caught_subset_ids),
    }

    if run_verifier:
        v = verify(pkg, {"dispositions": dispositions or []}, drop_invalid=False)
        result["verifier"] = {
            "valid": len(v["valid"]),
            "rejected": len(v["rejected"]),
            "queue_valid_rate": _rate(len(v["valid"]), len(queue)),
            "citation_checks": v["citation_checks"],
            "citation_valid": v["citation_valid"],
            "citation_validity": v["citation_validity_rate"],
            "rejections": [
                {"bank_line_id": r["bank_line_id"], "issues": r["issues"][:6]}
                for r in v["rejected"][:20]
            ],
        }
    return result


def compare(arm_scores: dict[str, dict]) -> dict:
    """Which correctly caught lines were novel to every deterministic baseline?"""
    baselines = [k for k in arm_scores if k.startswith(("A0_", "A1_", "A2_"))]
    whole = [k for k in arm_scores if not k.startswith(("A0_", "A1_", "A2_"))]
    out = {"baselines": baselines, "whole_package_arms": whole}
    for w in whole:
        w_cross = set(arm_scores[w]["caught_cross_doc_ids"])
        w_exc = set(arm_scores[w]["caught_exception_ids"])
        w_sub = set(arm_scores[w]["caught_subset_ids"])
        base_cross, base_exc, base_sub = set(), set(), set()
        for b in baselines:
            base_cross |= set(arm_scores[b]["caught_cross_doc_ids"])
            base_exc |= set(arm_scores[b]["caught_exception_ids"])
            base_sub |= set(arm_scores[b]["caught_subset_ids"])
        out[w] = {
            "baseline_union": {
                "cross_doc": sorted(base_cross),
                "exceptions": sorted(base_exc),
                "subset": sorted(base_sub),
            },
            "novel": {
                "cross_doc": sorted(w_cross - base_cross),
                "exceptions": sorted(w_exc - base_exc),
                "subset": sorted(w_sub - base_sub),
            },
            "missed_by_whole_but_caught_by_baseline": {
                "cross_doc": sorted(base_cross - w_cross),
                "exceptions": sorted(base_exc - w_exc),
                "subset": sorted(base_sub - w_sub),
            },
        }
    return out


def _rate(num: int, den: int) -> float:
    return round(num / den, 4) if den else 0.0
