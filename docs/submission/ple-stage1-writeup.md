# PLE Stage 1 Writeup — Working Draft (2,000-Word Cap)

- **Competition:** Physical-Engineering's Last Exam (PLE), Google / Kaggle
- **Team:** `papajams` (solo)
- **Repository:** `https://github.com/udirobert/ple-harness`
- **Submission Commit SHA:** `[TBD — provisional artifact candidate cd79f6b914991fedff4fc680d8b5a933c9ddb889 pending Neon validation/freeze]`
- **Target `model_api`:** `[default prize lane: google-cloud/gemini-4-neon; final compatibility/cost validation pending]`
- **License:** Apache-2.0 (harness code), CC BY 4.0 (writeup)
- **Generation/Judge Disclosure:** We ran `eval/run.py` through Nebius with `deepseek-ai/DeepSeek-V4.1-Flash-1017` and a 3,600-second harness budget. The 28-task run used `60346b9ece53eac26ad66d2b5ebc889113c1dda0`; `wind-diaphragm-shear` used `d59041e50f8168c026a46588a196620fd0101fc3`. Rubric and checks-judge grading used `openai/gpt-oss-120b`. Wind was graded by deterministic checks.

---

## 1. Executive Summary & System Architecture (~250 words)

On a wind design task, every scored register entry was correct, yet the design failed every hard-compliance scenario. That gap is why plan-verify separates two questions: can a reviewer open the deliverables, and does the engineering work? A workspace index feeds a planner, which numbers the requirements. A worker builds the files. Deterministic checks catch broken formats, then a fresh reviewer challenges the calculations and records a verdict for each requirement.

**Figure 1:** `research/data/ple-figures/fig1-harness-v2-architecture.png` — deterministic control flow and evidence boundaries.

Current dev evidence comes from the official local evaluation path, not a host Stage-2 run. A 28-task DeepSeek/Nebius export completed all trials at mean **0.350964**; adding the separately exported wind artifact (**0.161905**) gives generation-time raw mean **0.344445** and hidden-weighted proxy **0.331659**. Three local judge samples span **0.328109–0.344445** raw and **0.312144–0.331659** proxy. Cache-rate harness cost was approximately **$23.151** including wind, excluding unmeasured judge calls. Mean wall time was **48.4 minutes/task**. This is artifact-generation evidence, not frontier behavior.

The provisional v2.24 candidate is newer than both exports. It adds a compatibility entrypoint, lets the gateway select reasoning effort by default, and asks for an engineering evidence brief instead of a repair log. We did not edit the exported files or attribute their scores to those changes. One task has no usable file; it counts as zero.

---

## 2. Failure Analysis Across the 29 Dev Tasks (Rubric: 25 pts · ~500 words)

The hidden set is discipline-weighted differently from dev: Mechanical 23/56 (41.1%), Electrical 18/56 (32.1%), Civil 9/56 (16.1%), Structural 6/56 (10.7%). Mechanical+Electrical therefore carry 73.2% of hidden mass. The 29 dev tasks span five contracts: 12 MCP/workspace rubric, 12 zip checks/checks-judge, two MEP `solution.py`, two workspace-only rubric, and one IFC BIM.

**Figure 3:** `research/data/ple-figures/fig3-dev-task-coverage.png` — official-path means/min-max across judge samples; deterministic rows exact. Generation domain means: Civil **0.426**, Electrical **0.332**, Mechanical **0.321**, and Structural **0.230**. Three local judge samples (generation-time plus two offline replays) produce full-dev raw estimates from **0.328109** to **0.344445**; averaging the three judged-task samples while holding exact deterministic rows fixed gives raw mean **0.338210** and hidden-weighted proxy **0.323145**. Zero scores remain on both MEP routing tasks and `data-center-site-model`. Stronger but still judge-sensitive results include `landscape-sheet-revision` **0.844–0.883**, `emergency-spillway-check` **0.730–1.000**, `fire-test-validation-memo` **0.663–0.760**, `pre-application-capacity-response` **0.590–0.744**, and `permission-to-operate-memo` **0.523** exactly.

