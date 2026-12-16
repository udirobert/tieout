# PLE hidden-weighted scorecard

Generated: `2026-12-16T00:36:24.885559Z`

Hidden weights: mechanical 23/56, electrical 18/56, civil 9/56, structural 6/56.
`full-dev lower` counts missing/unmeasured dev tasks as zero; `renorm` renormalizes over domains with measurements and is directional only.

## Configuration groups (latest measured evidence per task)

| submission | model | judge | runs | measured | mean meas. | full-dev lower | renorm | coverage | cost/meas. |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| plan-verify | google-cloud/glm-5.2 | gpt-oss-120b | 2 | 1 | 0.3702 | 0.0217 | 0.3702 | 0.059 | $54.23 |
| plan-verify | google-cloud/gpt-oss-120b | gpt-oss-120b | 8 | 3 | 0.0876 | 0.0139 | 0.1216 | 0.121 | $0.99 |
| plan-verify | google-cloud/gpt-oss-120b | gpt-oss-120b-judge | 2 | 2 | 0.0096 | 0.0011 | 0.0153 | 0.085 | $0.58 |
| plan-verify | openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017 | deepseek-ai/DeepSeek-V4.1-Flash-1017 | 1 | 1 | 0.1619 | 0.0043 | 0.1619 | 0.027 | $6.71 |
| plan-verify | openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017 | openai/gpt-oss-120b | 2 | 28 | 0.3510 | 0.3273 | 0.3341 | 0.973 | $6.15 |

## Runs

| run | model | date | measured | mean meas. | full-dev lower | renorm | canary mean | cost |
|---|---|---|---:|---:|---:|---:|---:|---:|
| gptoss-truthfulness-canary3 | google-cloud/gpt-oss-120b | 2026-12-10T16:47:57Z | 1 | 0.1394 | 0.0082 | 0.1394 | 0.1394 | $0.57 |
| gptoss-budgeted-canary | google-cloud/gpt-oss-120b | 2026-12-10T17:58:24Z | 2 | 0.0096 | 0.0011 | 0.0153 | 0.0096 | $0.59 |
| gptoss-v2-t0 | google-cloud/gpt-oss-120b | 2026-12-10T23:16:23Z | 2 | 0.0986 | 0.0116 | 0.1563 | 0.0986 | $0.56 |
| gptoss-v2.1-t05b | google-cloud/gpt-oss-120b | 2026-12-11T13:08:42Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.14 |
| glm-v2.2-t1 | google-cloud/glm-5.2 | 2026-12-11T16:36:57Z | 1 | 0.3702 | 0.0217 | 0.3702 | 0.3702 | $22.27 |
| glm-v2.3-t1b | google-cloud/glm-5.2 | 2026-12-11T18:33:19Z | 0 | — | 0.0000 | — | — | $31.95 |
| gptoss-v2.6-wind-regression | google-cloud/gpt-oss-120b | 2026-12-13T13:34:48.670423Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.37 |
| gptoss-v2.10-backfeed-retry | google-cloud/gpt-oss-120b | 2026-12-13T15:58:09Z | 1 | 0.0656 | 0.0023 | 0.0656 | 0.0656 | $0.60 |
| gptoss-v2.13-wind-control | google-cloud/gpt-oss-120b | 2026-12-13T17:28:35Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.22 |
| gptoss-v2.15-wind-control | google-cloud/gpt-oss-120b | 2026-12-13T19:11:26Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.39 |
| nebius-gptoss-v2.16-wind-control | google-cloud/gpt-oss-120b | 2026-12-13T19:53:56Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.33 |
| nebius-gptoss-v2.19-wind-control | google-cloud/gpt-oss-120b | 2026-12-13T20:24:14Z | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | $0.34 |
| nebius-deepseek-v2.19-wind-control | openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017 | 2026-12-13T20:31:56Z | 0 | — | 0.0000 | — | — | $3.74 |
| nebius-deepseek-v2.19-wind-validation | openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017 | 2026-12-13T22:06:59Z | 1 | 0.1619 | 0.0043 | 0.1619 | 0.1619 | $6.71 |
| nebius-deepseek-v222-dev28-retry | openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017 | 2026-12-15T00:23:56Z | 28 | 0.3510 | 0.3273 | 0.3341 | 0.2576 | $168.33 |

## Domain detail by configuration group

### plan-verify / google-cloud/glm-5.2

| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |
|---|---:|---:|---:|---:|
| mechanical | 1/7 | 0.3702 | 0.0529 | 0.411 |
| electrical | 0/9 | — | 0.0000 | 0.321 |
| civil | 0/9 | — | 0.0000 | 0.161 |
| structural | 0/4 | — | 0.0000 | 0.107 |

### plan-verify / google-cloud/gpt-oss-120b

| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |
|---|---:|---:|---:|---:|
| mechanical | 1/7 | 0.1971 | 0.0282 | 0.411 |
| electrical | 1/9 | 0.0656 | 0.0073 | 0.321 |
| civil | 0/9 | — | 0.0000 | 0.161 |
| structural | 1/4 | 0.0000 | 0.0000 | 0.107 |

### plan-verify / google-cloud/gpt-oss-120b

| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |
|---|---:|---:|---:|---:|
| mechanical | 1/7 | 0.0192 | 0.0027 | 0.411 |
| electrical | 0/9 | — | 0.0000 | 0.321 |
| civil | 0/9 | — | 0.0000 | 0.161 |
| structural | 1/4 | 0.0000 | 0.0000 | 0.107 |

### plan-verify / openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017

| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |
|---|---:|---:|---:|---:|
| mechanical | 0/7 | — | 0.0000 | 0.411 |
| electrical | 0/9 | — | 0.0000 | 0.321 |
| civil | 0/9 | — | 0.0000 | 0.161 |
| structural | 1/4 | 0.1619 | 0.0405 | 0.107 |

### plan-verify / openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017

| domain | measured/dev | mean measured | mean full-dev zero-missing | hidden weight |
|---|---:|---:|---:|---:|
| mechanical | 7/7 | 0.3211 | 0.3211 | 0.411 |
| electrical | 9/9 | 0.3319 | 0.3319 | 0.321 |
| civil | 9/9 | 0.4261 | 0.4261 | 0.161 |
| structural | 3/4 | 0.2522 | 0.1892 | 0.107 |

## Interpretation guardrails

- Partial-slice `renorm` is not a full dev score and must be read with coverage.
- Latest-measured aggregation is not noise-controlled; do not promote harness changes from it without matched replicates.
- Costs are conservative uncached estimates where provider billing is uncertain; run/group cost includes unmeasured and cancelled attempts.
- Missing/unmeasured tasks count zero in `full-dev lower`, matching the artifact-submission risk.
