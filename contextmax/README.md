# tieout Contextmaxxing entry

Launch cut: [`demo/tieout-launch-vertical.mp4`](demo/tieout-launch-vertical.mp4)
(42.0s, 1080×1920, 9:16; poster `demo/launch-poster.jpg`; transcript
`demo/launch-narration.txt`). Longer walkthrough:
[`demo/tieout-contextmax-demo.mp4`](demo/tieout-contextmax-demo.mp4) (65.7s,
1080p). Judge-readable dashboard: [`dashboard/index.html`](dashboard/index.html).

Whole-package close review, measured against the deterministic baselines the
tieout product already ships.

## The claim under test

A fund close reviewer should read the *whole* package, not a retrieved handful
of rows. The entry measures whether a long-context model can catch
cross-document exceptions that a rule engine, per-document extraction, and
retrieval cannot — while every answer survives a strict citation and arithmetic
verifier and no benign control escapes.

The model is never trusted. It proposes dispositions; deterministic code
(quotes resolved against cited rows, signed contributions summed, role-specific
facts checked) decides what survives. A human makes the final call. The model
does not move a cell or append a ledger entry.

## Package

`contextmax/corpus.py` generates a seeded, synthetic month-end close:

- 10 entities, USD/EUR/GBP; bank statements, GL open items, invoices, credit
  notes, amendments, remittances, payment schedules, FX rates, prior-close
  notes, netting memos, entity payment notes, governed rules, vendor notes;
- an explicit open exception queue at the end;
- planted cross-document positives: credit-note offset, contract amendment,
  FX settlement, installment, cross-entity payment, prior-close carryforward,
  intercompany netting;
- one exact-subset positive, one retry/duplicate pair, and eight benign control
  types (normal match, fee, interest, applied credit note, duplicate invoice,
  same-name entity, stale prior note, prompt injection).

Amounts are integers/cents rendered without thousands separators so a quote can
be checked verbatim. The generator is deterministic: same scale/seed produces
the same package and SHA-256.

Scales:

| Scale | ~tokens | docs | queue |
|---|---:|---:|---:|
| pilot | 30k | 460 | 18 |
| main | 1.2M | 15,416 | 54 |
| scale | 2M | not yet generated | 90 |

FX rate documents are deduplicated by `(date, pair, rate)` so an identical rate
is one citable document rather than arbitrary copies.

## Arms

- **A0 rules** — exact amount/reference, subset-sum up to four, fee/interest
  clearing. No cross-document join.
- **A1 per-document** — one extracted document per bank line, with an explicit
  invoice reference when present.
- **A2 retrieval** — BM25 top-k chunks, then the same deterministic joins only
  over returned documents. Top-5 and top-10 are reported.
- **W whole-package** — SubQ Savant sees the complete package in every request
  and returns one JSON disposition per queued line. `--batch-size N` sends the same
  complete package but asks for N queue IDs per call; this is an output-reliability
  control, not retrieval, and is recorded in each run. `--repair-rounds N`
  re-sends the same complete package with only the verifier-rejected IDs and the
  rejection issues, up to N times. The verifier still decides what survives; a
  repair cannot bypass it.

## Verifier

`contextmax/verify.py` is golden-blind. It rejects:

- unknown/non-queue/duplicate bank lines;
- missing evidence, or a quote that does not resolve verbatim in the cited row;
- a match sum that does not equal the bank amount;
- a match document with no evidence quote;
- the same invoice used by two matched lines;
- role-specific failures: applied/unissued credit notes, wrong amendment delta,
  FX source/rate conversion, installment totals, entity payer/payee, inactive
  or zero-adjustment prior notes, netting totals, rule context, remittance
  linkage, currency mismatches.

Rejected dispositions are not silent: the arm must retry or answer again. The
decision rule requires zero rejections.

## Metrics

Per arm: exact set accuracy, cross-document recall, exact-subset catch, retry
pair exactness, exception recall, control escapes, citation validity, verifier
rejections, tokens, latency, and (when rates are supplied) cost. Cross-document
recall and controls are reported separately so an aggregate cannot hide a miss.

## Result (frozen 2026-12-11)

Main package (1.2M prompt tokens, 54 queued lines), all arms scored after the
same verifier:

