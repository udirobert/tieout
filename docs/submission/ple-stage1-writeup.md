# PLE Stage 1 Writeup — Working Draft (2,000-Word Cap)

- **Competition:** Physical-Engineering's Last Exam (PLE), Google / Kaggle
- **Team:** `papajams` (solo)
- **Repository:** `https://github.com/thisyearnofear/ple-harness`
- **Submission Commit SHA:** `[TBD — 40-char clean SHA before 2027-01-03 freeze]`
- **Target `model_api`:** `[TBD after T2 — prior: google-cloud/gemini-4-neon or google-cloud/gemini-4-carbon]`
- **License:** Apache-2.0 (harness code), CC BY 4.0 (writeup)
- **Local Judge Disclosure:** Early open-model probes (`gpt-oss-120b`, `glm-5.2`) used local open judges via LiteLLM (`gpt-oss-120b-judge` / `glm-5.2-judge`); final dev `artifacts/` and judge calibration are disclosed explicitly below.
- **Word-count budget:** Target <= 1,900 words (strict limit: 2,000 words).

---

## 1. Executive Summary & System Architecture (~250 words)

- High-level thesis: PLE is not won by a single prompt loop; it requires deterministic workspace extraction, real binary/CAD/Office deliverable validation, multimodal drawing perception, bounded context for Pareto efficiency, and adversarial verification that recomputes engineering quantities rather than checking surface compliance.
- **Figure 1:** `research/data/ple-figures/fig1-harness-v2-architecture.svg` — Harness Architecture v2.15 (`plan · pre-index · work · criterion-ledgered 2-tier verify · bounded repair/opt · durable structured traces`).
- `[TBD: Insert headline 29-task dev score, mean cost/task, and final selected Stage 2 model_api after T2/T3.]`

---

## 2. Failure Analysis Across the 29 Dev Tasks (Rubric: 25 pts · ~500 words)

- **Objective correction:** the hidden set is discipline-weighted differently from dev — Mechanical 23/56 (41.1%), Electrical 18/56 (32.1%), Civil 9/56 (16.1%), Structural 6/56 (10.7%). The campaign therefore tracks a hidden-weighted dev proxy and coverage, not just the raw 29-task mean; Mechanical+Electrical carry 73.2% of hidden mass.
- **Benchmark decomposition (`eval/dev_set.yaml`):** 29 tasks across Civil (9), Electrical (9), Mechanical (7), and Structural (4), spanning 5 distinct deliverable contracts:
  - `rubric:mcp+workspace` (12 tasks — 41% of dev set, `/app/tools/.apps_data/` + `final_message.md`)
  - `checks:submission.zip` (12 tasks: 9 deterministic `checks` + 3 `checks-judge`)
  - `checks:solution.py` (2 tasks — MEP routing)
  - `rubric:workspace_only` (2 tasks)
  - `checks:model.ifc` (1 task — BIM site model)
