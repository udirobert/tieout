"""Deterministic baseline arms for the whole-package comparison.

A0  rule engine: exact amount/reference match plus a small subset-sum.
A1  per-document: one extracted document per bank line, no cross-document join.
A2  retrieval: BM25 top-k shortlist, then the same deterministic joins only
    over documents the shortlist returned.

Every arm emits the same disposition shape as Savant so one verifier and one
scorer can compare them.
"""

from __future__ import annotations

import itertools
import math
import re
from collections import Counter

from .pack import PackageIndex

TOL = 0.011
_INV = re.compile(r"\bINV-\d{6}\b")
_FEE = re.compile(r"\b(BANK FEE|INTEREST CREDIT|INTEREST|TAX PAYMENT)\b", re.I)


def _money(x: float) -> float:
    return round(float(x), 2)


def _ms_invoice(item: dict) -> dict:
    return {
        "doc_id": item["ref"],
        "row_ref": "TOTAL",
        "role": "invoice",
        "amount": _money(item["amount"]),
        "source_amount": 0.0,
        "currency": item["currency"],
        "fx_rate": 0.0,
    }


def _evidence(idx: PackageIndex, bl: dict, entries: list[dict]) -> list[dict]:
    out = [
        {
            "doc_id": bl["doc_id"],
            "row_ref": bl["row_ref"],
            "quote": idx.row(bl["doc_id"], bl["row_ref"]) or "",
        }
    ]
    for entry in entries:
        text = idx.row(entry["doc_id"], entry["row_ref"])
        if text:
            out.append(
                {
                    "doc_id": entry["doc_id"],
                    "row_ref": entry["row_ref"],
                    "quote": text,
                }
            )
    return out


def _disp(bl: dict, status: str, entries: list[dict], evidence: list[dict], reason: str) -> dict:
    return {
        "bank_line_id": bl["id"],
        "status": status,
        "match_set": entries,
        "evidence": evidence,
        "reason": reason,
        "unknowns": [],
        "confidence": "high" if status == "matched" else "medium",
    }


def _open_items(pkg: dict, bl: dict, *, entity: str | None = None, currency: str | None = None) -> list[dict]:
    ent = entity if entity is not None else bl["entity"]
    cur = currency if currency is not None else bl["currency"]
    return [
        o for o in pkg["open_items"]
        if o["status"] == "open" and o["entity"] == ent and o["currency"] == cur
    ]


def _subsets(items: list[dict], target: float, max_size: int = 4):
    for size in range(1, min(max_size, len(items)) + 1):
        for combo in itertools.combinations(items, size):
            if abs(sum(o["amount"] for o in combo) - target) <= TOL:
                yield list(combo)


def _is_fee(pkg: dict, bl: dict) -> bool:
    """A fee/interest line is cleared unless an open item happens to equal it."""
    if not _FEE.search(bl["narrative"]):
        return False
    return not any(
        abs(o["amount"] - bl["amount"]) <= TOL for o in _open_items(pkg, bl)
    )


# --------------------------------------------------------------------- A0
def baseline_rules(pkg: dict, idx: PackageIndex) -> list[dict]:
    out = []
    for bid in pkg["queue"]:
        bl = idx.bank_lines[bid]
        if _is_fee(pkg, bl):
            out.append(
                _disp(
                    bl, "cleared", [],
                    _evidence(idx, bl, []),
                    "Bank fee/interest with no open ledger item.",
                )
            )
            continue
        items = _open_items(pkg, bl)
        refs = set(_INV.findall(bl["narrative"]))
        ref_hits = [o for o in items if o["ref"] in refs]
        if ref_hits:
            hit = ref_hits[0]
            if abs(hit["amount"] - bl["amount"]) <= TOL:
                entries = [_ms_invoice(hit)]
                out.append(
                    _disp(bl, "matched", entries, _evidence(idx, bl, entries),
                          "Explicit invoice reference and exact amount.")
                )
            else:
                out.append(
                    _disp(bl, "exception", [], _evidence(idx, bl, []),
                          "Referenced invoice does not equal the bank amount.")
                )
            continue
        exact = [o for o in items if abs(o["amount"] - bl["amount"]) <= TOL]
        if exact:
            entries = [_ms_invoice(exact[0])]
            out.append(
                _disp(bl, "matched", entries, _evidence(idx, bl, entries),
                      "Single open item equals the bank amount.")
            )
            continue
        combos = list(_subsets(items, bl["amount"], 4))
        if len(combos) == 1:
            entries = [_ms_invoice(o) for o in combos[0]]
            out.append(
                _disp(bl, "matched", entries, _evidence(idx, bl, entries),
                      "Unique exact subset of open items.")
            )
        elif len(combos) > 1:
            out.append(
                _disp(bl, "exception", [], _evidence(idx, bl, []),
                      f"{len(combos)} exact subsets; ambiguous without more evidence.")
            )
        else:
            out.append(
                _disp(bl, "exception", [], _evidence(idx, bl, []),
                      "No exact single item or subset within four open items.")
            )
    return out


