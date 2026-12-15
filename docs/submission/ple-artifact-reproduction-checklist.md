# PLE official artifact-generation and reproduction checklist

This checklist is for the one official 29-task dev-set artifact set that can be submitted. It is a plan only: running it will use paid model/judge endpoints and may download large Docker images, so every execution step requires explicit owner approval first.

## 1. Non-negotiable provenance rules

- The committed `artifacts/` must be exported by `eval/run.py` from the submitted harness. The current Kaggle Evaluation page explicitly allows local artifact generation with a self-hosted open-weight model or personal LLM subscription/API key, and allows switching `model_api` to the target sponsored model before the final commit; document the actual generation model and judge in the writeup.
- Do not create, edit, or repair files inside `artifacts/` by hand.
- Do not generate any part of the official artifacts with another harness. Do not misrepresent the actual generation model in the writeup or reproduction record; the Kaggle allowance is transparency, not license to disguise one model as another.
- Re-running individual dev tasks is allowed, but only through `eval/run.py --tasks ...` and allowing the official exporter to update those task folders. Staff clarified that artifacts may span successive versions of the same harness if documented; keeping one harness/model contract remains the safer default, but mixed versions are not automatic disqualifiers.
- Do not use a `--url` debugging run for submitted artifacts: it does not record the harness digest correctly.
- The harness must never read `artifacts/` at build or runtime.
- The submitted repository must contain no API keys, `.env` files, local absolute paths, test-task prompts/files, or machine-specific credentials.

## 2. Freeze the harness before the official run

Complete these checks in `/Users/udingethe/Dev/ple-harness` before any official dev-set execution:

- [ ] Final `model_api` selected and written in `submission.yaml` as an exact sponsored `google-cloud/<id>` value.
- [ ] `MODEL_NAME` is read from the runtime environment; no provider key or endpoint is hard-coded.
- [ ] `git status --porcelain` is empty.
- [ ] Record the pre-run harness commit SHA and tree state:
  ```bash
  git rev-parse HEAD
  git status --porcelain
  git log -5 --oneline
  ```
- [ ] Positive-control offline suite is green in `/Users/udingethe/Dev/products/tieout`.
- [ ] Public `README.md` accurately describes the committed harness version and its scope limits.
- [ ] Confirm there is no harness code in a top-level folder named `artifacts`, `artifact`, `dev_artifacts`, or similar reserved names.
- [ ] Confirm `requirements.txt` is complete and pinned enough for a clean container install.

Important SHA distinction: the artifact-producing harness commit and the final submission commit will differ because the final commit also adds `artifacts/`. The manifest validates the harness file tree/blob IDs, not equality with the final repository SHA. Record both SHAs honestly.

## 3. Preflight the official runtime environment

From `/Users/udingethe/Dev/ple`:

- [ ] Docker is running with enough CPU, memory, and disk. The full dev set sizes slots around 6 CPUs / 16.25 GB each; world images are large (about 17 GB). Given this Mac's disk constraints, use the remote runner. As of the v2.15 preflight it has 8 CPUs, about 16.75 GiB RAM, Docker 29.10.2, Harbor 0.20.0, and about 168 GiB free, but Docker already holds about 48 GiB of images and 104 GiB of build cache. Plan for serial `--trials 1`, run `/root/ple/ple_disk_watch.py` with an explicit free-GiB floor (implemented in `research/ple_disk_watch.py`; it logs filesystem/inode/Docker usage and terminates only the eval process group, never prunes data), and do not prune cache/images without explicit owner approval.
- [ ] Harbor is the required version:
  ```bash
  uv tool install harbor==0.20.0 --with websockets
  ```
- [ ] Hugging Face dataset access is accepted and `HF_TOKEN` is available outside the harness repo.
- [ ] If any of the three Collabora-dependent task images hit the known keyring redirect/HTTP 500 failure, apply only the staff-approved one-word local workaround (`www.collaboraoffice.com` in the keyring URL) and document it in the writeup; do not otherwise edit task environments.
- [ ] Model access is configured for the deliberate artifact-generation path. A frontier-matched proxy remains preferable when funded:
  ```bash
  gcloud auth application-default login
  export VERTEXAI_PROJECT=<your-gcp-project>
  export MODEL_PROXY_KEY=$(openssl rand -hex 24)
  kit/model_proxy/start.sh
  ```
  However, the current Kaggle Evaluation page does **not** require Google Cloud/Vertex billing for local dev artifact generation. A self-hosted open-weight model or personal API model is allowed if the actual model is documented. Prefer an accurate direct `openai-compatible/<exact-provider-model-id>` plus `model_base_url` over an alias that makes one upstream look like another model. The owner has directed remaining paid development spend to Nebius Token Factory. `kit.models.parse` accepts exact Nebius catalog IDs such as `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017` and `openai-compatible/zai-org/GLM-5.3-Flash` with `model_base_url: https://api.tokenfactory.nebius.com/v1`. That records the actual artifact-generation model honestly in the manifest, even though it is not evidence of frontier target-model behavior. The existing remote LiteLLM proxies remain fallbacks, not the preferred provenance path.
