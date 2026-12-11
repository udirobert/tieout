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
- **Figure 1:** `research/data/ple-figures/fig1-harness-v2-architecture.svg` — Harness Architecture v2.1 (`plan · pre-index · work · 2-tier verify · bounded repair/opt`).
- `[TBD: Insert headline 29-task dev score, mean cost/task, and final selected Stage 2 model_api after T2/T3.]`

---

## 2. Failure Analysis Across the 29 Dev Tasks (Rubric: 25 pts · ~500 words)

- **Benchmark decomposition (`eval/dev_set.yaml`):** 29 tasks across Civil (9), Electrical (9), Mechanical (7), and Structural (4), spanning 5 distinct deliverable contracts:
  - `rubric:mcp+workspace` (12 tasks — 41% of dev set, `/app/tools/.apps_data/` + `final_message.md`)
  - `checks:submission.zip` (12 tasks: 9 deterministic `checks` + 3 `checks-judge`)
  - `checks:solution.py` (2 tasks — MEP routing)
  - `rubric:workspace_only` (2 tasks)
  - `checks:model.ifc` (1 task — BIM site model)
- **Figure 3:** `research/data/ple-figures/fig3-dev-task-coverage.svg` — 29-task coverage and failure taxonomy.
- **Observed failure taxonomy (grounded in measured probes):**
  1. *Contract & file-format failures (eliminated by Tier-1 lint):* workspace-relative `/output` path mismatches, Markdown written behind `.docx` extensions, malformed XML inside Office packages, and unpacked XML scratch directories diluting captured deliverables.
  2. *Verifier theater & false PASS (eliminated by Tier-2 adversarial verifier):* empty verifier verdicts previously accepted as PASS; superficial heading/sheet checks emitting `PASS` on a placeholder `wind-diaphragm-shear` submission (`installed_cost = Infinity`, `max_deflection = 146,038 in`, `rows_filed = 0`).
  3. *Extraction & register recall bottleneck (addressed by v2.1 pre-indexer):* workers skipped systematic per-document sweeps across 26+ project files, yielding `recall_hard = 0.03` and `precision = 0.50` (< 0.60 precision floor → register voided).
  4. *Perception / modality floor (addressed by gated `view_image` + Tier-2 multimodal validation):* text-only models cannot read architectural/MEP drawings or scanned drainage sheets (`data-hall-device-takeoff`, `engineers-estimate-check`).
  5. *Deep causal synthesis ceiling (model-scaling boundary):* on `fire-test-validation-memo`, Harness v2 raised `gpt-oss-120b` from `0.0192` (4/208) to `0.1971` (41/208, 17/48 criteria), fixing factual/source-precedence/tolerance errors while 110/208 remaining points sat in multi-step physical/causal inference.
  6. *Environment / infrastructure friction:* upstream Collabora keyring HTTP 500 during `backfeed-energization-reply` container build; intermittent provider 429s.
- `[TBD: Replace partial canary counts with full 29-task failure breakdown table by class and domain after T3.]`

---

## 3. Engineering Reasoning — Causal Design Choices (Rubric: 25 pts · ~450 words)

Each Harness v2.1 component maps directly to a measured failure class rather than ad hoc prompt engineering:

1. **Deterministic `$0` Workspace Pre-Indexer (`/tmp/ple_work/workspace_index.json` + `extracted/`):** eliminates wasted LLM turns discovering and parsing PDFs/DOCX/XLSX/DXF/IFC files while keeping all intermediate files strictly outside captured deliverable paths.
2. **Gated Multimodal `view_image` + MCP Image Passthrough:** enables Gemini/Claude models to inspect drawings and rendered PDF/DXF crops directly, while `prune_old_images(keep=2)` prevents multi-million-token pixel blowups.
3. **Read-Only MCP Write Guard (`MUTATING_MCP_RE`):** prevents Planner and Verifier from mutating `/app/tools/.apps_data/` state on the 12 MCP-app tasks.
4. **Two-Tier Verification + Anti-Stall Exit:** Tier-1 Python lint deterministically validates files and embedded `submission.zip` members (`ZIP/XML/XLSX/DXF/PDF/PY`) at `$0`; Tier-2 adversarial verifier samples 3–5 source documents, recomputes governing physics/costs, checks `/tmp/ple_work/evidence.json`, and stops stalled/repeated loops.
5. **Generalization discipline:** no task-ID branching or grader inspection at runtime; 5 dev tasks (`seismic-diaphragm-shear`, `roof-deck-design`, `shoring-design-verification`, `permission-to-operate-memo`, `lv-cable-sizing`) held out untouched until the final 29-task benchmark.