# --------------------------------------------------------------------- A1
def baseline_per_document(pkg: dict, idx: PackageIndex) -> list[dict]:
    out = []
    for bid in pkg["queue"]:
        bl = idx.bank_lines[bid]
        if _is_fee(pkg, bl):
            out.append(
                _disp(bl, "cleared", [], _evidence(idx, bl, []),
                      "Bank fee/interest with no open ledger item.")
            )
            continue
        items = _open_items(pkg, bl)
        refs = set(_INV.findall(bl["narrative"]))
        ref_hits = [o for o in items if o["ref"] in refs]
        if ref_hits:
            hit = ref_hits[0]
            if abs(hit["amount"] - bl["amount"]) <= TOL:
                entries = [_ms_invoice(hit)]
                out.append(
                    _disp(bl, "matched", entries, _evidence(idx, bl, entries),
                          "Referenced open invoice equals the bank amount.")
                )
            else:
                out.append(
                    _disp(bl, "exception", [], _evidence(idx, bl, []),
                          "Referenced invoice amount does not tie.")
                )
            continue
        exact = [o for o in items if abs(o["amount"] - bl["amount"]) <= TOL]
        if exact:
            entries = [_ms_invoice(exact[0])]
            out.append(
                _disp(bl, "matched", entries, _evidence(idx, bl, entries),
                      "Single open invoice equals the bank amount.")
            )
        else:
            out.append(
                _disp(bl, "exception", [], _evidence(idx, bl, []),
                      "No single open invoice equals the bank amount.")
            )
    return out


# --------------------------------------------------------------------- A2
class BM25:
    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.tokenized = [_tokens(c["text"]) for c in chunks]
        self.df: Counter[str] = Counter()
        for toks in self.tokenized:
            self.df.update(set(toks))
        self.n = len(chunks)
        self.avgdl = (
            sum(len(t) for t in self.tokenized) / self.n if self.n else 0.0
        )

    def search(self, query: str, top_k: int = 10) -> list[dict]:
        q = _tokens(query)
        scores: list[tuple[float, int]] = []
        for i, toks in enumerate(self.tokenized):
            tf = Counter(toks)
            dl = len(toks)
            score = 0.0
            for term in q:
                if term not in tf:
                    continue
                df = self.df.get(term, 0)
                idf = math.log((self.n - df + 0.5) / (df + 0.5) + 1.0)
                denom = tf[term] + self.k1 * (
                    1.0 - self.b + self.b * (dl / (self.avgdl or 1.0))
                )
                score += idf * (tf[term] * (self.k1 + 1.0)) / denom
            if score:
                scores.append((score, i))
        scores.sort(reverse=True)
        return [self.chunks[i] for _, i in scores[:top_k]]


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower())


def _retrieval_chunks(pkg: dict, idx: PackageIndex) -> list[dict]:
    chunks = []
    for doc in pkg["docs"]:
        if doc["doc_type"] in {"bank_statement", "exception_queue", "entity_register"}:
            continue
        for row in doc["rows"]:
            text = (
                f"{doc['doc_type']} {doc['doc_id']} entity {doc['entity']} "
                f"counterparty {doc['counterparty']} date {doc['date']} "
                f"{row['text']}"
            )
            chunks.append(
                {
                    "doc_id": doc["doc_id"],
                    "row_ref": row["row_ref"],
                    "doc_type": doc["doc_type"],
                    "entity": doc["entity"],
                    "counterparty": doc["counterparty"],
                    "date": doc["date"],
                    "text": text,
                }
            )
    return chunks


def _entry_for_item(item: dict) -> dict:
    return _ms_invoice(item)


