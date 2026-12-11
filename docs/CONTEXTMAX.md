# Contextmaxxing opportunity — whole-package tie-out review

**Status:** implemented in `contextmax/` and measured 2026-12-11. This file is
the original opportunity plan, kept as written; current results, reproduce
commands, and judge notes live in [`contextmax/README.md`](../contextmax/README.md),
[`contextmax/JUDGES.md`](../contextmax/JUDGES.md), and
`contextmax/evidence/`. The contest gate below was applied without weakening it.
**Event:** [Subquadratic Contextmaxxing Competition](https://subq.ai/contextmax) ·
entries close **Tuesday 2026-12-15, 11:59pm PT** · Savant free window ends
**2026-12-13**.
**Likely prize fit:** Best Agent Workflow (primary); Best Document Intelligence
and Grand Prize if the package-scale comparison lands.

This is an additive workstream. Tieout's contract is unchanged: **every cell
tied to its source**, and a human decides. Savant is valuable only if it
strengthens the evidence path that feeds that decision. It does not become the
authority on whether a close is correct.

## Mission alignment

Tieout already enforces the right boundary:

- one evidence model — the cell, its current value, the proposed value, the
  reason, and the source rows;
- deterministic verification before any workbook is touched;
- an append-only ledger of what a human decided, when, and on what evidence;
- governed memory: correction → propose → validate → activate → revoke;
- no third path to change a workbook.

Savant fits upstream as a **batch whole-package review**: read the complete close
package once and surface the cross-document dependencies that per-document
extraction and retrieval miss. It may propose matches, exception explanations,
and rule candidates. It may not post, approve, or resolve anything.

## Why long context is load-bearing

A close exception is rarely explained by the row that raises it. It depends on:

- the invoice, credit note, and contract amendment that set the expected amount;
- remittance advice and emails that identify what a payment was for;
- duplicate or retried payments that differ only by reference format;
- prior-close notes that record why an item was left open;
- governed memory rules that apply to this counterparty or vendor;
- the full set of open items needed to find a subset that actually sums.

Retrieval can return the matched invoice and still miss the amendment, the
credit note, or the retry in another document. A whole-package pass is a
different operation: **global reconciliation over the complete evidence set**,
not a larger prompt over the same shortlist.

## The capability to add: whole-package tie-out review

### Input pack

Build a reproducible pack for one close package:

1. bank statement lines and remittance references;
2. GL / subledger open items with amounts, dates, and counterparties;
3. invoices, credit notes, and contract amendments where public or synthetic;
4. prior close notes and governed memory rules;
5. the current exception queue and any earlier decisions;
6. a manifest with hashes, sizes, provenance, and exclusion notes.

The pack must be public-safe: synthetic or published data only, no client
workbooks, credentials, or personal data.

### Savant output contract

Use strict JSON schema, not prose. Each proposal carries:

- `exception_id` and the candidate match set (document ids + row refs);
- the exact quoted span and document/row citation for every claim;
- the cross-document dependency chain in machine-readable form;
- a proposed rule candidate, if the exception generalises;
- explicit unknowns and what evidence would resolve them.

A proposal is invalid if its citations do not resolve. Citation validation is
deterministic and recorded in the task evidence bundle.

### Authority boundary

- Savant ranks and explains; the verifier decides whether a match ties.
- A proposed match becomes evidence only after the existing deterministic checks
  pass and a human approves it.
- A rule candidate enters memory only through the existing
  propose → validate → activate → revoke path.
- No model output moves a cell, a ledger entry, or a close state.

## Measurement plan

The contest's central question is whether this would work just as well on a
small-context model. Measure that directly.

### Primary corpus: seeded close package

A synthetic or public multi-entity close package at **0.5–2M tokens**, built
from the existing fixture machinery (`demo/build_fixtures.py`) and the
bank-reconciliation scenario already in `quantum_settlement/data/close_package.json`.
Planted exceptions with published ground truth, plus benign controls that must
not be flagged. The package is large enough that a 32k-context model cannot hold
it, and the exceptions depend on documents outside the row that raises them.

### Secondary check: SpreadsheetBench Verified 400

The existing `research/` harness already scores whole-workbook edits against
golden workbooks with LibreOffice recalculation. Use it as a transfer check on
cell-level tasks, not as the headline: single workbooks are small enough that a
small-context model can often read them, so they do not prove the long-context
claim.

### Arms

1. current rule engine / deterministic tie-out only;
2. per-document extraction;
3. retrieval over the package (chunked shortlist);
4. whole-package Savant review plus the existing verifier;
5. optionally Savant without the verifier, as an ablation — never as a product
   path.

### Metrics

- exception recall and precision against planted ground truth;
- exact match-set accuracy (all documents and rows, not just the sum);
- citation validity rate;
- false blocks on benign controls;
- retrieval-baseline misses caught by the whole-package pass;
- percentage of proposals rejected by citation validation or verification;
- input tokens, cached tokens, latency, output tokens, and cost;
- operator decisions and minutes in queue, from the existing close metrics.

The headline is not "Savant reads a spreadsheet." It is:

> **Whole-package review found reconciliations that depend on documents
> retrieval never returned, and every surviving finding tied deterministically.**

## Decision rule

Proceed only if a frozen comparison shows whole-package review catching
validated cross-document exceptions that the rule engine, per-document, and
retrieval arms miss, at 100% precision after verification, with zero control
escapes. If it merely restates the shortlist, or its citations cannot be
validated, record the negative result and do not submit.

## Demo narrative

A strong demo is an evidence-debugging story, not a chatbot:

1. show the package manifest: bank lines, open items, invoices, amendments,
   prior notes, token count;
2. run the retrieval baseline and show the shortlist it returns;
3. run the whole-package Savant pass;
4. highlight one exception that depends on a document outside the shortlist;
5. show the citation validator accepting or rejecting exact spans;
6. run the deterministic tie-out on the proposed match;
7. show the close desk: the cell, its source rows, the human decision, the
   ledger entry;
8. show a benign control that Savant did not flag.

The visual hero is the close desk and its evidence trail, not a model response
window.

## Implementation seams

Likely touch points, subject to normal design review:

- `harness/serializer.py` — deterministic package serializer with stable
  ordering, path/row delimiters, manifest hash, and token estimate;
- `harness/evidence.py` — carry Savant proposals as unverified evidence, not
  decisions;
- `harness/verifier.py`, `harness/exceptions.py` — execute the proposed match
  and rule checks; no new authority path;
- `harness/pipeline.py`, `harness/ledger.py` — attach the review to the existing
  close flow and ledger;
- `harness/memory_store.py` — rule candidates enter through the existing
  propose → validate → activate → revoke path;
- `demo/build_fixtures.py`, `quantum_settlement/data/close_package.json` —
  seeded package generator with ground truth and controls;
- `research/evaluate.py`, `research/sb.py`, `research/baseline/` — secondary
  SpreadsheetBench check and baseline arms;
- `close_keeper/app.py` — surface the review, citations, and verification state
  in the close desk;
- `scripts/` — Savant client, citation validator, comparison harness, and
  evidence bundle.

The Savant client can follow the same pattern already proven in Elcaro's
`swarm/savant.py`: SSE by default, usage and latency capture, key from the
environment only.

## Savant data-handling boundary

- Use public, synthetic, or explicitly approved close packages.
- Do not upload client workbooks, personal data, credentials, or private
  operational logs.
- Prefer extracted text and structured tables over file upload; SubQ file
  uploads persist until deleted.
- Record pack hashes and exclusion notes so reviewers can tell exactly what
  Savant saw.

## Contest packaging requirements if this becomes an entry

- public repository stays public until winners are announced;
- README explains precisely how Savant is used;
- demo video or screenshots included in the X post;
- X post tags `@subquadratic` and uses `#BuiltWithSavant` and `#contest`;
- entry form submitted separately;
- raw evidence preserved: model id, input and cached tokens, latency,
  structured output, citation validation, verifier outcome, baseline table;
- successful API calls, raw responses, usage logs, and demo footage captured
  before the free window ends on Dec 13.

## Timeline

| Day | Work |
|---|---|
| Dec 11 | Freeze the design; extend `build_fixtures.py` for a seeded package with planted exceptions and controls; write the Savant client and citation validator. |
| Dec 12 | First whole-package run; deterministic verifier arm; baseline table for rule engine, per-document, retrieval. |
| Dec 13 | Full comparison, repeats, freeze raw evidence; secondary SpreadsheetBench check on a stratified subset. |
| Dec 14–15 | Close-desk demo, video, README/JUDGES, X post, entry form. |

## Non-goals

- No "upload a workbook, ask questions" demo.
- No model-generated posting, approval, or ledger writes.
- No client or personal data in any pack.
- No small fixture presented as package scale.
- No claim that arithmetic verification alone proves a match is correct; the
  ground truth and provenance checks carry that weight.
- No weakening of the human decision, the ledger, or the governed-memory path.

## Relationship to current priorities

This is justified only where it strengthens the existing product: a batch
review at close that feeds the same evidence model and human queue. It is not a
parallel finance product, and it must not displace the close-desk work. If the
first comparison shows no material gain over the rule engine and retrieval,
record the negative result and stop.
