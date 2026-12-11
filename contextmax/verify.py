"""Deterministic citation validation and tie-out verification.

Savant proposes; this module decides what survives.  It never reads ground
truth.  It resolves every quoted span against the cited document row, checks
the signed contributions sum to the bank amount, and enforces the role-specific
facts (credit note, amendment, FX conversion, installment, entity note, prior
note, netting memo, rule).
"""

from __future__ import annotations

from datetime import date

from .pack import PackageIndex

TOL = 0.011


def _num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def verify(pkg: dict, raw: dict | list, *, drop_invalid: bool = True) -> dict:
    idx = PackageIndex(pkg)
    if isinstance(raw, dict):
        dispositions = raw.get("dispositions") or []
    else:
        dispositions = raw or []
    items: list[dict] = []
    valid: list[dict] = []
    rejected: list[dict] = []
    seen: set[str] = set()
    used_invoices: set[str] = set()
    citation_checks = 0
    citation_valid = 0

    for original in dispositions:
        disp = _normalise(original)
        issues: list[str] = []
        bid = disp["bank_line_id"]
        bl = idx.bank_lines.get(bid)
        if bl is None:
            issues.append(f"unknown bank line {bid}")
        elif bid not in idx.queue:
            issues.append(f"bank line {bid} is not in the open queue")
        if bid in seen:
            issues.append(f"duplicate disposition for {bid}")

        status = disp["status"]
        evidence = disp["evidence"]
        match_set = disp["match_set"]
        if status not in {"matched", "exception", "cleared"}:
            issues.append(f"invalid status {status!r}")
        if not evidence:
            issues.append("no evidence citations")
        if status == "matched" and not match_set:
            issues.append("matched disposition has an empty match set")
        if status != "matched" and match_set:
            issues.append(f"{status} disposition must have an empty match set")

        for ev in evidence:
            citation_checks += 1
            result = idx.quote(
                str(ev.get("doc_id", "")),
                str(ev.get("row_ref", "")),
                str(ev.get("quote", "")),
            )
            if result.ok:
                citation_valid += 1
            else:
                issues.append(
                    f"bad citation {ev.get('doc_id')}/{ev.get('row_ref')}: {result.detail}"
                )

        if bl is not None and status == "matched" and match_set:
            total = 0.0
            for entry in match_set:
                total += float(entry.get("amount", 0.0))
            if abs(total - bl["amount"]) > TOL:
                issues.append(
                    f"match sum {total:.2f} does not equal bank amount {bl['amount']:.2f}"
                )
            evidence_docs = {str(e.get("doc_id", "")) for e in evidence}
            for entry in match_set:
                doc_id = str(entry.get("doc_id", ""))
                if doc_id not in evidence_docs:
                    issues.append(f"match document {doc_id} has no evidence quote")
                issues.extend(_check_entry(idx, bl, entry, match_set))
            invoices = [
                str(e.get("doc_id", ""))
                for e in match_set
                if e.get("role") == "invoice"
            ]
            for ref in invoices:
                if ref in used_invoices:
                    issues.append(f"invoice {ref} was already used by another match")
            if not any(float(e.get("amount", 0.0)) > 0 for e in match_set):
                issues.append("matched disposition has no positive contribution")
            if issues:
                pass
            else:
                used_invoices.update(invoices)

        if issues:
            rejected.append(
                {
                    "bank_line_id": bid,
                    "issues": issues,
                    "status": status,
                    "match_set": match_set,
                    "evidence": evidence,
                    "reason": disp["reason"],
                    "raw": original,
                }
            )
            if drop_invalid:
                continue
        else:
            seen.add(bid)
        item = dict(disp)
        item["issues"] = issues
        items.append(item)
        if not issues:
            valid.append(item)

    checks = citation_checks
    return {
        "items": items,
        "valid": valid,
        "rejected": rejected,
        "citation_checks": checks,
        "citation_valid": citation_valid,
        "citation_validity_rate": (citation_valid / checks) if checks else None,
    }


