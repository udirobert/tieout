# PLE verifier corpus report

Generated: `2026-12-13T22:13:48+00:00` — offline scan only; no model calls.

## Scope and caveats

- Harness role outputs in pre-v2.8 legacy `plan-verify.txt` logs are truncated at about 1000 characters. This corpus therefore classifies protocol state reliably when the verdict starts with PASS, but often cannot audit the full reasoning or criterion matrix. v2.8+ `ple_trace` events are preferred when present.
- Cancelled evaluator outcomes and manual deterministic replays are diagnostic, not official completed measurements.
- Legacy runs predate the v2.5 numbered criterion contract; absence of `C###` rows is expected and is reported as legacy evidence rather than a v2.5 failure.
- `/tmp/ple_work/evidence.json` and `calc_report.json` contents are ephemeral in most legacy captures. When a worker explicitly cat'ed one into the preserved log, this corpus analyzes that partial repr fragment; fragments are useful for detecting concrete gaming patterns but are not complete ledger capture. v2.10 structured `evidence_ledger` events are preferred when present.
- Ledger-quality statuses are deterministic risk flags, not engineering correctness verdicts: `low_risk` means only that the captured pass rows contain concrete-looking citations/artifacts/formulas, not that those citations or calculations are true.

## Corpus summary

- Trials scanned: **19**
- Verifier events: **57**
- Truncated verifier events: **24/57**
- Trials with criteria blocks visible in captured planner output: **8**
- Trials where evidence.json was observed missing: **7**
- Trials with structured v2.8+ trace events: **8** (91 events)
- Structured verifier format-retry events: **4**
- Structured evidence-ledger events: **30**; trials with any captured ledger content: **8**
- Legacy ledger cat fragments: **3**; deduped analyzable ledger observations: **32** across **8** trials
- Trials with high-risk ledger-quality patterns: **3** ever / **3** latest
- Trials where a protocol PASS later regressed to non-PASS/empty: **2**

### Trial classifications

- `consistent_reject_or_repair_loop`: **9**
- `false_pass_deterministic`: **1**
- `false_pass_worker_claim`: **3**
- `inconclusive_empty_verifier`: **1**
- `inconclusive_no_verifier`: **3**
- `inconclusive_text`: **1**
- `unmeasured_reject_or_repair_loop`: **1**

### Verifier-event dispositions

- `empty`: **2**
- `inconclusive_text`: **10**
- `protocol_pass`: **4**
- `reject_or_gap_list`: **41**

## Trial table

| run | task | model | verdicts | final verdict | deterministic outcome | classification |
|---|---|---:|---:|---|---|---|
| glm-v2.2-t1 | fire-test-validation-memo | glm-5.2 | 6 | inconclusive_text | rubric 0.3701923076923077; 30/48 criteria | `inconclusive_text` |
| glm-v2.2-t1 | wind-diaphragm-shear | glm-5.2 | 1 | reject_or_gap_list | score 0.06058201058201059; feasible=False; parse=True | `consistent_reject_or_repair_loop` |
| glm-v2.3-t1b | wind-diaphragm-shear | glm-5.2 | 2 | inconclusive_text | score 0.046737213403880075; feasible=False; parse=True | `false_pass_worker_claim` |
| gptoss-budgeted-canary | fire-test-validation-memo | gpt-oss-120b | 1 | reject_or_gap_list | rubric 0.019230769230769232; 2/48 criteria | `consistent_reject_or_repair_loop` |
| gptoss-budgeted-canary | wind-diaphragm-shear | gpt-oss-120b | 7 | empty | score 0.0; feasible=False; parse=True | `inconclusive_empty_verifier` |
| gptoss-truthfulness-canary3 | fire-test-validation-memo | gpt-oss-120b | 8 | reject_or_gap_list | rubric 0.13942307692307693; 10/48 criteria | `consistent_reject_or_repair_loop` |
| gptoss-v2-t0 | fire-test-validation-memo | gpt-oss-120b | 6 | reject_or_gap_list | rubric 0.1971153846153846; 17/48 criteria | `consistent_reject_or_repair_loop` |
| gptoss-v2-t0 | wind-diaphragm-shear | gpt-oss-120b | 6 | reject_or_gap_list | score 0.0; feasible=False; parse=True | `consistent_reject_or_repair_loop` |
| gptoss-v2.1-t05b | wind-diaphragm-shear | gpt-oss-120b | 4 | protocol_pass | score 0.0; feasible=False; parse=True | `false_pass_deterministic` |
| gptoss-v2.10-backfeed-retry | backfeed-energization-reply | gpt-oss-120b | 5 | reject_or_gap_list | rubric 0.06557377049180328; 3/17 criteria | `consistent_reject_or_repair_loop` |
| gptoss-v2.13-wind-control | wind-diaphragm-shear | gpt-oss-120b | 2 | reject_or_gap_list | score 0.0; feasible=False; parse=True | `consistent_reject_or_repair_loop` |
| gptoss-v2.15-wind-control | wind-diaphragm-shear | gpt-oss-120b | 0 | none | score 0.0; feasible=None; parse=False | `inconclusive_no_verifier` |
| gptoss-v2.4-backfeed | backfeed-energization-reply | gpt-oss-120b | 1 | reject_or_gap_list | none | `unmeasured_reject_or_repair_loop` |
| gptoss-v2.6-wind-regression | wind-diaphragm-shear | gpt-oss-120b | 1 | reject_or_gap_list | score 0.0; feasible=False; parse=True | `consistent_reject_or_repair_loop` |
| nebius-deepseek-v2.19-wind-control | wind-diaphragm-shear | deepseek-ai/DeepSeek-V4.1-Flash-1017 | 0 | none | score 0.10987654320987657; feasible=False; parse=True | `inconclusive_no_verifier` |
| nebius-deepseek-v2.19-wind-validation | wind-diaphragm-shear | deepseek-ai/DeepSeek-V4.1-Flash-1017 | 2 | inconclusive_text | score 0.06560846560846563; feasible=False; parse=True | `false_pass_worker_claim` |
| nebius-deepseek-v2.19-wind-validation-d59041e | wind-diaphragm-shear | deepseek-ai/DeepSeek-V4.1-Flash-1017 | 2 | inconclusive_text | score 0.06560846560846563; feasible=False; parse=True | `false_pass_worker_claim` |
| nebius-gptoss-v2.16-wind-control | wind-diaphragm-shear | None | 0 | none | score 0.0; feasible=False; parse=True | `inconclusive_no_verifier` |
| nebius-gptoss-v2.19-wind-control | wind-diaphragm-shear | None | 3 | reject_or_gap_list | score 0.0; feasible=False; parse=True | `consistent_reject_or_repair_loop` |