The measured failure taxonomy is:

1. **Contract/file format.** Markdown behind `.docx` names, wrong `/output` roots, malformed Office/XML, and scratch contamination caused early zeros. Tier-1 lint now checks archives, schemas, package structure, aliases, and stubs deterministically.
2. **Verifier theater.** Positive-sounding incomplete verdicts once hid wrong rows and infeasible scenarios. Mandatory criterion disposal, traceable evidence, calculation payloads, and rejection of missing/failed/unknown coverage reduced semantic overclaiming.
3. **Extraction/register recall.** Wind recall ranged from `0.03` on weak open-model runs to `0.606` at perfect precision in the completed DeepSeek artifact. Surface-compliance repair can degrade extraction, so row/scenario validation remains deterministic.
4. **Perception.** `data-hall-device-takeoff` scored **0.157** and `engineers-estimate-check` **0.087** in the text-heavy artifact run. Gated `view_image` and rendered PDF/DXF crops attack this floor.
5. **Geometry after serialization.** Both MEP generators passed schema checks but failed clashes and connectivity. They wrote metre-scaled coordinates into raw IFC points in millimetre projects. In one hall, 128 racks of median width 600 mm spanned just 17.9 mm between extreme x-centres. Independent mesh checks found all 8,128 rack pairs overlapping by more than 2 mm. Restoring only placement scale in memory removed those rack overlaps, not necessarily other clashes or coverage failures. No artifact was changed or rescored.
6. **Generation versus validity.** On `data-center-site-model`, DeepSeek exhausted an hour without writing the IFC. Two diagnostic GPT-OSS runs produced files in 211 and 223 seconds but both scored zero: the parser crashed. The first had incorrect entity arity; the second duplicated STEP identifiers and left template expressions unexpanded. Faster generation solved neither serialization nor feasibility. Neither file replaced the original export.
7. **Judge/evidence salience.** Replays used unchanged artifacts and effectively identical judge inputs. Every usable deterministic checks task reproduced exactly, but rubric outcomes varied: across 323 portable-rubric criteria sampled three times, **195** always passed, **89** always failed, and **39** were mixed (**12.1%** of criteria, **16.2%** of weight). Direct statements were sometimes missed; inferential evidence was unreliable. Explicit engineering communication is a correctness requirement.

---

## 3. Engineering Reasoning — Causal Design Choices (Rubric: 25 pts · ~450 words)

Every component maps to a measured failure, not ad hoc prompt engineering. The zero-cost pre-indexer inventories and extracts workspace evidence outside deliverable paths; bounded edit/read/bash tools plus gated `view_image` control mutation and perception; planner/verifier MCP tools are read-only; planner criteria receive stable `C###` identifiers that worker evidence and verifier verdicts must dispose exactly once; Tier-1 lint checks exact paths, archives, Office/XML/XLSX/DXF/PDF/Python structure, placeholders, missing citations, and circular evidence before Tier-2 spends model effort recomputing physics, costs, and causal claims; anti-stall control stops repeated repair signatures and reuses valid planner-created deliverables. The harness never branches on task IDs or inspects graders at runtime; five dev tasks were reserved until the broad benchmark.

