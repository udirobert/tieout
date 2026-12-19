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

Complete these checks in `/Users/udingethe/Dev/research/ple-harness` before any official dev-set execution:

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

From `/Users/udingethe/Dev/research/ple`:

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
- [ ] For direct open-model generation, `MODEL_API_KEY` is in an env file outside the harness repository and is the key for the exact `model_base_url` host. If a `google-cloud/<id>` alias/proxy path is used instead, `MODEL_PROXY_URL` and `MODEL_PROXY_KEY` are in that env file. Never commit either key. Before the first paid task on a new direct endpoint/model pair, run the tiny compatibility probe (`research/ple_endpoint_probe.py`, deployed as `/root/ple/ple_endpoint_probe.py`) only after explicit owner approval; it sends a few small text/tool/optional-vision requests using the harness's `reasoning_effort`, `max_completion_tokens`, tool-schema, and `image_url` shapes and prints sanitized usage/error JSON. The probe now also has an opt-in strict `--tool-roundtrip` mode (one extra chat request on a valid tool call) that validates exact text/receipt answers instead of excerpts. The strict probe is staged separately as /root/ple/ple_endpoint_probe_roundtrip.py (SHA-256 matched 2026-12-19); the original path remains available for legacy callers. This probe is complete for the two current Nebius candidates (`deepseek-ai/DeepSeek-V4.1-Flash-1017` and `zai-org/GLM-5.3-Flash`); rerun it only if the endpoint/model pair or harness request shape changes.
- [ ] The judge configuration is deliberate and recorded. Paid frontier judge calls are not required for local dev artifact generation; an open/local judge such as Nebius `openai/gpt-oss-120b` is acceptable when documented. For direct Nebius generation use explicit `JUDGE_BASE_URL=https://api.tokenfactory.nebius.com/v1`, `JUDGE_API_KEY=<the Nebius key>`, and `JUDGE_MODEL=openai/gpt-oss-120b`; do not set the proxy-only alias `gpt-oss-120b` against the direct endpoint. Organizers re-score committed artifacts with the official judge. If a frontier judge is used, record that too. Judge calls are absent from Harness `result.json` token totals; if the local LiteLLM proxy is used for judging, enable the sanitized `usage_jsonl` callback (`research/ple_proxy_usage_logger.py`, deployed as `/root/ple/kit/model_proxy/usage_jsonl.py`) or otherwise reserve budget for judge spend rather than treating the harness-only watcher total as total run cost.
- [ ] `submission.yaml` deliberately sets non-secret harness resource controls (`env:`), especially `PLE_HARNESS_BUDGET_SEC`; do not rely on the six-hour task default when validating cost. Record the chosen value in the writeup. The DeepSeek wind control omitted this and therefore measured planner/worker behavior under a six-hour share allocation, not the intended dev budget.
- [ ] Secrets live only in the env file outside the submission repo.
- [ ] No prior unfinished `.plebench-` export directories or stale containers are interfering with the run.

## 4. Run the official dev set

Use the harness repository as the entry path. From `/Users/udingethe/Dev/research/ple`:

```bash
uv run python eval/run.py ../ple-harness --env-file local.env
```

Execution rules:

- [x] Do not pass `--no-export` for the official run. The completed 28-task export used the exporter (`no_export=false` in `results.json`).
- [x] Do not pass `--url` for the official run. The completed export used the harness repository path, not a debugging URL.
- [ ] Record the exact command, start time, selected concurrency/`--trials`, and run directory.
- [x] Keep the run directory under `runs/` until artifact validation and the final submission commit are complete. `/root/ple/runs/nebius-deepseek-v222-dev28-retry` remains on the runner.
- [x] Batch or single-task validation runs may be merged into the entry only through the kit exporter: `uv run python -m kit artifacts <submission-dir> --from <run-dir>`. Do not hand-edit artifact payloads; document each contributing run and harness SHA in the writeup. This is the staff-approved mixed-successive-version path, not a manual artifact edit.
- [ ] If a task is rerun, use the same harness commit/tree and model, for example:
  ```bash
  uv run python eval/run.py ../ple-harness --env-file local.env --tasks <task-id>
  ```