- [ ] For direct open-model generation, `MODEL_API_KEY` is in an env file outside the harness repository and is the key for the exact `model_base_url` host. If a `google-cloud/<id>` alias/proxy path is used instead, `MODEL_PROXY_URL` and `MODEL_PROXY_KEY` are in that env file. Never commit either key. Before the first paid task on a new direct endpoint/model pair, run the tiny compatibility probe (`research/ple_endpoint_probe.py`, deployed as `/root/ple/ple_endpoint_probe.py`) only after explicit owner approval; it sends a few small text/tool/optional-vision requests using the harness's `reasoning_effort`, `max_completion_tokens`, tool-schema, and `image_url` shapes and prints sanitized usage/error JSON. This probe is complete for the two current Nebius candidates (`deepseek-ai/DeepSeek-V4.1-Flash-1017` and `zai-org/GLM-5.3-Flash`); rerun it only if the endpoint/model pair or harness request shape changes.
- [ ] The judge configuration is deliberate and recorded. Paid frontier judge calls are not required for local dev artifact generation; an open/local judge such as Nebius `openai/gpt-oss-120b` is acceptable when documented. For direct Nebius generation use explicit `JUDGE_BASE_URL=https://api.tokenfactory.nebius.com/v1`, `JUDGE_API_KEY=<the Nebius key>`, and `JUDGE_MODEL=openai/gpt-oss-120b`; do not set the proxy-only alias `gpt-oss-120b` against the direct endpoint. Organizers re-score committed artifacts with the official judge. If a frontier judge is used, record that too. Judge calls are absent from Harness `result.json` token totals; if the local LiteLLM proxy is used for judging, enable the sanitized `usage_jsonl` callback (`research/ple_proxy_usage_logger.py`, deployed as `/root/ple/kit/model_proxy/usage_jsonl.py`) or otherwise reserve budget for judge spend rather than treating the harness-only watcher total as total run cost.
- [ ] `submission.yaml` deliberately sets non-secret harness resource controls (`env:`), especially `PLE_HARNESS_BUDGET_SEC`; do not rely on the six-hour task default when validating cost. Record the chosen value in the writeup. The DeepSeek wind control omitted this and therefore measured planner/worker behavior under a six-hour share allocation, not the intended dev budget.
- [ ] Secrets live only in the env file outside the submission repo.
- [ ] No prior unfinished `.plebench-` export directories or stale containers are interfering with the run.

## 4. Run the official dev set

Use the harness repository as the entry path. From `/Users/udingethe/Dev/ple`:

```bash
uv run python eval/run.py ../ple-harness --env-file local.env
```

Execution rules:

- [ ] Do not pass `--no-export` for the official run.
- [ ] Do not pass `--url` for the official run.
- [ ] Record the exact command, start time, selected concurrency/`--trials`, and run directory.
- [ ] Keep the run directory under `runs/` until artifact validation and the final submission commit are complete.
- [ ] Batch or single-task validation runs may be merged into the entry only through the kit exporter: `uv run python -m kit artifacts <submission-dir> --from <run-dir>`. Do not hand-edit artifact payloads; document each contributing run and harness SHA in the writeup. This is the staff-approved mixed-successive-version path, not a manual artifact edit.
- [ ] If a task is rerun, use the same harness commit/tree and model, for example:
  ```bash
  uv run python eval/run.py ../ple-harness --env-file local.env --tasks <task-id>
  ```
- [ ] Do not mix artifacts across harness versions. If harness code changes after the run, either treat the old artifacts as invalid for submission or revalidate very carefully against the manifest; the safe default is a fresh official run.

Run completion acceptance criteria:

- [ ] `results.json` exists.
- [ ] Every one of the 29 dev tasks has a measurement status; investigate any `unmeasured` task before accepting the run.
- [ ] `artifacts/manifest.json` exists.
- [ ] `manifest.harness.dirty` is false.
- [ ] The manifest harness file blob IDs are understood and documented. Exact blob equality is preferred for a fresh coherent run, but staff clarified that mixed successive harness versions are acceptable when documented.
- [ ] The manifest `model_api` and the run-time `submission.yaml` exactly match the actual artifact-generation model. If `submission.yaml` is later switched to the Stage-2 target model under the Kaggle allowance, record both values explicitly; do not silently rewrite the manifest or artifacts.
- [ ] The run used the intended judge configuration.

## 5. Validate artifacts before committing them

From `/Users/udingethe/Dev/ple`:

```bash
uv run python -m kit artifacts ../ple-harness
uv run python eval/run.py --artifacts ../ple-harness --env-file local.env
```

Acceptance criteria:

- [ ] `kit artifacts` has zero refusals.
- [ ] No actionable warnings remain unexplained. Staff clarified that `harness.tree = null` and documented model/harness-version provenance mismatches are warnings rather than automatic failures; missing task folders, raw Harbor trial folders, misplaced files, symlinks, Git LFS pointers, oversized files, or case-colliding paths must still be resolved through valid reruns/exports, not manual artifact edits.
- [ ] All 29 task folders are present and named exactly as in `eval/dev_set.yaml`.
- [ ] `eval/run.py --artifacts` completes and no artifact is unusable.
- [ ] Regraded scores are recorded. Small LLM-judge variance is expected; large discrepancies require investigation.
- [ ] No artifact file contains an API-key-like string.
- [ ] `artifacts/` stays under the official size/file limits: 512 MiB total, 10,000 files, 256 MiB per task, 95 MiB per deliverable file.

## 6. Commit the final entry

In `/Users/udingethe/Dev/ple-harness`:

```bash
git add -A
git commit -m "harness and official dev artifacts"
git rev-parse HEAD
git status --porcelain
```

Then from `/Users/udingethe/Dev/ple`:

```bash
uv run python -m kit check ../ple-harness
```

Final acceptance criteria:

- [ ] `kit check` ends with `ready to submit`.
- [ ] `git status --porcelain` is empty after the check.
- [ ] The final 40-character submission SHA is recorded in the writeup.
- [ ] The artifact-producing harness SHA/tree digest and final submission SHA are both recorded and not conflated.
- [ ] Repository visibility is correct: public GitHub repository or the `ple-submission` GitHub App installed, according to the final competition instructions.
- [ ] Push/submit only after explicit owner approval.

## 7. Reproduction record template

Copy this table into the campaign log when the official run exists:

| Field | Value |
|---|---|
| Final submission commit SHA | `TBD` |
| Artifact-producing harness commit SHA | `TBD` |
| Harness tree digest in manifest | `TBD` |
| Artifact-generation `model_api` / actual upstream | `TBD` |
| Final Stage-2 target `model_api` | `TBD` |
| Judge model/endpoint class | `TBD` |
| Dev dataset commit in `results.json` | `TBD` |
| Official run directory | `TBD` |
| Exact official run command | `TBD` |
| Start/end UTC | `TBD` |
| Parallelism / `--trials` | `TBD` |
| Raw 29-task mean | `TBD` |
| Hidden-weighted proxy mean | `TBD` |
| Tasks unmeasured or scoring zero | `TBD` |
| Total input/output/cache-read tokens | `TBD` |
| Conservative and cache-adjusted cost | `TBD` |
| `kit artifacts` result | `TBD` |
| Offline `--artifacts` regrade result | `TBD` |
| Final `kit check` result | `TBD` |

## 8. Current blocker state

As of **2026-12-14 00:25 UTC**, no complete official 29-task artifact set exists yet, but the first valid building block exists and the broad complement retry is actively running:

- `wind-diaphragm-shear` completed officially through `eval/run.py` at **score 0.161905** in run `research/ple-runs/nebius-deepseek-v2.19-wind-validation`. Artifact provenance is clean harness commit `d59041e50f8168c026a46588a196620fd0101fc3` (a v2.19 child that only selects direct-Nebius DeepSeek and sets `PLE_HARNESS_BUDGET_SEC=3600`), actual model `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017`, exact cache-rate cost `$0.759968`, and deterministic scoring with no judge involvement. This artifact is a candidate input to the official kit merge path, not a hand-editable final artifact.
- The remaining **28 catalog tasks** are running on `ple-runner` as retry `/root/ple/runs/nebius-deepseek-v222-dev28-retry` under a **$35.00** cache-aware cap. The first attempt (`/root/ple/runs/nebius-deepseek-v222-dev28-60346b9`) died during Hugging Face download rate limiting at 23:22 UTC with zero model spend; the retry relaunched at 23:38 UTC using the partial task cache. It uses artifact commit `60346b9` (a v2.22 child with the direct DeepSeek model/base URL and one-hour harness budget), serial `--attempts 1 --trials 1`, an independent direct Nebius `openai/gpt-oss-120b` judge, and a disk watcher. At 00:25 UTC the first task (`data-hall-mep-routing`) was running, 27 were pending, exact harness usage was about `$0.0701` inflight, and no task artifact/score completion existed yet.
- The successive-version artifact path is explicitly allowed when documented, but final artifacts must still be merged only through `uv run python -m kit artifacts <submission-dir> --from <run-dir>`. Do not hand-edit payloads or mix in diagnostic/manual-replay artifacts.
- Direct judge calls in the active 28-task run are not yet captured by exact per-call watcher accounting; reserve/document judge budget separately. The port-4001 Nebius proxy has been upgraded with the sanitized `usage_jsonl` callback for future judge accounting, but the already-launched export does not use it.
- Frontier access is still needed only for final Stage-2 target validation/evidence. It is not a blocker for local dev artifact generation under the documented open-model allowance.
- Remaining decisions after the export finishes: inspect every measured/unmeasured task, ingest ledger/corpus evidence, validate artifact manifest and size limits, run `kit artifacts` and offline `--artifacts` regrade, select the final sponsored `google-cloud/<id>` target, record both artifact-generation and final target models in the writeup, then commit/push only with explicit owner approval.
