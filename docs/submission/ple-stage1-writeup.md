# PLE Stage 1 Writeup — Working Draft (2,000-Word Cap)

- **Competition:** Physical-Engineering's Last Exam (PLE), Google / Kaggle
- **Team:** `papajams` (solo)
- **Repository:** `https://github.com/thisyearnofear/ple-harness`
- **Submission Commit SHA:** `[TBD — 40-char clean SHA before 2027-01-03 freeze]`
- **Target `model_api`:** `[TBD — public prior: google-cloud/gemini-4-hydrogen for Pareto value; google-cloud/gemini-4-carbon or google-cloud/gemini-4-neon for higher score]`
- **License:** Apache-2.0 (harness code), CC BY 4.0 (writeup)
- **Generation/Judge Disclosure:** Open-model probes used LiteLLM open judges (`gpt-oss-120b-judge` / `glm-5.2-judge`). Staff clarified that local/personal-model artifact generation plus a different final sponsored `model_api` is valid when documented; the final writeup must state artifact-generation model(s), judge setup, harness version(s), and the Stage-2 target `model_api` explicitly.
- **Word-count budget:** Target <= 1,900 words (strict limit: 2,000 words).

---

## 1. Executive Summary & System Architecture (~250 words)

- High-level thesis: PLE is not won by a single prompt loop; it requires deterministic workspace extraction, real binary/CAD/Office deliverable validation, multimodal drawing perception, bounded context for Pareto efficiency, and adversarial verification that recomputes engineering quantities rather than checking surface compliance.
- **Figure 1:** `research/data/ple-figures/fig1-harness-v2-architecture.svg` — Harness Architecture v2.23 (`plan · pre-index · work · criterion-ledgered 2-tier verify · anti-stall structural/advisory repair control · planner-artifact reuse · one-hour bounded dev allocation · durable structured traces`).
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
  6. *Control-plane contract instability:* the first real v2.10 trace showed a substantively good planner output using headed bare fences that the runtime parser read as zero criteria/deliverables, plus an `evidence.json` file catalog rather than a criterion ledger. Harness v2.11 corrects both; v2.12-v2.15 enforce exact zip/workbook contracts, cited-file existence, and substantive-stub rejection. The v2.15 wind control exposed a distinct control-loop failure: six deterministic lint rounds consumed every control round, so the adversarial verifier ran zero times. Harness v2.16 bounded deterministic repair and flagged header-only contracted worksheets; its wind control then produced a parseable artifact reaching seven deterministic scenario simulations in 257 s at `$0.330`, but semantic citation disagreements were still misclassified as hard structural failures and starved the verifier. Harness v2.18 therefore separates objective structural lockouts from advisory semantic/ledger quality gaps, and v2.19 stops deterministic repair immediately when the lint signature repeats unchanged. This class is distinct from model reasoning quality.
  7. *Environment / infrastructure friction:* upstream Collabora keyring HTTP 500 during `backfeed-energization-reply` container build; a later retry never started because the orchestration shell lacked Harbor on `PATH` — recorded as zero-spend infrastructure failure, not task evidence. Intermittent provider 429s remain a separate retry-class failure.
- `[TBD: Replace partial canary counts with full 29-task failure breakdown table by class and domain after T3.]`

---

## 3. Engineering Reasoning — Causal Design Choices (Rubric: 25 pts · ~450 words)

Each Harness v2.x component maps directly to a measured failure class rather than ad hoc prompt engineering:

1. **Deterministic `$0` Workspace Pre-Indexer (`/tmp/ple_work/workspace_index.json` + `extracted/`):** eliminates wasted LLM turns discovering and parsing PDFs/DOCX/XLSX/DXF/IFC files while keeping all intermediate files strictly outside captured deliverable paths.
2. **Gated Multimodal `view_image` + MCP Image Passthrough:** enables Gemini/Claude models to inspect drawings and rendered PDF/DXF crops directly, while `prune_old_images(keep=2)` prevents multi-million-token pixel blowups.
3. **Read-Only MCP Write Guard (`MUTATING_MCP_RE`):** prevents Planner and Verifier from mutating `/app/tools/.apps_data/` state on the 12 MCP-app tasks.
4. **Two-Tier Verification + Anti-Stall Exit:** Tier-1 Python lint deterministically validates files, exact instruction-level `submission.zip` member sets, high-confidence workbook sheet/column schemas, and embedded package structure (`ZIP/XML/XLSX/DXF/PDF/PY`) at `$0`; Tier-2 adversarial verifier samples 3–5 source documents, recomputes governing physics/costs, checks `/tmp/ple_work/evidence.json`, and stops stalled/repeated loops.
5. **C-Numbered Criterion-Ledger Contract (v2.5, hardened in v2.11-v2.19):** planner criteria become stable requirement IDs; the worker must tag evidence/calculation entries with `criterion_id`, scenario scope, source citation, artifact evidence, and `pass`/`fail`/`unknown`; deterministic lint rejects missing/failed/unknown coverage before verifier spend; and a verifier PASS is machine-rejected unless it disposes every criterion exactly once. v2.11-v2.19 correct the observed planner/ledger shapes, conservatively reject explicit pass citations to missing files, reject high-confidence substantive artifact stubs, require contracted one-row-per worksheets to contain data rows, bound deterministic repair, stop repeated lint repairs as stalls, hard-lock only persistent objective structural failures, and pass residual semantic/ledger concerns to the adversarial verifier as untrusted context rather than letting them starve verification. This is a direct response to measured false-PASS and control-plane failures and is general because criteria come from the task documents, not task IDs or graders.
6. **Generalization discipline:** no task-ID branching or grader inspection at runtime; 5 dev tasks (`seismic-diaphragm-shear`, `roof-deck-design`, `shoring-design-verification`, `permission-to-operate-memo`, `lv-cable-sizing`) held out untouched until the final 29-task benchmark.

