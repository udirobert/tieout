# PLE official artifact-generation and reproduction checklist

This checklist is for the one official 29-task dev-set artifact set that can be submitted. It is a plan only: running it will use paid model/judge endpoints and may download large Docker images, so every execution step requires explicit owner approval first.

## 1. Non-negotiable provenance rules

- The committed `artifacts/` must be exported by `eval/run.py` from the submitted harness, using the exact `model_api` declared in `submission.yaml`.
- Do not create, edit, or repair files inside `artifacts/` by hand.
- Do not generate any part of the official artifacts with another harness or another model.
- Re-running individual dev tasks is allowed, but only through `eval/run.py --tasks ...` using the same harness/model contract and allowing the official exporter to update those task folders.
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
- [ ] Positive-control offline suite is green in `/Users/udingethe/Dev/tieout`.
- [ ] Public `README.md` accurately describes the committed harness version and its scope limits.
- [ ] Confirm there is no harness code in a top-level folder named `artifacts`, `artifact`, `dev_artifacts`, or similar reserved names.
- [ ] Confirm `requirements.txt` is complete and pinned enough for a clean container install.

Important SHA distinction: the artifact-producing harness commit and the final submission commit will differ because the final commit also adds `artifacts/`. The manifest validates the harness file tree/blob IDs, not equality with the final repository SHA. Record both SHAs honestly.

## 3. Preflight the official runtime environment

From `/Users/udingethe/Dev/ple`:

- [ ] Docker is running with enough CPU, memory, and disk. The full dev set sizes slots around 6 CPUs / 16.25 GB each; world images are large (about 17 GB). Given this Mac's disk constraints, check free space and obtain explicit approval before image downloads.
- [ ] Harbor is the required version:
  ```bash
  uv tool install harbor==0.20.0 --with websockets
  ```
- [ ] Hugging Face dataset access is accepted and `HF_TOKEN` is available outside the harness repo.
- [ ] Google Cloud access is configured before starting the sponsored-model proxy:
  ```bash
  gcloud auth application-default login
  export VERTEXAI_PROJECT=<your-gcp-project>
  export MODEL_PROXY_KEY=$(openssl rand -hex 24)
  kit/model_proxy/start.sh
  ```
- [ ] `MODEL_PROXY_URL` and `MODEL_PROXY_KEY` are in an env file outside the harness repository, for example `/Users/udingethe/Dev/ple/local.env`.
- [ ] The judge configuration is deliberate and recorded:
  - preferred: leaderboard-like Claude Opus 5.5 through `MODEL_PROXY_URL`;
  - otherwise exact `JUDGE_BASE_URL`, `JUDGE_API_KEY`, and `JUDGE_MODEL` must be documented as a local approximation.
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
- [ ] The manifest harness file blob IDs match the harness files being submitted.
- [ ] The manifest `model_api` exactly matches `submission.yaml`.
- [ ] The run used the intended judge configuration.

## 5. Validate artifacts before committing them

From `/Users/udingethe/Dev/ple`:

```bash
uv run python -m kit artifacts ../ple-harness
uv run python eval/run.py --artifacts ../ple-harness --env-file local.env
```

Acceptance criteria:

- [ ] `kit artifacts` has zero refusals.
- [ ] No actionable warnings remain unexplained. Missing task folders, manifest mismatches, raw Harbor trial folders, misplaced files, symlinks, Git LFS pointers, oversized files, or case-colliding paths must be resolved through valid reruns/exports, not manual artifact edits.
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
| `model_api` | `TBD` |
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

As of Harness v2.14, no official 29-task artifact set exists. The immediate missing decisions are frontier access/model selection and explicit approval for the paid official run. Positive-control tests and offline autopsies are not substitutes for these artifacts.
