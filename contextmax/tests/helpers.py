from __future__ import annotations


def perfect_dispositions(idx, gt: dict) -> list[dict]:
    """Replay ground truth with real row quotes; used to test the verifier."""
    out = []
    for bid, t in gt["dispositions"].items():
        bl = idx.bank_lines[bid]
        evidence = [
            {
                "doc_id": bl["doc_id"],
                "row_ref": bl["row_ref"],
                "quote": idx.row(bl["doc_id"], bl["row_ref"]),
            }
        ]
        match_set = []
        for m in t["match_set"]:
            match_set.append(
                {
                    "doc_id": m["doc_id"],
                    "row_ref": m["row_ref"],
                    "role": m["role"],
                    "amount": m["amount"],
                    "source_amount": m.get("source_amount", 0.0),
                    "currency": m["currency"],
                    "fx_rate": m.get("fx_rate", 0.0),
                }
            )
            evidence.append(
                {
                    "doc_id": m["doc_id"],
                    "row_ref": m["row_ref"],
                    "quote": idx.row(m["doc_id"], m["row_ref"]),
                }
            )
        out.append(
            {
                "bank_line_id": bid,
                "status": t["status"],
                "match_set": match_set,
                "evidence": evidence,
                "reason": t["why"],
                "unknowns": [],
                "confidence": "high",
            }
        )
    return out
