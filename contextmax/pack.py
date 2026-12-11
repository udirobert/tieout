"""Package index, rendering, and exact-quote resolution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .corpus import load_package, render_pack


def _norm(text: str) -> str:
    return " ".join(str(text).split()).casefold()


def _clean_quote(quote: str) -> str:
    q = str(quote).strip()
    while q and q[0] in "\"'`":
        q = q[1:].lstrip()
    while q and q[-1] in "\"'`":
        q = q[:-1].rstrip()
    return q


@dataclass(frozen=True)
class QuoteResult:
    ok: bool
    detail: str
    normalized: str = ""


class PackageIndex:
    def __init__(self, pkg: dict):
        self.pkg = pkg
        self.docs = {d["doc_id"]: d for d in pkg["docs"]}
        self.doc_text = {d["doc_id"]: render_doc_text(d) for d in pkg["docs"]}
        self.rows = {
            (d["doc_id"], r["row_ref"]): r["text"]
            for d in pkg["docs"]
            for r in d["rows"]
        }
        self.row_lines = {
            (d["doc_id"], r["row_ref"]): f"{r['row_ref']}: {r['text']}"
            for d in pkg["docs"]
            for r in d["rows"]
        }
        self.bank_lines = {b["id"]: b for b in pkg["bank_lines"]}
        self.open_items = {o["id"]: o for o in pkg["open_items"]}
        self.open_by_ref = {}
        for item in pkg["open_items"]:
            self.open_by_ref.setdefault(item["ref"], []).append(item)
        self.queue = set(pkg["queue"])
        self.pack_text = render_pack(pkg)

    def doc(self, doc_id: str) -> dict | None:
        return self.docs.get(doc_id)

    def row(self, doc_id: str, row_ref: str) -> str | None:
        return self.rows.get((doc_id, row_ref))

    def open_item(self, invoice_ref: str) -> dict | None:
        items = self.open_by_ref.get(invoice_ref, [])
        for item in items:
            if item["status"] == "open":
                return item
        return items[0] if items else None

    def quote(self, doc_id: str, row_ref: str, quote: str) -> QuoteResult:
        doc = self.docs.get(doc_id)
        if doc is None:
            return QuoteResult(False, f"unknown document {doc_id}")
        cleaned = _clean_quote(quote)
        normalized = _norm(cleaned)
        if len(normalized) < 12:
            return QuoteResult(False, "quote shorter than 12 characters", normalized)
        if row_ref:
            row_text = self.rows.get((doc_id, row_ref))
            if row_text is None:
                return QuoteResult(False, f"unknown row {doc_id}/{row_ref}", normalized)
            # The pack renders rows as "<row_ref>: <text>", so a verbatim copy
            # may carry the label; accept the row text or that exact line.
            haystacks = [
                _norm(row_text),
                _norm(self.row_lines[(doc_id, row_ref)]),
            ]
        else:
            haystacks = [_norm(self.doc_text[doc_id])]
        if not any(normalized in h for h in haystacks):
            return QuoteResult(False, "quote not found verbatim in cited text", normalized)
        if not _supports(doc, cleaned):
            return QuoteResult(
                False,
                "quote carries no amount, reference, or role term",
                normalized,
            )
        return QuoteResult(True, "", normalized)


def _supports(doc: dict, quote: str) -> bool:
    q = _norm(quote)
    if any(ch.isdigit() for ch in q):
        return True
    keys = []
    for value in doc.get("facts", {}).values():
        if isinstance(value, str):
            keys.append(value)
        elif isinstance(value, list):
            keys.extend(str(v) for v in value if isinstance(v, str))
    if any(_norm(k) and _norm(k) in q for k in keys):
        return True
    role_terms = (
        "invoice", "credit", "amend", "retry", "duplicate", "rate", "fx",
        "installment", "netting", "netted", "prior", "withhold", "behalf",
        "fee", "interest", "cleared", "settle", "payment",
    )
    return any(term in q for term in role_terms)


def render_doc_text(doc: dict) -> str:
    head = [
        f"=== DOC {doc['doc_id']} | {doc['doc_type']} ===",
        f"entity: {doc['entity']}",
        f"counterparty: {doc['counterparty']}",
        f"date: {doc['date']}",
    ]
    body = [f"{row['row_ref']}: {row['text']}" for row in doc["rows"]]
    return "\n".join(head + body)


def load(path: Path | str) -> tuple[dict, PackageIndex]:
    pkg = load_package(path)
    return pkg, PackageIndex(pkg)


def pack_text(path: Path | str) -> str:
    path = Path(path)
    if path.is_dir():
        path = path / "pack.txt"
    return path.read_text(encoding="utf-8")