- [ ] Do not mix artifacts across harness versions unless the successive-version provenance is explicitly documented. Staff clarified this path is acceptable; the safer default remains one coherent harness run. The current set is mixed (`60346b9` for 28 tasks, `d59041e` for wind) and therefore must be documented rather than hidden.

Run completion acceptance criteria:

- [x] `results.json` exists for the 28-task complement and is preserved locally as `research/out/ple-v222-dev28-artifact-export/eval-results.json`.
- [x] Every one of the 29 dev tasks has a measurement status across the two contributing official runs (28-task complement + wind); none is `unmeasured`. Three score zero.
- [x] `artifacts/manifest.json` exists and is preserved locally as `research/out/ple-v222-dev28-artifact-export/artifact-manifest.json`.
- [x] `manifest.harness.dirty` is false.
- [x] The manifest harness file blob IDs are understood and documented. Exact blob equality is preferred for a fresh coherent run, but staff clarified that mixed successive harness versions are acceptable when documented. Current set: 28 tasks from `60346b9` + wind from `d59041e`.
- [x] The artifact-generation model identity is documented from `results.json` and the run-time `submission.yaml`. Note: the current artifact manifest format does not itself carry a `model_api` field. If `submission.yaml` is later switched to the Stage-2 target model under the Kaggle allowance, record both values explicitly; do not silently rewrite the manifest or artifacts.
- [x] The run used the intended judge configuration: direct Nebius `openai/gpt-oss-120b`; deterministic checks did not require judge inference.

## 5. Validate artifacts before committing them

From `/Users/udingethe/Dev/research/ple`:

```bash
uv run python -m kit artifacts ../ple-harness
uv run python eval/run.py --artifacts ../ple-harness --env-file local.env
```

Acceptance criteria:

- [x] `kit artifacts` has zero refusals (`28 ok / 1 empty / 0 refused / 0 missing`).
- [ ] No actionable warnings remain unexplained. Staff clarified that `harness.tree = null` and documented model/harness-version provenance mismatches are warnings rather than automatic failures; missing task folders, raw Harbor trial folders, misplaced files, symlinks, Git LFS pointers, oversized files, or case-colliding paths must still be resolved through valid reruns/exports, not manual artifact edits.
- [x] All 29 task folders are present and named exactly as in `eval/dev_set.yaml`.
- [x] `eval/run.py --artifacts` completes. The known `data-center-site-model` artifact remains empty/unusable and is tracked separately as a rerun decision, not as a replay failure.
- [x] Regraded scores are recorded. Large discrepancies were investigated: every usable deterministic checks task reproduced exactly; rubric variance is quantified across three local judge samples in `research/data/ple-regrade-20261218/analysis/` (39/323 mixed criteria, 16.2% of weight).
- [x] No artifact file contains an unexplained API-key-like string; the only PEM hits are encrypted Wiki.js fixture keys documented as scenario/application-state warnings.
- [x] `artifacts/` stays under the official size/file limits: measured about 168.68 MiB across 561 grader-readable payload files; total artifact tree 622 files / about 176.98 MB including metadata/trajectory files; largest task about 82.89 MiB; no file over 95 MiB.

## 6. Commit the final entry

In `/Users/udingethe/Dev/research/ple-harness`:

```bash
git add -A
git commit -m "harness and official dev artifacts"
git rev-parse HEAD
git status --porcelain
```

Then from `/Users/udingethe/Dev/research/ple`:

```bash
uv run python -m kit check ../ple-harness
```

Prepared final-check operational state (2026-12-18, zero inference spend):

- The earlier archive-only extraction is **not** suitable for final `kit check`:
  the kit evaluates committed Git state. The exact candidate branch has therefore
  been copied into the runner object repository and cloned to
  `/root/ple-harness-check-cd79f6b`.