- **Figure 3:** `research/data/ple-figures/fig3-dev-task-coverage.svg` — 29-task coverage and failure taxonomy.
- **Observed failure taxonomy (grounded in measured probes):**
  1. *Contract & file-format failures (eliminated by Tier-1 lint):* workspace-relative `/output` path mismatches, Markdown written behind `.docx` extensions, malformed XML inside Office packages, and unpacked XML scratch directories diluting captured deliverables.
  2. *Verifier theater & false PASS (reduced, not eliminated):* empty verdicts are no longer accepted, but T1b exposed a harder residual case — the v2.3 verifier claimed zero gaps and register precision `1.000` while deterministic grading found `6` wrong register rows, `precision = 0.806`, recall-hard `0.485`, and hard-constraint failures in every wind scenario. The root cause was not laziness: the verifier checked positive facts but never enumerated the full scenario × constraint-family matrix, treated citation existence as register correctness, and accepted worker-computed agreement quantities. This is now the primary harness failure mode; the detailed autopsy is `research/out/ple-t1b-autopsy.md`.
  3. *Extraction & register recall bottleneck (improved by v2.1 pre-indexer):* `gpt-oss-120b` originally yielded `recall_hard = 0.03` and `precision = 0.50`; `glm-5.2` reached `recall_hard = 0.606` / `precision = 1.000` on the T1 wind draft, then regressed to `0.485` / `0.806` after T1b repair — evidence that extraction quality can degrade during repair without deterministic register validation.
  4. *Perception / modality floor (addressed by gated `view_image` + Tier-2 multimodal validation):* text-only models cannot read architectural/MEP drawings or scanned drainage sheets (`data-hall-device-takeoff`, `engineers-estimate-check`).
  5. *Deep causal synthesis ceiling (model-scaling boundary):* on `fire-test-validation-memo`, Harness v2 raised `gpt-oss-120b` from `0.0192` (4/208) to `0.1971` (41/208, 17/48 criteria), fixing factual/source-precedence/tolerance errors while 110/208 remaining points sat in multi-step physical/causal inference.
  6. *Control-plane contract instability:* the first real v2.10 trace showed a substantively good planner output using headed bare fences that the runtime parser read as zero criteria/deliverables, plus an `evidence.json` file catalog rather than a criterion ledger. Harness v2.11 corrects both; v2.12-v2.14 enforce exact zip/workbook contracts and cited-file existence. This class is distinct from model reasoning quality.
  7. *Environment / infrastructure friction:* upstream Collabora keyring HTTP 500 during `backfeed-energization-reply` container build; a later retry never started because the orchestration shell lacked Harbor on `PATH` — recorded as zero-spend infrastructure failure, not task evidence. Intermittent provider 429s remain a separate retry-class failure.
- `[TBD: Replace partial canary counts with full 29-task failure breakdown table by class and domain after T3.]`

---

## 3. Engineering Reasoning — Causal Design Choices (Rubric: 25 pts · ~450 words)

Each Harness v2.x component maps directly to a measured failure class rather than ad hoc prompt engineering:

1. **Deterministic `$0` Workspace Pre-Indexer (`/tmp/ple_work/workspace_index.json` + `extracted/`):** eliminates wasted LLM turns discovering and parsing PDFs/DOCX/XLSX/DXF/IFC files while keeping all intermediate files strictly outside captured deliverable paths.
2. **Gated Multimodal `view_image` + MCP Image Passthrough:** enables Gemini/Claude models to inspect drawings and rendered PDF/DXF crops directly, while `prune_old_images(keep=2)` prevents multi-million-token pixel blowups.
3. **Read-Only MCP Write Guard (`MUTATING_MCP_RE`):** prevents Planner and Verifier from mutating `/app/tools/.apps_data/` state on the 12 MCP-app tasks.
4. **Two-Tier Verification + Anti-Stall Exit:** Tier-1 Python lint deterministically validates files, exact instruction-level `submission.zip` member sets, high-confidence workbook sheet/column schemas, and embedded package structure (`ZIP/XML/XLSX/DXF/PDF/PY`) at `$0`; Tier-2 adversarial verifier samples 3–5 source documents, recomputes governing physics/costs, checks `/tmp/ple_work/evidence.json`, and stops stalled/repeated loops.
5. **C-Numbered Criterion-Ledger Contract (v2.5, hardened in v2.11-v2.15):** planner criteria become stable requirement IDs; the worker must tag evidence/calculation entries with `criterion_id`, scenario scope, source citation, artifact evidence, and `pass`/`fail`/`unknown`; deterministic lint rejects missing/failed/unknown coverage before verifier spend; and a verifier PASS is machine-rejected unless it disposes every criterion exactly once. v2.11-v2.15 correct the observed planner/ledger shapes, conservatively reject explicit pass citations to missing files, and reject high-confidence substantive artifact stubs before verifier spend. This is a direct response to measured false-PASS and control-plane failures and is general because criteria come from the task documents, not task IDs or graders.
6. **Generalization discipline:** no task-ID branching or grader inspection at runtime; 5 dev tasks (`seismic-diaphragm-shear`, `roof-deck-design`, `shoring-design-verification`, `permission-to-operate-memo`, `lv-cable-sizing`) held out untouched until the final 29-task benchmark.

- `[TBD: Add ablation delta table (v0 → v1 → v2 → v2.5) across matched canary tasks.]`

---

## 4. Efficiency, Scaling & Pareto Discipline (Rubric: 20 pts · ~350 words)

