# PLE validation experiments - 2026-12-19

Decision: keep v2.24 Neon `cd79f6b` provisional and v2.29 `36789bd` as the comparison. Test v2.30 separately on `experiment/ple-v230-validation`, based on `7846826`. Do not substitute new outputs, change the frozen artifact tree, or describe offline checks as a score gain.

**Reproducible checkpoint:** `udirobert/ple-harness` branch `experiment/ple-v230-validation`, commit `eaf029b322c8a831d380c3746ab4c7b9e145472d`. The harness repository is private at this checkpoint. The scripts in this public research repository require the corresponding checkout for harness replays. The experiment does not contain `artifacts/`, and its inherited model declaration is not the final model selection.

## What the public implementation actually does

[Reference snapshot](https://github.com/nsuderman/ple-engineering-harness/tree/d5240f9f0a4233c029aaf40b93d2be7e7bd9d35a). Its public `artifacts/manifest.json` reports Neon and 29 rewards from 11 run labels. Their arithmetic mean is 0.582402 (minimum 0.209524). The author's $9.55/task is a changelog claim, not a cost reproduced here. This is not a hidden leaderboard result or a controlled comparison with DeepSeek. No competitor code or task solutions were imported.

| Mechanism (snapshot lines) | Implication for plan-verify |
|---|---|
| `serve.py:1737-1773` recursively substitutes file contents in arguments immediately before app calls. | Our worker forwards parsed arguments directly. The frozen 29 trajectories record 245 HTTP posts across 12 tasks, largest recorded request 8,174 bytes. The trace records sizes, not full arguments; it cannot rule out failed generation before dispatch. No demonstrated large upload bottleneck. Defer automatic file expansion; if needed, require explicit upload fields, bounded reads from approved task paths and successful read-back. |
| `harness/reqsweep.py:346-388` orders sources, redistributing unused context from short documents. | Wind achieved precision 1.000 but recall 0.606. Test source coverage at a fixed token budget before increasing context. More citations are not proof of feasibility. |
| `harness/verifier.py:252-283` reads worksheet stored values. | A value-only scan can miss live formulas. Preserve formulas; do not assume a missing cache means a blank design. |
| `harness/checker.py:279-329,374-404,581-610` uses IFC schema checks, geometry creation, a bounded collision scan and a local fallback. | Our two routing tasks submit Python generators, not IFC files. Their rewards were both zero versus public manifest values 0.923077 and 0.947368. A static IFC lint cannot validate geometry that has not been generated. These numbers do not identify the failed gate or prove a collision scan caused the difference. |

## Offline controls and limits

Inspected Git tree `939e0fbf102ee582ca9f841b15618e8704cc5508` without checkout. Excluding captured app state, 16 delivered XLSX files across nine tasks were inspected, including workbooks inside submission ZIPs. Only `conveyance_study.xlsx` contained formulas. An independent openpyxl formula/data-only comparison found no stored values for 544 formulas on Alternatives and nine on LaborRates. The task explicitly permits absent caches and requires live formulas. Its 0.137219 reward is not evidence that caches caused a loss. v2.30 reports an advisory for missing numeric results or cached formula errors; it does not evaluate formulas, detect stale numeric caches or force a repair.

v2.28 had an extra level of nesting in its IFC 2D coordinate list. v2.30 checks numeric point tuple dimensions for simple single-line STEP entities. It accepts the shipped example, retains detection of v2.27 arity failures and identifies the v2.28 nesting defect. Isolated in-memory variations distinguish tuple errors from unrelated GUID/duplicate failures. It is not a general IFC parser or collision detector. The isolated follow-up below tests the geometry hypothesis. Never run submitted generators directly on the host.

Run from tieout with the experimental worktree and the private artifact Git objects present:

```bash
export PLE_HARNESS_SERVE="$HOME/Dev/research/ple-harness-v230/serve.py"
research/.venv/bin/python research/ple_v230_replay.py -v
research/.venv/bin/python -m unittest discover -s research -p 'test_ple_harness_v2.py' -q
```

## Routing failure autopsy

The original and regrade `verifier/artifacts.json` reports match byte-for-byte per task. Source: `ple-runner:/root/ple/runs/` under `nebius-deepseek-v222-dev28-retry` and `plan-verify-artifacts-regrade-prebuilt-20261218T191402Z`, `attempt1/jobs/dev/data-hall-mep-routing*/verifier/`. Both reports show `gate_0.passed=true`, then `ERR_CLASH`. Both also fail coverage. An empty disconnected-components list does not mean the services reach their targets.

| Public dev task | Reported clashes (all types) | Row/service pairs below 80% | Unreached chilled-water consumers |
|---|---:|---:|---:|
| Routing | 62,817 | 18/18 | 20/22 |
| Routing offset | 71,360 | 11/12 | 9/16 |

### Independent unit control

The task mentions metre translations for placement matrices. Neither generator used a high-level SI placement API for the affected points. They wrote raw `IfcCartesianPoint` values in a millimetre project, dividing coordinates by 1,000 while leaving profile dimensions and extrusion lengths in millimetres. Inspect `placement` and `MM` in the first generator and `mk_axis` and `pipe_seg` in the offset generator. A check against the original design arrays misses this error.

I streamed the exact Git blobs and `research/ple_mep_geometry.py` into the two prebuilt task images on the runner, one at a time. Each disposable container ran unprivileged with no network, no host mounts, a read-only root, 128 MiB temporary storage and bounded CPU, memory and time. No image pulls or builds. The generator wrote only scratch output; the diagnostic read `model.ifc` in a separate process with IfcOpenShell 0.8.4.post1, not via the grader. To reproduce, use these pinned inputs in the same isolation, with `python3 -IB /tmp/solution.py /tmp/model.ifc` then `python3 -IB /tmp/ple_mep_geometry.py /tmp/model.ifc` inside the container only.

| Task | Frozen solution blob | Local Docker image ID (SHA-256) |
|---|---|---|
| Routing | `3a2c19e695692a8eccc41107e5cd98aa6d7df6aa` | `b38e3e7a487dc18f41b9aeb377b17cd95f501bd58ba60d6e2efd1893bc54cb9a` |
| Offset | `45d78a4a162b7bbcc0d8debfdd20577cfb724e50` | `8303bd2ef31108511b971dc6884123707f80884d8d5a25b3d8e86c5e2dee6b66` |

World meshes were read in SI and converted once to mm. The checker requires unparented placements and axis-aligned rectangular rack solids with the eight expected corners; it counts unordered rack pairs penetrating by more than 2 mm on all three axes. Face contact, exactly 2 mm, 2.1 mm and vertically separated boxes are controls. The second view moves each box by 999 times its original placement vector in memory, keeping box dimensions fixed. Both median rack sizes stayed 600 x 1,200 x 2,000 mm.

| Task | Racks | Serialized centre span X/Y (mm) | Control span X/Y (mm) | Overlapping rack pairs, original to control |
|---|---:|---:|---:|---:|
| Routing | 128 | 17.9 / 13.8 | 17,900 / 13,800 | 8,128 of 8,128 to 0 |
| Offset | 94 | 19.7 / 9.0 | 19,700 / 9,000 | 4,371 of 4,371 to 0 |

This establishes a scale failure in both serialized layouts, not that all clashes would disappear. It does not test corrected route reach, fittings, insulation, allowable contacts or overall compliance. No repaired IFC was written, graded or merged. No score lift is claimed.

### Experimental world-space check

Only the separate v2.30 worktree includes `ifc_geometry.py`. The worker is asked to refresh `/tmp/ple_work/geometry.ifc` when a generator is the deliverable. Lint never runs a generator. It checks that the scratch file is not older than the script, which detects a stale timestamp, not model provenance. For direct IFC files with recognized element classes or a fresh generator output it invokes the native reader in a task-side child process, at most two reads per lint pass (18 seconds each; 20 MB per model). The optional reader reports unavailable geometry as unverified, not as a reason to modify the deliverable.

The checker samples at most 400 represented elements (160 per repeated class/object-type group of four or more). It uses world-space bounding boxes in mm, reporting up to two groups and two example entity pairs per group. More than 2 mm of overlap on all axes is a candidate only. If at least half the pairs overlap and the XY centre spans are both less than one tenth of the median corresponding dimensions, it also suggests checking placement units. All findings go to the verifier as advisories, not structural repair. Rotations, nesting and intentional intersections can give false positives. A clean sample cannot establish clearance, complete IFC validity or service connectivity.

The integrated checker recovered the 8,128/8,128 and 4,371/4,371 furniture pair counts above. Both isolated fixtures also passed checks for missing/stale scratch output, four face-touching boxes (no warning), and one 5 mm overlap among six pairs (warning without a collapse diagnosis). Reproduce from tieout with `PLE_HARNESS_SERVE` set as above and the prebuilt images present on `ple-runner`: `research/.venv/bin/python research/ple_geometry_replay.py`. This uses no inference and does not read the pilot trial.

## Second-model experiment

Run `research/.venv/bin/python research/ple_second_model_cost.py` from tieout with the local artifact Git objects. It matches ledger trial IDs and rewards to the 29 frozen tasks at revision `cff3e546812e6528c2671ee3a513136254361d78`, including the zero and the separate wind run. The measured envelope is 554,601,400 prompt tokens including 516,607,872 cache reads, plus 7,211,308 output tokens. Repricing DeepSeek gives $23.151275, consistent with prior accounting. This is a fixed-volume sensitivity check, not predicted model usage or a spending cap.

Public Nebius USD per million fresh/cached/output tokens, checked 2026-12-19: [GLM-5.3-Flash](https://nebius.com/models/zai-org/GLM-5.3-Flash) 0.15/0.03/0.50, [GPT-OSS-120B](https://nebius.com/models/openai/gpt-oss-120b) 0.15/0.10/0.60. [Caching is best-effort](https://docs.tokenfactory.nebius.com/cached-tokens). Half hits means half the original cached tokens are charged as fresh input. Rows are cumulative alternatives, not additive. Generation only; infrastructure, retries, and judges excluded.

| Model / scope | Original cache mix | Half the hits | No hits |
|---|---:|---:|---:|
| GLM / two-task pilot | $1.43 | $3.00 | $4.57 |
| GLM / existing hiddenmix8 dev subset | $7.00 | $16.01 | $25.02 |
| GLM / 29 | $24.80 | $55.80 | $86.80 |
| GPT-OSS / 29 | $61.69 | $74.60 | $87.52 |

The two completed judge passes each logged 21 calls. At the above GPT-OSS cached-input rate, the corresponding estimates are $0.128 and $0.104 ($0.133 and $0.135 without discounts). This uses the current rate rather than the earlier cache assumption; do not add overlapping usage snapshots. New artifact lengths may differ.

**Scope approved 2026-12-19:** $5 total inference for the two-task pilot only. No full sweep. GLM supports image input unlike GPT-OSS but exhausted 4k-8k completions in earlier direct IFC probes. First run `data-hall-mep-routing` (drawing to geometry), then `fire-test-validation-memo` (evidence synthesis). One attempt each, sequential, isolated outputs, no replacement exports. For a model comparison use the original 28-task source `60346b9` with only the direct model switched to `zai-org/GLM-5.3-Flash`, the same task revision, 3,600 s and GPT-OSS judge; use the original wind source `d59041e` for wind if expanded. Do not mix in v2.30 changes. Compare first-attempt rewards, verifier reach, usable outputs, spend and duration. Keep failures and distinguish unmeasured cancellations from zero scores.

The pilot runs separately in `/root/ple-glm-pilot-20261219` on `ple-runner`, with `--attempts 1 --trials 1 --no-export`, the pinned task cache and prebuilt task images. The entry is a detached checkout at `60346b9` with the model ID alone changed in its working copy. The validation-only adapter `research/ple_glm_pilot.py` serializes both roles through a single local endpoint. Its exclusive journal reserves $0.55 for GLM or $0.084 for GPT-OSS before each request, pricing more than the full context at output rates. Settlement uses actual tokens without crediting cache savings to the cap; a separate cached estimate is not an invoice. Missing usage, transport uncertainty or upstream refusal retains the reservation and stops forwarding. Two consecutive truncated responses without tool calls stop the pilot. Only a measured routing run with a nonempty generator and a passing schema gate can proceed to fire. The runner's `STOP` marker blocks further requests, not one already sent. Do not restart the controller to retry a failed trial.

### Pilot outcome: stop, do not expand

The 2026-12-19 GLM-5.3-Flash routing trial (`data-hall-mep-routing__cwA3KcX`) earned **0.0000 measured** in 3,051 s. This was not another clash failure: `ERR_NO_SUBMISSION` preceded the schema gate. The task capture contained the 536-byte starter `solution.py` unchanged; the exporter found no usable deliverable. The original DeepSeek run on this task also scored zero but reached the geometry gates. GLM made 46 image-view calls, logged eight proactive image compactions and reached a 282,674-token prompt without a recorded verifier verdict. The final two completions each used 32,000 tokens without a tool call. The guard stopped forwarding; the deterministic grader still ran. No fire memo, judge calls or further attempts. The pilot is partial evidence only, not two complete sweeps or a v2.30 result.

The journal covers 132 upstream responses: 18,722,021 input (15,279,616 cached) and 350,599 output. At the stated rates this is **$1.150049 estimated**, **$2.983603 without cache discounts** and **$3.475216 peak including the active reservation**, not three additive charges. All reservations settled. The kit logged 130 responses; the two missing usage records match truncated calls 112 and 132 (524,948 input, 513,280 cached and 64,000 output in aggregate). Use the journal for spend, not just kit tokens. Compact evidence: `research/data/ple-glm-pilot-20261219/pilot-summary.json`, `budget.jsonl`, and the staged verifier metrics. Full trace remains in the isolated runner directory. Both temporary Docker access rules and the guard listener are gone.

The experimental Python lint now flags an unconditional top-level `raise SystemExit` with the explicit unreplaced submission-stub diagnostic as structural. The captured file triggers it; comments, conditional raises and normal exits do not. This is a backstop only: enforce an earlier transition from evidence gathering to a first runnable deliverable before considering a paid retry. No revision has demonstrated score recovery.

### Reconcile the compact pilot evidence

From tieout, run `research/.venv/bin/python research/ple_glm_pilot_report.py research/data/ple-glm-pilot-20261219`. This reads the usage journal, kit result and verifier summaries without making model requests. Compare the costs and token totals with `pilot-summary.json`; the saved summary also records verifier verdicts counted on the runner. Raw traces, prompts, tool arguments and generated deliverables are not included in the compact evidence. The single-use pilot controller is not a replay command.

## Delivery controls after the GLM pilot

The experimental v2.30 initial worker now interleaves evidence capture and construction. Only plans with declared paths get the following checks. The worker clock starts after planning and excludes the time reserved for verification.

- At 12 requested image views or 24 tool-bearing turns, whichever comes first, check the planned files on disk. If none passes a preliminary format check, ask the worker to save cited facts, stop broad reading and start building. An accepted file ends these interventions, not the final audit.
- At half the available construction window or 40 tool turns, whichever comes first, check again if needed. If still missing, pause `view_image` for three tool-bearing turns, leaving construction and text tools available. Recheck and surface any remaining blocker. The timing check happens between requests, not by cancelling inference. It does not guarantee a write, prevent all reading via shell or execute a generated program.
- The probe uses the task container, declared paths and `/output` aliases. It skips ledger and native geometry checks and does not scan directories. Unknown results (including unavailable probes) do not restrict tools. The intervention is disabled near wrap-up, for planning, verification and repairs. Existing parseable files may count as progress even if incomplete; the actual lint and verifier still apply.
- Measure net prompt tokens at the next ordinary usage report after proactive compaction. If still at or above the threshold (100k by default) and the reduction is less than 5%, clip up to 16 older tool results longer than 1,000 characters, keeping their beginning and end. Preserve the latest four results, all call IDs, signed assistant turns and user instructions. Measure again without recursively trimming. The delta includes new content; it is not a causal estimate of tokens saved. Assistant-heavy histories can still grow.

**Offline replay, not an improved score.** `research/data/ple-glm-pilot-20261219/control-replay.json` retains only the 99 initial-worker responses visible to the harness (upstream call numbers and tool names) and eight before/after prompt-size pairs from the captured harness log. It omits the upstream-only responses noted above. The replay uses journal settlement times relative to the planner's last response, a simulated 3,200 seconds remaining, the same 1,260-second verifier reserve, and a synthetic unreplaced starter. It never executes recorded commands. The first reminder would occur after upstream call 37 (8:07 after planning, nine worker image requests), and construction focus after call 53 (14:17, 13 views). Two recorded image requests fall in that pause. The original behavior after intervention is unknowable. All eight recorded compactions removed one image and none reduced the next reported prompt by even 1%. The fallback tests use synthetic long tool outputs with those measured prompt pairs; they do not estimate real token savings.

Run `PLE_HARNESS_SERVE="$HOME/Dev/research/ple-harness-v230/serve.py" research/.venv/bin/python research/ple_delivery_replay.py -v` from tieout. Before promotion, measure time to first usable file, verifier reach, missing requirements, final reward and generation spend in a matched run.

## Freeze decision

[Staff allow documented model switches](https://www.kaggle.com/competitions/physical-engineerings-last-exam/discussion/761330). [Changed verification code](https://www.kaggle.com/competitions/physical-engineerings-last-exam/discussion/766276) is a separate follow-up; do not present a participant's interpretation as a staff ruling. Both candidates change executable code relative to the broad export. Keep generation commits and final SHA distinct. The [rubric](https://www.kaggle.com/competitions/physical-engineerings-last-exam/overview/evaluation) asks for two-model dev coverage. Use the task-matched rows in the draft, sourced from `research/data/ple-ledger.json` (`reward`, `tokens.input`, `tokens.output`, `estimated_cost_usd.total_if_no_cache_discount`); do not substitute public scores or interrupted trials.

After credentials arrive, follow the reproduction checklist. A strict tool return proves that the endpoint can consume the returned assistant turn and tool result; it cannot establish the effective [thinking level](https://www.kaggle.com/competitions/physical-engineerings-last-exam/discussion/763920). Keep task, effort, time limit and judge fixed across v2.24 and v2.29. Compare completed deliverables, structural failures, verifier reach, reward and cost. Do not promote on an ambiguous single rubric draw.