- That checkout is at `cd79f6b914991fedff4fc680d8b5a933c9ddb889`, has an empty
  `git status --porcelain`, contains root `submission.yaml`, `serve.py`,
  `harness.py`, `LICENSE`, and committed `artifacts/`, and passes zero-spend
  `kit validate` plus `kit artifacts` (`28 ok / 1 empty / 0 refused / 0 missing`).
  Evidence: `research/data/ple-final-candidate-cd79f6b/ple-candidate-cd79f6b-gitbacked-*`.
- Runner ports 4000 and 4001 are already occupied by older proxies. Use port
  4002 for the Neon validation proxy.

After the owner places `/root/.ple-neon.env`, the intended tiny preflight and
final-check sequence on the runner is:

```bash
cd /root/ple
set -euo pipefail
set -a
. /root/.ple-nebius4001.env
. /root/.ple-neon.env
set +a
export MODEL_PROXY_PORT=4002
export MODEL_PROXY_URL=http://localhost:4002
export PLE_PROXY_USAGE_LOG=/root/ple-neon-proxy-usage.jsonl

nohup kit/model_proxy/start_neon.sh \
  >/root/ple-neon-proxy-4002.log 2>&1 &
echo $! >/root/ple-neon-proxy-4002.pid
for i in $(seq 1 30); do
  curl -fsS -H "Authorization: Bearer $MODEL_PROXY_KEY" \
    http://localhost:4002/v1/models >/dev/null && break
  sleep 2
done
curl -fsS -H "Authorization: Bearer $MODEL_PROXY_KEY" \
  http://localhost:4002/v1/models >/dev/null

# Verify strict mode on the staged probe before the first paid request.
python3 /root/ple/ple_endpoint_probe_roundtrip.py --help | grep -q -- --tool-roundtrip

# Neon strict probe: at most 4 chat requests (text, tools, tool_roundtrip,
# vision), each capped at the same 64 max_completion_tokens.
python3 /root/ple/ple_endpoint_probe_roundtrip.py \
  --base-url http://localhost:4002/v1 \
  --api-key-env MODEL_PROXY_KEY \
  --model gemini-4-neon --vision --tool-roundtrip --max-output-tokens 64 \
  | tee /root/ple-neon-tiny-probe.json
# Judge probe unchanged: 2 chat requests, same 64-token cap, legacy summaries.
python3 /root/ple/ple_endpoint_probe.py \
  --base-url http://localhost:4002/v1 \
  --api-key-env MODEL_PROXY_KEY \
  --model gpt-oss-120b-judge --max-output-tokens 64 \
  | tee /root/ple-neon-judge-tiny-probe.json
```

Strict-mode notes for the Neon probe:

- A `length` finish reason reports `inconclusive_token_limit`: stop there; do
  not automatically retry at a larger `--max-output-tokens`.
- The kit documents HIGH for unspecified Gemini effort; the benchmark lists XHIGH for Neon. Our validation proxy passes through omitted effort. Neither requested_effort nor HTTP success establishes the effective Stage 2 level.
- Strict summaries contain only safe diagnostics (counts, finish reason,
  error class); assistant content, provider extensions, and thought
  signatures are replayed to the endpoint but never printed.

Only after every probe reports `ok`, and only within the approved
model-connected budget, run the final check in its own gated step:

```bash
uv run python -m kit check /root/ple-harness-check-cd79f6b \
  --work /root/plebench-check-cd79f6b \
  2>&1 | tee /root/ple-check-cd79f6b-kit-check.log
```

Do not proceed from the tiny probes to `kit check` if either probe returns an
authentication, model-not-found, tool-schema, or vision incompatibility error.
`kit check` itself is model-connected and therefore not zero-cost; keep it small
by not adding `--cancel-test` unless the basic check passes and the owner
approves the extra cancelled-task validation.

Final acceptance criteria:

- [x] Root `harness.py` compatibility entrypoint exists (the writeup instructions explicitly name it even though `serve.py` remains the executable server).
- [x] Exact provisional Neon candidate `cd79f6b914991fedff4fc680d8b5a933c9ddb889` passes zero-spend validation: `kit validate` ok, `kit artifacts` accepted (28 ok / 1 known empty / 0 refused / 0 missing), `kit build` pass, container `py_compile` pass, and no-model server startup reaches `listening on 8765`. Evidence: `research/data/ple-final-candidate-cd79f6b/`.
- [ ] `kit check` ends with `ready to submit`.
- [ ] `git status --porcelain` is empty after the check.
- [ ] The final 40-character submission SHA is recorded in the writeup.
- [ ] The artifact-producing harness SHA/tree digest and final submission SHA are both recorded and not conflated.
- [ ] Repository visibility is correct: public GitHub repository or the `ple-submission` GitHub App installed, according to the final competition instructions.
- [ ] Push/submit only after explicit owner approval.

## 7. Reproduction record template

Current partial record (not final until the remaining validation and commit steps complete):

Research checkpoint (2026-12-19): `udirobert/ple-harness` is private. Keep `experiment/ple-v230-validation` at `eaf029b322c8a831d380c3746ab4c7b9e145472d` separate from the v2.24 and v2.29 Neon candidates. This experiment is based on master `7846826`, contains no official exports and retains master's model metadata. It is **not** the submission SHA. Both candidate artifact trees remain `939e0fbf102ee582ca9f841b15618e8704cc5508`. Confirm the submission app can access the final repository or arrange public visibility before submitting.

| Field | Value |
|---|---|
| Final submission commit SHA | `TBD` |
| Artifact-producing harness commit SHA | Broad 28 tasks: `60346b9ece53eac26ad66d2b5ebc889113c1dda0`; wind: `d59041e50f8168c026a46588a196620fd0101fc3` |
| Harness tree digest in manifest | Broad run/tree `69932e5ae935f197b3b5205f128329f1303487e686afd4f36e4920e4072559f4`; wind tree differs and is the documented mixed-version warning |
| Artifact-generation `model_api` / actual upstream | `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017` via `https://api.tokenfactory.nebius.com/v1` |
| Final Stage-2 target `model_api` | `TBD — provisional candidate google-cloud/gemini-4-neon in cd79f6b; fallback google-cloud/gemini-4-carbon, then google-cloud/gemini-4-hydrogen only if validation/cost forces it` |
| Judge model/endpoint class | Direct Nebius `openai/gpt-oss-120b`; deterministic tasks used no judge inference |
| Dev dataset commit in `results.json` | `cff3e546812e6528c2671ee3a513136254361d78` |
| Official run directory | `/root/ple/runs/nebius-deepseek-v222-dev28-retry` plus wind run `nebius-deepseek-v2.19-wind-validation-d59041e` |
| Exact official run command | `TBD — not recovered from the runner; do not fabricate it. Reconstruct future rerun commands explicitly before execution.` |
| Start/end UTC | Retry relaunched 2026-12-13 23:38 UTC; completed 2026-12-15 00:23:56 UTC |
| Parallelism / `--trials` | serial, `--attempts 1 --trials 1` |
| Raw 29-task mean | `0.344445` combined artifact evidence |
| Hidden-weighted proxy mean | `0.331659` |
| Tasks unmeasured or scoring zero | unmeasured: none; zero: `data-hall-mep-routing`, `data-hall-mep-routing-offset`, `data-center-site-model` |
| Total input/output/cache-read tokens | broad run: 533,338,701 input / 496,373,504 cached / 6,936,256 output |
| Conservative and cache-adjusted cost | broad run exact cache-rate `$22.391307`; broad uncached conservative `$168.325119`; cache-rate incl. wind approximately `$23.151`; judge cost unmeasured |
| `kit artifacts` result | accepted; 28 ok / 1 empty / 0 refused / 0 missing; wind earlier-version warning |
| Offline `--artifacts` regrade result | First full replay completed 2026-12-18 20:02 UTC, 29/29 rows: raw `0.328109` vs generation `0.344445`; 11/11 usable deterministic checks exact. Second judged replicate completed 20:28 UTC, 17/17 rows. Hybrid full-dev estimates: generation `0.344445`, first replay `0.328109`, second replay `0.342078`, mean-of-three `0.338210` raw / `0.323145` hidden-weighted. All validation judge calls incl. aborted attempt/smoke: `$0.295243` upper/list-rate, `$0.198259` cache-rate. Evidence: `research/data/ple-regrade-20261218/` |
| Final `kit check` result | `TBD — requires explicit approval because smoke/model calls may cost money` |

