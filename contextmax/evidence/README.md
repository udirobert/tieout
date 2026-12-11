# Evidence bundle

Every number in `contextmax/JUDGES.md` and the dashboard comes from these files.
The package is deterministic: `generate --scale main --seed 20261211` rebuilds
`corpus.json` and `pack.txt` with the SHA-256 recorded in `manifest.json`.

## main-v2/

The deduplicated main package (FX rates keyed by `(date, pair, rate)`).

- `manifest.json` — doc/line/queue counts, chars, `pack_sha256`, token estimate.
- `ground_truth.json` — planted dispositions (status, match set, family) and the
  24 benign controls.
- `baselines.json` — raw deterministic dispositions for A0 rules, A1
  per-document, A2 retrieval top-5/top-10.
- `baseline_scores.json` — scores for each arm before and after the verifier.
- `run-high18-framed/` — the whole-package Savant run:
  - `batches/NN/response.json` raw API response (usage, latency included);
  - `batches/NN/assistant.txt` model text; `parsed.json` schema-parsed output;
  - `batches/repair-NN/` the bounded repair call for verifier-rejected IDs;
  - `first_pass.json`, `first_pass_verified.json`, `first_pass_parsed.json` the
    run before repair, preserved so the rejection is visible;
  - `calls.json`, `repairs.json` per-call latency, tokens, queue IDs;
  - `result.json` consolidated run record and scores;
  - `verified.json` dispositions that survived the golden-blind verifier.

`result.json` is regenerable from the saved batches with `analyze --reuse`
without calling the model, which is how the run was re-scored after verifier
fixes.

## pilot-v4/

The 18-line, 30k-token pilot used to shake out prompt and validator behavior.
`manifest.json`, plus `run-high18-v2/` and `run-low18/` (result, verified
dispositions, calls). Both arms re-verify at 18/18 after the row-label fix.

## needle-1m.json

A reach preflight: 3.6M characters of filler with a marker near the head and
one near the tail. Records actual prompt tokens, completion tokens, latency, and
whether both markers were recovered.

## refusal-unframed/

The raw 1.2M-token run sent without synthetic-benchmark framing, which refused
because of planted hostile vendor notes, plus the probe that recovered after the
system prompt stated the benchmark context. Historical record; not scored.

## Verify the bundle

```bash
cd /Users/udingethe/Dev/tieout
shasum -a 256 -c contextmax/evidence/SHA256SUMS
```

No API key, customer workbook, tenant store, ledger, or live graph content is
present in this directory.
