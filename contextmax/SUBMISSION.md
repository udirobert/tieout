# Contextmaxxing submission pack (pre-flight, nothing posted)

Deadline **2026-12-15 11:59pm PT**. Requires a **public repo**, an **X post**
tagging `@subquadratic` with `#BuiltWithSavant #contest`, and the **entry form**.
This file prepares every field; do not post or submit until the owner says go.

## Entry form fields (exact labels from subq.ai/contextmax)

| Field | Value |
|---|---|
| First name | Quincy |
| Last name | _(owner)_ |
| Email | _(owner)_ |
| Country of residence | _(owner)_ |
| Project name | tieout — whole-package close review |
| Short description (≤500 chars) | `tieout gives SubQ Savant an entire synthetic fund close — 15,416 documents, 754 bank lines, ~1.2M prompt tokens — in one context, then accepts a disposition only if every quoted span resolves in the cited row and the signed amounts tie. On a seeded benchmark, whole-package review tied 21/21 cross-document exceptions (rules 0/21, per-document 0/21, retrieval top-10 10/21) with 0/24 benign controls flagged and 0 verifier rejections. Savant proposes; deterministic code and a human decide.` (490 chars, fits) |
| Public repo link | `https://github.com/udirobert/tieout` — **must be public before submitting** |
| Link to X post | _(after posting)_ |
| 18+ / rules checkbox | owner confirms |

## X post (main, ≤280 chars)

```
Pointed @subquadratic Savant at an entire 1.2M-token fund close — no chunking, no RAG.

It tied 21/21 cross-document exceptions that rules and retrieval missed. Every quote verified against its source row. 0/24 benign controls flagged.

#BuiltWithSavant #contest
```

Repo link goes in the post (X counts links as 23 chars; the draft is ~270 with it,
verify before posting). Alternative shorter opener if needed:

```
1.2M tokens. A whole fund close. No chunking, no RAG.

@subquadratic Savant found 21/21 cross-document ties that rules and top-10 retrieval missed — every quote verified against the cited row, zero false alarms on 24 controls.

#BuiltWithSavant #contest
```

Thread (optional, for the Most Viral angle):

1. Hook post above.
2. "The hard part isn't reading 1.2M tokens. It's refusing to trust what comes
   back. Savant proposes a match set and an exact quote per document; a
   golden-blind verifier resolves each quote in the cited row, sums signed
   contributions, and checks role-specific facts (FX pair/rate, installment
   schedule, entity payer). First pass rejected two uncited clears; one bounded repair fixed both, and the final run kept 54 of 54."
3. "Retrieval didn't just miss one document — it missed 11 of 21 cross-document
   ties even at top-10. A tie lives across the invoice, the credit note, the
   amendment, the prior-close note. No shortlist contains all of them."
4. Link to repo + JUDGES.md + one screenshot of the dashboard.

## Demo storyboard (~60s, screen recording)

Needs owner approval to launch a browser/recording (Playwright is paused).

1. Title card: "1.2M tokens. 54 exceptions. No chunking."
2. Dashboard header: 15,416 docs, 754 bank lines, 1,200,965 prompt tokens per pass, model
   `subq-savant-1.4`, high effort.
3. Comparison table: rules 30/54, per-document 27/54, retrieval top-10 37/54,
   whole package 54/54 — pause on the cross-document row (0 / 0 / 10 / 21).
4. Worked example (BL-000701 or selected): bank line, retrieval returned
   nothing, whole-package match set, three exact quotes beside their source rows.
5. Verifier badge: 54/54 accepted, 84/84 citations valid, 0 rejections. First pass was 52/54; one repair call fixed the two uncited clears.
6. Control card: duplicate invoice not flagged.
7. Close: "Savant proposes. Deterministic checks decide. A human signs."

Capture from `contextmax/dashboard/index.html` (self-contained, no server) plus a
terminal replay of `python -m contextmax report`.

## Pre-submit gates

- [x] main-v2 run passes the strict decision rule (report.json says GO)
- [x] evidence frozen with SHA256SUMS
- [x] README reproduce commands match the frozen package
- [ ] repo is public and contains no secrets (check `.env` is ignored)
- [ ] X post includes repo link + demo, tags `@subquadratic`,
      `#BuiltWithSavant`, `#contest`
- [ ] form short description ≤500 chars
- [ ] owner confirms identity fields, eligibility, and posting time

## Fees

None. Entry is free; Savant free window ends 2026-12-13, so capture any
remaining runs before then.