## 8. Current blocker state

As of **2026-12-18**, a broad artifact baseline exists and is now protected for
disaster recovery, but the entry is still **amber, not submittable-final**:

- The 28-task complement completed successfully through `eval/run.py` at mean **0.350964**, exact harness-side cache-rate cost **$22.391307**, with all 28 trials status `ok`. Adding the separately completed wind artifact gives raw 29-task mean **0.344445** and hidden-weighted proxy **0.331659**. Compact evidence is preserved in `research/out/ple-v222-dev28-artifact-export/`.
- Disaster protection is complete under the preferred `udirobert` identity: private `github.com/udirobert/ple-harness` has master at v2.29 `78468262eb35fc15299ecae73d96c74d7c59c580` plus `artifact-backup/ple-v222-dev29` at `2504187a01708c3689403c4fd4855d641f3ec89f`. Master is research head, not the frozen artifact-bearing candidate; the final candidate remains v2.24 Neon `cd79f6b914991fedff4fc680d8b5a933c9ddb889` unless a separate validation/freeze decision changes it.
- The original artifact extraction remains uncommitted in `/root/ple-harness-artifact-60346b9` (`?? artifacts/`, about 172 MiB), but the payload is protected immutably in Git and must not be hand-edited there. The final-check path is now the clean git-backed clone `/root/ple-harness-check-cd79f6b` at `cd79f6b914991fedff4fc680d8b5a933c9ddb889` with an empty status; use that clone (or an equivalent fresh clone) for `kit check`.
- `kit artifacts --json` accepts the tree with **28 ok / 1 empty / 0 refused / 0 missing**. `data-center-site-model` is empty because it has no grader-readable `files/` payload; `wind-diaphragm-shear` is valid but warns that it came from an earlier harness version.
- Staff explicitly confirmed that documented successive-version artifact provenance is acceptable and that `harness.tree=null` is a warning rather than an automatic failure. Do not pay to rerun wind merely to remove the warning.
- The original data-center zero was a decode/control failure: max-reasoning DeepSeek repeatedly consumed the 32k completion budget, emitted 311,055 output tokens against only 239,542 input tokens, never wrote the evidence/calculation ledgers or `model.ifc`, and exhausted one hour. The owner-approved bounded decode-control campaign has now run: controlled reruns cost `$0.840148` (plus a conservative sub-$0.10 direct-probe allowance) and proved that Nebius `openai/gpt-oss-120b` solves decode starvation but still produces IFC files that hard-fail the official parser. Both v2.27 (`$0.242360`) and v2.28 (`$0.289346`) are measured hard-zero diagnostics. Do not merge either artifact and do not launch another paid artifact rerun without fresh owner approval.
- Secret scan found no provider/API token patterns in 622 artifact files. The only PEM hits are confined to task-fixture `wiki_dump.sql` captures in four artifact tasks: three copies of one encrypted Wiki.js certificate key and one copy of a second encrypted Wiki.js certificate key (two unique DEK-Info values). Both are `Proc-Type: 4,ENCRYPTED` scenario/application state, not provider credentials or plaintext keys. This is an expected `kit check` warning class, not a payload defect; document it and never hand-edit artifact payloads.
- The writeup instructions explicitly name a root `harness.py`. Harness commit `dbbb034` now adds a thin compatibility shim delegating to `serve.py`; carry it into the final artifact-bearing SHA. This is a compliance fix, not a score experiment. Artifact-bearing merge candidate `03f76ba35823258dcc5c302664672b767433f535` now exists on `udirobert/ple-harness` branch `artifact-candidate/ple-v223-dbbb034-dev29`; its `artifacts/` tree digest exactly matches the backup (`939e0fbf102ee582ca9f841b15618e8704cc5508`), so no payload changed. It is a candidate, not the final SHA, because final `model_api` selection is still pending. A metadata-only descendant `c365a1268188afbdbff606b1fed7d2751f5931c3` on `artifact-candidate/ple-v223-neon-dev29` changes exactly one line to `model_api: google-cloud/gemini-4-neon` and preserves the same artifact tree digest; use it only if Neon remains selected after compatibility validation.
- Harness v2.24 (`6f4c2599042e2c4be970f59b1b41133efcb4d5ef`) makes `FINAL_MESSAGE.md` a concise engineering evidence brief rather than a repair/process log because offline grading confirmed that final messages are part of the judge's evidence bundle. Artifact-bearing v2.24 candidates are protected: `7001528df628bbf01df91b169e364b73e3356980` on `artifact-candidate/ple-v224-6f4c259-dev29` and Neon metadata descendant `cd79f6b914991fedff4fc680d8b5a933c9ddb889` on `artifact-candidate/ple-v224-neon-dev29`; both preserve artifact tree digest `939e0fbf102ee582ca9f841b15618e8704cc5508` exactly and differ from old master only by the committed artifacts (plus the Neon descendant's one-line `model_api` metadata change). Harness master has since advanced to v2.29 `78468262eb35fc15299ecae73d96c74d7c59c580` with artifact-first verification and IFC STEP lint informed by the data-center controls. Artifact-bearing v2.29 candidates are also protected: `6970092aa1a829b959c3bcf91debff96422ed144` on `artifact-candidate/ple-v229-7846826-dev29` and Neon metadata descendant `36789bd235f2f40c82d9c8898a2c335a47e4c8c4` on `artifact-candidate/ple-v229-neon-dev29`; both preserve the same artifact tree digest exactly. The v2.29 Neon candidate passes zero-spend `kit validate` and `kit artifacts` (28 ok / 1 empty / 0 refused / 0 missing), but v2.24 Neon `cd79f6b` remains the frozen final candidate until the v2.24/v2.29 Neon bakeoff or an explicit schedule-risk decision.
- The apparent `openpyxl`/`pdfminer-six` dependency issue belongs to the tieout measurement/test tooling, not the current harness runtime: `serve.py` imports only stdlib modules plus `openai` and `taskbridge`/`websockets`. Do not add those packages to `ple-harness/requirements.txt` unless a future harness change imports them.
- Frontier target validation remains blocked: SandBase had a negative organization balance, OpenRouter reports zero credits/free tier, native Gemini/Anthropic keys fail authentication, and both visible GCP billing accounts are closed. The default prize target is now `google-cloud/gemini-4-neon`; Carbon is the fallback, and Hydrogen is the efficiency fallback rather than the first-choice lane.
- Reasoning effort has been made deliberate in harness commit `dbbb034`: plan-verify now omits `reasoning_effort` unless `REASONING_EFFORT` is explicitly configured, so an evaluation/proxy default can apply. Validate the actual Neon gateway behavior with a tiny compatibility probe before any expensive run.
- Closed experiments are not standing spend approvals. The 49 regrade judge calls cost $0.295243 at upper/list rates ($0.198259 under the original cache assumption); the data-center controls cost $0.840148 plus the sub-$0.10 probe allowance.
- The separate [GLM-5.3-Flash pilot](ple-v230-research.md#pilot-outcome-stop-do-not-expand) stopped after a measured routing zero ($1.150049 estimated; $2.983603 without cache discounts). No fire memo or second sweep ran. No official exports were replaced. Wait for credential confirmation and fresh approval before any Neon or judge probes, model-connected checks or additional trials.
- Kaggle read-only CLI still shows `userHasEntered=True`, deadline **2027-01-05 23:59:59 UTC**, **325 teams**, and no ranked score. Standard submissions are empty; writeup creation/submission was not reverified because browser automation is intentionally disabled.
