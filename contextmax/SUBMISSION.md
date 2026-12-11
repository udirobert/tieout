# Contextmaxxing submission pack (pre-flight, nothing posted)

Deadline **2026-12-15 11:59pm PT**. Requires a **public repo**, an **X post**
tagging `@subquadratic` with `#BuiltWithSavant #contest`, and the **entry form**.
This file prepares every field; do not post or submit until the owner says go.

## Entry form fields (exact labels from subq.ai/contextmax)

| Field | Value |
|---|---|
| First name | Quincy |
| Last name | _(owner)_ |
| Email | _(owner)_ |
| Country of residence | _(owner)_ |
| Project name | tieout — whole-package close review |
| Short description (≤500 chars) | `tieout gives SubQ Savant an entire synthetic fund close — 15,416 documents, 754 bank lines, ~1.2M prompt tokens — in one context, then accepts a disposition only if every quoted span resolves in the cited row and the signed amounts tie. On a seeded benchmark, whole-package review tied 21/21 cross-document exceptions (rules 0/21, per-document 0/21, retrieval top-10 10/21) with 0/24 benign controls flagged and 0 verifier rejections. Savant proposes; deterministic code and a human decide.` (490 chars, fits) |
| Public repo link | `https://github.com/udirobert/tieout` — **must be public before submitting** |
| Link to X post | _(after posting)_ |
| 18+ / rules checkbox | owner confirms |

## X post (main, ≤280 chars)

```
Pointed @subquadratic Savant at an entire 1.2M-token fund close — no chunking, no RAG.

It tied 21/21 cross-document exceptions rules and retrieval missed. Every quote verified against its source row. 0/24 controls flagged.

github.com/udirobert/tieout

#BuiltWithSavant #contest
```

275 counted characters (the URL counts as 23). Attach
`contextmax/demo/tieout-contextmax-demo.mp4` natively so it plays in-feed.
Alternative shorter opener if needed:

```
1.2M tokens. A whole fund close. No chunking, no RAG.

@subquadratic Savant found 21/21 cross-document ties that rules and top-10 retrieval missed — every quote verified against the cited row, zero false alarms on 24 controls.

#BuiltWithSavant #contest
```

Thread (optional, for the Most Viral angle):

1. Hook post above.
2. "The hard part isn't reading 1.2M tokens. It's refusing to trust what comes
   back. Savant proposes a match set and an exact quote per document; a
   golden-blind verifier resolves each quote in the cited row, sums signed
   contributions, and checks role-specific facts (FX pair/rate, installment
   schedule, entity payer). First pass rejected two uncited clears; one bounded repair fixed both, and the final run kept 54 of 54."
3. "Retrieval didn't just miss one document — it missed 11 of 21 cross-document
   ties even at top-10. A tie lives across the invoice, the credit note, the
   amendment, the prior-close note. No shortlist contains all of them."
4. Link to repo + JUDGES.md + one screenshot of the dashboard.

## Demo video (captured)

`contextmax/demo/tieout-contextmax-demo.mp4` — 65.7s, 1920×1080, 30 fps,
Samantha narration, captions baked in. Poster: `contextmax/demo/poster.jpg`.
Transcript: `contextmax/demo/narration.txt`. Source stage:
`contextmax/dashboard/demo.html` (six deterministic scenes rendered at 1080p).

Beats:

1. 0:00 Hero — 15,416 documents, 754 bank lines, 1,200,965 prompt tokens,
   "no chunking, no retrieval"; propose → verify → human.
2. 0:12 The catch — BL-000701 receipt; retrieval top-10 returns no complete
   tie; invoice $12,000 + credit note −$1,500 = $10,500 (verified tie stamp).
3. 0:21 Precision — 84/84 quotes resolved, 54/54 accepted, 24/24 controls;
   quote shown against its source row; 52/54 → one bounded repair → 54/54.
4. 0:37 Comparison — bars: rules 0/21, per-document 0/21, retrieval 10/21,
   whole package 21/21; families missed by every baseline; 11 novel ties.
5. 0:48 Controls — 24/24 benign controls kept; duplicate invoice cleared, not
   flagged; 0 escapes.
6. 0:59 Close — "Savant proposes. Deterministic checks decide. A human signs."
   with repo, tags, and the 54/54 · 21/21 result.

## How the demo was rendered

Six scenes from `contextmax/dashboard/demo.html`, driven by
`window.render(scene, progress)` so every state is deterministic. Frames were
captured at 1920×1080 and crossfaded in ffmpeg; narration was generated from
`contextmax/demo/narration.txt` and normalized to −16 LUFS. Nothing in the
video is a live screen recording of a model call — it restates the frozen
main-v2 artifacts, which are the reproducible evidence.

`contextmax/dashboard/index.html` is the judge-readable dashboard of the same
numbers (self-contained, no server).

## Pre-submit gates

- [x] main-v2 run passes the strict decision rule (report.json says GO)
- [x] evidence frozen with SHA256SUMS
- [x] README reproduce commands match the frozen package
- [x] demo captured (65.7s, 1080p) and checked at every scene boundary
- [x] dashboard shows formatted counts and "single context" wording
- [x] repo is public and contains no secrets (`git ls-files .env` empty; root
      `.env` ignored) — https://github.com/udirobert/tieout
- [ ] X post includes repo link + demo, tags `@subquadratic`,
      `#BuiltWithSavant`, `#contest`
- [ ] form short description ≤500 chars
- [ ] owner confirms identity fields, eligibility, and posting time

## Fees

None. Entry is free; Savant free window ends 2026-12-13, so capture any
remaining runs before then.