`wind-diaphragm-shear` is the concrete comparison with a licensed engineer. A delegated lateral engineer would first establish the governing document revision, extract wind coefficients, as-built geometry, and acceptance criteria into a calculation basis, model the load path through roof diaphragm, chords, collectors, and shear walls, then iterate deck and connection selections against hard constraints and certified cost. The agent initially inverted that discipline: it produced a parseable package but filed almost no register rows (hard recall **0.03**, precision **0.50**), so cost was infinite and the hard/design families failed. v2.19 restored verifier control, but weak model row selection still capped it. The final DeepSeek artifact shows both progress and the remaining gap: **34** judged rows plus **23** neutral rows, **zero wrong rows**, precision **1.000**, hard recall **0.606**, and reward **0.1619** after 192 steps and two verifier rounds. Yet `feasible_all_scenarios` remained false, `hard_rate` was zero, installed cost was **$410,574**, and objective credit was unpaid. The reasoning held up in source discrimination and citation hygiene; it failed in engineering synthesis — turning correct clauses into a cost-feasible lateral system. That is why Tier-2 recomputation exists: register population is evidence, not design correctness.

These are the strongest honest lineage comparisons, not a factorial ablation or independent replicate estimates:

| Comparison | Control held | Measured change | Interpretation |
|---|---|---|---|
| v1 fire controls → Harness v2 | task and `gpt-oss-120b` | budget-matched **0.0192→0.1971** (4/208→41/208 points); against the less constrained v1 baseline, **0.1394→0.1971** while input fell **4.85M→2.58M** and time **3,021→1,573 s** | higher score with fewer inputs than the longer baseline; single draws |
| v2.15 → v2.19, wind | task and `gpt-oss-120b` | parse failure/zero verifier rounds → parse success/three rounds; register precision **0.50** with three wrong rows; score stayed **0**; time **2,095→223 s** | the verifier ran again, but parsing did not make the design feasible |


---

## 4. Efficiency, Scaling & Pareto Discipline (Rubric: 20 pts · ~350 words)

**Figure 2:** `research/data/ple-figures/fig2-score-vs-cost-pareto.png` — score versus Neon-envelope projected cost and public hidden-reference lanes.

Harness v2.6+ writes exact per-call `{input, output, cache_read}` usage inside the serve container. The 28-task broad export reconciled exactly at **533.34M input / 496.37M cache-read / 6.94M output tokens**, a **93.1%** cache share, and **$22.391307** cache-rate cost. Including wind, the 29-task artifact evidence cost approximately **$23.151** at cache rates, excluding direct judge calls, which were not captured by the harness watcher. Conservative uncached accounting for the broad run alone was **$168.325119**, showing why cache behavior is central to Pareto efficiency.

Surgical edits, bounded reads, context compaction and image pruning target repeated input cost. On wind, verification resumed and runtime fell, but reward stayed at zero. The engineering check that mattered was whether any design met all hard constraints.

Projecting the measured 29-task token envelope onto organizer-fixed Stage-2 prices gives approximate per-task costs of **$5.17 Hydrogen**, **$10.33 Neon**, and **$13.78 Carbon/Opus**. The live hidden-reference matrix now favors Neon: Neon/Hermes **0.525**, Neon/Claude Code **0.519**, and Neon/agy **0.507**, versus Carbon/agy **0.468** and Hydrogen/Claude Code **0.430**. Because the final ranking rewards mean score among Pareto-nondominated systems, Neon is the default prize lane; Carbon is the fallback and Hydrogen the efficiency backup. This is an envelope projection, not frontier behavior evidence.

The completed validation replicate also quantifies judge noise cheaply: all logged offline validation calls, including the aborted first attempt and smoke, cost **$0.295243** at list/upper-bound rates (**$0.198259** cache-rate estimate). This is cheap insurance against the generation envelope and requires reporting dev scores as ranges, not point estimates.

---

## 5. Cross-Model Generalizability (Rubric: 15 pts · ~300 words)

These are generation-time rewards on the same tasks, not a model-only ablation. Fire and backfeed used GPT-OSS-120B rubric judging; wind used Python checks. Tokens are total input (including cached reads) / output in millions. For consistency, the last column prices each observed run **without cache discounts**, excluding judges. It is not an invoice.

