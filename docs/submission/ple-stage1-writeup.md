# PLE Stage 1 Writeup — Working Draft (2,000-Word Cap)

- **Competition:** Physical-Engineering's Last Exam (PLE), Google / Kaggle
- **Team:** `papajams` (solo)
- **Repository:** `https://github.com/udirobert/ple-harness`
- **Submission Commit SHA:** `[TBD — final clean 40-char SHA before the 2027-01-03 freeze]`
- **Target `model_api`:** `[default prize lane: google-cloud/gemini-4-neon; final compatibility/cost validation pending]`
- **License:** Apache-2.0 (harness code), CC BY 4.0 (writeup)
- **Generation/Judge Disclosure:** dev artifacts were generated locally through the official `eval/run.py` path using direct-Nebius `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017`; rubric/checks-judge grading used direct-Nebius `openai/gpt-oss-120b`. Staff clarified that local/personal-model artifact generation plus a different final sponsored `model_api` is valid when documented. The final writeup must state the generation model, judge, harness versions, and final target model exactly.
- **Word-count budget:** target <= 1,900 words; strict limit 2,000.

---

## 1. Executive Summary & System Architecture (~250 words)

PLE is not won by a single prompt loop. The tasks require agents to extract evidence from heterogeneous project files, produce real Office/CAD/IFC/application-state artifacts, and verify engineering consequences rather than surface compliance. Harness v2.23 is therefore a deterministic control plane around a model, not a prompt template: pre-index the workspace at zero model cost, plan stable criteria, execute with bounded tools, validate artifact contracts before verifier spend, and require an adversarial verifier to dispose every criterion.

**Figure 1:** `research/data/ple-figures/fig1-harness-v2-architecture.svg` — `plan · pre-index · work · criterion-ledgered two-tier verify · anti-stall repair control · planner-artifact reuse · one-hour bounded dev allocation · durable traces`.

Current dev evidence comes from the official local evaluation path, not a host Stage-2 run. A 28-task DeepSeek/Nebius export completed all trials at mean **0.350964**; adding the separately exported wind artifact (**0.161905**) gives raw 29-task mean **0.344445** and hidden-weighted proxy **0.331659**. Cache-rate harness cost was approximately **$23.151** including wind, excluding unmeasured judge calls. Mean wall time was **48.4 minutes/task**. This is artifact-generation evidence, not a prediction of frontier target behavior.

The current harness is v2.23 plus compatibility commit `dbbb034` (root `harness.py` shim and deliberate reasoning-effort omission). The artifact set is deliberately documented as mixed successive versions: 28 tasks from v2.22-child commit `60346b9`, and wind from v2.19-child `d59041e`. No artifact payload was hand-created or hand-repaired.

---

## 2. Failure Analysis Across the 29 Dev Tasks (Rubric: 25 pts · ~500 words)

The hidden set is discipline-weighted differently from dev: Mechanical 23/56 (41.1%), Electrical 18/56 (32.1%), Civil 9/56 (16.1%), Structural 6/56 (10.7%). Mechanical+Electrical therefore carry 73.2% of hidden mass. The dev set contains 29 tasks across five deliverable contracts: 12 MCP/workspace rubric tasks, 12 zip-based checks/checks-judge tasks, two MEP `solution.py` tasks, two workspace-only rubric tasks, and one IFC BIM model task.

**Figure 3:** `research/data/ple-figures/fig3-dev-task-coverage.svg` — all 29 tasks now have at least one measured official-path result. Generation-time domain means were Civil **0.426**, Electrical **0.332**, Mechanical **0.321**, and Structural **0.230**. A full offline artifact replay produced raw mean **0.328109** versus generation-time **0.344445**, hidden-weighted proxy **0.312144** versus **0.331659**, and replay domain means Civil **0.401**, Electrical **0.336**, Mechanical **0.280**, Structural **0.230**. Zero scores remain on both MEP routing tasks and `data-center-site-model`. Stable stronger results include `landscape-sheet-revision` **0.844–0.883**, `fire-test-validation-memo` **0.745–0.760**, `solar-witness-test-package` **0.537** exactly, `pre-application-capacity-response` **0.590** exactly, and `permission-to-operate-memo` **0.523** exactly. `emergency-spillway-check` remains strong but not point-stable at **0.730–1.000** across two judge samples.

The measured failure taxonomy is:

