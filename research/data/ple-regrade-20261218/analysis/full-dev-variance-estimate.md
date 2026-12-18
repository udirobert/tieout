# Full-dev variance estimate

Generation-time grading is treated as one local gpt-oss judge sample. var2 hybrid substitutes var2 scores only for the 17 rubric/checks-judge tasks and keeps the 12 deterministic checks rows from var1 because every usable deterministic checks task reproduced exactly. The three-sample estimate averages generation, var1, and var2 only on judged rows and likewise keeps nonjudged rows fixed.

| estimate | judged-17 mean | raw 29 mean | hidden-weighted proxy |
|---|---:|---:|---:|
| `generation_full_plus_separate_wind` | 0.464622 | 0.344445 | 0.331659 |
| `var1_full` | 0.436755 | 0.328109 | 0.312144 |
| `var2_hybrid_full_estimate` | 0.460585 | 0.342078 | 0.325632 |
| `mean_of_three_judge_samples_hybrid_full_estimate` | 0.453987 | 0.338210 | 0.323145 |

Validation judge cost at list/upper-bound rates was $0.295243 across all logged validation calls including the aborted first attempt and smoke; cache-rate estimate was $0.198259. The completed full regrade plus second judged replicate alone were $0.268562 upper / $0.171629 cache-rate.
