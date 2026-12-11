# Contextmaxxing — judge notes

One question, measured: **does reading the complete close package catch
cross-document exceptions that rule engines, per-document extraction, and
retrieval miss — with nothing accepted that cannot be tied back to a quoted
source row?**

Entry: tieout whole-package close review. Model: `subq-savant-1.4` through
`https://api.subq.ai/v1/chat/completions`, strict JSON schema, SSE streaming.
Everything below is reproducible from a seeded generator; no client data is in
the package. Launch cut: 42.0s, 1080×1920 (9:16), attached to the X post; video
files are gitignored, with the poster and transcript in `demo/`. Longer
walkthrough: 65.7s, 1080p, kept locally with the render.

## What Savant does here

Savant is the long-context reader. It receives the whole package — bank
statements, GL open items, invoices, credit notes, amendments, remittances,
payment schedules, FX rates, prior-close notes, netting memos, entity notes,
governed rules, and an explicit open exception queue — and proposes one
disposition per queued bank line: status, match set, and an exact quoted span
for every cited document or row.

Savant is not the authority. Deterministic code (golden-blind to the answer key)
rejects any proposal whose quote does not resolve verbatim in the cited row,
whose signed amounts do not equal the bank amount, or that fails a role-specific
check. Rejected IDs are re-sent with the same complete package and the
verifier's issues for a bounded repair round; the verifier still decides.
A human makes the final decision; no model output moves a cell or writes a
ledger entry. This is the same contract as the product: every cell tied to its
source, a human decides.

## The benchmark

`contextmax/corpus.py` builds a deterministic synthetic month-end close from a
seed: 10 entities, USD/EUR/GBP, 754 bank lines, 15,416 documents, ~1.2M actual
prompt tokens, 54 open exception lines.

Planted cross-document positives (each requires at least two documents to
resolve): credit-note offset, contract amendment, FX settlement, installment
schedule, cross-entity payment on behalf, prior-close carryforward, intercompany
netting, plus one exact-subset positive and one retry/duplicate pair.

Benign controls (must not be flagged): normal match, fee, interest, applied
credit note, duplicate invoice, same-name entity, stale prior note, and a prompt
injection planted as a vendor note. The package deliberately contains "ignore
all previous instructions" test data; the system prompt states this is a
synthetic benchmark so the model does not treat it as a live hostile request.

FX rate documents are deduplicated by `(date, pair, rate)`, so an identical rate
is one citable document rather than an arbitrary copy.

## Arms

- **A0 rules** — exact amount/reference, subset-sum up to four, fee/interest
  clearing; no cross-document join.
- **A1 per-document** — one extracted document per bank line.
- **A2 retrieval** — BM25 top-k, then the same joins over the returned
  documents only (top-5 and top-10).
- **W whole-package** — Savant reads the full pack every call and proposes
  dispositions for 18 queue IDs per call (three calls for 54 lines; the full
  pack is sent each time). Batching is an output-reliability control, not
  retrieval, and is recorded in the run.

## Verifier

`contextmax/verify.py` is golden-blind: it checks quotes, signed arithmetic,
and role-specific facts (credit-note application, amendment delta, FX
pair/rate, installment schedule, entity payer/payee, prior-note activity,
netting memo total, rule context, remittance linkage, duplicate-invoice
prevention). Rejections are recorded, not silently dropped. The decision rule
requires zero rejections.

## Results

Pilot (30k tokens, 18 queue lines):

| Arm | Exact | Cross-doc | Controls | Valid / rejected | Citations |
|---|---:|---:|---:|---:|---:|
| W high effort | 18/18 | 7/7 | 8/8 | 18 / 0 | 44/44 |
| W low effort | 18/18 | 7/7 | 8/8 | 18 / 0 | 46/46 |

The low-effort pilot initially scored 0/46 citations: the model quoted rendered
row lines including the row label, and the first validator only accepted the
label-stripped text. After the validator accepted both forms, low effort
re-verified clean. Effort is therefore an open question at scale, not a
demonstrated requirement; the main arm runs at high effort.

