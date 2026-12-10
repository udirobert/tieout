# Open Agent 2026 — demo video beats (target 3:00, max 4:00)

Reuse the v6 spine: workflow first, refusal second — the FinOps fix.
Screen-record `close_keeper/app.py` (the close desk) + one terminal for the
agent. Record each beat separately; cut later. If the box drops mid-shoot,
keep rolling — the agent saying "off" honestly is the product thesis.

## Prep checklist (before recording)

- [ ] `ssh -fN -L 3000:localhost:3300 -L 8888:localhost:8888 snapflip-vultr` is up; `nc -z 127.0.0.1 3000`
- [ ] `cd harness/hmem && npx tsx src/server.ts` running on :8737
- [ ] `ZETARIS_*` + `HMEM_SIDECAR_URL=http://127.0.0.1:8737` in env
- [ ] Clean terminal font, dark theme; close desk open in browser

## Beats

**0:00–0:25 — the workflow (Impact).** Voiceover over the six-step month-end
table (deck slide 2 or README). "Month end at a company with no controller.
Steps 1–2 are solved by the provider. Step 3 is a person guessing 'what did
we code it as last month' — and nothing records that it was a guess."

**0:25–1:00 — the queue (Demo).** Close desk: load the close package, show the
exception queue — 12 cells, evidence rows visible. "The agent ties out what
the evidence supports and routes the rest — 12 rows, not the whole package."

**1:00–1:45 — federation (SponsorTech / Zetaris).** Terminal, agent session:
`"what would these staging lines be in GBP at value-date rates?"` — the
agent calls `query_close_source` and one SELECT crosses object-store CSVs
and a live FX REST API. Show the GBP restatement rows. Narrate: "the bank
feed is files in object storage; the rates are a live public API. Neither
knows the other exists — Zetaris answers across both. Same guard as
everything else: read-only by construction."

**1:45–2:30 — governed memory (SponsorTech / Meterless + H-MEM).** Close
desk Memory tab: the layered view + `memory_sleep_preview`; then History:
the two ledgers side by side. "A correction becomes a rule through
propose-validate-activate — the replay gate demands 7 cases with zero
regressions. And there are now two audit trails that must agree: the
tenant ledger and the engine's trust ledger."

**2:30–2:55 — the write path (the differentiator).** Terminal: approve a
cell, watch `apply_review_decisions` preview → evidence → write. Then show
one refusal (activate without validate → refused). "Seapoint's mutating
tools never reach the model. The only write path previews, demands
evidence, and returns the provider's audit record. Blank is an answer —
enforced by the tools, not the prompt."

**2:55–3:00 — close.** "close-keeper. New on this branch: Zetaris
federation across three storage types, Meterless H-MEM under governed
memory. Everything you just saw is in the public repo — the diff is the
entry." URL card: github.com/udirobert/tieout (branch open-agent-2026).

## Fallbacks

- Zetaris down → capture shows "off" banner + say it degrades honestly;
  splice in the saved `zetaris-live-capture.json` output.
- Nemotron beat optional: a second terminal running the agent on
  `CLOSE_KEEPER_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free` (verified
  26 Oct) — mention in the sponsor-tech text, worth ~5s on screen if smooth.