- `[TBD: Add ablation delta table (v0 → v1 → v2 → v2.1) across matched canary tasks.]`

---

## 4. Efficiency, Scaling & Pareto Discipline (Rubric: 20 pts · ~350 words)

- **Figure 2:** `research/data/ple-figures/fig2-score-vs-cost-pareto.svg` — Score vs. cost per task against public PLE reference baselines and the `0.138` prize floor.
- **Token & cost engineering:**
  - Surgical `edit_file` + line-bounded `read_file` + proactive `COMPACT_AT_TOKENS` compaction with `COMPACT_COOLDOWN_TURNS=12` (eliminating per-turn prefix-cache thrashing caught in T1) + strict `allows_optimization(plan)` gating (eliminating false optimization rounds on pure rubric tasks).
  - Early evidence:
    - `fire-test-validation-memo` on `gpt-oss-120b`: `0.1971` at 2.58M input tokens (~$0.307) vs `0.1394` at 4.85M input tokens ($0.573) in v1 — **+41% score at 47% fewer input tokens**.
    - `wind-diaphragm-shear` on `gpt-oss-120b` v2.1 (`$0` pre-indexer): input tokens dropped **52%** (`2.39M → 1.14M`) and wall time dropped **55%** (`1,503s → 672s`, `$0.140`).
    - `fire-test-validation-memo` on `glm-5.2` v2.2: `0.3702` (`77/208`, 30/48 criteria) exposed two ~60% token-burn bugs (false rubric optimization rounds + per-turn compaction thrashing), both fixed in v2.3 (`82161c1`).
  - Conservative cost accounting: provider billing reconciliation on Baseten confirmed cached input tokens were billed at list rate (`$0.10/1M`), so all internal plots report conservative uncached totals alongside cache share.
- **Stochasticity & Stage 2 variance:** `[TBD: Insert 3x replicate mean/min/max on 3–4 representative tasks from T3.]`

---

## 5. Cross-Model Generalizability (Rubric: 15 pts · ~300 words)

Matched-slice evaluation across three distinct model families using identical Harness v2.x code (only `model_api` switched):

| Model | Family | Modality | Matched Canary Evidence (so far) | Mean Cost/Task | Key Scaling Finding |
|---|---|---|---:|---:|---|
| `google-cloud/gpt-oss-120b` | OpenAI open-weight | Text-only | `fire`: `0.1971`; `wind`: `0.0000` | `$0.14–$0.31` | Cheap plumbing/mechanics; hits causal & 26-doc extraction ceiling |
| `google-cloud/glm-5.2` | Zhipu GLM | Text-only (1M ctx) | `fire`: `0.3702` (77/208); `wind` draft-1 offline: `0.1556` (`O_raw=0.812`, `precision=1.0`, `recall_hard=0.606`) | `[TBD: T1b v2.3]` | Major causal & 26-doc extraction lift with `$0` pre-indexer |
| `google-cloud/gemini-4-carbon` | Google Gemini 4 | Multimodal | `[TBD: T2]` | `[TBD]` | `[TBD: vision + Pareto efficiency]` |
| `google-cloud/gemini-4-neon` | Google Gemini 4 | Multimodal | `[TBD: T2]` | `[TBD]` | `[TBD: peak score vs cost trade-off]` |

- `[TBD: Explain why final model_api was chosen for Stage 2 Pareto ranking.]`

---

## 6. Reproducibility & Submission Compliance Checklist

- [x] Harness licensed under Apache-2.0 (`ple-harness/LICENSE`)
- [x] Zero API keys or secrets in repository
- [x] Deterministic figure generation from `research/data/ple-ledger.json` and `research/data/ple-dev-catalog.json`
- [ ] `artifacts/` exported by `eval/run.py` on final committed SHA matching `submission.yaml`
- [ ] `uv run python -m kit artifacts` passes with 0 refusals / 0 manifest warnings
- [ ] `uv run python -m kit check` ends with `ready to submit`
- [ ] Repo visibility confirmed (public or `ple-submission` GitHub App installed)
- [ ] Writeup <= 2,000 words, cover image + 3 figures uploaded, submitted on Kaggle before **2027-01-05 23:59 UTC** (48h freeze **2027-01-03**)