def _match_shortlist(pkg: dict, idx: PackageIndex, bl: dict, short: list[dict]) -> tuple[str, list[dict], str]:
    docs = {c["doc_id"] for c in short}
    items_all = {
        o["ref"]: o for o in pkg["open_items"] if o["status"] == "open"
    }

    def open_item(ref: str) -> dict | None:
        item = items_all.get(ref)
        if item and item["entity"] == bl["entity"]:
            return item
        return item

    # Cross-document joins first: if the shortlist contains the support docs,
    # the deterministic matcher can tie them even when no single amount does.
    for c in short:
        doc = idx.doc(c["doc_id"])
        if doc is None:
            continue
        f = doc.get("facts", {})
        if doc["doc_type"] == "credit_note" and f.get("status") == "issued":
            inv = open_item(str(f.get("related_invoice", "")))
            if inv and inv["ref"] in docs and abs(
                inv["amount"] - float(f.get("credit", 0.0)) - bl["amount"]
            ) <= TOL:
                entries = [
                    _entry_for_item(inv),
                    {
                        "doc_id": doc["doc_id"], "row_ref": "TOTAL",
                        "role": "credit_note",
                        "amount": _money(-float(f["credit"])),
                        "source_amount": 0.0, "currency": bl["currency"],
                        "fx_rate": 0.0,
                    },
                ]
                return "matched", entries, "Credit note and invoice are both in the shortlist."
        if doc["doc_type"] == "amendment":
            inv = open_item(str(f.get("related_invoice", "")))
            if inv and inv["ref"] in docs and abs(
                inv["amount"] + float(f.get("delta", 0.0)) - bl["amount"]
            ) <= TOL:
                entries = [
                    _entry_for_item(inv),
                    {
                        "doc_id": doc["doc_id"], "row_ref": "TOTAL",
                        "role": "amendment",
                        "amount": _money(float(f["delta"])),
                        "source_amount": 0.0, "currency": bl["currency"],
                        "fx_rate": 0.0,
                    },
                ]
                return "matched", entries, "Amendment and invoice are both in the shortlist."
        if doc["doc_type"] == "payment_schedule":
            inv = open_item(str(f.get("invoice", "")))
            if inv and inv["ref"] in docs:
                first = float(f.get("first", 0.0))
                second = float(f.get("second", 0.0))
                if abs(first - bl["amount"]) <= TOL or abs(second - bl["amount"]) <= TOL:
                    entries = [
                        {
                            "doc_id": inv["ref"], "row_ref": "TOTAL",
                            "role": "invoice", "amount": 0.0,
                            "source_amount": 0.0, "currency": bl["currency"],
                            "fx_rate": 0.0,
                        },
                        {
                            "doc_id": doc["doc_id"], "row_ref": "R1",
                            "role": "installment",
                            "amount": _money(bl["amount"]),
                            "source_amount": 0.0, "currency": bl["currency"],
                            "fx_rate": 0.0,
                        },
                    ]
                    return "matched", entries, "Installment schedule and invoice are both in the shortlist."
        if doc["doc_type"] == "prior_close_note" and f.get("status") == "active":
            inv = open_item(str(f.get("invoice", "")))
            adjustment = float(f.get("adjustment", 0.0))
            if (
                inv
                and inv["ref"] in docs
                and abs(adjustment) > 0.005
                and abs(inv["amount"] + adjustment - bl["amount"]) <= TOL
            ):
                entries = [
                    _entry_for_item(inv),
                    {
                        "doc_id": doc["doc_id"], "row_ref": "R1",
                        "role": "prior_note",
                        "amount": _money(float(f["adjustment"])),
                        "source_amount": 0.0, "currency": bl["currency"],
                        "fx_rate": 0.0,
                    },
                ]
                return "matched", entries, "Prior-close note and invoice are both in the shortlist."
        if doc["doc_type"] == "entity_payment_note":
            inv = open_item(str(f.get("invoice", "")))
            if inv and inv["ref"] in docs and abs(
                inv["amount"] - bl["amount"]
            ) <= TOL and f.get("payer") == bl["entity"]:
                entries = [
                    _entry_for_item(inv),
                    {
                        "doc_id": doc["doc_id"], "row_ref": "R1",
                        "role": "entity_note", "amount": 0.0,
                        "source_amount": 0.0, "currency": bl["currency"],
                        "fx_rate": 0.0,
                    },
                ]
                return "matched", entries, "Entity payment note and invoice are both in the shortlist."
        if doc["doc_type"] == "netting_memo":
            refs = [str(x.get("ref", "")) for x in f.get("invoices", [])]
            invs = [open_item(r) for r in refs]
            if invs and all(inv and inv["ref"] in docs for inv in invs):
                total = sum(inv["amount"] for inv in invs)
                if abs(total - bl["amount"]) <= TOL:
                    entries = [_entry_for_item(inv) for inv in invs]
                    entries.append(
                        {
                            "doc_id": doc["doc_id"], "row_ref": "R1",
                            "role": "netting_memo", "amount": 0.0,
                            "source_amount": 0.0, "currency": bl["currency"],
                            "fx_rate": 0.0,
                        }
                    )
                    return "matched", entries, "Netting memo and both invoices are in the shortlist."
        if doc["doc_type"] == "fx_rate":
            pair = str(f.get("pair", ""))
            rate = float(f.get("rate", 0.0))
            if "/" in pair and rate > 0:
                base, quote = pair.split("/", 1)
                if base == bl["currency"]:
                    for c2 in short:
                        d2 = idx.doc(c2["doc_id"])
                        if d2 and d2["doc_type"] == "invoice" and d2["facts"].get("currency") == quote:
                            inv = open_item(d2["doc_id"])
                            if inv and abs(inv["amount"] / rate - bl["amount"]) <= 0.02:
                                entries = [
                                    {
                                        "doc_id": inv["ref"], "row_ref": "TOTAL",
                                        "role": "invoice",
                                        "amount": _money(bl["amount"]),
                                        "source_amount": _money(inv["amount"]),
                                        "currency": bl["currency"],
                                        "fx_rate": rate,
                                    },
                                    {
                                        "doc_id": doc["doc_id"], "row_ref": "R1",
                                        "role": "fx", "amount": 0.0,
                                        "source_amount": 0.0,
                                        "currency": bl["currency"], "fx_rate": rate,
                                    },
                                ]
                                return "matched", entries, "FX rate and invoice are both in the shortlist."

    # An explicit invoice reference in the narrative is a direct lookup; a
    # retrieval baseline should not let a same-amount distractor win.
    refs = set(_INV.findall(bl["narrative"]))
    for item in _open_items(pkg, bl):
        if item["ref"] in refs:
            if abs(item["amount"] - bl["amount"]) <= TOL:
                return "matched", [_entry_for_item(item)], "Referenced invoice equals the bank amount."
            return "exception", [], "Referenced invoice does not equal the bank amount."

    # Single exact invoice within the shortlist.
    for item in _open_items(pkg, bl):
        if item["ref"] in docs and abs(item["amount"] - bl["amount"]) <= TOL:
            return "matched", [_entry_for_item(item)], "Single invoice equals the bank amount."

    # Exact subset only over shortlisted open items.
    short_items = [o for o in _open_items(pkg, bl) if o["ref"] in docs]
    combos = list(_subsets(short_items, bl["amount"], 4))
    if len(combos) == 1:
        return "matched", [_entry_for_item(o) for o in combos[0]], "Unique exact subset in the shortlist."
    if len(combos) > 1:
        return "exception", [], f"{len(combos)} exact subsets in the shortlist; ambiguous."
    return "exception", [], "No complete tie found in the retrieval shortlist."