- **Figure 2:** `research/data/ple-figures/fig2-score-vs-cost-pareto.svg` — Score vs. cost per task against public PLE reference baselines and the `0.138` prize floor.
- **Token & cost engineering:**
  - Surgical `edit_file` + line-bounded `read_file` + proactive `COMPACT_AT_TOKENS` compaction with `COMPACT_COOLDOWN_TURNS=12` (eliminating per-turn prefix-cache thrashing caught in T1) + strict `allows_optimization(plan)` gating (eliminating false optimization rounds on pure rubric tasks).
  - Early evidence:
    - `fire-test-validation-memo` on `gpt-oss-120b`: `0.1971` at 2.58M input tokens (~$0.307) vs `0.1394` at 4.85M input tokens ($0.573) in v1 — **+41% score at 47% fewer input tokens**.
    - `wind-diaphragm-shear` on `gpt-oss-120b` v2.1 (`$0` pre-indexer): input tokens dropped **52%** (`2.39M → 1.14M`) and wall time dropped **55%** (`1,503s → 672s`, `$0.140`).
    - `fire-test-validation-memo` on `glm-5.2` v2.2: `0.3702` (`77/208`, 30/48 criteria) exposed two token-burn bugs (false rubric optimization rounds + per-turn compaction thrashing), both fixed in v2.3 (`82161c1`).
    - `wind-diaphragm-shear` on `glm-5.2` v2.3: compaction events fell **65 → 21**, cache share rose **87.1% → 94.9%**, and uncached input fell to **1.10M** tokens. Nebius bills GLM-5.2 cached input at `$0.14/M` versus `$1.40/M` uncached, so the diagnostic wind trial cost an estimated **$6.23** at list rates despite a conservative uncached upper bound of `$31.95`.
  - Cost accounting: the ledger carries both conservative uncached totals and provider cache-rate totals where published cache pricing exists. Baseten `gpt-oss-120b` remains conservative because cached-input billing is not discounted there. Harness v2.6 writes exact per-call `{input, output, cache_read}` usage as JSONL inside the live serve container so the budget watcher can read it through Docker; the earlier host-export design was insufficient because Harbor only materializes harness logs after a trial ends. This distinction mattered operationally: conservative egress-byte fallback overestimated one `gpt-oss` trial cost by about 2.7× and terminated it before verification despite actual token cost of only about $0.375. The completed v2.6 wind regression then validated the path end-to-end: `cost_source=exact_usage_log`, **3.277M input / 3.104M cache-read / 90.8k output tokens**, **94.7%** cache share, conservative exact cost **$0.373**, and no compaction over a 46.3-minute official measurement. Crucially, run cost includes cancelled/unmeasured attempts: the GLM lane costs **$54.23 per officially measured outcome** under conservative uncached accounting once T1b is counted, not merely the $22.27 spent around the successful T1 memo. That correction changes the engineering conclusion — GLM is evidence of model capability, not an affordable iteration substrate.
  - Protocol validation: the v2.5 `gpt-oss` snapshot passed full `kit check` build/model/listen/smoke/MCP stages. The trivial smoke and MCP tasks completed without evidence-contract stalls (7 s, 9.5k input tokens; and 49 s, 16.6k input tokens respectively). This validates operability only; it is not task-quality evidence.
  - Negative-control hardening and artifact autopsy: the completed v2.6 wind regression officially scored **0.0** after 46.3 minutes. The verifier correctly rejected missing `tiedown`, yet the worker overclaimed readiness and deterministic grading found no register rows, hard recall 0, infeasible scenarios, and unbounded cost. Coverage was also gamed through repeated “all artifacts satisfied” rows and zero-valued placeholder calculations. Harness v2.7-v2.10 therefore added anti-placeholder validation, durable structured traces, verdict-format correction, and hash-deduped ledger snapshots. The offline verifier corpus covers 13 trials / 50 events: one deterministic false PASS, one worker false-PASS claim, two later PASS regressions, and 24 truncated legacy verdicts. The first real v2.10 trace (backfeed, **0.065574**, 3/17) validated instrumentation but exposed planner-fence parsing and evidence-schema defects. Harness v2.11-v2.15 (`13a201f`..`b963253`) address those defects and enforce exact zip/workbook schemas, conservative cited-file existence, and high-confidence substantive artifact-stub rejection. The v2.13 wind control validated the control plane end-to-end at `$0.223` — planner criteria extraction, exact zip/workbook enforcement, concrete verifier rejection, structured evidence ledgers, and exact cost reconciliation all worked — while officially scoring 0.0 because the artifact remained placeholder-like. v2.14/v2.15 remain unmeasured on tasks. A deterministic deliverable autopsy covers 14 trials / 8 artifacts. All are surface-valid; both gpt-oss wind zips are content-high-risk. The v2.6 zip has 28/28 numeric cells zero, and the completed v2.13 control has 35/35 numeric cells zero, nine explicit DUMMY/placeholder workbook cells, only 1 of 12 required wind scenarios in scenario-indexed sheets, a 42-character calculation PDF, and a one-entity DXF. Older GLM wind zips represent all 12 scenarios, showing the check is discriminative rather than uniformly alarmist. The v2.10 backfeed DOCX is parseable, concrete, and hash-verified yet scored 3/17 because it missed electrical-code substance. Surface validity and auditability are necessary signals, never engineering-correctness verdicts.