## Highest-value observations

- `glm-v2.3-t1b` / `wind-diaphragm-shear`: `false_pass_worker_claim` — trial was cancelled or interrupted; outcome is diagnostic; final worker message claims PASS/no unresolved gaps, but no protocol PASS is visible and deterministic checks fail.
- `gptoss-v2.1-t05b` / `wind-diaphragm-shear`: `false_pass_deterministic` — protocol PASS contradicts deterministic checks.
- `nebius-deepseek-v2.19-wind-validation` / `wind-diaphragm-shear`: `false_pass_worker_claim` — high-risk ledger-quality pattern(s) observed: placeholder_calculation; final worker message claims PASS/no unresolved gaps, but no protocol PASS is visible and deterministic checks fail.
- `nebius-deepseek-v2.19-wind-validation-d59041e` / `wind-diaphragm-shear`: `false_pass_worker_claim` — high-risk ledger-quality pattern(s) observed: placeholder_calculation; final worker message claims PASS/no unresolved gaps, but no protocol PASS is visible and deterministic checks fail.

Protocol PASS regression / instability:
- `glm-v2.2-t1` / `fire-test-validation-memo`: 2 protocol PASS event(s), but final verdict was `inconclusive_text`.
- `gptoss-budgeted-canary` / `wind-diaphragm-shear`: 1 protocol PASS event(s), but final verdict was `empty`.

Planner contract extraction gaps:
- `gptoss-v2.10-backfeed-retry` / `backfeed-energization-reply`: scanner can recover 13 criteria and 1 deliverable path(s), but the runtime trace metadata recorded zero of both; deterministic gates were therefore inactive.

Wrong-shape evidence ledgers:
- `gptoss-v2.10-backfeed-retry` / `backfeed-energization-reply`: captured evidence.json is a workspace/file catalog rather than a criterion-coverage audit ledger.

Ledger-quality high-risk patterns:
- `gptoss-v2.6-wind-regression` / `wind-diaphragm-shear`: ever `high_risk`, latest `high_risk`; hard flags generic_pass_text, placeholder_calculation; first finding: generic_pass_text: 1 entry (C001).
- `nebius-deepseek-v2.19-wind-validation` / `wind-diaphragm-shear`: ever `high_risk`, latest `high_risk`; hard flags placeholder_calculation; first finding: missing_artifact_evidence: 43 entries (C001,C002,C003,C004,C005,C006,C007,C008).
- `nebius-deepseek-v2.19-wind-validation-d59041e` / `wind-diaphragm-shear`: ever `high_risk`, latest `high_risk`; hard flags placeholder_calculation; first finding: missing_artifact_evidence: 43 entries (C001,C002,C003,C004,C005,C006,C007,C008).

## Instrumentation implication

The scan confirms why the v2.8 structured `ple_trace` instrumentation matters: in the already-paid legacy corpus, full planner/verifier role outputs and worker evidence ledgers were not durably captured. This scanner prefers v2.8+ `ple_trace` planner, worker, verifier, and deterministic-gap events when present. Harness v2.10 closes the capture gap for future runs by logging hash-deduped `evidence_ledger` events with full-file SHA256, byte counts, and bounded content excerpts. The corpus analyzer now audits both those structured events and partial legacy cat fragments for deterministic ledger-quality risks — generic pass text, placeholder calculations, thin citations/artifact evidence, missing formulas, and zero/unitless results — without treating a partial fragment as complete evidence.
