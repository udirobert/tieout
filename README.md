# tieout

**Every cell tied to its source.**

tieout is human-reviewed spreadsheet reconciliation for the finance close. For
each unmatched cell it shows the evidence — the current value, the proposed
value, the reason, and the source rows — and a person decides. Decisions are
appended to that tenant's ledger before any workbook is touched. An explicit
correction can become a scoped, replay-tested rule for future proposals.

The workflow is local and human-approved: not autonomous ledger posting.

## Current entry — Contextmaxxing

**SubQ Savant reads one whole close.** tieout gives Savant an entire synthetic
public-pension-fund close — 15,416 documents, 754 bank lines, ~1.2M prompt
tokens — in a single context, with no chunking, no retrieval, no shortlist. The
model proposes; a golden-blind verifier accepts a disposition only if every
quoted span resolves in the cited row and the signed amounts tie.

Result: **21/21** cross-document exceptions tied (rules 0/21, per-document 0/21,
retrieval top-10 10/21), **0/24** benign controls flagged, **84/84** quotes
resolved, 0 verifier rejections.

Claim, evidence, and submission copy: [contextmax/SUBMISSION.md](contextmax/SUBMISSION.md).
Judge notes: [contextmax/JUDGES.md](contextmax/JUDGES.md). The 42s launch cut
is attached to the X post; video files are gitignored, with the poster and
transcript in `contextmax/demo/`.

## Surfaces

| Surface | Where | What |
|---|---|---|
| Public site | [udirobert.github.io/tieout](https://udirobert.github.io/tieout/) | The workflow, counted numbers, and Fig. 01 |
| Console | [demo/console.py](demo/console.py) · [molab](https://molab.marimo.io/github/udirobert/tieout/blob/main/demo/console.py) | Run grading, governed memory, lineage graph |
| Close desk | [close_keeper/app.py](close_keeper/app.py) | Load a close package → queue → decision → memory → history |

All three render the same evidence model and write through
`exceptions.apply_decisions`. There is no second write path.

## Behind it

- `harness/evidence.py` — one evidence model, rendered by every surface.
- `harness/tenant.py`, `harness/tenant_store.py` — one store per tenant;
  another tenant's rows are structurally invisible, not filtered.
- `harness/ledger.py` — append-only decisions, written before the workbook.
- `harness/memory_store.py` — correction → propose → validate → activate →
  revoke, enforced in the tools rather than in a prompt.

## Docs

- [docs/README.md](docs/README.md) — documentation hub; start here for detail.
- [contextmax/SUBMISSION.md](contextmax/SUBMISSION.md) — the current entry.
- [close_keeper/README.md](close_keeper/README.md) — the agent surface.
- [research/README.md](research/README.md) — the SpreadsheetBench track.
- Earlier entries: [docs/SYNDICATE.md](docs/SYNDICATE.md) (the original
  engine), [docs/COREWEAVE.md](docs/COREWEAVE.md) (correction memory).

## Quick start

```bash
uv sync --directory research
uv run --directory research marimo run ../close_keeper/app.py   # close desk
uv run --directory research marimo run ../demo/console.py       # research console
```

```bash
python3 demo/build_fixtures.py
./demo/simulate_demo.sh close-tieout-bank-cp
```

## Layout

```
contextmax/    Contextmaxxing entry: benchmark, evidence, submission pack
close_keeper/  Strands agent for the close
demo/          fixtures, scripts, marimo console
docs/          documentation hub
harness/       pipeline, ledger, memory, evidence
research/      dependencies and the research track
```

The original reconciliation engine is disclosed prior work from Syndicate by
Maximor (Autonomous Office of the CFO):
[Devpost](https://syndicate-by-maximor.devpost.com/).

Built with Python · openpyxl · marimo · Strands · SubQ Savant.