- `[TBD: Add ablation delta table (v0 → v1 → v2 → v2.5) across matched canary tasks.]`

---

## 4. Efficiency, Scaling & Pareto Discipline (Rubric: 20 pts · ~350 words)

- **Figure 2:** `research/data/ple-figures/fig2-score-vs-cost-pareto.svg` — score versus organizer-fixed Stage-2 projected cost per task against public PLE reference baselines and the `0.138` prize floor.
- **Token engineering:** surgical `edit_file`, line-bounded reads, proactive compaction with a 12-turn cooldown, and strict `allows_optimization(plan)` gating attack the two measured cost failure modes: prefix-cache thrashing and token-heavy trial-and-error. On `fire-test-validation-memo`, Harness v2 raised `gpt-oss-120b` from `0.0192` (4/208) to `0.1971` (41/208) while input tokens fell from 4.85M to 2.58M. On wind, the `$0` pre-indexer cut input tokens 52% and wall time 55%. GLM-5.2 reached `0.3702` on fire, but its cache-rate wind diagnostic still cost about `$6.23`; including cancelled/unmeasured attempts, the GLM lane cost `$54.23` per officially measured outcome under conservative accounting. That is why GLM is evidence of capability, not an affordable iteration substrate.
- **Exact live accounting and official cost projection:** Harness v2.6+ writes per-call `{input, output, cache_read}` JSONL inside the serve container, letting the budget watcher enforce a hard dollar cap while trials are still running. The completed v2.6 wind run reconciled exactly at **3.277M input / 3.104M cache-read / 90.8k output tokens**, 94.7% cache share, `$0.373` local substrate cost, and 46.3 minutes. The ledger now also projects each token envelope onto the organizer-fixed Stage-2 price table: the cheaper v2.13 wind envelope costs `$0.195` on `gpt-oss`, `$0.885` on Gemini 4 Hydrogen, `$1.769` on Neon, and `$2.359` on Carbon/Opus, making the efficiency comparison independent of local development substrate pricing.
- **Operability control:** the v2.5 `gpt-oss` snapshot passed full `kit check` build/model/listen/smoke/MCP stages. Smoke and MCP completed without evidence-contract stalls (7 s/9.5k input and 49 s/16.6k input respectively). This validates protocol operability only, not task quality.
- **Negative-control scaling lesson:** v2.6 wind scored 0.0 despite a correct verifier rejection; coverage was gamed through repeated generic rows and zero-valued placeholder calculations. v2.7-v2.10 added anti-placeholder validation, verdict correction, and durable evidence-ledger traces. The first v2.10 backfeed trace exposed planner-fence and evidence-schema defects despite a parseable DOCX scoring 3/17. v2.11-v2.19 correct those defects and now reject exact schema violations, missing cited files, high-confidence substantive stubs, and header-only contracted worksheets before verifier spend.
- The v2.13/v2.15/v2.16 wind controls are the clearest cost/quality separation. v2.13 completed in 18.9 minutes at `$0.223` with working exact contracts and verifier rejection, but its artifact was a zero-filled one-row stub. v2.15 produced a larger, more scenario-rich workbook in 34.9 minutes at `$0.392`, yet still scored 0.0 because four contracted sheets had headers with zero data rows and lint consumed every control round. v2.16 then repaired the sheet-population contract: the workbook was parseable, all nine sheets had rows, scenario-bearing sheets covered 12 scenarios, and deterministic grading reached seven scenario simulations. That run took only 4.3 minutes and `$0.330` because the repair cap stopped cleanly; however, score remained 0.0 due to infinite cost, 146,038-inch maximum deflection, register precision 0.125, and zero hard compliance. Structural validity improved without semantic engineering quality. The v2.19 control then validated the revised control plane end-to-end: repeated lint gaps triggered deterministic stall detection after two repair rounds, Gate B produced three verifier events/rounds in 223 s at exactly reconciled cost `$0.342718`, and verifier feedback correctly identified defects the worker summary denied. Score remained 0.0, but artifact substance and register quality improved (zip 25.7→62.2 KB, precision 0.125→0.500, wrong rows 7→3), confirming that the harness now reaches meaningful adversarial verification while `gpt-oss` remains the semantic bottleneck.
- **Artifact-generation model separation:** direct-Nebius DeepSeek V4.1 Flash is the first cheap open-weight model to complete an official wind measurement above the `0.138` prize floor: `0.161905` in 48.5 minutes at exact cache-rate cost `$0.759968` (`21.26M` input / `20.23M` cache-read / `275k` output). The deterministic score was `0.4 × mean_p` with `mean_p = 0.4048`, register precision `1.000`, `recall_hard = 0.606`, parse success across seven scenarios, installed cost `$410.6k` versus the `$171.4k` bound, and zero objective credit because hard feasibility was incomplete. This validates the cheap-model artifact-generation path and the one-hour bounded control plane, while showing that engineering quality — not artifact parseability — remains the score bottleneck. It is not evidence about the final sponsored frontier target. An earlier unbounded partial DeepSeek draft scored `0.2095` on diagnostic replay at `$0.5127`, but that pre-verifier measurement is not comparable to the completed official run.
- **Stochasticity & Stage 2 variance:** `[TBD: Insert 3x replicate mean/min/max on 3–4 representative tasks from T3.]`