def _normalise(disp: dict) -> dict:
    return {
        "bank_line_id": str(disp.get("bank_line_id", "")),
        "status": str(disp.get("status", "")),
        "match_set": list(disp.get("match_set") or []),
        "evidence": list(disp.get("evidence") or []),
        "reason": str(disp.get("reason", "")),
        "unknowns": list(disp.get("unknowns") or []),
        "confidence": str(disp.get("confidence", "")),
    }


def _check_entry(idx: PackageIndex, bl: dict, entry: dict, match_set: list[dict]) -> list[str]:
    issues: list[str] = []
    role = str(entry.get("role", ""))
    doc_id = str(entry.get("doc_id", ""))
    row_ref = str(entry.get("row_ref", ""))
    doc = idx.doc(doc_id)
    if doc is None:
        return [f"unknown match document {doc_id}"]
    if row_ref and idx.row(doc_id, row_ref) is None:
        issues.append(f"unknown match row {doc_id}/{row_ref}")
    try:
        amount = float(entry.get("amount", 0.0))
        source_amount = float(entry.get("source_amount", 0.0))
        fx_rate = float(entry.get("fx_rate", 0.0))
    except (TypeError, ValueError):
        return [f"non-numeric amount in {doc_id}"]
    if str(entry.get("currency", "")) != bl["currency"]:
        issues.append(
            f"match entry {doc_id} currency {entry.get('currency')!r} != bank "
            f"currency {bl['currency']!r}"
        )

    facts = doc.get("facts", {})
    invoices = [e for e in match_set if e.get("role") == "invoice"]
    invoice_refs = {str(e.get("doc_id", "")) for e in invoices}

    if role == "invoice":
        ref = str(facts.get("invoice_ref") or doc_id)
        item = idx.open_item(ref)
        if item is None:
            issues.append(f"invoice {ref} is not an open ledger item")
        else:
            if item.get("status") != "open":
                issues.append(f"invoice {ref} is not an open ledger item")
            elif item.get("entity") != doc.get("entity"):
                issues.append(f"invoice {ref} open item entity mismatch")
            if abs(float(facts.get("total", 0.0)) - float(item.get("amount", 0.0))) > TOL:
                issues.append(f"invoice {ref} open item amount mismatch")
        if facts.get("currency") != bl["currency"]:
            fx_entries = [e for e in match_set if e.get("role") == "fx"]
            if not fx_entries:
                issues.append(
                    f"invoice {ref} currency {facts.get('currency')} differs from bank "
                    "currency without an FX entry"
                )
            else:
                if source_amount <= 0:
                    issues.append(f"invoice {ref} missing source_amount for FX")
                if abs(source_amount - float(facts.get("total", 0.0))) > TOL:
                    issues.append(f"invoice {ref} source_amount mismatch")
                if fx_rate <= 0:
                    issues.append(f"invoice {ref} missing fx_rate")
                else:
                    if not any(
                        abs(_num(e.get("fx_rate")) - fx_rate) <= 1e-6
                        for e in fx_entries
                    ):
                        issues.append(
                            f"invoice {ref} fx_rate does not match the FX entry"
                        )
                    if abs(source_amount / fx_rate - amount) > 0.02:
                        issues.append(
                            f"invoice {ref} FX conversion {source_amount}/{fx_rate} "
                            f"!= {amount}"
                        )
        else:
            installment_context = amount == 0 and any(
                e.get("role") == "installment" for e in match_set
            )
            if not installment_context and abs(
                amount - float(facts.get("total", 0.0))
            ) > TOL:
                issues.append(f"invoice {ref} contribution {amount} != total")
        if doc.get("entity") != bl["entity"]:
            if not _has_entity_justification(match_set, bl, doc):
                issues.append(
                    f"invoice {ref} entity {doc.get('entity')} differs from bank "
                    "entity without an entity note or netting memo"
                )

    elif role == "credit_note":
        ref = str(facts.get("credit_note_ref") or doc_id)
        if amount >= 0:
            issues.append(f"credit note {ref} contribution must be negative")
        if abs(abs(amount) - float(facts.get("credit", 0.0))) > TOL:
            issues.append(f"credit note {ref} amount mismatch")
        if facts.get("status") == "applied":
            issues.append(f"credit note {ref} was already applied")
        related = str(facts.get("related_invoice", ""))
        if related not in invoice_refs:
            issues.append(f"credit note {ref} related invoice {related} not in match set")
        if facts.get("currency") != bl["currency"]:
            issues.append(f"credit note {ref} currency mismatch")
        for inv in invoices:
            inv_doc = idx.doc(str(inv.get("doc_id", "")))
            if inv_doc and inv_doc.get("entity") != doc.get("entity"):
                issues.append(f"credit note {ref} entity differs from its invoice")

    elif role == "amendment":
        ref = str(facts.get("amendment_ref") or doc_id)
        if amount == 0:
            issues.append(f"amendment {ref} adds no adjustment")
        if abs(amount - float(facts.get("delta", 0.0))) > TOL:
            issues.append(f"amendment {ref} delta mismatch")
        related = str(facts.get("related_invoice", ""))
        if related not in invoice_refs:
            issues.append(f"amendment {ref} related invoice {related} not in match set")
        if abs(
            float(facts.get("revised", 0.0))
            - float(facts.get("original", 0.0))
            - float(facts.get("delta", 0.0))
        ) > TOL:
            issues.append(f"amendment {ref} original/revised/delta inconsistent")
        if facts.get("currency") != bl["currency"]:
            issues.append(f"amendment {ref} currency mismatch")

    elif role == "fx":
        ref = str(facts.get("fx_ref") or doc_id)
        if amount != 0:
            issues.append(f"FX entry {ref} must have amount 0")
        if abs(fx_rate - float(facts.get("rate", 0.0))) > 1e-6:
            issues.append(f"FX entry {ref} rate mismatch")
        pair = str(facts.get("pair", ""))
        if not invoices:
            issues.append(f"FX entry {ref} has no invoice")
        else:
            inv_doc = idx.doc(str(invoices[0].get("doc_id", "")))
            if inv_doc:
                expected = f"{bl['currency']}/{inv_doc.get('facts', {}).get('currency')}"
                if pair != expected:
                    issues.append(
                        f"FX entry {ref} pair {pair} != bank/invoice {expected}"
                    )
        if not _date_near(doc.get("date", ""), bl.get("date", ""), 2):
            issues.append(f"FX entry {ref} date is not near the bank date")

    elif role == "installment":
        ref = str(facts.get("schedule_ref") or doc_id)
        if amount <= 0:
            issues.append(f"installment {ref} contribution must be positive")
        first = float(facts.get("first", 0.0))
        second = float(facts.get("second", 0.0))
        if abs(amount - first) > TOL and abs(amount - second) > TOL:
            issues.append(f"installment {ref} amount does not match either installment")
        related = str(facts.get("invoice", ""))
        if related not in invoice_refs:
            issues.append(f"installment {ref} invoice {related} not in match set")
        elif len(invoices) == 1 and str(invoices[0].get("doc_id", "")) != related:
            issues.append(f"installment {ref} invoice does not match the invoice entry")
        for inv in invoices:
            inv_doc = idx.doc(str(inv.get("doc_id", "")))
            if inv_doc and abs(float(facts.get("total", 0.0)) - float(
                inv_doc.get("facts", {}).get("total", 0.0)
            )) > TOL:
                issues.append(f"installment {ref} total differs from invoice total")

    elif role == "entity_note":
        ref = str(facts.get("note_ref") or doc_id)
        if amount != 0:
            issues.append(f"entity note {ref} must have amount 0")
        if str(facts.get("payer", "")) != bl["entity"]:
            issues.append(f"entity note {ref} payer is not the bank entity")
        if not invoices:
            issues.append(f"entity note {ref} has no invoice")
        else:
            inv_doc = idx.doc(str(invoices[0].get("doc_id", "")))
            if inv_doc and str(facts.get("payee", "")) != inv_doc.get("entity"):
                issues.append(f"entity note {ref} payee is not the invoice entity")
            if str(facts.get("invoice", "")) not in invoice_refs:
                issues.append(f"entity note {ref} invoice not in match set")

    elif role == "prior_note":
        ref = str(facts.get("prior_note_ref") or doc_id)
        if amount == 0:
            issues.append(f"prior note {ref} adds no adjustment")
        if abs(amount - float(facts.get("adjustment", 0.0))) > TOL:
            issues.append(f"prior note {ref} adjustment mismatch")
        if facts.get("status") != "active":
            issues.append(f"prior note {ref} is not active")
        related = str(facts.get("invoice", ""))
        if related not in invoice_refs:
            issues.append(f"prior note {ref} invoice {related} not in match set")
        for inv in invoices:
            inv_doc = idx.doc(str(inv.get("doc_id", "")))
            if inv_doc:
                expected_net = float(inv_doc.get("facts", {}).get("total", 0.0)) + amount
                if abs(float(facts.get("net", 0.0)) - expected_net) > TOL:
                    issues.append(f"prior note {ref} net does not equal invoice + adjustment")

    elif role == "netting_memo":
        ref = str(facts.get("memo_ref") or doc_id)
        if amount != 0:
            issues.append(f"netting memo {ref} must have amount 0")
        memo_refs = {
            str(x.get("ref", "")) for x in facts.get("invoices", []) if isinstance(x, dict)
        }
        if memo_refs != invoice_refs:
            issues.append(f"netting memo {ref} invoices do not match the match set")
        total = 0.0
        for inv in invoices:
            total += _num(inv.get("amount"))
        if abs(float(facts.get("total", 0.0)) - total) > TOL:
            issues.append(f"netting memo {ref} total does not equal invoice sum")
        entities = {str(x) for x in facts.get("entities", [])}
        if bl["entity"] not in entities:
            issues.append(f"netting memo {ref} does not include the bank entity")
        for inv in invoices:
            inv_doc = idx.doc(str(inv.get("doc_id", "")))
            if inv_doc and inv_doc.get("entity") not in entities:
                issues.append(f"netting memo {ref} does not include an invoice entity")

    elif role == "rule":
        ref = str(facts.get("rule_ref") or doc_id)
        if amount != 0:
            issues.append(f"rule {ref} must have amount 0")
        if facts.get("status") != "active":
            issues.append(f"rule {ref} is not active")
        if str(facts.get("counterparty", "")) != bl["counterparty"]:
            issues.append(f"rule {ref} scope does not match the counterparty")

    elif role == "remittance":
        ref = str(facts.get("remittance_ref") or doc_id)
        if amount != 0:
            issues.append(f"remittance {ref} must have amount 0")
        if str(facts.get("invoice", "")) not in invoice_refs:
            issues.append(f"remittance {ref} invoice not in match set")

    else:
        issues.append(f"unknown role {role!r}")
    return issues


def _has_entity_justification(match_set: list[dict], bl: dict, invoice_doc: dict) -> bool:
    # The authoritative payer/payee and memo checks are the entity_note and
    # netting_memo role checks.  This only decides whether a justification
    # document is present; an invalid one is rejected on its own checks.
    roles = {e.get("role") for e in match_set}
    return bool({"entity_note", "netting_memo"} & roles)


def _date_near(a: str, b: str, days: int) -> bool:
    try:
        da = date.fromisoformat(a[:10])
        db = date.fromisoformat(b[:10])
        return abs((da - db).days) <= days
    except (TypeError, ValueError):
        return False
