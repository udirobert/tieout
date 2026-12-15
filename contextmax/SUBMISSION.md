# Contextmaxxing submission pack (submitted 2026-12-12)

Deadline **2026-12-15 11:59pm PT**. Requires a **public repo**, an **X post**
tagging `@subquadratic` with `#BuiltWithSavant #contest`, and the **entry form**.
The form was submitted on 2026-12-12 and the page confirmed **"Entry received."**
Winners are contacted the week of 21 Dec. Only non-secret identity facts are
recorded here; last name and email are not.

## Entry form fields (exact labels from subq.ai/contextmax)

| Field | Value |
|---|---|
| First name | Udi |
| Last name | owner-supplied at submission |
| Email | owner-supplied at submission (kept out of this public repo) |
| Country of residence | United Kingdom |
| Project name | tieout — whole-package close review |
| Short description (≤500 chars) | `tieout gives SubQ Savant an entire synthetic fund close — 15,416 documents, 754 bank lines, ~1.2M prompt tokens — in one context, then accepts a disposition only if every quoted span resolves in the cited row and the signed amounts tie. On a seeded benchmark, whole-package review tied 21/21 cross-document exceptions (rules 0/21, per-document 0/21, retrieval top-10 10/21) with 0/24 benign controls flagged and 0 verifier rejections. Savant proposes; deterministic code and a human decide.` (490 chars, fits) |
| Public repo link | `https://github.com/udirobert/tieout` — **must be public before submitting** |
| Link to X post | https://x.com/persidiandotcom/status/2131520632177197487 |
| 18+ / rules checkbox | confirmed by owner at submission |

## X post (main, ≤280 chars)

Posted 2026-12-11 from **@persidiandotcom** (owner-authorized), 42s video
attached natively:
https://x.com/persidiandotcom/status/2131520632177197487
Replies carry the verifier mechanism, the retrieval gap, repo + entry page, and
the YouTube/TikTok links.

```
1.2M tokens. One pension fund close. No chunking, no RAG.

@subquadratic Savant tied 21/21 cross-document exceptions rules (0/21) and top-10 RAG (10/21) missed.

Every quote checked against its row. 0 false alarms.

Re-run it: github.com/udirobert/tieout

#BuiltWithSavant #contest
```

277 counted characters (the URL counts as 23). Attach
`contextmax/demo/tieout-launch-vertical.mp4` natively so it plays in-feed. Video
files are gitignored; the render lives next to this pack, not in the repo.
Alternative shorter opener if needed:

```
One 1.2M-token fund close. No chunking, no RAG.

@subquadratic Savant tied 21/21 cross-document exceptions that rules and top-10 retrieval missed — every quote verified against its row, 0/24 controls flagged.

github.com/udirobert/tieout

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
5. The 42s cut, if watching beats reading:
   https://www.youtube.com/shorts/FB6BSFQH1FU ·
   https://www.tiktok.com/@papajimjam/video/7718167641239604498

## Launch cut (primary attachment)

Published 2026-12-11 (owner-authorized):

- YouTube Shorts — https://www.youtube.com/shorts/FB6BSFQH1FU
- TikTok (@papajimjam) — https://www.tiktok.com/@papajimjam/video/7718167641239604498
- Entry page — https://udirobert.github.io/tieout/evidence.html

`contextmax/demo/tieout-launch-vertical.mp4` (local; gitignored) — 42.0s,
1080×1920 (9:16), 30 fps, H.264 + AAC 48 kHz, −14.3 LUFS master. Music-led at
100 BPM with a manufactured drop at 19.2s; nine sparse VO lines; every story
beat reads muted from on-screen type. Poster:
`contextmax/demo/launch-poster.jpg`. Transcript:
`contextmax/demo/launch-narration.txt`.

Beats:

1. 0:00 The proof — a public pension fund's month-end close; a person buried in
   paper at night; `15,416` documents, 754 payments, 54 open questions;
   "somebody's retirement is on this ledger."; "Prove every dollar."
2. 0:06 The mistake — INV-100701 $12,000 + CN-200079 −$1,500 = BL-000701
   $10,500, each line resolved against a verbatim quote; "and you signed it."
3. 0:13 The old way — rules 0/21, top-10 search 10/21, read everything ?;
   "The answer is across documents."
4. 0:19 Drop — the whole close in one pass; `1,200,965` prompt tokens;
   "One context."; no chunking / no retrieval / no shortlist; SubQ Savant.
5. 0:27 Result — 21/21; the checker receipt: first pass 52/54, rejected 2
   uncited clears, repaired → 54/54; 84/84 quotes, 0 false alarms, 24/24
   benign controls kept.
6. 0:35 Close — "Savant proposes. Code checks. A human signs." End card with
   repo, stats, and a call to action: "Re-run the audit yourself." /
   "follow the build · @subquadratic".

### Platform copy

TikTok caption (attach the 9:16 master):

```
A public pension fund's close is 15,416 documents. Rules caught 0 of 21
cross-document ties. Retrieval caught 10. One context caught 21.