def baseline_retrieval(pkg: dict, idx: PackageIndex, top_k: int = 10) -> list[dict]:
    chunks = _retrieval_chunks(pkg, idx)
    bm25 = BM25(chunks)
    out = []
    for bid in pkg["queue"]:
        bl = idx.bank_lines[bid]
        if _is_fee(pkg, bl):
            out.append(
                _disp(bl, "cleared", [], _evidence(idx, bl, []),
                      "Bank fee/interest with no open ledger item.")
            )
            continue
        query = (
            f"{bl['narrative']} {bl['counterparty']} {bl['entity']} "
            f"{bl['amount']:.2f} {bl['currency']} invoice settlement"
        )
        short = bm25.search(query, top_k=top_k)
        status, entries, reason = _match_shortlist(pkg, idx, bl, short)
        out.append(_disp(bl, status, entries, _evidence(idx, bl, entries), reason))
    return out


def run_all(pkg: dict, idx: PackageIndex, top_k: int = 10) -> dict[str, list[dict]]:
    return {
        "A0_rules": baseline_rules(pkg, idx),
        "A1_per_document": baseline_per_document(pkg, idx),
        "A2_retrieval_top5": baseline_retrieval(pkg, idx, top_k=5),
        "A2_retrieval_top10": baseline_retrieval(pkg, idx, top_k=10),
    }
