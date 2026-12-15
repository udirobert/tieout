# Research track: SpreadsheetBench

Given a workbook and a plain-English instruction from a real Excel forum post, produce the workbook with the answer filled in. Fine-tune a model, build a harness around one, or both. The score is the share of tasks where every graded cell matches the golden workbook.

Dataset: [SpreadsheetBench Verified](https://huggingface.co/datasets/KAKA22/SpreadsheetBench), 400 human-validated tasks. Licence CC-BY-SA-4.0. Paper: [arxiv 2406.14991](https://arxiv.org/abs/2406.14991).

## Setup

```sh
uv sync
uv run data/download.py
```

Then install LibreOffice, which the scorer uses to recalculate formulas:

| OS | Install | Notes |
|---|---|---|
| macOS | `brew install --cask libreoffice` | tested |
| Linux | `sudo apt install libreoffice-calc` | tested on Debian 12 |
| Windows | use WSL2 with Ubuntu, then follow the Linux row | native Windows is not supported |

If `soffice` is somewhere else, set `SOFFICE=/path/to/soffice`. Run every script with `uv run`, for example `uv run evaluate.py --oracle`.

`download.py` pulls a 15 MB tarball from Hugging Face, checks its SHA-256, and unpacks it to `data/spreadsheetbench_verified_400/`. Direct link if you prefer:

```
https://huggingface.co/datasets/KAKA22/SpreadsheetBench/resolve/main/spreadsheetbench_verified_400.tar.gz?download=true
```

LibreOffice is only needed to score. The evaluator recalculates your output workbooks headlessly so formulas you write with openpyxl get values.

If you write formulas with openpyxl, newer Excel functions need the prefix Excel itself stores in the file, or both Excel and the LibreOffice recalculation return `#NAME?`: `_xlfn.XLOOKUP(...)`, `_xlfn.UNIQUE(...)`, `_xlfn.LET(...)`, `_xlfn.CHOOSECOLS(...)`, and `_xlfn._xlws.FILTER(...)`. Classic functions such as `SUM`, `SUMIFS`, `INDEX`, `MATCH`, `VLOOKUP` need no prefix. Dates must be written as real dates, not text.

## Data

```
data/spreadsheetbench_verified_400/
  dataset.json                 400 tasks
  spreadsheet/<id>/
    1_<id>_init.xlsx           the workbook you start from
    1_<id>_golden.xlsx         the expected result
    prompt.txt                 the instruction
```

One entry in `dataset.json`:

```json
{"id": "51-12", "instruction": "How can I create a VBA code that will count ...", "spreadsheet_path": "spreadsheet/51-12",
 "instruction_type": "Sheet-Level Manipulation", "answer_position": "B6", "answer_sheet": "Sheet1",
 "data_position": "A1:M7"}
```

| Type | Tasks |
|---|---|
| Cell-Level Manipulation | 275 |
| Sheet-Level Manipulation | 125 |

## Score

Only the cells in `answer_position` on `answer_sheet` are compared, after recalculation, with the official SpreadsheetBench normalisation: numbers rounded to 2 decimals, dates as Excel serials, empty string equals empty cell.

| Metric | Meaning | Use |
|---|---|---|
| `pass_rate` | tasks where every graded cell matches | ranking |
| `cell_accuracy` | graded cells that match, over all tasks | tie-break |
| `pass_rate_cell_level`, `pass_rate_sheet_level` | pass rate per instruction type | judges |

```sh
uv run evaluate.py --predictions submissions/<team>/predictions.jsonl
uv run evaluate.py --predictions submissions/<team>/predictions.jsonl --all   # every task counts, missing = fail
uv run evaluate.py --oracle            # golden vs golden, must be 1.0
uv run evaluate.py --predictions ... --out results.json                       # per-cell results as JSON
```

Without `--all` only the tasks present in `predictions.jsonl` are scored, which is what you want while iterating on a few ids. Judges always score with `--all`.

## Quick start

```sh
uv run baseline/llm_predict.py --out-dir submissions/my-llm --model deepseek/deepseek-v3.2 --ids 13-1,51-12
uv run evaluate.py --predictions submissions/my-llm/predictions.jsonl --no-recalc
```

`llm_predict.py` is a one-shot LLM baseline via [Pydantic AI](https://ai.pydantic.dev) + OpenRouter. Put `OPENROUTER_API_KEY` in `.env`. It writes `predictions.jsonl`, `outputs/<id>.xlsx`, `traces/<id>.jsonl` with one line per model call, and `run.log` into the out dir. `--concurrency 8` runs the 400 in minutes.

`tinker_predict.py` is the same baseline through [Tinker](https://tinker-docs.thinkingmachines.ai), for a base model or your fine-tuned checkpoint. `uv sync --extra tinker`, put `TINKER_API_KEY` in `.env`, then `--base-model Qwen/Qwen3-8B` and optionally `--model-path tinker://<run-id>/sampler_weights/final`.

Reference numbers for one-shot prompting, values not formulas, on all 400: DeepSeek-V3.2 55.8% pass, Qwen3.8-27B 59.0% pass, Gemini 3.7 Flash 68.3% pass.

## Fireworks clean-split training arm

Status: **zero-spend train-golden dataset built; free-tier Fireworks SFT
completed and promoted; paired direct-values holdout evaluation completed**.
The local values-SFT export has 263 rows covering 196/206 cell-level and 67/94
sheet-level train tasks, with zero held-out rows. The approved GLM 5.3 Flash
LoRA run completed 33/33 steps and promoted
`accounts/papajams/models/tieout-sb-values-300100-20261215`. Training evidence
is local and gitignored under `data/sft/fireworks_logs/sb-golden-300-100-v1/`
and `fireworks-training-runs/sb-golden-300-100-v1/`; evaluation evidence is
gitignored under `data/eval/fireworks_values_holdout_v1/`. The temporary SMI
copy used for evaluation was unloaded after scoring, no dedicated deployment
was created, and the unrelated pre-existing `jev-intent` SMI copy was not
modified. No Fireworks key should be committed.

Staged with zero spend:

- Frozen split `data/splits/sb_verified_300_100_v1.json`: 300 train / 100
  holdout, stratified by instruction type (206 cell + 94 sheet train; 69 cell
  + 31 sheet holdout), seed `20261214`, `split_hash`
  `sha256:67712364a651d2f59a6a07e23da33ff07d893d39f380879ec50a69c7fc00bde4`.
  Verify with `uv run python sb_split.py --check`.
- `sample_data.py --split-file data/splits/sb_verified_300_100_v1.json`
  restricts new sampling to train ids, refuses held-out or unknown `--ids`, and
  fails the SFT build if any trajectory id is outside the train split. Use a
  fresh `--out-dir` for post-freeze sampling. The legacy
  `data/sft/trajectories.jsonl` is a mixed pre-freeze archive: it may be fed to
  `build_sft_clean.py` for filtering, but it is not a clean sampling resume
  state.
- `build_sft_clean.py` filters to train ids, rejects held-out,
  parse-broken / schema-invalid / oversized completions, missing graded cells,
  extra output cells, and any value mismatch against the train task's golden
  workbook. Valid completions are normalized to sorted minified JSON. It
  re-renders every training input under the canonical values contract
  (`values-all-graded-cells-v1`): even sheet-level rows verified via
  codegen are trained as workbook/instruction → all-graded-cell JSON, not as
  codegen prompt → values JSON. Outputs are `sft_train.jsonl`,
  `fireworks_sft.jsonl`, and `manifest.json` with split, serializer, input/output
  contract, coverage-readiness, provenance, and output hashes. The explicit
  `--from-train-goldens` mode builds the same export zero-spend directly from
  train-split golden workbooks; pair it with `--no-balance` when the intent is
  to keep every valid extracted row rather than downsample to a class ratio.
- `train_lora_fireworks.py` is dry-run by default: it validates the manifest
  and dataset against the frozen split, verifies the canonical input contract
  and exact train-golden agreement, and refuses datasets that do not cover at
  least 20% of the frozen train tasks for each instruction kind unless
  `--allow-unbalanced` is explicit. `--execute` requires `FIREWORKS_API_KEY`,
  a checkout of `fw-ai-external/cookbook`, and a simple lowercase
  `--output-model-id` so the final checkpoint is promoted. Install the cookbook
  in `<cookbook>/training/.venv`; for cookbook `2026.12.7.2`, pin
  `fireworks-ai==1.2.44` because `1.2.45` removed concurrency exports the
  cookbook still imports. Post-training evaluation/inference is billed.

Operator sequence for the zero-spend train-golden values-SFT arm:

```bash
uv run python build_sft_clean.py \
  --from-train-goldens \
  --no-balance \
  --out-dir data/sft/golden_300_100_v1
uv run python train_lora_fireworks.py \
  --sft data/sft/golden_300_100_v1/sft_train.jsonl \
  --fireworks-data data/sft/golden_300_100_v1/fireworks_sft.jsonl \
  --manifest data/sft/golden_300_100_v1/manifest.json  # dry run
```

The Fireworks launcher remains network-free unless `--execute` is passed.
Generated `data/sft/clean_*`, `golden_*`, `postfreeze-*`, `codegen_*`, and
Fireworks log directories are local artifacts and gitignored; rebuild them rather than
committing derived benchmark data. Post-freeze rejection sampling is now
optional rather than required for values-only SFT. It remains useful only if
the experiment explicitly needs model-elicitation/acceptance-rate evidence or
a future richer target such as reasoning or codegen. If used, run it only with
an explicit model, budget, and owner approval:

```bash
uv run python sample_data.py \
  --dataset-dir data/spreadsheetbench_verified_400 \
  --out-dir data/sft/postfreeze-pilot \
  --split-file data/splits/sb_verified_300_100_v1.json \
  --n 8
uv run python build_sft_clean.py \
  --trajectories data/sft/postfreeze-pilot/trajectories.jsonl \
  --out-dir data/sft/clean_300_100_v1
```

Frozen direct-values evaluation protocol (pre-registered before paid
inference):

- `evaluate_fireworks_values.py` is dry-run by default and requires
  `--execute` before any inference request. The full run selects exactly the
  frozen 100-task holdout; smoke tests must use train IDs or synthetic inputs,
  never a holdout subset.
- Base and tuned arms render the same canonical `values-all-graded-cells-v1`
  input. Frozen decoding is temperature `0`, `max_completion_tokens=6000`,
  `reasoning_effort=max` (matching the `glm53_flash` training renderer's
  default Max-effort prefix), standard/default service tier, no JSON-mode or
  schema constraint, and no content repair or fallback. Transport retries are
  allowed; a final unrecovered API failure aborts the arm so partial successful
  responses can be resumed rather than silently scored as model failures.
- Responses are parsed with the harness-compatible lenient parser and written
  into output workbooks. Parse/write failures leave the output missing and
  score as failure. Strict canonical-schema, exact-canonical-text, graded-cell
  coverage, truncation, reasoning-size, token-usage, latency, and cost metrics
  are recorded separately. Local scoring uses `recalc=False` because this arm
  writes values directly and LibreOffice is not part of the frozen comparison.
- Generation must not inspect holdout golden workbooks. Goldens are read only
  by the local scorer after generation. Artifacts under
  `data/eval/fireworks_values*/` are gitignored.
- The preflight cost bound treats input characters as tokens, uses the hard
  output-token cap, and adds a 20% contingency; `--execute` refuses to run if
  that conservative bound exceeds `--cost-ceiling`.
- This is a paired direct-values mechanism evaluation. It is evidence about
  the SFT contract, but it is not by itself the final promotion-gate comparison
  against the full base-plus-harness pipeline.

Example dry run:

```bash
uv run python evaluate_fireworks_values.py \
  --out-dir data/eval/fireworks_values_holdout_v1
```

First paired holdout result (2026-12-15, exact frozen protocol above; train
smoke ID `105-24` only, then all 100 holdout inputs):

- Strict benchmark outcome: base 46/100 pass versus tuned 61/100 pass
  (+15 points); cell accuracy 5.98% versus 22.66%. Treating truncation as a
  frozen-budget failure, an exploratory exact McNemar comparison gives 23
  tuned-only passes, 8 base-only passes, and p≈0.011. This headline is mainly
  a completion/contract result, not evidence of a semantic reasoning gain.
- Completion and format: base produced parseable workbooks for 56/100 tasks
  and hit the 6,000-completion-token cap on 44; tuned produced parseable
  workbooks for 94/100 and hit the cap on 6. Exact canonical text was 51/100
  versus 92/100, and exact graded-cell coverage was 55/100 versus 90/100.
- Reasoning/efficiency: base used 346,153 reasoning tokens (94.2% of its
  completion tokens); tuned used zero reported reasoning tokens. Tuned output
  tokens fell 74.9%, usage-derived cost per arm fell 64.2%, and mean latency
  fell 73.9% (17.2s to 4.5s). Full paired evaluation cost was $0.2911 by
  returned token usage; including the two train-smoke calls, total spend was
  $0.2928 versus the approved conservative bound of $0.9057 and $1 ceiling.
- Semantic comparison on the 56 tasks both arms completed: base passed 46/56
  versus tuned 43/56, while micro cell accuracy was essentially tied
  (95.22% versus 95.33%). Discordance was 8 base-only versus 5 tuned-only
  (exploratory exact McNemar p≈0.581). Thus the adapter reliably learned the
  direct-output contract, but this evaluation does not show a meaningful
  semantic improvement once both models produce complete outputs. A full-cell
  re-read of the common-completed failures found similar total wrong-cell
  counts (42 base versus 41 tuned) but a shifted mixture: base wrong cells
  were predominantly missing values (32 missing, 5 numeric, 5 string), while
  tuned wrong cells were concrete but wrong substitutions (19 numeric, 21
  string, 1 spurious value, no missing values). In other words, values-SFT
  removed conservative blanks/omissions without improving the underlying
  lookup/arithmetic fidelity. This is aggregate evaluation analysis only; it
  must not be used for task-specific holdout repair or training.
- Size skew: the six tuned-truncated tasks contain 10,156 of 13,974 graded
  cells (72.7%), so the headline cell-accuracy metric is dominated by very
  large answer ranges that cannot fit the values-only contract within the
  frozen cap. Large structural rewrites still need a codegen or hybrid arm;
  values-only SFT is best interpreted as a compact-output mechanism arm.
- Across all completed tuned failures, remaining errors are mostly wrong
  numeric values, blanks/missing values, spurious values for blank targets,
  and date/string-format mistakes.
  Local artifacts include `analysis.json`, per-arm `scored_items.json`,
  responses, output workbooks, cost records, and SMI load/unload/resource
  verification under the gitignored evaluation directory.

### Train-only codegen arm

Status: **train-only sampling, dataset construction, free-tier training, and
the first paired codegen holdout evaluation completed; the adapter improved
output completion but did not improve strict pass rate**. The generation
artifacts (including train-only raw candidate scripts for audit/re-verification,
but not raw hidden reasoning) are local-only and gitignored. A static validation
bug was found after the first 8 purchased candidates: the gate counted
`SUMMARY_JSON` source occurrences and wrongly rejected valid try/except scripts
with separate success/error print branches. The run was stopped before further
spend, the validator was fixed in commit `c28f196`, and local re-verification
of saved raw candidates recovered 4 exact accepted scripts without another API
call. All counts below use the corrected validator.

The target population is defined entirely from the frozen train split. The
values-only arm excludes 37 train tasks because their canonical golden JSON is
too large or uses a scalar outside the values contract. One of those tasks has
no graded-cell value change between init and train golden, so execution
correctness cannot distinguish a transformation from a no-op; the codegen
target therefore contains 36 train tasks: 26 sheet-level and 10 cell-level,
totaling 277,208 graded cells. Of the original exclusions, 36 are `too_long`
and one is `unsupported_golden_scalar`. These tasks are exactly where
enumerating every output cell is the wrong interface. The held-out evaluation
motivated the need for this arm at the aggregate level, but no holdout ID,
instruction, golden, verifier result, or task-specific failure example is used
to select or filter codegen training data.

Canonical contracts:

- Input: `codegen-openpyxl-script-v1`, rendered by
  `codegen_sft.canonical_codegen_input`. Mutable category-skill fragments are
  excluded from both the system and user messages: the system is the static
  `CODEGEN_SYSTEM`, and `build_codegen_prompt(..., include_skill=False)`
  suppresses the user-prompt copy, so overlay edits cannot silently alter
  frozen training inputs.
- Output: `python-fence-openpyxl-script-v1`, exactly one fenced Python block
  and no prose. The script must pass the harness executor's static import and
  builtin checks, contain at least one `SUMMARY_JSON` print path, reference both
  `INIT_XLSX` and `OUT_XLSX`, and be at most 24,000 visible completion characters.
  Execution must emit exactly one summary line with status `ok`.
- Acceptance: every candidate is executed against a copy of the train task's
  init workbook. The output workbook must pass the golden-independent harness
  sanity/post-checks and then agree with the train golden on every graded cell
  under the same scalar-equality rules used by the local scorer. Scripts that
  leave formulas without calculated values therefore do not pass this values
  comparison; accepted targets must materialize the final graded values.
- Dedup/coverage: `build_codegen_sft.py` canonicalizes whitespace inside the
  single fenced block, dedupes identical scripts, keeps at most two accepted
  scripts per task, and records overall and per-kind target-group
  coverage/readiness in `manifest.json`. It hard-fails if any held-out ID
  appears rather than silently filtering it.
- Trainer gate: `train_codegen_lora_fireworks.py` is dry-run-first. It
  revalidates the frozen split, file hashes, exact re-rendered canonical input,
  canonical script output, target-group readiness, and the hash of the codegen
  verification module recorded by the builder. It does not re-execute scripts;
  execution correctness is established when the dataset is built.

Network-free dry-run command:

```bash
uv run python sample_codegen_sft.py \
  --target-group values-excluded \
  --out-dir data/sft/codegen_values_excluded_v1 \
  --n 3 \
  --max-completion-tokens 8000
```

The current dry-run plan for all 36 train-only values-excluded tasks is:
GLM 5.3 Flash serverless chat completions, temperature 0.7,
`max_completion_tokens=8000`, `reasoning_effort=max`, standard/default service
tier, three samples per task (108 requests), API concurrency 4, and at most
two concurrent local verification subprocesses. The conservative
standard-rate bound treats characters as input tokens and assumes every
response reaches the output cap: at most 1,262,832 input tokens and 864,000
output tokens, or $0.746 including a 20% contingency. Local verification uses
the harness's 120-second per-script timeout, so wall-clock time can be
substantial even though the dollar bound is small. The hard ceiling remains
$1.00. `--execute` additionally requires an explicit `--approval-quote` in the
same invocation.

First train-only sampling result (2026-12-15, exact approved plan above):

- Coverage/integrity: exactly 108 request rows, 3 for each of the 36 selected
  train tasks; zero holdout or outside-train IDs; usage fields present on all
  rows; no raw reasoning text stored. Usage-derived cost was **$0.43979969**,
  below the $0.746 conservative bound and $1 ceiling. Prompt tokens were
  587,307, of which 384,928 were cached; output tokens were 795,790, of which
  776,711 (97.6%) were reasoning tokens.
- Outcome: 25 candidates exact-passed execution and train-golden verification
  across 15 unique tasks. `build_codegen_sft.py` re-verified all of them and
  kept 21 rows after the two-per-task cap: 18 sheet-level and 3 cell-level rows.
  Initial target coverage was 15/36 tasks overall (41.7%), 13/26 sheet-level
  (50.0%), and 2/10 cell-level (20.0%), so the cell-coverage gate initially
  blocked training.
- Failure mode: 72 responses were empty visible scripts because all 8,000
  completion tokens were consumed as reasoning tokens; 8 more were unsafe or
  syntactically invalid/truncated scripts, and only 3 reached execution but
  mismatched the train golden. Thus the dominant sampling failure is output
  budget/reasoning allocation at `reasoning_effort=max`, not verified semantic
  incorrectness.
- Local artifact size is about 2.2 MB under
  `data/sft/codegen_values_excluded_v1/`; the initially built Fireworks export
  was 21 rows with maximum combined message length about 25.3k characters.

Supplementary cell-level sampling result (2026-12-15): after the initial
coverage shortfall, the owner approved exactly 16 additional requests: two
samples for each of the 8 remaining cell-level train tasks
(`37462,42216,45738,53161,54196,54667,57232,9569`), temperature 0.7,
`max_completion_tokens=12000`, `reasoning_effort=max`, standard/default tier,
and a $0.25 ceiling. The run completed exactly 16/16 requests with zero
holdout/outside-train IDs and cost **$0.09826896**. It produced exact accepted
scripts for 2 tasks (`54196` and `57232`); 12 responses were empty after
consuming the cap as reasoning tokens, and 2 visible scripts mismatched the
train golden. Combined train-only sampling spend is therefore
**$0.53806865**. The combined builder input contains 27 verified candidates
(25 initial + 2 supplementary).

Final combined dataset: `data/sft/codegen_values_excluded_combined_v1/built/`
contains **23 rows across 17 train tasks**: 18 sheet-level rows and 5
cell-level rows. Coverage is 17/36 tasks overall (47.2%), 13/26 sheet-level
(50.0%), and 4/10 cell-level (40.0%); readiness is true with no reasons. The
Fireworks export SHA-256 is
`7a2a9b08c1118ab5d578fa6e01a4b4c527df8f21d78b2705f5295841decb37e6`. Offline
tokenizer preflight with the cached GLM 5.3 Flash tokenizer rendered a maximum
sequence of 11,272 tokens, mean 5,469 tokens, aggregate 125,790 tokens, and no
rows over the configured 32,768-token sequence budget. The trainer gate
accepted this dataset in dry-run mode.

Codegen training result (2026-12-15): the owner approved the exact one-epoch
free-tier Serverless Training API plan. The run completed 3/3 optimizer steps
in 256.9 seconds and promoted
`accounts/papajams/models/tieout-sb-codegen-300100-20261215` successfully.
Step losses were 0.3841, 0.3618, and 0.2833; final gradient norm was 2.1202.
The trainer consumed 125,790 sequence tokens, matching the offline preflight.
The recipe's final `cost` field was null, but the run was accepted with
`training_tier=free`; expected training cost is $0. The training session was
deleted after promotion to release the free-tier slot, the promoted model
remained `READY`, checkpoint metadata remained listable, and no deployment,
inference, serving resource, or holdout evaluation was created. Local evidence
is under `research/data/sft/fireworks_logs/sb-codegen-values-excluded-v1/` and
`fireworks-training-runs/sb-codegen-values-excluded-v1/run.md` (both
gitignored). This training loss is only fit to the 23 train-only scripts; it
is not evidence of holdout generalization.

After sampling, build and inspect the dataset before any training approval:

```bash
cat \
  data/sft/codegen_values_excluded_v1/codegen_trajectories.jsonl \
  data/sft/codegen_cell_max12k_v1/codegen_trajectories.jsonl \
  > data/sft/codegen_values_excluded_combined_v1/codegen_trajectories.jsonl
uv run python build_codegen_sft.py \
  --trajectories data/sft/codegen_values_excluded_combined_v1/codegen_trajectories.jsonl \
  --out-dir data/sft/codegen_values_excluded_combined_v1/built
uv run python train_codegen_lora_fireworks.py \
  --sft data/sft/codegen_values_excluded_combined_v1/built/sft_train.jsonl \
  --fireworks-data data/sft/codegen_values_excluded_combined_v1/built/fireworks_sft.jsonl \
  --manifest data/sft/codegen_values_excluded_combined_v1/built/manifest.json  # dry run
```

A key interpretation risk is direct-script distillation: accepted targets
contain the final script, not the teacher's hidden reasoning. The values arm
showed that this kind of SFT can suppress reported reasoning tokens. That is
less damaging here than in values-only output because the script itself encodes
the transformation procedure, but it is still an explicit experimental
question. The evaluation must therefore report reasoning tokens/visible script
tokens separately; a semantic failure with collapsed reasoning would motivate
a reasoning-preserving or verifier-guided arm rather than more of the same SFT.

Codegen evaluation protocol and result:
`evaluate_fireworks_codegen.py` compares base GLM 5.3 Flash with
`accounts/papajams/models/tieout-sb-codegen-300100-20261215` using identical
canonical codegen inputs, executes at most one statically validated script per
response in the harness sandbox, and scores the resulting workbooks with
`recalc=False`. Scripts must satisfy the execution contract (safe script,
exactly one successful summary line, readable output workbook) to be scored;
sanity/postcheck failures are recorded but the produced workbook is still
scored, since missing or erroneous cells are already wrong under the scorer.
Consistent with the values evaluation, script extraction is harness-lenient;
strict exact canonical fenced-output compliance is reported separately rather
than silently treated as the same metric. The runner reports completion,
static-rejection, execution failure, pass rate, cell accuracy, output/script
tokens, reasoning size, latency, and cost.

The target population was the frozen holdout subset selected by the
inference-time hybrid routing rule `sheet-or-large`: every sheet-level task,
plus cell-level tasks whose declared answer range contains more than 100 graded
cells. This uses instruction type and answer-range metadata only, never holdout
golden workbook contents or verifier feedback. In the frozen holdout it selects
36 tasks: 31 sheet-level and 5 cell-level. The network-free dry-run prompt hash
is `8f61f4b4d36646db162612b1065807b3d52394ff8d80d0978018f2aebb55050b`.
Tokenizer preflight measured approximately 106,927 input tokens per arm before
chat-template overhead; the conservative character-based upper bound remains
500,482 input tokens across both arms.

The approved paid plan was: load only the codegen adapter onto serverless SMI
(no deployment), smoke-test base and tuned on train task `433-47` (upper bound
about $0.016), then run the 36-task paired holdout evaluation with temperature
0.0, `max_completion_tokens=12000`, `reasoning_effort=max`, standard/default
tier, API concurrency 8, and at most 2 concurrent local script executions.
Each candidate script retains the harness's 120-second execution timeout, so
wall-clock time can be substantial even though execution itself adds no API
cost. The full-eval conservative upper bound is $0.507, or $0.608 with 20%
contingency;
the proposed ceiling is $0.75 including smoke. `fireworks_smi.py` records SMI
status/load/unload evidence and refuses to unload any copy whose backing model
does not match the codegen adapter. The pre-existing unrelated SMI copy must
not be touched. No response-format constraint, repair, content retry, or
holdout pilot is part of the plan. Aggregate holdout evidence may motivate the
next mechanism, but task-specific holdout failures must not be repaired into
training data or prompts.

First paired codegen holdout result (2026-12-15, exact approved protocol
above):

- Train smoke: train task `433-47` passed under both arms with exact canonical
  scripts. Because this is a training task, that result validates plumbing only
  and is not generalization evidence. Smoke cost was $0.0049864. Base used
  6,601 reasoning tokens before a 915-token visible completion; tuned used zero
  reasoning tokens and a 1,051-token visible completion.
- Strict benchmark outcome, with missing outputs scored as failure: base passed
  **19/36** (52.8%) versus tuned **16/36** (44.4%); pass-rate delta was -8.3
  points. Overall cell accuracy was **57.28% base versus 73.69% tuned**
  (+16.4 points) because tuned produced partially correct workbooks on large
  tasks where base often produced no workbook. Strict paired discordance was 13
  both-pass, 6 base-only, 3 tuned-only, and 14 neither; exploratory exact
  McNemar p≈0.508. Thus the pass-rate difference is not statistically meaningful
  in either direction, and the adapter does **not** meet a promotion gate
  requiring pass-rate improvement.
- Output completion: base wrote scorer-readable outputs for 19/36 tasks and
  tuned for 27/36. Completion discordance was 16 both-output, 3 base-only, 11
  tuned-only, and 6 neither (exploratory exact McNemar p≈0.057). Base statically
  valid/exact-canonical responses were 19/36; 16 rejections were empty after
  consuming the completion cap as reasoning and one omitted the required
  workbook references. Tuned statically valid/exact-canonical responses were
  31/36; its five static rejections were two reasoning-cap-empty responses and
  three unsafe/invalid scripts. Four additional tuned scripts executed but did
  not produce `OUT_XLSX`.
- Semantic quality conditional on completion: every base output passed (19/19).
  Tuned passed 16/27 output-written tasks. On the 16 tasks where both arms wrote
  scorer-readable outputs, base passed 16/16 versus tuned 13/16; micro cell
  accuracy was 100.00% versus 99.15%. This is the central negative result:
  direct-script SFT improved output production, but when base completed it was
  more reliable, while tuned introduced concrete transformation errors.
- Type breakdown: sheet-level pass rates were base 19/31 versus tuned 15/31;
  large cell-level pass rates were base 0/5 versus tuned 1/5. Large cell-level
  micro accuracy was 0% base versus 33.78% tuned because base exhausted its
  reasoning budget before emitting a script on all five. Tuned's wrong-output
  mixture included wrong row/key selection, wrong numeric aggregation, trailing
  whitespace/date formatting, missing output blocks, spreadsheet error values
  such as `#N/A`, and one near-miss truncated string. This aggregate
  analysis may motivate future mechanisms but must not be used for task-specific
  holdout repair.
- Reasoning/efficiency: base used 298,279 of 309,993 completion tokens as
  reasoning (96.2%) and had zero zero-reasoning responses. Tuned used 39,314 of
  79,060 completion tokens as reasoning (49.7%); 31/36 responses reported zero
  reasoning tokens, while two consumed the entire cap as reasoning. Tuned's
  usage-derived arm cost was 67.5% lower ($0.05563925 versus $0.17110575) and
  mean API latency was 62.9% lower (19.6s versus 52.9s). Cost per strict pass
  was about $0.00348 tuned versus $0.00901 base, but this efficiency comparison
  does not override the lack of pass-rate improvement.
- Cost reconciliation: artifact-recorded holdout generation spend was
  **$0.226745**; including smoke, recorded evaluation spend was **$0.2317314**.
  During the first tuned-arm attempt, a local executor timeout bug crashed the
  runner after some requests were already in flight. The bytes/str timeout bug
  was fixed in commit `3244a6f` and the same artifact directory was resumed.
  No response was regenerated because of a model-side failure or low score;
  only requests whose records were lost in the local crash could be repeated.
  Scheduling evidence bounds the possibly repeated in-flight tuned requests at
  eight; if all eight had been billed at the full output cap, additional
  unrecorded spend would be at most $0.0509733
  (about $0.0120798 if their usage matched the rerun). Even the conservative
  worst-case total, **$0.2827047 including smoke**, is far below the approved
  $0.75 ceiling.
- Resource reconciliation: the temporary SMI copy
  `accounts/papajams/deployedModels/tieout-sb-codegen-300100-20261215-kj82w7gi`
  was unloaded. Post-teardown status shows zero deployments and only the
  unrelated pre-existing `jev-intent` serverless copy still deployed. Local
  gitignored artifacts include responses, output workbooks, predictions,
  `scored_items.json`, per-arm summaries, paired comparison, cost records, and
  SMI load/unload/status evidence under `data/eval/fireworks_codegen_holdout_v1/`.
- Interpretation: this is a negative semantic-generalization result for the
  first direct-script codegen adapter, despite improved contract compliance,
  cell-level partial credit, latency, and cost. It does not justify more of the
  same direct-script SFT as-is. The next mechanism should separate output-format
  learning from transformation reasoning — for example reasoning-preserving
  supervision, train-only verifier-guided optimization, or a controlled decoding
  baseline — before any further paid holdout evaluation.

Zero-spend hybrid reanalysis (2026-12-15): `analyze_fireworks_hybrid.py`
combines only the already-generated and already-scored values/codegen holdout
artifacts. It performs no inference and reads no additional golden workbooks;
it validates matching split hashes, arm task-ID sets, the frozen `sheet-or-large`
selection recorded in the codegen config, and per-task graded-cell counts.
The gitignored artifact is `data/eval/fireworks_hybrid_reanalysis_v1/analysis.json`.

- Upfront `sheet-or-large` routing is not a pass-rate win. Routing those 36
  tasks to codegen and the remaining 64 to the tuned values adapter gives
  57/100 pass with tuned codegen (versus 61/100 for tuned values alone) or
  60/100 with base codegen. Cell accuracy rises sharply (74.52% and 59.36%
  versus 22.66%), but replacing values outputs wholesale discards many tasks
  the values adapter already solves.
- A narrow values-first fallback is more promising. If codegen is called only
  when the tuned values arm produces no workbook, the recombined system passes
  **63/100** with **77.86%** cell accuracy; only 6 codegen calls are needed,
  raising usage-derived cost from $0.07673545 to $0.08530655. If the trigger
  also includes outputs that omit required graded cells — inference-time
  contract evidence, not golden feedback — the recombined system passes
  **64/100** with **77.55%** cell accuracy; 8 codegen calls cost $0.01373365
  extra, for $0.0904691 total before the small unrecorded duplicate-request
  uncertainty documented above. Mean measured API latency rises only from 4.5s
  to about 5.6s per task because fallback triggers are rare; local script
  execution time is additional and was not included in either arm's latency
  field.
- These fallback gains cannot overwrite a passing primary answer under the
  same deterministic outputs: missing output or omitted required graded cells
  already guarantee primary failure, so fallback can only add passes on those
  triggered tasks while adding cost. In the recomputed artifacts the refined
  trigger adds 3 passes and loses none. Nevertheless, the refined rule was
  selected after inspecting aggregate results, so this is hypothesis-generating
  rather than confirmatory holdout evidence. It needs train-only validation or
  a fresh pre-registered confirmation before promotion.
- The improvement is concentrated in sheet-level tasks: the refined fallback
  reaches 23/31 sheet-level passes, while large cell-level pass remains 0/5.
  Large cell-level manipulation therefore remains an unresolved population.
- Tuned values and tuned codegen are highly complementary on the 36-task
  codegen population: 9 both-pass, 11 values-only, 7 codegen-only, 9 neither,
  for a union of 27/36. Much of that union is not reachable by the simple
  contract fallback because values often emits a complete-looking but wrong
  answer. This motivates future verifier/selection work, but oracle-style
  per-task cherry-picking would be leakage and is not a valid mechanism.
- Practical implication: the first useful hybrid design is not `codegen instead
  of values` for large/sheet tasks. It is `values first; codegen only on
  inference-time contract failure`, possibly followed by a validated quality
  selector for complete-but-suspect outputs. The next experiment should validate
  that cascade on train tasks absent from the relevant SFT exports before any
  further holdout evaluation.

Train-validation cohort and evaluator hardening (2026-12-15):
`build_cascade_validation_cohort.py` performs a zero-spend provenance analysis
of the frozen train split and the two SFT manifests. It independently recomputes
the 36-task `values-excluded` codegen target population, verifies both export
hashes and identity-bearing row task IDs, verifies the values-SFT training
complement against canonical-values extraction exclusions, removes the 17 tasks
represented in codegen-SFT, and writes the gitignored artifact
`data/validation/cascade_values_excluded_train_v1/cohort.json`. The resulting
train-only validation cohort has **19 tasks absent from both SFT exports**:
13 sheet-level and 6 cell-level, totaling 235,985 graded cells, with cohort hash
`ef304b59777c59d298f413a17f7dcbaa443b75ebac554dc23acdcbaa50e4d8b3`.
"Absent" means absent from these SFT exports, not a guarantee about base-model
pretraining exposure. This cohort is suitable for validating the cascade on the
large-output-interface population, but it does **not** provide uncontaminated
compact-task validation because values-SFT included most compact train tasks.
It is also a hard, nonrandom slice: because codegen-SFT coverage arose from
rejection-sampling acceptance, the validation remainder is enriched for tasks
the teacher failed to solve.

The future codegen evaluator is hardened without changing the already reported
holdout artifacts or their frozen interpretation:

- Generation records are now appended to `generation_records.jsonl` immediately
  after each response and before local script execution. On resume, an
  unexecuted generation is reused only when task, model, prompt hash, contract,
  and decoding fields exactly match the current plan; stale, duplicate, or
  ambiguous rows fail closed before any new billed request. Reused generations
  are marked in the final records.
- Executor records now include wall-clock `execution_duration_ms`, and response
  records retain bounded 1,000-character stdout/stderr diagnostic tails in
  addition to their lengths and hashes. Aggregate generation summaries report
  mean/total execution duration separately from API latency.
- The static executor no longer treats direct `re.compile(...)` as the banned
  builtin `compile`; builtin or other-attribute `compile` remains rejected.
  This affects future evaluations only and is not a rescoring of the completed
  codegen holdout comparison.
- The values evaluator now persists per-item scorer output in
  `scored_items.json`, matching the codegen evaluator. This is an artifact
  persistence fix; it does not change scoring logic or prior reported results.

`analyze_cascade_validation.py` is the deterministic zero-spend combiner for
the train-only validation. It validates the cohort hash, requires the
values arm to cover exactly the 19 cohort tasks, reconstructs the trigger using
only response-contract fields (missing output or a positive
`coverage_missing_cells`), requires the codegen arm to cover exactly that
triggered ID set, verifies consistent arm/model metadata, and fails closed on
incomplete or inconsistent artifacts. It then combines already scored items
into values-only, triggered-codegen, cascade, kind-breakdown, cost,
API-latency, and codegen-execution-latency metrics without reading golden
workbooks or calling a model.

Train-only cascade validation (executed 2026-12-15 under the approved **$0.35
hard ceiling**): stage 1 was exactly 19 tuned-values requests at temperature 0,
`max_completion_tokens=6000`, `reasoning_effort=max`, standard/default tier;
prompt hash
`3692eb4d760e5bb8b57cf82d6ef3c41f53527cf4019308de59fe021ba55d18e8`.
Artifact-recorded stage-1 cost was **$0.0616504**, below the $0.113 contingency
bound and $0.12 evaluator ceiling. The deterministic inference-time trigger
fired for **13/19** tasks:
`118-50,170-13,194-19,24-23,247-24,290-27,341-40,408-5,41-47,455-35,45738,80-42,9569`.
Stage 2 was exactly 13 tuned-codegen requests at temperature 0,
`max_completion_tokens=12000`, `reasoning_effort=max`, standard/default tier;
triggered-subset prompt hash
`3529fd9aaab52c68e1cc628e0ee6ba71ffea96a846a898e98659e35d0f0a019d`.
Artifact-recorded stage-2 cost was **$0.03563445**, below the adaptive $0.127
contingency bound and $0.19 evaluator ceiling. The run therefore used **32 of
at most 38 approved requests** and cost **$0.09728485**, below the conservative
$0.295 plan bound and the $0.35 hard ceiling. No content repair or content retry
was used. Session-created SMI copies
`tieout-sb-values-300100-20261215-w4yr67xl` and
`tieout-sb-codegen-300100-20261215-oc15hlyv` were unloaded afterward; final
verification showed zero deployments and only the unrelated pre-existing
`jev-intent` copy still deployed.

| strategy | scored tasks | strict pass | cell accuracy | artifact-recorded cost |
|---|---:|---:|---:|---:|
| values only on cohort | 19 | 1/19 = 5.26% | 4.88% | $0.0616504 |
| tuned codegen on triggered tasks | 13 | 4/13 = 30.77% | 58.16% | $0.03563445 |
| values-first cascade on cohort | 19 | **4/19 = 21.05%** | **58.24%** | **$0.09728485 total** |

The cascade adds 3 strict passes and 53.36 points of cell accuracy over values
only; marginal codegen cost per added pass is about **$0.011878**. Mean values
API latency is 24.325s. Amortized serial API latency across the cohort is
38.198s per task. Codegen local execution is small in this run: 4.115s total
across the 10 executed scripts, or 0.217s amortized per cohort task; API latency
excludes local values workbook writing.

The trigger decomposition is the important mechanism result:

- **No-output trigger, 9 tasks:** values passed 0/9 and had zero correct graded
  cells because the responses truncated before producing workbooks. Codegen
  passed **3/9** and reached 56.24% cell accuracy on those tasks. All net strict
  pass gains came from this catastrophic missing-output group.
- **Positive missing-cell-coverage trigger, 4 tasks:** values passed 1/4 with
  86.13% cell accuracy; the cascade also passed 1/4 but reached 93.07% cell
  accuracy. The pass count did not improve because `170-13` regressed while
  `9569` improved. A positive `coverage_missing_cells` count is therefore not
  a reliable pass-failure trigger: an incomplete values response can still pass
  when omitted cells already contain correct values in the init workbook.
- **No trigger, 6 tasks:** all six complete-contract values outputs failed
  strictly. This confirms the known cascade blind spot: inference-time contract
  evidence cannot detect complete-but-wrong semantic outputs.

Codegen produced exact canonical/static-valid scripts and scorer-readable
workbooks for **10/13** triggered tasks. The other three hit the 12k completion
cap and were contract-rejected; two consumed all 12k tokens as hidden reasoning
and emitted no visible script, while the third produced a long invalid/unsafe
script with no hidden reasoning. Codegen generation cost is dominated by those
three cap-exhaustion cases.

Interpretation: this train-only validation supports the narrow fallback from
values to codegen when values catastrophically fails to produce a workbook. It
does **not** validate the broader positive-missing-cell trigger as a strict
pass-rate improvement, even though that broader trigger improved aggregate cell
accuracy in this cohort. It also does not validate compact-task trigger rates
or representative target-population performance: the cohort is a hard,
nonrandom remainder enriched for tasks the codegen teacher failed to solve. No
holdout inputs, outputs, or outcomes were used. This is mechanism-selection
evidence, not a fresh holdout confirmation.

Artifacts are `data/eval/fireworks_values_cascade_validation_v1/`,
`data/eval/fireworks_codegen_cascade_validation_v1/`, and
`data/validation/cascade_values_excluded_train_v1/cascade_analysis.json`.

Zero-spend counterfactual recombination supports narrowing the candidate rule
to missing-output-only fallback. Using the same already-generated outputs but
calling codegen only for the 9 tasks where values produced no workbook gives
the same **4/19** strict pass rate, 57.89% cell accuracy, and a lower total
artifact-recorded cost of **$0.08534355**. Compared with the broader cascade,
that is equal strict pass, 0.35 points lower cell accuracy, and $0.0119413 less
codegen spend. This counterfactual is recorded in
`cascade_analysis.json` as `missing_output_only_counterfactual`; it is not a
separate inference run.

Failure classification motivates a small semantic-complementarity probe before
a decoding study. Three triggered codegen responses exhausted the 12k cap, but
six untriggered values outputs were complete-contract yet all failed strictly,
and several executed codegen scripts were semantic near misses or partial
misses rather than format failures: `341-40` missed 3 of 11,917 graded cells,
`41-47` missed 8 of 6,403, `118-50` missed 22 of 9,998, while `247-24`,
`170-13`, and `45738` had larger semantic gaps. The first question is therefore
whether codegen has any complementary correctness signal on tasks where values
produces complete-but-wrong output. If it does not, a semantic trigger or
selector has little headroom; if it does, trigger/quality-selection work is
justified before spending on decoding variants.

Train-only untriggered-codegen probe (executed 2026-12-15 under the approved
**$0.10 additional hard ceiling**): exactly six tuned-codegen requests were run
for `208-20,37462,395-36,42216,53161,54667` at temperature 0,
`max_completion_tokens=12000`, `reasoning_effort=max`, standard/default tier.
Prompt hash:
`2a8a85dab5111db18e4694fb243b0fdd7fb33ed463b8b4766d668a30fe6977e0`.
Artifact-recorded cost was **$0.0071659**, far below the $0.055 contingency
bound. Session-created SMI copy `tieout-sb-codegen-300100-20261215-cpuxfjts`
was unloaded afterward; final verification again showed zero deployments and
only the unrelated pre-existing `jev-intent` copy deployed.

The primary endpoint was negative: both values and codegen passed **0/6**. The
secondary endpoint was worse for codegen, not better:

| task | kind | values correct / graded | codegen correct / graded | codegen status |
|---|---|---:|---:|---|
| `208-20` | sheet-level | 221/222 | 195/222 | output written |
| `37462` | cell-level | 238/241 | 0/241 | output written |
| `395-36` | sheet-level | 201/300 | 201/300 | output written |
| `42216` | cell-level | 289/320 | 0/320 | contract rejected |
| `53161` | cell-level | 44/208 | 0/208 | execution failed |
| `54667` | cell-level | 0/56 | 2/56 | output written |

Aggregate cell accuracy on these six tasks was **73.72% values** versus
**29.55% codegen**. Codegen wrote scorer-readable outputs for 4/6 tasks, had no
finish-length truncation, and used zero reasoning tokens, but one script was
statically unsafe/invalid and one statically valid script failed at runtime
because it used `re` without importing it. Thus the probe gives **no evidence
of positive semantic complementarity** for complete-but-wrong values outputs in
this cohort. Triggering codegen merely because a complete values output is
suspect would often make cell accuracy worse. A semantic selector remains
interesting only if it has independent quality evidence; simply knowing that
values may be wrong is not enough to prefer this codegen adapter.

This redirects the next small mechanism question back to decoding/cap behavior
for the three tasks where the existing tuned-codegen arm produced no script:
`194-19` and `408-5` consumed all 12k completion tokens as hidden reasoning,
while `80-42` used no hidden reasoning but produced a long invalid/unsafe
script. A compact controlled decoding probe can compare those existing
`reasoning_effort=max` outcomes at zero additional baseline cost against one
low-reasoning arm.

Train-only low-reasoning cap probe (executed 2026-12-15 under the approved
**$0.05 additional hard ceiling**): exactly three tuned-codegen requests were
run for `194-19,408-5,80-42` at temperature 0, `max_completion_tokens=12000`,
`reasoning_effort=low`, standard/default tier. Prompt hash:
`48a17afd9257d8ad9ff80657f23d1d13bf2dfbd85b0fccc42e408ff0bbc1abcc`.
Artifact-recorded cost was **$0.00533975**, below the $0.032 contingency bound.
Session-created SMI copy `tieout-sb-codegen-300100-20261215-qwq893fm` was
unloaded afterward; final verification again showed zero deployments and only
the unrelated pre-existing `jev-intent` copy deployed.

The primary output-contract endpoint improved: low reasoning produced statically
valid canonical scripts for **3/3** tasks and scorer-readable workbooks for
**2/3**, versus 0/3 scorer-readable outputs under the existing max-reasoning
arm. Strict pass remained **0/3**:

| task | max-reasoning outcome | low-reasoning outcome | low correct / graded |
|---|---|---|---:|
| `194-19` | 12k hidden reasoning; no visible script | output written | 588/740 |
| `408-5` | 12k hidden reasoning; no visible script | output written | **684/685** |
| `80-42` | no hidden reasoning; long invalid/unsafe script | statically valid script, runtime failure | 0/95,988 |

Low reasoning used only 517 reasoning tokens and 1,905 visible output tokens,
compared with 24,000 reasoning and 12,000 visible output tokens in the three
max-reasoning failures. Cost for the same three tasks fell from $0.02212875
under max to **$0.00533975** under low. Weighted cell accuracy across all three
tasks is only 1.31% because `80-42` contributes 95,988 missing cells, but the
two recovered smaller tasks together reached **1,272/1,425 = 89.26%** graded
cells. `408-5` missed exactly one graded cell: `Sheet1!D4` was expected to
contain the computed subtotal but was left empty.

Interpretation: low reasoning is a promising **decode fallback after max
reasoning exhausts the contract budget**, not evidence that low reasoning is a
generally superior semantic policy. It converts some no-output failures into
high-partial-coverage outputs and cannot reduce strict pass or cell accuracy
when used only after a no-output failure, but it does add inference cost and it
did not solve the visible-output/execution failure on `80-42`. The remaining
errors are semantic and operational rather than simple JSON/script-format
failures.

Train-only high-reasoning cap probe (executed 2026-12-15 under the approved
**$0.05 additional hard ceiling**): exactly three tuned-codegen requests were
run for `194-19,408-5,80-42` at temperature 0, `max_completion_tokens=12000`,
`reasoning_effort=high`, standard/default tier. Prompt hash:
`48a17afd9257d8ad9ff80657f23d1d13bf2dfbd85b0fccc42e408ff0bbc1abcc`.
Artifact-recorded cost was **$0.01071525**, below the $0.032 contingency bound.
Session-created SMI copy `tieout-sb-codegen-300100-20261215-h1f10cf2` was
unloaded afterward; final verification again showed zero deployments and only
the unrelated pre-existing `jev-intent` copy deployed.

The dose-response result was materially positive for high reasoning:

| arm | scorer-readable outputs | strict pass | correct / graded cells | cost | reasoning / visible tokens |
|---|---:|---:|---:|---:|---:|
| max | 0/3 | 0/3 | 0/97,413 | $0.02212875 | 24,000 / 12,000 |
| low | 2/3 | 0/3 | 1,272/97,413 | $0.00533975 | 517 / 1,905 |
| high | **3/3** | **1/3** | **49,435/97,413** | $0.01071525 | 9,968 / 3,205 |

High reasoning passed `194-19` exactly (**740/740**), produced **682/685** on
`408-5`, and recovered **48,013/95,988** correct cells on `80-42` with no
finish-length truncation. The relation is not strictly monotone at task level:
low reasoning was slightly closer on `408-5` (**684/685**) than high. But high
was clearly the best aggregate decode arm in this three-task cap-failure probe.

A deterministic zero-spend recombination is implemented in
`analyze_codegen_decode_fallback.py` and written to
`data/validation/cascade_values_excluded_train_v1/decode_fallback_high_analysis.json`.
It treats high reasoning as a fallback only when the base max-reasoning codegen
response has `finish_reason=length` and no usable output, then validates exact
artifact coverage before combining scorer outputs:

| rule | strict pass | cell accuracy | total artifact-recorded cost |
|---|---:|---:|---:|
| broad trigger, max codegen only | 4/19 | 58.24% | $0.09728485 |
| broad trigger, max→high decode fallback | **5/19** | **79.19%** | $0.1080001 |
| missing-output-only trigger, max→high decode fallback | 4/19 | 78.52% | **$0.09275765** |

The pass composition exposes the remaining trigger tradeoff. Broad+high passes
`194-19,24-23,290-27,455-35,9569`; narrow+high passes
`170-13,24-23,290-27,455-35`. The narrow rule never reaches `194-19` because
values produced a partial workbook rather than no workbook. Across the four
positive missing-cell trigger tasks, values passed 1/4 (`170-13`), max codegen
passed 1/4 (`9569`), and max→high codegen passed 2/4 (`9569` plus `194-19`).
This is still post hoc, four-task mechanism evidence rather than validation of
the broad trigger, but it means the positive missing-cell route should not yet
be discarded if high-reasoning decode fallback is part of the system.

The next controlled question is whether high reasoning should be the **initial
codegen decode effort** or only a fallback after max cap failure. The three
cap-task high outputs are already purchased. What is missing is high-reasoning
behavior on the 10 triggered tasks where max already produced scorer-readable
outputs.

Train-only high-reasoning control cohort (executed 2026-12-15 under the
approved **$0.12 additional hard ceiling**): exactly ten tuned-codegen requests
were run for `118-50,170-13,24-23,247-24,290-27,341-40,41-47,455-35,45738,9569`
at temperature 0, `max_completion_tokens=12000`, `reasoning_effort=high`,
standard/default tier. Prompt hash:
`00765d125f26b81cf3f7537f4705c4fa6de6855329a2905449c2d38569c64483`.
Artifact-recorded cost was **$0.0308147**, below the $0.096 contingency bound.
Session-created SMI copy `tieout-sb-codegen-300100-20261215-betnid0k` was
unloaded afterward; final verification again showed zero deployments and only
the unrelated pre-existing `jev-intent` copy deployed.

On the 10 control tasks, high reasoning passed **5/10** versus max reasoning's
4/10 because it fixed `170-13`. However, high reasoning also exhausted the 12k
cap on `41-47` and `45738`, so its weighted control-cell accuracy was lower
(94.84% versus 99.44% for max). This means neither effort dominates by itself:
max fails to emit on `194-19,408-5,80-42`, while high fails to emit on
`41-47,45738`.

A second deterministic zero-spend combiner,
`analyze_codegen_decode_strategies.py`, validates exact artifact coverage and
compares four deployable decode policies. It writes
`data/validation/cascade_values_excluded_train_v1/decode_strategy_analysis.json`.
Sequential fallback costs include both decode attempts when triggered:

| decode strategy on 13 triggered tasks | codegen strict pass | codegen cell accuracy | output written | codegen cost |
|---|---:|---:|---:|---:|
| max only | 4/13 | 58.16% | 10/13 | $0.03563445 |
| high first | **6/13** | 76.53% | 11/13 | $0.04152995 |
| max→high on cap failure | 5/13 | 79.22% | **13/13** | $0.04634970 |
| high→max on cap failure | **6/13** | **79.26%** | **13/13** | $0.04519410 |

Combined with the fixed values-first stage on all 19 validation tasks:

| broad-trigger cascade | strict pass | cell accuracy | total artifact-recorded cost |
|---|---:|---:|---:|
| values→max codegen | 4/19 | 58.24% | $0.09728485 |
| values→high-first codegen | **6/19** | 76.52% | **$0.10318035** |
| values→max→high fallback | 5/19 | 79.19% | $0.10800010 |
| values→high→max fallback | **6/19** | **79.23%** | $0.10684450 |

High→max is therefore the best current train-only decode policy: it ties
high-first for strict pass, restores the two high-effort cap failures using the
already direct max-effort behavior, produces scorer-readable output for all 13
triggered tasks, and costs slightly less than max→high. Its gain is not just
contract recovery: high reasoning fixes `170-13` and `194-19` semantically.
The remaining positive missing-cell trigger caveat still applies—narrow
missing-output-only high→max passes 4/19 rather than 6/19—but the broad rule is
now the explicit candidate to test rather than a silently assumed rule.

Most importantly, the output-contract problem is solved on this train cohort
under high→max: **13/13 triggered tasks produce scorer-readable workbooks**.
The remaining failures are semantic, not decode/format failures. Near misses
include `341-40` (3/11,917 cells wrong), `41-47` (8/6,403 wrong), `408-5`
(3/685 wrong), and `118-50` (24/9,998 wrong); larger unresolved semantic gaps
remain on `247-24`, `45738`, and `80-42`. Further decoding-only probes are
therefore deprioritized. The next mechanism question is how to improve or
select semantic correctness—preferably through verifier-guided train-only
optimization with exact train-golden rewards—while preserving the high→max
contract behavior. Any such design should be costed and approved separately
before paid sampling or training.


Fireworks is offering free serverless LoRA training for
`accounts/fireworks/models/glm-5p3-flash` and
`accounts/fireworks/models/inkling-2-small` through 2027-01-07. Trainer tokens
and rollout sampling from active run checkpoints are free, one active free run
per model per account is allowed, and post-training evaluation/serving is
billed. SpreadsheetBench is a strong candidate because the scorer is exact,
the task mix covers Office manipulation, and the repository already has a
failed LoRA baseline to learn from. It is also a contamination risk: training
on all 400 benchmark tasks and then reporting the same 400 is not evidence of
generalization.

Non-negotiable protocol:

1. Freeze a task-level split before any new sampling — frozen at
   `data/splits/sb_verified_300_100_v1.json`: 300 train / 100 heldout,
   stratified across the 275 cell-level and 125 sheet-level tasks. Record the
   IDs and the split hash in the run manifest. Be precise about provenance:
   pre-freeze archives may contain holdout attempts and must be filtered, not
   described as clean post-freeze sampling.
2. Do not use held-out instructions, golden workbooks, accepted trajectories,
   verifier feedback, or repair traces in training data or prompt search.
   Post-freeze rejection sampling and execution feedback are restricted to
   train IDs. Train-split golden workbooks may be used as an offline
   correctness filter and, as an explicit owner-approved train-only arm
   (2026-12-15), as direct canonical SFT targets. Both uses remain forbidden
   for holdout IDs.
3. Freeze the workbook serializer and input/output contract, then hash them.
   The prior LoRA failure showed that malformed or concatenated completions are
   learned behavior, not noise; only canonical parse-clean outputs covering
   exactly the graded cells and matching train goldens may enter SFT.
4. Compare like with like on the same held-out IDs: GLM base one-shot, GLM
   base plus the harness, and the tuned adapter with the same inference
   budget. Inkling is an optional second arm, not a substitute for a clean
   GLM comparison.

Scope limitation: the all-graded-cell values contract is size-limited. In the
frozen train split the median graded-cell count is 7 for cell-level tasks and
56 for sheet-level tasks; 24/94 sheet-level train tasks have more than 200
graded cells and the largest expands to 104,110. The 8,000-character completion
cap therefore selects compact answer ranges and must not be interpreted as
coverage of large structural rewrites. This arm tests values-output behavior;
a future codegen-output arm would need to preserve the accepted script as the
assistant target rather than only the graded-value read-back.

Training arms, in order:

- **SFT first.** The primary values arm is direct extraction from train-split
  golden workbooks into canonical brief/input → all-graded-cell JSON pairs.
  The owner explicitly approved this train-only supervision arm on 2026-12-15:
  because the canonical output has no reasoning or style diversity, a correct
  rejection sample is semantically identical to the extracted golden target,
  so paid values-only rejection sampling adds cost without adding target
  information. A zero-spend audit found 196/206 cell-level and 67/94
  sheet-level train tasks whose exact golden values fit the 8,000-character
  cap (one additional cell-level task uses an unsupported `timedelta` scalar;
  the rest exceed the cap). Post-freeze rejection sampling remains optional
  evidence about model elicitation, not the default data source.
- **RL second, if SFT is stable.** Use GRPO/REINFORCE with reward derived
  from exact task pass, partial graded-cell credit, and explicit penalties
  for parse failure, execution failure, and malformed diffs. Do not reward
  partial code that merely runs if the graded cells are wrong.

Primary metrics remain `pass_rate`, `cell_accuracy`,
`pass_rate_cell_level`, and `pass_rate_sheet_level`; add parse-error rate,
execution-error rate, output tokens, and cost per solved task.

Promotion gate: pre-register the frozen 100-task holdout and require an
absolute pass-rate improvement over the same-base harness without a
sheet-level collapse. If the adapter only memorizes train tasks or improves by
emitting conservative empty or incomplete answers, treat it as a negative result.

The lesson from `data/eval/lora_v1/DIAGNOSIS.md` is that data validity gates
come before scale. Fireworks removes the compute excuse; it does not make a
leaky split or corrupted trajectory set informative.

References: [Fireworks promotion](https://fireworks.ai/blog/train-inkling-2-small-and-glm-5.3-flash-for-free)
and [free Serverless Training constraints](https://docs.fireworks.ai/fine-tuning/training-api/free-training).

## Docker

If your pipeline is an agent or executes model-written code, it runs inside a Docker container you write. The judges mount a dataset dir read-only at `/data` and take `/out`. See [submission.md](../docs/_archive/encode/submission.md) (archived).

## Submit

See [submission.md](../docs/_archive/encode/submission.md) (archived).