| Task | Model / harness | Reward | M tokens in / out | USD |
|---|---|---:|---:|---:|
| Fire memo | GPT-OSS-120B / v2 | 0.1971 | 2.576 / 0.099 | 0.307 |
| Fire memo | GLM-5.2 / v2.2 | 0.3702 | 14.667 / 0.395 | 22.273 |
| Fire memo | DeepSeek Flash / v2.22 lineage | 0.7452 | 19.329 / 0.245 | 6.093 |
| Backfeed | GPT-OSS-120B / v2.10 | 0.0656 | 5.593 / 0.079 | 0.599 |
| Backfeed | DeepSeek Flash / v2.22 lineage | 0.1639 | 15.358 / 0.213 | 4.863 |
| Wind | GPT-OSS-120B / v2.19 | 0.0000 | 2.078 / 0.052 | 0.343 |
| Wind | DeepSeek Flash / v2.19 lineage | 0.1619 | 21.263 / 0.275 | 6.709 |

Wind is the closest comparison. Hard-register recall rose from 0.061 to 0.606, but DeepSeek used over ten times the input and still earned no objective credit. On fire, GLM earned more rubric points than GPT-OSS but cost more even than DeepSeek at uncached rates. Model choice, budgets and harness revisions varied; these comparisons cannot isolate their effects.

A separate GLM-5.3-Flash pilot on the original routing harness scored 0.0000 in 3,051 seconds. DeepSeek reached the clash gate; GLM left the supplied Python stub untouched after 46 image views. Two consecutive 32k completions without tool calls triggered our stop rule ($1.15 estimated). The second task did not run.

Only DeepSeek has 29/29 measured rows. The table compares three overlapping tasks with GPT-OSS and one with GLM, not two full sweeps. Public Neon results informed our target choice; they are not our measurements.

---

## 6. Reproducibility & Submission Compliance Checklist

**Internal checklist — do not paste this section into Kaggle. The submission body is the header plus sections 1–5.**

- [x] Harness licensed under Apache-2.0 (`ple-harness/LICENSE`)
- [x] No provider/API token patterns found in the 622-file artifact scan; the only PEM hits are encrypted Wiki.js certificate keys inside task-fixture `wiki_dump.sql` captures (four files, two unique encrypted blocks), documented as scenario-data warnings rather than credentials
- [x] Deterministic figure generation from `research/data/ple-ledger.json` and `research/data/ple-dev-catalog.json`; media-gallery cover and figure PNGs generated under `research/data/ple-figures/` (plus SVG sources)
- [x] Artifacts exported through `eval/run.py` / the kit exporter, not hand-edited; generation model, judge, and mixed harness provenance documented
- [x] `kit artifacts` accepts the tree: 28 ok / 1 empty / 0 refused / 0 missing; wind has a documented earlier-version warning
- [x] Diagnostic reruns both failed; keep the original zero.
- [x] `eval/run.py --artifacts` regrade completed and discrepancies investigated (29/29 rows; deterministic checks exact, rubric variance documented)
- [x] Root `harness.py` compatibility entrypoint exists alongside `serve.py` (`dbbb034`)
- [ ] `uv run python -m kit check` ends with `ready to submit`
- [ ] Final artifact-bearing commit SHA, artifact-producing SHA(s), tree digest(s), generation model, judge, and final target model recorded without conflation
- [ ] Repository is public, or, if private at submission, the [ple-submission GitHub App](https://github.com/apps/ple-submission) is installed and the repository will be made public at competition close.
- [ ] Criterion 3 requests two models across the 29 dev tasks; the matched subset is partial evidence, not a second sweep.
- [x] Kaggle metadata prepared — title: `plan-verify: evidence-led engineering agents under budget`; subtitle: `Criterion-led planning, deterministic lint, adversarial verification, and cost-visible PLE artifacts`
- [ ] Writeup <= 2,000 words, cover image + 3 figures uploaded, submitted before **2027-01-05 23:59 UTC**; freeze begins **2027-01-03**