Every quote checked against its row. 0 false alarms.

Re-run the benchmark: github.com/udirobert/tieout
Built with @subquadratic Savant.
#BuiltWithSavant #contest #ai #fintech
```

YouTube Shorts title: `The 1.2M-token fund close nobody reads`

```
A public pension fund's whole-package close review with SubQ Savant: 15,416
documents, 754 bank lines, 1.2M prompt tokens in one context.

21/21 cross-document exceptions tied — rules 0/21, per-document 0/21,
retrieval top-10 10/21. 84/84 quotes resolved against source rows. 24/24 benign
controls clean. 0 false alarms.

Savant proposes. Deterministic code decides. A human signs.

Re-run the benchmark: github.com/udirobert/tieout
#BuiltWithSavant #contest
```

## Walkthrough (longer cut)

`contextmax/demo/tieout-contextmax-demo.mp4` (local; gitignored) — 65.7s,
1920×1080, 30 fps, Samantha narration, captions baked in. Poster:
`contextmax/demo/poster.jpg`. Transcript: `contextmax/demo/narration.txt`.
Source stage: `contextmax/dashboard/demo.html` (six deterministic scenes
rendered at 1080p).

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

## How the cuts were rendered

Both cuts drive a deterministic HTML stage through `window.render(scene,
progress)`; frames are captured at fixed timestamps, so every state is
reproducible. Nothing is a live screen recording of a model call — the films
restate the frozen main-v2 artifacts, which are the reproducible evidence.

Walkthrough: six scenes at 1920×1080, crossfaded in ffmpeg; narration from
`contextmax/demo/narration.txt`, normalized to −16 LUFS.

Launch cut: six transparent scenes at 1080×1920 composited over FAL Kling 2.5
B-roll (night desk buried in paper, teal data stream, ink stamp), cut on a
100 BPM grid. VO (ElevenLabs eleven_v4), score (music_v1), and SFX were mixed
under the VO with a sidechain duck; the master is −14 LUFS with true peak
≤ −1.0 dBTP.

`contextmax/dashboard/index.html` is the judge-readable dashboard of the same
numbers (self-contained, no server).

## Pre-submit gates

- [x] main-v2 run passes the strict decision rule (report.json says GO)
- [x] evidence frozen with SHA256SUMS
- [x] README reproduce commands match the frozen package
- [x] launch cut captured (42.0s, 9:16) and checked at every cut boundary;
      walkthrough (65.7s, 1080p) also checked
- [x] dashboard shows formatted counts and "single context" wording
- [x] repo is public and contains no secrets (`git ls-files .env` empty; root
      `.env` ignored) — https://github.com/udirobert/tieout
- [x] X post posted 2026-12-11 from @persidiandotcom with repo link + 42s demo,
      tagging `@subquadratic`, `#BuiltWithSavant`, `#contest`
- [x] form short description ≤500 chars (490 submitted)
- [x] owner confirmed identity fields, eligibility, and posting time
- [x] entry form submitted 2026-12-12; confirmation: "Entry received."

## Fees

None. Entry is free; Savant free window ends 2026-12-13, so capture any
remaining runs before then.