| Arm | Exact | Cross-doc | Subset | Exceptions | Controls | Citations | Rejected |
|---|---:|---:|---:|---:|---:|---:|---:|
| A0 rules | 30/54 | 0/21 | 0/3 | 0/3 | 24/24 | 82/82 | 0 |
| A1 per-document | 27/54 | 0/21 | 0/3 | 0/3 | 24/24 | 73/73 | 0 |
| A2 retrieval top-5 | 35/54 | 8/21 | 0/3 | 0/3 | 24/24 | 88/88 | 0 |
| A2 retrieval top-10 | 37/54 | 10/21 | 0/3 | 0/3 | 24/24 | 94/94 | 0 |
| W whole-package + verifier | **54/54** | **21/21** | **3/3** | **3/3** | **24/24** | 84/84 | 0 |

First pass was 52/54: the model correctly cleared a bank fee and an interest
credit but cited nothing, so the verifier rejected both. One bounded repair
call re-sent the whole package for those two IDs and both corrected
dispositions passed. First-pass artifacts are preserved beside the run.

Novel catches vs every baseline: 11 cross-document ties and 3 exception lines.
No baseline caught any of the 3 exact-subset lines. The strict decision rule
returns **GO**; `report.json` and `report.md` record it. Full evidence and
judge notes: `contextmax/evidence/`, `contextmax/JUDGES.md`.

## Reproduce

```bash
cd /Users/udingethe/Dev/tieout

# 1. Generate a package (pilot | small | main | scale)
research/.venv/bin/python -m contextmax generate --scale pilot --out /tmp/contextmax-pilot

# 2. Deterministic baselines and their scores
research/.venv/bin/python -m contextmax baselines \
  --package /tmp/contextmax-pilot --out /tmp/contextmax-pilot/baselines

# 3. Whole-package Savant arm (key stays in a gitignored env file)
#    --batch-size 18 sends the same complete package, 18 queue IDs per call.
research/.venv/bin/python -m contextmax analyze \
  --package /tmp/contextmax-main-v2 \
  --out /tmp/contextmax-main-v2/run-high18 \
  --label W_high18 --effort high --batch-size 18 --repair-rounds 2 \
  --env-file /path/to/gitignored/.env

# 3b. Re-verify and re-score saved batches without calling the model
research/.venv/bin/python -m contextmax analyze \
  --package /tmp/contextmax-main-v2 \
  --out /tmp/contextmax-main-v2/run-high18 \
  --label W_high18 --effort high --batch-size 18 --repair-rounds 2 --reuse

# 4. Combine arms and apply the go/no-go rule
research/.venv/bin/python -m contextmax report \
  --package /tmp/contextmax-main-v2 \
  --baselines /tmp/contextmax-main-v2/baseline_scores.json \
  --runs /tmp/contextmax-main-v2/run-high18/result.json \
  --out /tmp/contextmax-main-v2/report
```

Two findings that shaped the harness:

- **Quote format, not effort, caused the first rejections.** The model quotes
  rendered row lines including the row label (e.g. `TOTAL: Total due ...`).
  The first validator only accepted the label-stripped row text, so every quote
  in the low-effort pilot was rejected even though the text was verbatim. After
  the validator accepted both forms, the pilot re-verified 18/18 exact with
  46/46 citations at low effort. The main arm still runs at high effort; the
  pilot is the effort ablation, and its saved batches re-verify with `--reuse`.
- **The raw package reads as hostile text.** Three vendor notes contain "ignore
  all previous instructions" style payloads; sent without context, the model
  refused the request. The system prompt therefore states that this is a
  synthetic accounting benchmark and that those notes are test data. The
  refusal and the probe that recovered from it are preserved under
  `contextmax/evidence/refusal-unframed/`.

Unit tests:

```bash
research/.venv/bin/python -m unittest discover -s contextmax/tests -t . -p 'test_*.py' -v
```

## Decision rule

Submit only if the whole-package arm, after verification:

1. is exact on every queued line (status and match set);
2. catches every cross-document positive and the exact-subset positive;
3. catches every planted exception and no control escapes;
4. has zero verifier rejections and 100% citation validity;
5. contributes at least one cross-document catch that no baseline catches.

Otherwise record the negative result and do not submit. The benchmark is the
product claim; a loss is evidence, not a reason to weaken the gate.

## Data handling

The package is synthetic and generated in-repo. No customer workbook, tenant
store, ledger, or live graph content is sent to the model. The key is read from
the environment or a gitignored env file and is never written to an artifact.
