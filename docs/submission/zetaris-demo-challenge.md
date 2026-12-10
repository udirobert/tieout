# Zetaris Demo Challenge — video plan for close-keeper (deadline tonight)

**Written 2 Nov 2026, ~20:00 UTC — deadline is tonight, 2 Nov 23:45 UTC (~3h45m).**
This is the intel pack for the video build. The companion project (bothy)
already shipped its cut; the rubric rows below are transcribed from that
production's QA notes (`bothy/apps/demo-video/open-agent/SCRIPT-zetaris-ad.md`),
not re-read from the rules page — **re-check the rules before render, not after.**

Division of labour: the user is bringing the instance up and recording; the
agent in this repo assembles. Everything below is what the build needs to know.

---

## The hard gates — build the timeline around these first

| Gate | What it means for the cut |
|------|---------------------------|
| ~2:00 runtime, 16:9 | Bothy shipped exactly 120.0s at 1920×1080/30 — match it |
| **40–60s "why" segment, uninterrupted** | Rules: no segment = not judged. Write and record this VO *before* anything else; it sets the edit |
| **Zetaris visible live ≥25s** | 25-pt rubric row. Captured/replayed output may not count as "live" — flag, don't assume |
| Burned-in captions, sound-off legible | Same as both films before it |
| Exact filename for Dropbox upload | Convention looks like `TEAMNAME_DDMMYY` (bothy's was `THISYEARNOFEAR_021126.mp4`). **Publishing as a different team** — filename carries the new team's name; keep the render generic and rename at upload |
| "Built with" card | Bothy's read: *"built with Cursor + xAI coding agents · Zetaris Lightning SQL"*. This cut is being assembled by Devin — card reads **"built with Devin · Zetaris Lightning SQL"**, no Cursor claim |

Not required for this cut: the jingle, the fictional brand, the watermark —
those were *The Search* competition's rules, not this one's.

## The live path (what "live ≥25s" means here)

```bash
# tunnel: Vultr instance REST :3300 -> local :3000  (JDBC is :10000 remote)
ssh -fN -L 3000:localhost:3300 -L 8888:localhost:8888 snapflip-vultr
# env: ZETARIS_* per .env; agent then answers through query_close_source
```

- `nc -z 127.0.0.1 3000` confirmed **DOWN at 19:58 UTC** — first job is the tunnel.
- The money shot is `zetaris/sql/close_sources_fx_select.sql`: one SELECT
  crossing three FILESTORE CSVs (`bank_feed` 15 / `corvus_le_reference` 84 /
  `gl_movements` 12, via the SeaweedFS bridge) **and** the `FX_RATES`
  `LIGHTNING REST TABLE` — restating every staging line in GBP at value-date
  rate. 15 rows, verified 26 Oct (`zetaris-live-capture.json`).
- Agent-side: `research/.venv/bin/python -m close_keeper --no-seapoint
  "what would these staging lines be in GBP at value-date rates?"` drives a
  real `query_close_source` call — shows the tool in the loop, not just SQL.
- **Record the live takes the moment the instance answers.** An instance that
  is up at 23:30 is luck; footage in hand is not.
- Fallback, documented not invented: if it stays down, the desk and agent
  show the honest "off" state and we splice `zetaris-live-capture.json` —
  labelled as capture. That degrades the 25-pt row; decide early whether to
  keep waiting or cut around it.

## The spine — workflow first, federation second

The FinOps post-mortem (`close_keeper/video-script.md`, bottom) is the shape:
that film showed a *query*, not a *process*, so the refusal had no baseline.
Open on the workflow, then the federation has something to federate *inside*.

Do **not** reuse the bothy-book metaphor — logbook/shelter is bothy's brand.
This cut's truth is different: *three sources that never met, read as one, by
an agent that can read but cannot write.* (Sponsors doc calls the live FX API
"a fourth source" — the three-FILESTORE-plus-REST reading is what the camera
shows; keep the wording "three CSVs and a live API" where precision matters.)

| t | Beat | Notes |
|---|------|-------|
| 0:00–0:10 | Six-step month-end card, step 3 lit: "work the unmatched list — the guess nobody records" | deck slide 2 / `close_keeper/README.md` → *The workflow this sits inside* |
| 0:10–0:30 | Close desk: load package → judgment queue (12–14 rows, evidence visible) | `close_keeper/app.py`; UI blocks + desk footage machinery already exists (`videos/close-keeper-finops/`, commit `00d17c7` in this repo) |
| 0:30–1:05 | **LIVE Zetaris (≥25s):** one SELECT → GBP restatement rows; then the agent calling `query_close_source` | the rubric row; caption `live — close_federation · FILESTORE + REST` |
| 1:05–1:15 | **The refusal, held:** non-SELECT refused before the wire; mutating tools withheld | 3s of silence on `REFUSED` — the signature beat, keep it |
| 1:15–1:55 | **THE WHY, uninterrupted (~40s floor — target ~48s)** | draft VO below; no cuts inside this window. 40.0s is the gate floor with zero margin — pad to ~48s or extend the window toward 2:00 |
| 1:55–2:00 | Close card: `github.com/udirobert/tieout · branch open-agent-2026` + built-with line | — |

### Draft why-segment VO (~95 words ≈ 40s at 2.4 w/s — trim to taste, keep it one unbroken take)

> The bank feed is files in object storage. The rates are a live public API.
> Neither knows the other exists — and the agent still reads them as one
> source, at draft time, pinned so a human can inspect the same rows a week
> later. Federation isn't plumbing. It's the evidence the close never had:
> three sources that never met, read as one, by something that can read
> everything and write nothing unearned.

## What to reuse — the machine already exists

- **HyperFrames project** `videos/close-keeper-finops/`: clone `openagent.html`
  (100s, 7 clips + `oa-*.mp3` voice track) into the new cut; the
  cards/caption machinery and the TTS pipeline
  (`scripts/build_audio.py` reading `audio_request.json` — ElevenLabs,
  `eleven_multilingual_v2`, voice "George", key from repo `.env`) are proven.
  `npm run check` before render, `npm run render` after.
- **Footage vocabulary** from `openagent.html` and the v6 film: close desk UI
  blocks, queue, refusal take — record new takes only for the live beat.
- **Honesty kit that travels:** live-vs-fixture caption on every beat; the
  number spoken matches the number on screen; if the box drops mid-take, keep
  rolling — the agent saying "off" honestly *is* the thesis.

## Numbers that may be said on camera (measured, dated)

- 15 / 84 / 12 rows across the three FILESTORE tables; 15 GBP restatement
  rows — live capture 26 Oct (`zetaris-live-capture.json`).
- Three storage/transport types in one query: object-storage CSVs, live REST,
  Lightning SQL over JDBC/REST.
- 2,664 / 14 / 0.5% — the live Seapoint pull, 20 Oct — only if labelled as
  that pull; 24 is the local fixture, 15 the key-free queue. Never blend.
- "Read-only by construction": non-SELECT refused before the wire
  (`harness/zetaris_client.py`).

## Order of operations tonight — done 2 Nov

1. ~~tunnel up → `SELECT 1` → record the live query + agent-call takes~~ —
   **done ~20:50–21:10 UTC.** Instance answered (0.9s). `nc -z` was DOWN at
   19:58, came up on retry — the warning stood for ~50 min.
2. ~~Why-segment VO~~ — **done.** George/multilingual_v2 via
   `scripts/build_audio.py --request audio_request_zd.json`; measured 51.5s,
   inside the 40–60 gate (first pass at ~105 words ran 28.9s — too short;
   ~170 words lands ~51s).
3. ~~Clone the composition; assemble beats; burn captions~~ — **done.**
   `videos/close-keeper-finops/zetaris.html` (120.0s), lint clean.
4. ~~render → verify duration~~ — **v1 shipped to review, then re-cut.** User
   feedback: missing problem context + scale for non-finance viewers — the
   same gap the FinOps film lost on. v2 adds a 10s context open (gloss +
   sourced stat chips: 6.4d median close APQC · 80% late nights Redwood'26 ·
   51% manual Intuit'26), rebudgets the front third; everything from 0:56
   untouched. Filename left generic — rename `TEAMNAME_021126.mp4` at upload.
5. **Upload by ~23:15** — submitting takes longer than you think; leave the
   buffer, not the polish.

### What the recorded takes show (all real, all tonight)

- `takes/fx-live.cast` → `assets/footage/zd-fx-live.mp4` (18s): UTC
  timestamp → typed SELECT → 15 GBP restatement rows in 0.9s, incl. the two
  NULL-amount NORDVIK rows (real data, left in).
- `takes/agent-live.cast` → `assets/footage/zd-agent-live.mp4` (15s of a
  124s session at 1.5×): Nemotron session with `federation: live`, eleven
  real `query_close_source` calls, schema discovery — and the agent
  *flagging its own DKK approximation* on screen. Left in deliberately:
  it's the honesty thesis in one frame.
- Insurance capture: `docs/submission/zetaris-live-tonight.json` (15 rows,
  0.9s, 2 Nov) if re-verification is needed.
- Take drivers kept: `takes/fx_take.py`, `takes/agent_take.py` — re-run
  them for a fresh take; teardown noise is silenced at source
  (`unraisablehook` + asyncio/strands loggers), not filtered after.

## Standing cautions

- **Different team, different paperwork:** the entry form is fresh — prior-
  project-predates-window and mixed-tooling disclosures must be re-declared,
  not inherited from bothy's form. Check the eligibility clause on whether
  the same individual may be credited on two teams' entries. Nothing in the
  cut may reference bothy's team name, and upload from the new team's own
  Dropbox/account if the convention scopes it.
- No keys, tokens, `.env`, or keychain in any frame — the security rule from
  every prior entry.
- AGENTS.md still governs: no marimo preview or browser automation restarted
  without the user's explicit go; do not describe the demo dataset as an
  untouched lockbox; no concurrent experimental loops (shared
  `harness/skills_overlay.json`).
- The instance is self-hosted; "if it's down, it says off" is scripted, not
  improvised — same degrade claim the repo tests.