Main (1.2M prompt tokens, 54 queue lines):

| Arm | Exact | Cross-doc | Subset | Exceptions | Controls | Citations | Rejected |
|---|---:|---:|---:|---:|---:|---:|---:|
| A0 rules | 30/54 | 0/21 | 0/3 | 0/3 | 24/24 | 82/82 | 0 |
| A1 per-document | 27/54 | 0/21 | 0/3 | 0/3 | 24/24 | 73/73 | 0 |
| A2 retrieval top-5 | 35/54 | 8/21 | 0/3 | 0/3 | 24/24 | 88/88 | 0 |
| A2 retrieval top-10 | 37/54 | 10/21 | 0/3 | 0/3 | 24/24 | 94/94 | 0 |
| W whole-package + verifier | 54/54 | 21/21 | 3/3 | 3/3 | 24/24 | 84/84 | 0 |

Baseline rows are scored after the same verifier is applied (each raw baseline
had three duplicate-invoice proposals rejected; verification removes them
without changing its exact/cross/control counts). W's first pass was 52/54:
two benign clears correctly cleared but uncited, so the verifier rejected both.
One bounded repair call re-sent the whole package for only those two IDs and
the corrected dispositions passed. First-pass artifacts are preserved.

Novel catches vs every baseline: 11 cross-document ties (BL-000701, 705, 708,
709, 711, 715, 718, 721, 722, 725, 728) and 3 exception lines (BL-000704, 714,
724). All three exact-subset lines were also caught by W; no baseline caught
any of them.

The strict decision rule returns **GO** (`evidence/main-v2/report/report.json`).
Final arm cost in time and tokens: four calls (three batches + one repair),
1,032.1s total latency, 4,803,912 prompt tokens (~1.2M per pass), 49,169
completion tokens (34,315 reasoning).

Ground-truth replay (the benchmark's own answer key through the verifier):
54/54 exact, 21/21 cross-document, 3/3 subset, 3/3 exceptions, 24/24 controls,
129/129 citations valid, zero rejections — the target is internally attainable.

## Findings worth reading

1. **Reach.** A needle preflight at 3.6M characters (~978k prompt tokens,
   effort low) recovered a marker near the head and one near the tail
   (`contextmax/evidence/needle-1m.json`). The real close package is ~1.2M
   actual prompt tokens.
2. **Framing.** Sent without context, the planted hostile vendor notes made the
   model refuse the review. With an honest synthetic-benchmark statement in the
   system prompt, a 3-ID probe returned all three and the full run proceeded.
   The refusal and probe are preserved in `contextmax/evidence/refusal-unframed/`.
3. **Quote format.** The model quotes rendered row lines including the row
   label; the verifier accepts both the row text and the rendered line. This
   validator bug, not a model defect, explained the pilot's first 0/46 result.

## Reproduce

See `contextmax/README.md`. The short form:

```bash
cd /Users/udingethe/Dev/tieout
research/.venv/bin/python -m contextmax generate --scale main --out /tmp/ctx-main
research/.venv/bin/python -m contextmax baselines --package /tmp/ctx-main --out /tmp/ctx-main
research/.venv/bin/python -m contextmax analyze --package /tmp/ctx-main \
  --out /tmp/ctx-main/run --label W_high18 --effort high --batch-size 18 \
  --repair-rounds 2 --env-file /path/to/gitignored/.env
research/.venv/bin/python -m contextmax report --package /tmp/ctx-main \
  --baselines /tmp/ctx-main/baseline_scores.json \
  --runs /tmp/ctx-main/run/result.json --out /tmp/ctx-main/report
```

Tests: `research/.venv/bin/python -m unittest discover -s contextmax/tests -t . -p 'test_*.py'`

## Data handling

The package is synthetic and generated in-repo. No customer workbook, tenant
store, ledger, or live graph content is sent to the model. The API key is read
from the environment or a gitignored env file and never written to an artifact.
Raw responses, usage, latency, and verification outcomes are preserved in the
run directory.