1. **Contract and file-format failures.** Early agents wrote Markdown behind `.docx` names, missed `/output` roots, emitted malformed Office/XML packages, or diluted deliverables with scratch trees. Tier-1 lint now validates ZIP membership, workbook schemas, package structure, source-path aliases, and substantive-stub patterns deterministically at zero model cost.
2. **Verifier theater and false PASS.** Early verifiers accepted empty or positive-sounding verdicts while deterministic grading found wrong rows and infeasible scenarios. The harness now requires criterion-by-criterion disposal, traceable evidence, calculation payloads, and machine rejection of missing/failed/unknown coverage. This reduced but did not eliminate semantic overclaiming.
3. **Extraction/register recall.** Wind diagnostics showed register recall varying from `0.03` on weak open-model runs to `0.606` with perfect precision in the completed DeepSeek artifact. Repair can also degrade extraction when it optimizes surface compliance; deterministic row/scenario validation is therefore separate from LLM judgment.
4. **Perception and drawing floor.** `data-hall-device-takeoff` scored only **0.157** and `engineers-estimate-check` **0.087** in the text-heavy open-model artifact run. These tasks motivate gated `view_image`, rendered PDF/DXF crops, and multimodal target models; they are not evidence that the final multimodal target will hit the same ceiling.
5. **Deep engineering synthesis.** MEP routing scored zero despite producing grader-readable `solution.py` files. The remaining bottleneck is constraint solving and geometric/mechanical reasoning, not artifact parseability.
6. **Decode/control starvation.** `data-center-site-model` is the clearest control failure: the planner produced a detailed 37-criterion IFC plan, but max-reasoning DeepSeek repeatedly consumed the 32k completion budget without usable visible actions. It emitted **311,055 output tokens** against only **239,542 input tokens**, never wrote the evidence/calculation ledgers or `model.ifc`, and exhausted one hour. Output budget allocation is therefore a first-class harness concern, not a decoding afterthought.
7. **Infrastructure friction.** The first broad export died during Hugging Face 429 download throttling with zero model spend; the retry reused the partial task cache and completed. Such events are recorded separately from model/task evidence.
8. **Judge/evidence-salience variance.** Replay used the same artifacts and effectively identical rendered judge inputs; every usable deterministic checks task reproduced exactly, while 8 of 14 rubric tasks changed. The largest swings were `fire-solve-convergence` **0.729→0.426**, `emergency-spillway-check` **1.000→0.730**, `footing-settlement-verification` **0.306→0.548**, and `shoring-design-verification` **0.443→0.254**. Manual audit shows the strict decisions often turn on whether the artifact makes a required conclusion as a direct statement; inferential or nearby evidence is not reliable. This makes explicit engineering communication a correctness requirement, not presentation polish.

| Artifact evidence | raw 29-task mean | hidden-weighted proxy | interpretation |
|---|---:|---:|---|
| Generation-time grading | **0.344445** | **0.331659** | first official-path local judge sample |
| Offline artifact replay | **0.328109** | **0.312144** | second judge sample over unchanged artifacts; replay cost about **$0.12–0.13** |

The two samples should be read as a judge-variance range, not as independent model-quality measurements. They validate artifact replay and expose rubric explicitness risk; they do not invalidate the deterministic checks reproduction, which was exact.

---

## 3. Engineering Reasoning — Causal Design Choices (Rubric: 25 pts · ~450 words)

Every major component maps to a measured failure rather than ad hoc prompt engineering:

1. **Zero-cost workspace pre-indexer.** Before model inference, the harness inventories PDFs, Office files, DXF/IFC artifacts, images, and text into `/tmp/ple_work/workspace_index.json` plus extracted evidence outside captured deliverable paths. This removes repeated discovery turns and prevents intermediate files from contaminating `output/`.
2. **Bounded tools and multimodal perception.** `edit_file`, line-bounded `read_file`, bash timeouts, MCP image passthrough, and gated `view_image` give the worker precise mutation and perception channels. Image pruning keeps at most two old images in context, attacking pixel-driven token blowups.
3. **Read-only planner/verifier MCP guard.** Planner and verifier phases cannot invoke mutating MCP tools, preventing accidental corruption of `/app/tools/.apps_data/` on the 12 application-state tasks.
4. **Criterion-ledger contract.** Planner criteria receive stable `C###` identifiers. Worker evidence and calculations must cite criteria, scenarios, source files, artifact evidence, and `pass/fail/unknown` status. The verifier must dispose every criterion exactly once; a generic PASS is invalid.
5. **Two-tier verification.** Tier-1 lint deterministically checks file existence, exact archive members, workbook sheet/column contracts, embedded ZIP/XML/XLSX/DXF/PDF/Python structure, placeholder content, missing cited files, and circular evidence. Tier-2 then samples source documents, recomputes physics/costs, and audits causal claims. Separating structural lockouts from advisory semantic gaps prevents lint loops from starving the adversarial verifier.
6. **Anti-stall repair control.** Repeated identical lint signatures terminate deterministic repair; v2.22 instructs the worker to parse and reuse valid planner-created deliverables rather than duplicate them; v2.23 fixes the intended one-hour dev budget in `submission.yaml`.
7. **Generalization discipline.** The harness does not branch on task IDs or inspect graders at runtime. Five dev tasks (`seismic-diaphragm-shear`, `roof-deck-design`, `shoring-design-verification`, `permission-to-operate-memo`, `lv-cable-sizing`) were reserved until the broad benchmark and all now have measurements.

`[TBD: add the final concise ablation table if time permits; do not invent deltas that are not in the ledger.]`

---

## 4. Efficiency, Scaling & Pareto Discipline (Rubric: 20 pts · ~350 words)

**Figure 2:** `research/data/ple-figures/fig2-score-vs-cost-pareto.svg` — score versus organizer-fixed Stage-2 projected cost.

