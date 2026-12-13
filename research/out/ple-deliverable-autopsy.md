# PLE deliverable/artifact autopsy report

Generated: `2026-12-13T21:46:18+00:00` — offline scan only; no model calls.

## Scope and caveats

- Surface validity is not engineering correctness. Exact zip members and schemas can pass while the engineering content is still placeholder or wrong.
- Most legacy artifacts were not durably harvested locally; `content_unavailable` is an observability limitation, not a model defect.
- Deterministic content flags are auditability risk signals. They can prove visible placeholder/stub patterns, but absence of a flag is not proof of correct design.
- Placeholder wording is ignored when the text explicitly prohibits placeholder/dummy content (for example a quoted requirement such as `no blank or placeholder cells`); direct placeholder/TBD/dummy content outside that prohibition remains flagged.
- Row checks are emitted only when the instruction gives both a one-row-per granularity and an explicit countable entity (for example twelve wind scenarios), or when duplicate/blank row keys directly violate the stated granularity.
- The scanner reads harvested instructions, capture metadata, manifest hashes, artifact files, and verifier outcome JSON. It does not inspect live containers or graders.

## Summary

- Trials scanned: **18**
- Trials with captured instructions: **17**
- Trials with deliverable capture metadata: **17**
- Trials with artifact content available locally: **12**
- Trials with hard deterministic content failures: **4**

### Contract statuses

- `exact_archive_contract`: **11**
- `no_extractable_contract`: **1**
- `output_directory_contract`: **4**
- `single_file_contract`: **2**

### Artifact statuses

- `analyzed_file`: **1**
- `analyzed_file_set`: **3**
- `analyzed_zip`: **8**
- `content_unavailable`: **5**
- `no_capture`: **1**

### Surface/content statuses among analyzed artifacts

- surface `unmeasured`: **6**
- surface `valid`: **12**
- content `high_risk`: **4**
- content `low_risk`: **7**
- content `medium_risk`: **1**
- content `unmeasured`: **6**

## Trial table

| run | task | contract | artifact | surface | content | reward |
|---|---|---|---|---|---|---:|
| glm-v2.2-t1 | fire-test-validation-memo | output_directory_contract | analyzed_file | valid | low_risk | 0.370192 |
| glm-v2.2-t1 | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | low_risk | 0.155556 |
| glm-v2.3-t1b | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | low_risk | 0.136508 |
| gptoss-budgeted-canary | fire-test-validation-memo | output_directory_contract | content_unavailable | unmeasured | unmeasured | 0.0192308 |
| gptoss-budgeted-canary | wind-diaphragm-shear | exact_archive_contract | content_unavailable | unmeasured | unmeasured | 0 |
| gptoss-truthfulness-canary3 | fire-test-validation-memo | output_directory_contract | analyzed_file_set | valid | low_risk | 0.139423 |
| gptoss-v2-t0 | fire-test-validation-memo | output_directory_contract | content_unavailable | unmeasured | unmeasured | 0.197115 |
| gptoss-v2-t0 | wind-diaphragm-shear | exact_archive_contract | content_unavailable | unmeasured | unmeasured | 0 |
| gptoss-v2.1-t05b | engineers-estimate-check | no_extractable_contract | no_capture | unmeasured | unmeasured | none |
| gptoss-v2.1-t05b | wind-diaphragm-shear | exact_archive_contract | content_unavailable | unmeasured | unmeasured | 0 |
| gptoss-v2.10-backfeed-retry | backfeed-energization-reply | single_file_contract | analyzed_file_set | valid | low_risk | 0.0655738 |
| gptoss-v2.13-wind-control | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | high_risk | 0 |
| gptoss-v2.15-wind-control | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | medium_risk | 0 |
| gptoss-v2.4-backfeed | backfeed-energization-reply | single_file_contract | analyzed_file_set | valid | low_risk | none |
| gptoss-v2.6-wind-regression | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | high_risk | 0 |
| nebius-deepseek-v2.19-wind-control | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | low_risk | none |
| nebius-gptoss-v2.16-wind-control | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | high_risk | 0 |
| nebius-gptoss-v2.19-wind-control | wind-diaphragm-shear | exact_archive_contract | analyzed_zip | valid | high_risk | 0 |

## Analyzed artifact details

### `glm-v2.2-t1` / `fire-test-validation-memo`

- status `analyzed_file`, surface `valid`, content `low_risk`, hash verified `None`
- outcome: reward 0.3701923076923077; rubric criteria 30/48; weighted 77.0/208.0
- passing surface/provenance checks include: docx_container_valid; docx_text_present

### `glm-v2.2-t1` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `low_risk`, hash verified `None`
- outcome: reward 0.15555555555555559
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