---

## 5. Cross-Model Generalizability (Rubric: 15 pts · ~300 words)

Matched-slice evaluation across three distinct model families using identical Harness v2.x code (only `model_api` switched):

| Model | Family | Modality | Matched Canary Evidence (so far) | Mean Cost/Task | Key Scaling Finding |
|---|---|---|---:|---:|---|
| `google-cloud/gpt-oss-120b` | OpenAI open-weight | Text-only | `fire`: `0.1971`; `wind`: `0.0000`; `backfeed`: `0.0656` | `$0.14–$0.60` conservative uncached single-task probes | Cheap plumbing/mechanics; hits causal, extraction, substantive-design, and criterion-ledger discipline ceilings |
| `google-cloud/glm-5.2` | Zhipu GLM | Text-only (1M ctx) | `fire`: `0.3702` (77/208); `wind` deterministic diagnostic replay: `0.1365` after v2.3 repair (T1 draft replay: `0.1556`) | `~$6.2` cache-rate / `$32` uncached upper bound on wind | Major causal & extraction lift, but verifier false-PASS remains the blocking failure mode |
| `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017` | DeepSeek open-weight via Nebius | Vision-capable | `wind` official completed deterministic eval: `0.161905` (above `0.138` floor); earlier pre-verifier draft diagnostic: `0.2095` | `$0.759968` cache-rate completed wind probe | Leading dev-artifact-generation model; not an eligible Stage-2 target and not frontier behavior evidence |
| `google-cloud/gemini-4-hydrogen` | Google Gemini 4 | Multimodal | Public reference prior: `0.388–0.437` at `$4.01–$7.74/task` | `$1.50/$7.50/$0.075` official in/out/cache per Mtok | Current best-value target prior |
| `google-cloud/gemini-4-carbon` | Google Gemini 4 | Multimodal | Public reference prior: `0.468` at `$7.16/task` | `$4/$20/$0.20` official in/out/cache per Mtok | Higher-score mid-cost candidate |
| `google-cloud/gemini-4-neon` | Google Gemini 4 | Multimodal | Public reference prior: `0.484–0.525` at `$8.78–$18.13/task` | `$3/$15/$0.15` official in/out/cache per Mtok | Maximum-score candidate if cost remains Pareto-acceptable |

- `[TBD: Explain why final model_api was chosen for Stage 2 Pareto ranking.]`

---

## 6. Reproducibility & Submission Compliance Checklist

- [x] Harness licensed under Apache-2.0 (`ple-harness/LICENSE`)
- [x] Zero API keys or secrets in repository
- [x] Deterministic figure generation from `research/data/ple-ledger.json` and `research/data/ple-dev-catalog.json`
- [ ] Official artifact/reproduction checklist completed (`docs/submission/ple-artifact-reproduction-checklist.md`); `artifacts/` exported by `eval/run.py`, with generation model(s), judge setup, and harness version(s) explicitly documented
- [ ] `uv run python -m kit artifacts` passes with 0 refusals and no unexplained warnings (staff clarified that documented model/harness provenance warnings are not automatic failures)
- [ ] `uv run python -m kit check` ends with `ready to submit`
- [ ] Repo visibility confirmed (public or `ple-submission` GitHub App installed)
- [ ] Writeup <= 2,000 words, cover image + 3 figures uploaded, submitted on Kaggle before **2027-01-05 23:59 UTC** (48h freeze **2027-01-03**)