Harness v2.6+ writes exact per-call `{input, output, cache_read}` usage inside the serve container. The 28-task broad export reconciled exactly at **533.34M input / 496.37M cache-read / 6.94M output tokens**, a **93.1%** cache share, and **$22.391307** cache-rate cost. Including wind, the 29-task artifact evidence cost approximately **$23.151** at cache rates, excluding direct judge calls, which were not captured by the harness watcher. Conservative uncached accounting for the broad run alone was **$168.325119**, showing why cache behavior is central to Pareto efficiency.

Token engineering is causal, not cosmetic: surgical edits and bounded reads reduce prefix-cache thrashing; proactive compaction controls context growth; the pre-indexer avoids rediscovery; anti-stall caps prevent zero-value repair loops. On fire, Harness v2 raised `gpt-oss-120b` from **0.0192** to **0.1971** while input tokens fell from 4.85M to 2.58M. GLM-5.2 reached **0.3702** on fire but cost orders of magnitude more per successful iteration, making it capability evidence rather than an affordable substrate.

Projecting the measured 29-task token envelope onto organizer-fixed Stage-2 prices gives approximate per-task costs of **$5.17 Hydrogen**, **$10.33 Neon**, and **$13.78 Carbon/Opus**. The live hidden-reference matrix now favors Neon: Neon/Hermes **0.525**, Neon/Claude Code **0.519**, and Neon/agy **0.507**, versus Carbon/agy **0.468** and Hydrogen/Claude Code **0.430**. Because the final ranking rewards mean score among Pareto-nondominated systems, Neon is the default prize lane; Carbon is the fallback and Hydrogen the efficiency backup. This projection is an envelope comparison, not evidence about frontier behavior.

`[TBD: insert final 3× replicate variance on representative tasks if approved before the freeze.]`

---

## 5. Cross-Model Generalizability (Rubric: 15 pts · ~300 words)

| Model | Evidence under the same harness lineage | Cost signal | Interpretation |
|---|---|---:|---|
| `google-cloud/gpt-oss-120b` | fire **0.1971**, wind **0.0000**, backfeed **0.0656** | cents/task cache-rate in small probes | validates plumbing cheaply; hits causal, extraction, and design ceilings |
| `google-cloud/glm-5.2` | fire **0.3702**; wind diagnostic replay up to **0.1556** | about **$6.2** cache-rate on wind | stronger reasoning/extraction but uneconomic as an iteration substrate |
| DeepSeek V4.1 Flash via Nebius | 29-task artifact evidence: raw **0.3444**, hidden-weighted **0.3317** | **$23.15** cache-rate incl. wind | best current artifact-generation substrate; not an eligible final `model_api` |
| Gemini 4 Hydrogen | public hidden reference up to **0.437** | projected envelope **$5.17/task** | efficiency backup, not the expected first-place lane |
| Gemini 4 Carbon | public hidden reference **0.468** on agy | projected envelope **$13.78/task** | best fallback if Neon compatibility/cost fails |
| Gemini 4 Neon | public hidden reference **0.507–0.525** across mature harnesses | projected envelope **$10.33/task** | default maximum-score target |

The key generalizability result is that harness behavior is model-agnostic: the same criterion-ledger, lint, verifier, accounting, and artifact-export path ran across OpenAI, Zhipu, and DeepSeek open-weight families with only `model_api` changed. The remaining model-dependent differences are semantic reasoning, vision, and decode discipline.

---

## 6. Reproducibility & Submission Compliance Checklist

- [x] Harness licensed under Apache-2.0 (`ple-harness/LICENSE`)
- [x] No provider/API token patterns found in the 622-file artifact scan; the only PEM hits are encrypted Wiki.js certificate keys inside task-fixture `wiki_dump.sql` captures (four files, two unique encrypted blocks), documented as scenario-data warnings rather than credentials
- [x] Deterministic figure generation from `research/data/ple-ledger.json` and `research/data/ple-dev-catalog.json`
- [x] Artifacts exported through `eval/run.py` / the kit exporter, not hand-edited; generation model, judge, and mixed harness provenance documented
- [x] `kit artifacts` accepts the tree: 28 ok / 1 empty / 0 refused / 0 missing; wind has a documented earlier-version warning
- [ ] `data-center-site-model` rerun decision completed; current artifact is empty and scored zero
- [x] `eval/run.py --artifacts` regrade completed and discrepancies investigated (29/29 rows; deterministic checks exact, rubric variance documented)
- [x] Root `harness.py` compatibility entrypoint exists alongside `serve.py` (`dbbb034`)
- [ ] `uv run python -m kit check` ends with `ready to submit`
- [ ] Final artifact-bearing commit SHA, artifact-producing SHA(s), tree digest(s), generation model, judge, and final target model recorded without conflation
- [ ] Repository visibility confirmed (public or `ple-submission` GitHub App installed)
- [ ] Writeup <= 2,000 words, cover image + 3 figures uploaded, submitted before **2027-01-05 23:59 UTC**; freeze begins **2027-01-03**
