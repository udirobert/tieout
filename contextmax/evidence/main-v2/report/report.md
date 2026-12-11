# Contextmaxxing comparison

Package: `/tmp/contextmax-main-v2`

| Arm | Exact | Cross-doc | Subset | Retry | Exceptions | Controls | Citations | Rejected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A0_rules | 30/54 | 0/21 | 3/3 | 3/3 | 0/3 | 24/24 | 88/88 | 3 |
| A0_rules_verified | 30/54 | 0/21 | 3/3 | 3/3 | 0/3 | 24/24 | 82/82 | 0 |
| A1_per_document | 27/54 | 0/21 | 0/3 | 3/3 | 0/3 | 24/24 | 79/79 | 3 |
| A1_per_document_verified | 27/54 | 0/21 | 0/3 | 3/3 | 0/3 | 24/24 | 73/73 | 0 |
| A2_retrieval_top10 | 37/54 | 10/21 | 0/3 | 3/3 | 0/3 | 24/24 | 100/100 | 3 |
| A2_retrieval_top10_verified | 37/54 | 10/21 | 0/3 | 3/3 | 0/3 | 24/24 | 94/94 | 0 |
| A2_retrieval_top5 | 35/54 | 8/21 | 0/3 | 3/3 | 0/3 | 24/24 | 94/94 | 3 |
| A2_retrieval_top5_verified | 35/54 | 8/21 | 0/3 | 3/3 | 0/3 | 24/24 | 88/88 | 0 |
| W_high18_framed | 54/54 | 21/21 | 3/3 | 3/3 | 3/3 | 24/24 | 84/84 | 0 |

## Novel catches

- **W_high18_framed**: cross-doc ['BL-000701', 'BL-000705', 'BL-000708', 'BL-000709', 'BL-000711', 'BL-000715', 'BL-000718', 'BL-000721', 'BL-000722', 'BL-000725', 'BL-000728'], exceptions ['BL-000704', 'BL-000714', 'BL-000724'], subset []

## Runs

- `W_high18_framed`: model `subq-savant-1.4`, effort `high`, latency 1032.08s, usage `{'completion_tokens': 49169, 'completion_tokens_details': {'reasoning_tokens': 34315}, 'prompt_tokens': 4803912, 'prompt_tokens_details': {'cached_tokens': 0}, 'total_tokens': 4853081}`

## Decision

**GO**
- passing arms: W_high18_framed