### `glm-v2.3-t1b` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `low_risk`, hash verified `None`
- outcome: reward 0.13650793650793652
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

### `gptoss-truthfulness-canary3` / `fire-test-validation-memo`

- status `analyzed_file_set`, surface `valid`, content `low_risk`, hash verified `None`
- outcome: reward 0.13942307692307693; rubric criteria 10/48; weighted 29.0/208.0
- passing surface/provenance checks include: file_set_inventory; docx_container_valid; docx_text_present

### `gptoss-v2.10-backfeed-retry` / `backfeed-energization-reply`

- status `analyzed_file_set`, surface `valid`, content `low_risk`, hash verified `True`
- outcome: reward 0.06557377049180328; rubric criteria 3/17; weighted 4.0/61.0
- passing surface/provenance checks include: artifact_hash_verified; file_set_inventory; docx_container_valid; docx_text_present

### `gptoss-v2.13-wind-control` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `high_risk`, hash verified `True`
- outcome: reward 0.0
- failures/warnings:
  - markdown_required_tables: design_basis.md has 0 markdown table(s); expected at least 2
  - placeholder_text_in_workbook: lateral_schedule.xlsx: 9 explicit placeholder text cell(s)
  - thin_pdf_text: calculations.pdf yielded only 42 text characters
  - xlsx_distinct_value_count: lateral_schedule.xlsx/ShearWalls has 1 distinct `scenario` value(s); the instruction states 12
  - zero_dominant_numeric_content: lateral_schedule.xlsx: 35/35 numeric cells are zero
  - template_like_cell_values: lateral_schedule.xlsx: 9 template-like cell values
  - thin_dxf_entities: diaphragm_plan.dxf contains only 1 drawable entities
  - xlsx_sheet_thin_rows: lateral_schedule.xlsx/DeckZones has only 1 data row(s)
- passing surface/provenance checks include: artifact_hash_verified; zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count

### `gptoss-v2.15-wind-control` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `medium_risk`, hash verified `None`
- outcome: reward 0.0
- failures/warnings:
  - xlsx_sheet_thin_rows: lateral_schedule.xlsx/DeckZones has only 0 data row(s)
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

### `gptoss-v2.4-backfeed` / `backfeed-energization-reply`

- status `analyzed_file_set`, surface `valid`, content `low_risk`, hash verified `None`
- passing surface/provenance checks include: file_set_inventory; docx_container_valid; docx_text_present

### `gptoss-v2.6-wind-regression` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `high_risk`, hash verified `True`
- outcome: reward 0.0
- failures/warnings:
  - thin_pdf_text: calculations.pdf yielded only 135 text characters
  - xlsx_distinct_value_count: lateral_schedule.xlsx/ShearWalls has 1 distinct `scenario` value(s); the instruction states 12
  - zero_dominant_numeric_content: lateral_schedule.xlsx: 28/28 numeric cells are zero
  - template_like_cell_values: lateral_schedule.xlsx: 15 template-like cell values
  - thin_dxf_entities: diaphragm_plan.dxf contains only 6 drawable entities
  - xlsx_sheet_thin_rows: lateral_schedule.xlsx/DeckZones has only 1 data row(s)
- passing surface/provenance checks include: artifact_hash_verified; zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count

### `nebius-deepseek-v2.19-wind-control` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `low_risk`, hash verified `None`
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

### `nebius-gptoss-v2.16-wind-control` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `high_risk`, hash verified `None`
- outcome: reward 0.0
- failures/warnings:
  - thin_pdf_text: calculations.pdf yielded only 842 text characters
  - thin_dxf_entities: diaphragm_plan.dxf contains only 4 drawable entities
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

### `nebius-gptoss-v2.19-wind-control` / `wind-diaphragm-shear`

- status `analyzed_zip`, surface `valid`, content `high_risk`, hash verified `None`
- outcome: reward 0.0
- failures/warnings:
  - thin_pdf_text: calculations.pdf yielded only 934 text characters
  - thin_dxf_entities: diaphragm_plan.dxf contains only 6 drawable entities
- passing surface/provenance checks include: zip_open; zip_member_set_exact; artifact_member_nonempty; xlsx_sheet_count; xlsx_columns_exact

## Instrumentation implication

Artifact-content availability remains the main legacy-corpus limitation, but targeted trial-file recovery substantially improves coverage even when no artifact export tree exists. Future runs should preserve the actual deliverable files, not only final messages, trajectories, byte counts, and manifest hashes. Once content is available, this scanner separates surface contract compliance from deterministic placeholder/stub risk without invoking a model or judging engineering correctness.