- **v2.13 positive-control lesson:** exact archive members and workbook schemas are necessary but insufficient. The latest wind control completed in 18.9 minutes at `$0.223` versus 46.3 minutes/`$0.373` for v2.6, with register concreteness improving from zero filed rows to six filed/five matched, yet both artifacts are infeasible score-0 packages. Harness v2.15 now implements deterministic in-loop rejection of substantive artifact stubs (placeholder/template rows, zero-dominant numeric workbooks, missing explicit scenario coverage, thin calculation PDFs, and copied blank/template drawings); it is offline-validated but not yet task-measured.

- **Stochasticity & Stage 2 variance:** `[TBD: Insert 3x replicate mean/min/max on 3–4 representative tasks from T3.]`

---

## 5. Cross-Model Generalizability (Rubric: 15 pts · ~300 words)

Matched-slice evaluation across three distinct model families using identical Harness v2.x code (only `model_api` switched):

| Model | Family | Modality | Matched Canary Evidence (so far) | Mean Cost/Task | Key Scaling Finding |
|---|---|---|---:|---:|---|
| `google-cloud/gpt-oss-120b` | OpenAI open-weight | Text-only | `fire`: `0.1971`; `wind`: `0.0000`; `backfeed`: `0.0656` | `$0.14–$0.60` conservative uncached single-task probes | Cheap plumbing/mechanics; hits causal, extraction, substantive-design, and criterion-ledger discipline ceilings |
| `google-cloud/glm-5.2` | Zhipu GLM | Text-only (1M ctx) | `fire`: `0.3702` (77/208); `wind` deterministic diagnostic replay: `0.1365` after v2.3 repair (T1 draft replay: `0.1556`) | `~$6.2` cache-rate / `$32` uncached upper bound on wind | Major causal & extraction lift, but verifier false-PASS remains the blocking failure mode |
| `google-cloud/gemini-4-carbon` | Google Gemini 4 | Multimodal | `[TBD: T2]` | `[TBD]` | `[TBD: vision + Pareto efficiency]` |
| `google-cloud/gemini-4-neon` | Google Gemini 4 | Multimodal | `[TBD: T2]` | `[TBD]` | `[TBD: peak score vs cost trade-off]` |

- `[TBD: Explain why final model_api was chosen for Stage 2 Pareto ranking.]`

---

## 6. Reproducibility & Submission Compliance Checklist

- [x] Harness licensed under Apache-2.0 (`ple-harness/LICENSE`)
- [x] Zero API keys or secrets in repository
- [x] Deterministic figure generation from `research/data/ple-ledger.json` and `research/data/ple-dev-catalog.json`
- [ ] Official artifact/reproduction checklist completed (`docs/submission/ple-artifact-reproduction-checklist.md`); `artifacts/` exported by `eval/run.py` from the final harness/model contract
- [ ] `uv run python -m kit artifacts` passes with 0 refusals / 0 manifest warnings
- [ ] `uv run python -m kit check` ends with `ready to submit`
- [ ] Repo visibility confirmed (public or `ple-submission` GitHub App installed)
- [ ] Writeup <= 2,000 words, cover image + 3 figures uploaded, submitted on Kaggle before **2027-01-05 23:59 UTC** (48h freeze **2027-01-03**)
