# Where close-keeper goes next — hackathon targets

**Written 20 Oct 2026, the day the FinOps entry was judged.** The film was re-cut the same
night (`videos/close-keeper-finops/`, v6) to fix the stated reason we didn't place: no existing
workflow on screen, so the refusal had no baseline. That fix is what these entries are made of.

Sources: lablab.ai, Devpost, GenAI.Works and HackerEarth listings, read on 20 Oct 2026. Rule
quotations below are copied from the event's own pages; everything else is a paraphrase and
should be re-checked against the live rules before an entry goes in.

## Campaign status — 2026-12-18

One-screen view of what is live. Detail and dated evidence remain in the sections below; when
this table and a later section disagree, the later section and
`research/data/ple-ledger.json` win. Local evidence only — no organiser or browser check was
made for this table.

| Opportunity | State | Key evidence | Next action |
|---|---|---|---|
| **PLE** (Kaggle, solo `papajams`) | **Active — waiting for Neon credentials** | Protected Neon candidates: v2.24 `cd79f6b` (provisional) and v2.29 `36789bd` (challenger). Both pass offline validation with 28 accepted exports and one known empty. Local raw range **0.328–0.344** across three judge samples. [v2.30](submission/ple-v230-research.md#delivery-controls-after-the-glm-pilot) `eaf029b` is experimental, not a submission. GLM pilot closed at one measured zero; no sweep. | Confirm credentials and a fresh budget, run strict compatibility probes, then compare candidates. Resolve repository access, final SHA and `kit check` before submission. **Freeze 3 Jan. Deadline 2027-01-05 23:59 UTC.** |
| **Contextmaxxing** (SubQ Savant) | **Submitted — entry received (2026-12-12)** | `contextmax/`: seeded 1.2M-token close (15,416 docs, 54 lines, sha `a57c309f…`). Whole-package + verifier: 54/54 exact, 21/21 cross-doc, 3/3 subset, 3/3 exceptions, 24/24 controls, 0 rejections. Best baseline (retrieval top-10): 37/54, 10/21 cross. 11 novel cross-document catches. One bounded repair after a 52/54 first pass. `report.json` = GO; evidence and SHA256SUMS in `contextmax/evidence/`; dashboard in `contextmax/dashboard/`. | Entry form submitted 2026-12-12 and confirmed; repo public; X post live. Winners announced the week of 21 Dec — record the outcome. |
| **Open Agent 2026** (wildcard) | **Entered; outcome unrecorded** | Registration 22 Oct; submission window closed 27 Oct 23:45 UTC. Branch `open-agent-2026` and entry materials in `docs/submission/`. | Confirm the judging outcome and record it here. |
| **PayPal AI** | **Lapsed** | Deadline 12 Nov 2026; no PayPal integration exists in the repo. | Archive; no action. |
| **UGREEN NAS** | **Treated as missed** | Owner decision 2026-12-10: finalists were selected before the submission existed. | Stop unless UGREEN confirms a valid second judging path. |
| **Qollab / IonQ quantum** | **Event closed; credits held** | Tieout capped at ~15% of the cross-project credit budget. Committed artifacts still contradict `quantum_settlement/PROJECT_PAGE.md` (see `REVIEW.md`). | Regenerate artifacts before any hardware run; then one packed 28-qubit run with `first_line=2`. |
| **SpreadsheetBench 2** | **Methodology artifact only** | Qwen3-8B thinking-on/off result in `research/data/eval/qwen3-8b-molab/`; leaderboard is frontier-API dominated. | Keep as a transfer check, not a campaign. |
| **FinOps / Agents for Humans** | **Closed** | FinOps judged 20 Oct, did not place; Agents for Humans submitted earlier. | None. |

---

## The filter that actually decides

Almost every agent hackathon requires the work to be **created inside the build window**. We
have a finished product and a two-minute film, so the interesting question is not "which event
is open?" but "which event admits prior work, or admits a prior project plus new work?"

Only two do, both read from their own rule text:

- **Open Agent Hackathon 2026** — bonus track *Wildcard [Tinkerer]: Bring Your Own Project*,
  "scored on the new work rather than prior development".
- **PayPal AI Hackathon** — *New & Existing*: an existing project is admissible if it was
  "significantly updated after the start of the Hackathon Submission Period".

Everything else below is a rebuild on someone else's infrastructure. Some of those rebuilds are
worth doing on their own merits; they are not re-submissions.

Assumptions the shortlist is filtered on, none of them verified against our own facts:
**UK-resident working professionals, 1–4 builders, online-first, no travel budget.** If any of
those is wrong — especially the country of residence — re-run the eligibility section of each
event, because "all countries excluding standard exceptions" has a list behind it.

---

## Target

| Event | Deadline (UTC unless noted) | Format | Purse | What we'd have to build | Verdict |
|---|---|---|---|---|---|
| [Open Agent Hackathon 2026](https://hackathon.genai.works/event/open-agent-hackathon-2026) | **reg closes 22 Oct 23:59** · build 22–27 Oct · submissions 27 Oct 23:45 | fully online, worldwide, 16+, teams 1–5, free | up to $20,000 (wildcard track $2,000) | a Zetaris **and** Meterless integration in five days | **Enter.** The only door the v6 film walks through as-is. |
| [PayPal AI Hackathon](https://paypalaihackathon.devpost.com/) | **12 Nov 2026** (submissions opened 1 Oct) | online, worldwide, individuals/teams/**organisations** | $69,750 advertised | PayPal as a real governed source + payout action; public repo; <3-min video; live testing access for judges | **Primary target.** Best purse, and the integration is a genuine extension rather than a logo. |
| [Vultr: Agent Rush](https://lablab.ai/ai-hackathons/vultr-hackathon) | online build **3–8 Nov**; optional on-site 8 Nov, Salt Lake City, travel not covered | hybrid, worldwide, all levels | $9,000 cash + $5,000 credits (free $200 Vultr credit) | deploy on a Vultr VM, agent actions inside their sandbox, public demo URL. "Submissions must be original and MIT-compliant" | **Maybe.** Theme fit is the best of the list; it is a fresh build, not a re-entry. |
| [Airwallex Agentic Banking](https://airwallex.hackerearth.com) | **apply by 23 Oct** · build 25 Oct – 13 Nov | online, global, teams 1–4, free | $100K in prizes and credits | agents that move money on Airwallex sandbox APIs | **Pass unless we want the build.** Biggest purse, most forced integration, and the application window is three days. |
| [Agents for Impact](https://cloud.google.com/resources/agents-for-impact-2026) | Phase I in-person Oct–Dec 2026 · **Phase III digital Jan–Mar 2027**, rolling | Google Cloud | cash prizes | a social-impact framing the product doesn't currently have | **Back pocket.** Real dates, later, and honest reframing is hard. |
| Since AI, Turku · AI for Good Lab UAE · Devpost minor events | 6–8 Nov (Finland, in person) · 8 Dec (Abu Dhabi) · e.g. Arbiter Hacks 21 Dec, $3,800 | mixed | €50,000 · — · small | — | **Skip.** Travel, theme, or prize-to-effort. |

---

## The two that matter, in detail

### Open Agent Hackathon 2026 — GenAI.Works

Registration closes **22 Oct 2026, 23:59 UTC**; the build window is 22–27 Oct; submissions close
27 Oct 23:45 UTC. Fully online, worldwide from age 16, teams of 1–5, free to enter. Employees of
the organiser and judging sponsors may participate but can't win cash.

The wildcard track, verbatim from the event page:

> **Wildcard [Tinkerer]: Bring Your Own Project** — Bring an existing project, prototype or
> concept and extend it using sponsor technology such as Meterless and Zetaris. Entries are
> judged on the same criteria as the other tracks, must integrate Zetaris and Meterless, and are
> scored on the new work rather than prior development.

Prize pool for that track is $2,000 (1st $1,000 / 2nd $600 / 3rd $400) inside an event that pays
up to $20,000 overall — Track 01 and 02 pay $3,700 each, Track 03 $3,600, plus in-kind awards
(NVIDIA DGX Spark for best use of Nemotron, Cursor credits). Scoring is out of 100. The criteria
readable from the page are **Impact 30** ("how effectively the solution addresses a meaningful
real-world problem for its intended users"), **Technical 20**, **Innovation 15**, **Demo 15**;
the remaining 20 points sit in criteria the static page wouldn't give up, so read the scoring
block in a browser before deciding what to over-polish.

The two main tracks are worth reading before choosing. **Track 02, "The Agent That Can Explain
Why":** *build agents that investigate complex questions across multiple data sources, connect
findings, and produce evidence-backed answers or recommendations.* **Track 03, "Reasoning
Architecture":** *demonstrate a novel ability to turn data, knowledge, memory, and reasoning into
reliable decisions and actions.* That is close-keeper described by strangers. The blocker is that
tracks 01–03 are governed by rule sections **04 Build window** and **05 What you can use**, whose
text is behind expand-on-click accordions and was not readable from a plain fetch — verify in the
browser whether prior work is admissible there. The wildcard states its allowance outright, which
is why it is the entry we can actually plan around.

Sponsors whose tech must appear in a wildcard entry: **Zetaris** (data access / virtualisation —
its CTO is judging) and **Meterless** — *re-read 22 Oct: it is not metering.* Meterless is an
Apache-2.0 local-first context stack for agents: **H-MEM** (a three-tier memory with provenance, an
append-only trust ledger, and preview-first "sleep" consolidation), World Model, Markovian, Scout
Intent, and an OpenAI-compatible **Meterless Runtime** at `127.0.0.1:8088/v1`. Each engine ships as
an AGENTS.md spec + TypeScript reference + conformance suite; "integrate Meterless" means implement
an engine spec in your stack and pass its conformance. Neither is in the product today. The
plausible reading of Zetaris for us is that the judgment queue stops being Seapoint-only: invoices,
the bank feed and the ledger read through one federated source, which is also the honest answer to
"does this work outside one provider's sandbox". Meterless fits the governed memory itself:
`record_correction → propose_rule → validate_rule → activate_rule` is already the H-MEM shape —
mine → store → preview-first consolidate → promote — and the tenant ledger is already a trust
ledger. Porting the H-MEM spec into `harness/memory_store.py` and passing its conformance suite is
a real integration, not a logo; Meterless Runtime is also a drop-in agent-loop provider via
`CLOSE_KEEPER_BASE_URL`.

**Day-1 status, 22 Oct:** registered. Sponsor set has since widened — NVIDIA (DGX Spark prize for
best Nemotron use), SpaceXAI with Cursor, and Bright Data joined Zetaris and Meterless. Zetaris
runs as a "local install" on `snapflip-vultr` (Ubuntu x86_64, 4 CPU, 31 GB RAM, Docker 29, 104 GB
free — meets every requirement; the Mac can't host it: 8 GB total, no Docker, amd64 emulation).
Reach it over JDBC `:10000` via SSH tunnel. Download needs a Zetaris Cloud account; hackathon
getting-started repo is github.com/zetaris/getting-started.

**Day-1 record — the five answers** (the Day-1 brief's required output):

1. **User:** the finance owner at a ~12-person company with no controller — founder or
   fractional CFO doing month-end close, working the rows the auto-matcher couldn't tie.
2. **Problem:** the unmatched queue gets resolved by *"what did we code it as last month?"*,
   and nothing records that it was a guess — the guess silently becomes next month's pattern.
3. **Goes in:** bank feed, invoices, coded ledger — read through Zetaris federation across
   sources, not one provider's API — plus the tenant's prior governed corrections.
4. **Comes out:** a short judgment queue (proposed coding + evidence rows + explicit
   refusals), audited write-back returning `change_id`, governed rules for next month.
5. **Why an agent:** matching is a script's job. Weighing conflicting evidence across live
   sources, knowing when to refuse, and carrying learned rules across months is not. A
   single prompt has no memory and no enforced write gate; a script cannot abstain.

**Build shape:** Zetaris runs on `snapflip-vultr` via its docker-compose bundle — installed
22 Oct (compose bundle + registry creds from Zetaris Cloud, the one manual step, done).
Federate the close package: invoices/bank/GL as separate sources (file + REST cookbooks),
queue read through Lightning SQL, JDBC `:10000` over SSH tunnel. Meterless is H-MEM as a
TypeScript sidecar — the conformance runner (`npx tsx conformance/runner.ts`,
`HMEM_IMPL=<index.ts>`) requires a TS module exporting `HMEM`; reference passes 13/13 on
this machine. `harness/memory_store.py` stays the governed facade: `record_correction`→
`add(source=user_correction)`, `propose`→`dream_proposed`, `validate`→approval boundary,
`activate`→`dream_approved`+promote to long_term, `revoke`→`supersededBy` (never deleted),
tenant ledger→TrustLedgerService, `suggest`→hybrid retrieval. Meterless Runtime as model
provider is optional — its default port 8088 is already bound on the Vultr box (veles
stack; the box also runs iota/bothy workloads, so budget its resources politely). New work
goes on branch `open-agent-2026` so the wildcard's "scored on new work" diff stays legible.

**Day-1 build state:** `harness/hmem/` vendors the reference engine (`vendor/`, unmodified)
plus a tenant-scoped `src/index.ts` and an HTTP sidecar `src/server.ts` on **:8737** — one
HMEM instance per tenant, `x-tenant` on every call, `HMEM_PERSIST_ROOT` for per-tenant
persistence. `harness/hmem_client.py` is the only Python path in; `available()` is how
surfaces degrade to the SQLite store without pretending. Conformance: 13/13 against our
`src/index.ts`. Smoke-verified: add/query/ledger/feedback, tenant isolation, python client.

**Day-1 wiring state:** `MemoryStore(path, hmem=client|True)` — SQLite stays the system of
record, the engine adds recall + a second audit trail. Lifecycle mapping is live:
correction→`working` memory, propose→derived memory, activate→`promote` to `long_term`,
revoke→`superseded`, `suggest` attaches `recall` while `resolve` stays the decision. A
mismatched-tenant client is `CrossTenantWrite`; a dead sidecar degrades cleanly. The agent
surface opts in via `HMEM_SIDECAR_URL`/`CLOSE_KEEPER_HMEM` (`agent.hmem_enabled()`, probed
once, reported on stderr and in the system prompt — the agent can never overclaim recall).
68/68 tests incl. 7 engine-seam tests; live end-to-end verified (engine ledger logged
create/promote/read/update alongside the SQLite event trail).

**Day-1 surface state:** `query_close_source` (Zetaris, read-only by construction) +
`list_memory_conflicts` / `memory_sleep_preview` (engine-native ops) join the agent's
tools, each with a live/offline block in the system prompt — the agent cannot claim a
capability it does not have. Verified in a real Strands run: the model used recall and
correctly described it as corroborating evidence, not the decision. Zetaris pieces
(`harness/zetaris_client.py`, `zetaris/sql/`, `scripts/export_close_sources.py`) are
built against the now-confirmed live contract — the documented `/sql-editor/sqls/run`
307s; the UI proxies everything under `/api/proxy` (`POST /api/proxy/sql-editor/sqls/run`
→ `{headers, data, total}`; tunnel convention Mac `:3000` → vultr `:3300`). Registered
22 Oct under a second, close-keeper-scoped API key: `close_federation` + three FILESTORE
tables, verified counts 15/84/12 and a live `query_close_source` call. FILESTORE rejects
local paths outright — the bridge is a SeaweedFS container (`seaweed-s3`, anonymous S3 on
`zetaris_default`, nothing public; uploads via its filer on host loopback `:18888`), which
also keeps credentials out of the committed SQL via `isS3BucketPublic`. The close desk (`close_keeper/app.py`,
`marimo check` clean) now renders the story: an integrations status strip, the engine's
layered view under Memory, and the two ledgers side by side under History — "two trails
that must agree" is shown, not asserted.

**Welcome Guide deltas (read 22 Oct, authoritative):**

- Full rubric — the 20 unread points resolved: Impact 30, Technical 20, Innovation 15,
  Demo 15, **Product & UX 10**, **Sponsor Tech 10**. Ties break on Impact, then timestamp.
- **Cursor is required** — "teams must use Cursor as their development environment", and
  the sponsor-tech explanation must say how it was used. The build so far ran in Devin;
  remaining work should run in Cursor where practical, and the deck states that honestly.
- **NVIDIA "wherever it contributes"** — must appear in the sponsor-tech explanation.
  Cheapest honest fit: Nemotron via NVIDIA's OpenAI-compatible endpoint as an agent-loop
  model option (`CLOSE_KEEPER_BASE_URL`/`_MODEL` already support it); the DGX Spark prize
  is for best Nemotron use.
- **Submission needs (27 Oct 23:45 UTC):** 1–4 min demo video showing the workflow + both
  integrations; slide deck (problem/users, agent architecture, stack, sponsor use);
  public repo with README; sponsor-tech explanation covering Zetaris, Meterless, Cursor,
  NVIDIA; and **pre-existing components must be declared on the form** — the tieout
  harness and pre-branch close-keeper are exactly that. Declare them.
- Their "strong agent" vocabulary maps cleanly: verify→repair→blank loop = executor +
  evaluator; the replay gate = governance evaluator; governed store + H-MEM recall =
  shared memory; decision ledger + engine trust ledger = the reasoning trace. Frame the
  deck's architecture section in those terms.
- Security rule: no keys anywhere — `.env.example` is placeholders only, verify before
  submission (grep for sk-/Bearer/long tokens on the branch before pushing public).

**Journey-map deltas (read 22 Oct):** team composition locks the moment the first
submission is created — confirm solo/team before touching the form. Their rhythm puts
23–24 Oct on agent behaviour + logging (ours: the two ledgers already log everything),
25 Oct on data/tools (Zetaris lands here), 26 Oct on README + deck + clean-setup test +
1–4 min video, 27 Oct final checks + declare pre-existing + **submit early**, not at
23:45. "Log agent activity from day one" — already true by design.

### PayPal AI Hackathon

Deadline **12 Nov 2026** — the project page shows 12:00 PST and the rules page has shown 14:00
PST, so treat the earlier time as the one to hit. Submissions opened 1 Oct, so the "updated
during the period" clock started a fortnight ago and there are four working weeks left. Online;
open to individuals above the age of majority in their country, teams, and **organisations**
(which matters if this is now a company rather than a hobby); all countries and territories except
a standard exclusion list. $69,750 across overall prizes and special awards.

The prior-work rule, verbatim from [the official rules](https://paypalaihackathon.devpost.com/rules):

> **New & Existing:** Projects must be either newly created by the Entrant or, if the Entrant's
> Project existed prior to the Hackathon Submission Period, must have been significantly updated
> after the start of the Hackathon Submission Period. Entrants should explain how their Project
> was significantly updated during the Submission Period. Sponsor and Administrator will
> determine what constitutes a "significant change" at their sole discretion.

Submission also requires: meaningful use of **both PayPal and AI**, a **public open-source
repo**, all source and setup instructions, a **demo video under 3 minutes** on YouTube, and
**testing access to a working project** for the judges. Originality and ownership are warranted
by the entrant, and a project must not have been developed with financial or preferential support
**from the sponsor or Devpost** — Seapoint and 13books are not PayPal, so that clause does not
bite. Note separately that the film we already have is exactly the right length for their video
limit, but it is not an entry film until it shows PayPal.

Why the integration is not cosmetic: the close does not end with a coded journal, it ends with
money moving. Two honest uses, both of which the governance model already handles:

1. **PayPal as a source that must tie out.** Payouts and fees are transactions the bank feed has
   to be reconciled against — a new side of the match, and new rows for the judgment queue.
2. **PayPal as an action behind the gate.** A vendor payout is the highest-stakes write an agent
   can make. It goes through the same withheld-tool wrapper as `set_transaction_coding`:
   `confirm=true`, evidence attached, audit record returned. "The agent that won't write" is a
   stronger claim when the thing it refuses to do is move money.

That second point is the same argument the FinOps judges asked for, expressed against a
concrete baseline: payouts are the step a person does at 11pm today.

**Open question to settle before entering:** whether any investment has been taken in this
project. 13books Capital is on the judging side of the FinOps event, but if the relationship is
also a funding one, re-read the sponsor/investment clauses in every entry — some events exclude
already-funded projects outright.

---

## Closed, or never open to us

| Event | Why not |
|---|---|
| FinOps Hackathon (Seapoint × 13books × Claude) | Judged 20 Oct 2026. Did not place. The v6 cut is the record of the fix, not a re-entry. |
| Agents for Humans (Strands, Professional track) | Prior submission, already made. |
| [Agenthon 2026](https://www.agenthon.net/rules) | NeurIPS-track competition; registration and development closed 12 Oct, final uploads 25 Oct, **open-source models only**, scored on sealed private tests. Not built for a Claude/MCP product. |
| [Shenzhen FinTechathon 2026](https://www.its.ac.id/international/2026-10-06/2026-shenzhen-fintechathon-international-track-a-fully-funded-international-competition/) | Deadline is today, students only, grand final in Shenzhen. |
| [CDIR Agentic Regulator Hackathon](https://www.cdir.global/cdir-hackathon) | Concept notes closed in early August. Theme (AI-enabled regulation) would have fit the audit trail. |

---

## What carries into every entry

The honesty rules survived judging intact and are the differentiator, not a disclaimer, so they
travel with the project rather than being re-derived per event:

- No number spoken or written that is not measured and shown. The 0.5%, the 14 of 2,664 and the
  10 refusals are counted off the 20 Oct live pull; fixture counts never blend with live ones.
- Every capture labelled with its provenance, including "styled replay" where it is one.
- The founder is a frame, not a case study. No invented customer.
- Steps 1–2 of the close are not ours, steps 4–5 are not implemented, and no days-saved number
  exists because there is no customer. Say so before a judge finds it.
- Green means counted; orange means claim or frame. Don't let a future cut swap them.

---

## Update — 2026-11-23: GPU-window review (PLE + SpreadsheetBench 2)

Reviewed during the Shadeform grant-window triage — the box is a Dallas Quadro
RTX 6000 (Turing, sm_75, 24 GB), not the Blackwell-class molab card the name
suggests; ~50 h of expiring credit. Both events are live; neither is entered.

Probed 2026-11-24 UTC (receipts: `research/data/env_reports/shadeform-quadro-rtx6000-2026-11-23.json`,
`shadeform-smoke-2026-11-23.json`):
14 cores / 54 GB RAM / ~400 GB free, driver 580.105.08 (CUDA 13.0), full CUDA
12.8 toolkit with nvcc (unlike molab), passwordless sudo + apt-get, HF egress
fine, tmux/screen/nohup present. One caveat: a root-owned `VLLM::EngineCore`
from another tenant held ~20 GB VRAM at probe time — shared box, don't kill
others' work; check `nvidia-smi` before starting a job.

Bounded smoke verified the rubric's "works" column in 20 s GPU-time
(`research/smoke_shadeform.py`, run under the borrowed torch 2.10+cu128 env):
fp16/fp32/bf16 matmul all numerically sane (bf16 runs emulated — fp16
preferred), Qwen3-0.6B fp16 transformers generate at ~21 tok/s inside 1.1 GB
VRAM, and a manual LoRA attach (A/B on q_proj) takes grads on the adapter only
and moves after a step. `research/verify_lora_adapter.py` hardened that into a
reusable check — peft-format adapter deltas on GPU-fp16 vs CPU-fp64, verdict +
a negative control that must flag injected GPU-side divergence. Self-test on
the box: 28 layers pass at ~9e-4 rel dev; poisoned control flags at 7.9
(receipt: `shadeform-lora-verify-2026-11-24.json`). Confirmed shape: small
torch/LoRA verification jobs — the vLLM serving path remains out.

Instance terminated 2026-11-24 via the aghcloud.ai dashboard (the grant was
Africa GPU Hub, not Shadeform — "shadeform" was just the SSH user) after ~4.3 h
uptime ≈ $4.15; no stop/pause option exists, termination is the only billing
cutoff. All receipts/scripts live in this repo; nothing was kept on the box.

### Physical-Engineering's Last Exam (PLE) — https://ple-bench.com/competition

- **Deadline:** 2027-01-05 · **Prize:** $250k / $100k / $50k, ranked on performance
  *and* cost per task · free entry; a submission is a GitHub commit — harness,
  `model_api` and the dev-set `artifacts/` — entered on Kaggle
- **Task:** an agent harness (WebSocket `serve.py`) driving a model through 85 engineering
  tasks (29 public dev, 56 hidden) — project folders of spreadsheets, CAD, PDFs, specs,
  emails; deliverables graded 0–1 by automated checks + LLM rubric, 6 h per task,
  three runs averaged
- **Constraint:** scored runs use one of eight Google-sponsored `google-cloud/` models
  only — own API keys and model servers are not accepted. Local dev reaches the same
  sponsored models through the kit's local proxy, billed to your own GCP project:
  entry is free, iteration is not.
- **Runtime:** the harness container is 2 CPU / 4 GB RAM on a read-only rootfs with no
  runtime package downloads; the task container has no network beyond the declared
  model endpoint. No GPU exists at scored-run time, and every live integration
  (Neo4j, REST sources, SeaweedFS) must be stripped into a self-contained image.
- **Fit:** close-keeper's spreadsheet verification + exception-queue discipline transfers
  to harness tooling (deterministic checks, artifact graders, refusal-safe file handling),
  and the cost axis rewards an efficient loop over a maximal one. The GPU is optional —
  it helps a local model proxy / OCR / verification tooling, but the scored model is
  hosted. Do not burn grant hours expecting a model advantage.
- **Gate:** accept the gated HF dataset terms (+ read token), then `kit check` and the
  29-task dev set before committing; the dev-set score is the honest signal, not vibes.
- **Rules / publicity (docs/rules.md):** no harness reads of dev graders or its own
  `artifacts/` (disk, git history, or network); `artifacts/` must be `eval/run.py`
  output from the declared `model_api`; no egress except the model endpoint; never
  publish test-task prompts/files. No rule requires the repo to be public before
  submission — and since an entry is a repo+commit, the repo boundary *is* the
  disclosure boundary. Harness therefore lives in its own repo
  (`~/Dev/research/ple-harness`, private github.com/thisyearnofear/ple-harness, started
  from the `plan-verify` sample — planner/worker/verifier roles match
  close-keeper's verify-first discipline); flip public only when submission
  mechanics require it. Keep harness code and artifacts out of tieout.
- **Local prerequisites:** Docker is required by the kit — and the kit
  explicitly does NOT support a remote `DOCKER_HOST`, so dev runs happen
  where a daemon lives (the aghcloud rental, a Codespace, or a small VPS;
  this laptop stays Docker-free). `uv tool install harbor==0.20.0 --with
  websockets`; HF read token in `~/Dev/products/tieout/.env` (gate verified: dataset
  `google/physical-engineerings-last-exam` accessible as user Papajams).
- **Model access (no GCP):** `kit/model_proxy/config.sandbase.yaml` +
  `start_sandbase.sh` in the ple clone replicate the official LiteLLM proxy
  with SandBase (`api.sandbase.ai/v1`) as upstream — key in `.env` as
  `SANDBASE_API_KEY`. Verified end-to-end: `claude-opus-5-5` and the
  `-judge` alias route through, tool calls and streaming both work.
  9/11 sponsored models exist on SandBase (missing only `gemma-4-26b` and
  `llama-4-maverick` — the weakest two). SandBase bills per call on the
  funded key; still metered, but no GCP project needed. The dev/artifact
  path is the docs-sanctioned "own proxy serving the sponsored names".
- **Dev host: nuncio-vultr** (existing VPS — Docker 29, 56 GB free, passwordless
  sudo; reclaim disk when done). Setup there: `~/ple` (kit clone incl. the
  sandbase proxy files), `~/ple-harness` (via write deploy key
  `~/.ssh/ple_deploy_key`), secrets in `~/.ple-env` (600), proxy on
  `localhost:4000` via nohup. **`kit check` on plan-verify passes all stages**
  (2026-11-24): build 45 s, model answers through the egress proxy, websocket +
  smoke task clean. Open items: harness doesn't yet exercise the http-MCP path
  (kit warns held-out tasks may need it). **First dev task run 2026-11-24:**
  `data-hall-mep-routing` on stock plan-verify = **0.000** — 112 steps / 33 min /
  ~11.5M input tokens (2.9M cached) through SandBase, and the worker called
  `done` while still measuring drawings, never writing `output/solution.py`.
  Pipeline is fully proven end-to-end (HF gated download, docker, proxy,
  grader, artifacts export); the stock harness has deliverable-discipline
  failure as its baseline. Iterate on a cheap model (gemini-3.8-flash) —
  a full dev run at this token rate is real money on the funded key.
  **Second dev run 2026-11-24 (deliverable-gate fix, gemini-3.8-flash):**
  still **0.000** but the failure moved — all three deliverables were
  written (`solution.py`, `model.ifc`, `reconciliation.json`; gate worked,
  37 min, 8.4M in / 209K out tokens). Grader detail: `valid=1.0` (script
  ran) but `gate_1_no_hard_clash` failed (10,731 clashes),
  `gate_2_connectivity` failed (every service unserved on every row),
  routed 15m of an ~260m optimum, and `final_message.md` confidently
  claimed "adheres to all project requirements". The discipline fix
  produced files; the remaining gap is *self-verification* — nothing in
  the loop checks the task's stated success criteria (connectivity, clash
  count) against the artifact before `done`.
  **Third dev run 2026-11-24 (criteria-verifier, gpt-oss-120b — free):**
  **0.000** again, but every mechanism fired — the planner emitted a
  ```criteria block, the verifier ran 6 rounds citing measurable
  requirements (>=80% row coverage, 460 mm sprinkler clearance, 2 mm
  clash tolerance), 6 fix rounds attempted. Failure mode is now
  *convergence*, not detection: the same root bug (services extruded
  vertically instead of horizontally) recurred across rounds while the
  worker patched symptoms. Detection is solved; closing the loop on this
  task is a model-strength question. 832 s / 3.5M input tokens on the
  H100 at zero marginal cost.
  **Task-card survey (task_cards.jsonl):** 29 dev = 13 checks /
  13 rubric / 3 checks-judge. **7 tasks need task MCP servers** (all
  rubric, mcp:8-13) — without MCP the harness can't even see those
  inputs; `mcp_find`/`mcp_call` plumbing added to serve.py (commit
  c680b2e, adapted from the custom-openai sample; taskbridge.MCPClient
  already ships the JSON-RPC/session layer). Fix-round message now
  tells the worker to rebuild rather than re-patch a recurring gap.
  Next target when the H100 frees: `fire-test-validation-memo` (rubric,
  1 deliverable, 50 inputs, no MCP — softest non-MCP candidate for a
  first nonzero score); a rubric+MCP task like
  `backfeed-energization-reply` exercises the new path after that.
  **FIRST NONZERO: `fire-test-validation-memo` = 0.370** (2026-11-25,
  gemini-3.8-flash via SandBase, 2304 s, 847K input tokens — cheap).
  The verifier arc was textbook: round 1 missing output dir, round 2
  missing .docx, round 3 caught markdown-renamed-as-.docx by executing a
  real OOXML parse (PackageNotFoundError), round 4 PASS. Rubric breakdown
  shows lost points are *analytical depth* (attributing systematic lag to
  shared through-wall physics, correct corrective scope, correct
  client-facing claims) — model-judgment limits, not harness plumbing.
  Batch1 running: wind-diaphragm-shear + backfeed-energization-reply
  (13 MCP servers — first live MCP test) + data-hall-device-takeoff,
  sequential on flash.
  **Batch1 results (2026-11-25):** `backfeed-energization-reply` =
  **0.164** (rubric + MCP — the `apps` server exposed 353 tools, worker
  made 20 live `mcp_call`s, 729 s, 1.9M in-tokens) and
  `data-hall-device-takeoff` = **0.122** (checks, 1414 s, 3M in).
  `wind-diaphragm-shear` = 0.000 — worker deep-dived 24 min, never wrote
  the breadth-first zip the task explicitly pays partial credit for;
  fixed with the breadth-first WORKER ordering prompt (890c76f).
  Infra notes: backfeed's 13-server image never builds inside the
  60-min cap on weak nuncio (disk-full cascade, ~61 GB docker) — MCP/big
  tasks now run on gemma-h100 CPU (742 GB disk, 16 cores; ubuntu added
  to docker group there), non-MCP small tasks stay on nuncio.
  **Scoreboard after day 2:** memo 0.370 / backfeed 0.164 / takeoff
  0.122 / wind 0 / routing 0x3 — plumbing solved, depth is the gap:
  all three nonzero-but-low scores lose points to *analytical depth*
  (rubric wants specific NEC violations an engineer must discover, not
  stated requirements; the verifier can only enforce checkable
  structure).
- **LEADERBOARD INTEL (2026-11-25, ple-bench.com/leaderboard — public):**
  best model+harness on the 56 hidden tasks = Gemini 4 Neon 0.525,
  Claude Opus 5.5 0.486 (harness-insensitive, 0.022 range — natively
  agentic), Sonnet 5.5 0.451, Gemini 4 Carbon 0.468 with agy but 0.238
  with openhands (0.230 harness swing!), Gemini 4 Hydrogen 0.437.
  **Nobody is at 0.7 — the world bar is ~0.5.** Harness quality is the
  biggest single lever for Gemini-family models; Claude carries itself.
  Cost per task on the leaderboard spans $0.002–$100 (log axis) — the
  efficiency frontier is a first-class ranking dimension.
- **RULES constraints now fully mapped (docs/rules.md):** scored entries
  must call a sponsored google-cloud/<id> model through the egress
  proxy — no web search, no external APIs, no own endpoints at runtime
  (kills Tavily-in-harness and any fine-tuned model — Tinker credits are
  useless for PLE entries; spend them on basanos). Fair-play: no reading
  dev graders/artifacts at runtime, artifacts must come from eval/run.py
  with the declared model. Scoring math for design tasks
  (`paper_score.py`): `s = 0.4·p + 0.6·G·O'` per item — any hard-
  constraint violation caps the item at 0.4, and O' is objective quality
  vs the task's certified bound, normalized against an unoptimized
  compliant baseline. Deliverables written before a harness failure
  still grade → breadth-first artifact production is doubly right.
- **STRATEGY (reprioritized 2026-11-25):** the bar is ~0.5 not 0.7, and
  harness quality is the lever. Swings, in order: (1) optimization phase
  — after hard constraints pass, run real parameter sweeps against the
  objective instead of one-shot design (no generic harness does this;
  worth up to 0.6/item on paper_score tasks); (2) exhaustive evidence
  ingestion for rubric tasks — structured extraction of every input
  before writing (targets the missed-violations depth gap); (3) model
  choice under the cost axis — Gemini-family harness sensitivity means a
  superior harness on a cheap Gemini may beat opus+stock harness on the
  efficiency frontier; (4) cross-task memory within a run. Experiments
  in flight: wind breadth-first A/B (flash) + backfeed opus probe
  (isolates model-strength vs harness-behavior for depth).
  **Probe results (2026-11-25/26):** wind A/B = breadth-first prompt
  took `wind-diaphragm-shear` 0.000 -> **0.124** (mechanics fix works).
  Opus probe: `backfeed-energization-reply` flash 0.164 -> opus
  **0.443** on identical harness — depth is substantially MODEL-BOUND,
  the largest single effect measured; 0.443 nears the world-best
  harness bar (~0.5). (Contamination caveat: serve.py was overwritten
  mid-run, probe may have carried the optimization prompt.)
  `heat-rejection-life-cycle-cost` on flash = **0.329** but the
  verifier never reached PASS in 2h5m, so optimization rounds never
  fired — convergence binds before optimization matters on design
  tasks. First opus probe on the same task CRASHED in 260 s / 1.5M
  input tokens (~$real money): agents sed-ing hundreds of lines of
  spec PDFs into context per request (context explosion), then the
  verifier returned EMPTY — which the harness counted as PASS and
  exited with an empty output dir. Two harness bugs fixed in 00daaaf:
  empty verifier verdict is now inconclusive (not PASS), and
  planner/worker carry bounded-reading discipline (grep + small sed
  slices, never dump large sections; script bulk extraction instead).
  Best-per-task scoreboard: memo .370 / backfeed .443 / heat .329 /
  wind .124 / takeoff .122 / routing 0 — mean .23 over 6 of 29 dev.
- **BUDGET-CONSTRAINED PLAN (agreed 2026-11-26; deadline 2027-01-05 is
  ~6 WEEKS out, not months):** user cannot sustain opus-level spend —
  and the leaderboard ranks on cost per task ($0.002–$100 span), so
  cheap-but-good is a ranking advantage, not just thrift. Phases:
  (1) now -> Dec 10: iterate ONLY on gemini-3.8-flash (~$1-3/task) and
  zero-cost self-served gpt-oss when GPU windows open; NO further opus
  probes beyond opt-opus2 in flight (it measures the ceiling once —
  harness improvements are mostly model-agnostic and transfer).
  (2) Dec 10-25: ONE full 29-dev-task run on flash (~$40-80) — the
  real baseline, first artifacts candidate, per-category coverage map;
  optionally one sonnet probe here if flash proves too shallow for
  convergence (sonnet ~= 1/5 opus cost, most of the capability).
  (3) Dec 25 -> Jan 5: final entry — model choice on the cost/score
  data; opus must score DRAMATICALLY higher to justify price since
  cost halves the ranking. Total projected spend ~$100-250 for the
  whole competition. Rationale: the harness is the lever (Carbon
  swings 0.23 on harness alone), and harness work transfers across
  models, so expensive-model iteration is the worst use of funds.
  **PIVOT (2026-11-26): SandBase credit exhausted — 402 killed the
  opt-opus2 probe 335 s in (but the log showed the bounded-reading fix
  WORKING: grep slices, extraction scripts, real engineering). User
  decision: park all paid iteration until topped up; go all-in on
  free self-served models. nuncio also hit its ceiling (disk-full on
  batch2's 4,691 files) — big tasks live on gemma-h100 now. Free
  pipeline live on gemma: gpt-oss-20b (fits in the spare GPU pool
  beside the neighbor — 0.30 mem-util ~24 GB; 120b at 61 GB can NOT
  share, serves only in full-GPU windows) on vLLM bound to the docker
  bridge IP 172.17.0.1:8001 (NOT 127.0.0.1 — harness containers can't
  reach loopback; bridge IP is not externally routable so it stays
  private). Serve via ~/ple-model/serve20.sh. submission.yaml for oss
  runs: model_api openai-compatible/gpt-oss-20b, model_base_url
  https://llm.example.org/v1 placeholder (validation demands https +
  public DNS name) overridden at runtime with --model-base-url
  http://172.17.0.1:8001/v1. Judge too: JUDGE_MODEL/BASE_URL/API_KEY
  in ~/.ple-env point at the same vLLM — solver AND judge both free.
  First zero-cost validation: memo-oss20 on fire-test-validation-memo
  (flash baseline 0.370).
  **Free-tier autopsy (2026-11-27):** memo-oss20 scored 0.091 vs flash
  0.370 (20b doubly weak — solver AND judge since judge was itself).
  Calibration on checks tasks: oss-20b takeoff valid=1.0 but content
  0.0, wind ERR_NO_SUBMISSION — too weak for score signal. Pivoted to
  Qwen3-30B-A3B-Instruct-2507-FP8 (~30 GB, fits beside neighbor's
  37.5 GB server) — then hit the CONTEXT WALL ladder: 24K/40K/65K all
  died on `input_tokens exceeds max_model_len` 400s (a 400 = harness
  failure per rules). Root cause chain: harness default output demand
  32000 tokens; RESULT_CHARS 20K per tool result (env-var override
  does NOT propagate — the yaml `env:` block is the documented path);
  wind-class tasks carry 20-40K tokens of immutable task payload, so
  even 65K leaves ~25-45K working room and the model enters
  cut->re-read->refill death spirals (89 hard-drops, still died at
  878 s). Harness improvements landed regardless (32b3f3a RESULT_CHARS
  env-configurable, 15544da trim-then-drop recovery) — these are COST
  weapons for the paid path since input tokens dominate spend.
  VERDICT: small-context free iteration is structurally dead for big
  tasks. **Chosen path: gpt-oss-120b in full-GPU windows** (needs
  neighbor's server released; 120b is strong AND carries 65K+ context
  — eval 3 ran the full criteria-verifier cleanly on it). Free tier
  (qwen-30b) retained for mechanics-only validation on small tasks.
- **Model access (self-serve, 2026-11-24):** `gpt-oss-120b` now served
  locally on `gemma-h100` (Nebius H100 80 GB, shared box — GPU was idle,
  0.90 mem-util leaves ~8.5 GB headroom for the other tenant; vLLM 0.34,
  MXFP4 weights ~61 GB, `--max-model-len 65536`, tool calls enabled).
  Topology: proxy on nuncio-vultr:4000 → SSH tunnel nuncio:8001 →
  vllm :8000 on gemma-h100 (tunnel key `~/.ssh/gemma-h100` on nuncio,
  `~/ple-model/serve.sh` + `vllm.log` there; restart tunnel via
  `setsid ssh -N -L 8001:localhost:8000 gemma-h100`; restart proxy via
  `~/restart-proxy.sh`). `gpt-oss-120b` + `-judge` in
  `config.sandbase.yaml` repointed to the tunnel — **zero marginal cost
  per token**, and weights are identical to the sponsored model so runs
  through it are the legitimate declared-model path. SandBase remains
  upstream for the other 8 covered models. **Neighbor policy:** vLLM is
  bound to `127.0.0.1` (was briefly `0.0.0.0` — closed) and is STOPPED
  between runs so the shared box's other tenant gets the GPU; restart is
  `~/ple-model/serve.sh`, ~3 min cold with cached weights. The
  `~/gpu-release-watcher.sh` idea (auto-release on eval exit) had a
  self-match bug — a leftover parent `bash -c` whose cmdline contained
  "eval/run.py" kept the waiter's pgrep alive forever; released manually,
  use pid-scoped checks not pattern waits if revived.

### SpreadsheetBench 2 — https://spreadsheetbench.github.io/

- **Status:** ongoing leaderboard (NeurIPS 2026 benchmark); submissions by email to
  spreadsheetbench@gmail.com — logs, output files, official-eval JSON, reproducible
  artifacts. A separate Kaggle board (updated 2026-11-02) hosts the 297-task scored subset.
- **Fit:** direct — 297 scored tasks (of 321; the 24 visualization tasks are excluded —
  their scorer needs Windows Excel + a VLM judge) across financial modeling (100),
  debugging (100), template (97); cell-exact grading, unchanged cells included
- **Caveat:** frontier-API dominated (top ~35%); a Qwen3-8B local run via
  `research/gpu_eval.py` would be a methodology artifact, not a competitive
  score. Worth one bounded eval slice only — and not on this box as-is: vLLM
  serving fails on sm_75 (no FA2, no xformers in V1, TRITON_ATTN can exceed the
  48 KB smem ceiling), so a slice here needs a plain-transformers predict path
  or a pinned V0-era vLLM. The grant's honest shape is bounded torch/LoRA
  smoke work.

`gpu_eval.py` is environment-agnostic as of this review: it probes the box it
lands on (GPU, CUDA toolkit vs driver-only, package manager, HF egress), writes
`env_report.json` into the out dir, and adapts — molab's no-toolkit quirks are
detected, not assumed. First contact with the grant box is `--probe-only`.

---

## Update — 2026-11-25: Qollab/IonQ hardware-credit allocation

The Qollab × IonQ hackathon is closed, but remaining hardware credits should be
treated as an experiment budget rather than a demo budget. Cross-project
allocation decided today:

- **Kytos is primary** (~70% of the budget): its prepared 10/16/20-qubit
  quantum-allostery panels turn hardware time into predeclared measurements.
- **Tieout quantum settlement is secondary** (**cap ~15%**): one careful
  28-qubit governed-finance validation is worthwhile; repeated QAOA runs are
  not, because the exact classical baseline solves the 14-item instances
  instantly.
- **Reserve ~10%** for failed or suspicious runs.
- **GlyphGenesis cap ~5%** if hardware-provenance art artifacts are wanted.
- Pinball-style gameplay, simulator-first QSVC/QML demos, and the Google
  verifiable-competition circuit work are poor or irrelevant uses of IonQ
  hardware credits.

For this repo, the operational plan lives in
[`../quantum_settlement/PROJECT_PAGE.md`](../quantum_settlement/PROJECT_PAGE.md).
The credit allocation does **not** override the evidence problems in
[`REVIEW.md`](REVIEW.md): regenerate the stale simulator artifacts before any
hardware run. The single packed hardware run should use `first_line=2` so one
28-qubit job covers `BL-1203` and the deliberate exception case `BL-1290`.

## AGH Cloud operations playbook (hard-won, 2026-11-27)

Africa GPU Hub grant ($50, ~$24.14 left after the lessons below) rents partner VMs
(shadeform/lambdalabs/hyperstack/massedcompute) billed per second while active.

**Access model — read before renting:**
- Keys are generated PER INSTANCE at creation. After Confirm & Rent, a dialog offers
  "Download Key File" — the pem is ONLY available there. Miss it and the instance is
  a brick: no key re-download exists anywhere in the UI (checked rental history,
  instance detail, profile settings, chrome://downloads).
- SSH user is `shadeform` (partner VMs), not ubuntu/root.
- The rental modal has a **startup script (cloud-init) field — use it** to inject
  your own pubkey into shadeform/ubuntu/root authorized_keys. This makes access
  independent of the one-shot pem download. Script verified working pattern in
  /tmp/agh_l40_provision.sh header.
- Kebab (ellipsis) menu on instance row: SSH Instructions / Terminate. Terminate is
  immediate, no confirm dialog. Billing stops at termination; there is no pause.
- Radix UI: synthetic clicks need the full pointerdown→mouseup→click sequence
  dispatched via evaluate(); page.mouse.click misses some handlers.

**Inventory realities:**
- "Rent Now" label appears even on out-of-stock cards. Ground truth is
  button.disabled + "Out of Stock" text in the card.
- Sub-$6/hr in-stock single/dual GPU inventory is thin: mostly 24GB cards (useless
  for 120b-class models). Workable options observed: L40x2 96GB $2.80 (tensor-parallel
  120b), L40x4 192GB $5.60, GH200 96GB $3.206 (single-GPU, ideal, scarce).
- Terminating an instance does NOT instantly re-list the offer — the GH200 slot was
  lost this way (~30+ min unlisted at time of writing). Never terminate a scarce
  instance you still need.

Cost of the education: one bricked GH200 (~$0.53) + losing the GH200 slot.

### Verifier-alignment autopsy + fix (2026-11-28, offline, zero cost)

Read the actual grader source + verdicts harvested from the AGH batch. Root causes
of the PASS-but-zero gap, quantified:

1. **Parse-gate fatalities**: heat-rejection scored 0 despite internal PASS because
   the grader's first act is a strict semantic parse ("no PLANT rows on the cooling
   tower schedule layer" — nulls all 28 constraint families). The DXF format spec
   is prescribed by the design-criteria memorandum — a PROJECT DOCUMENT, not the
   instruction. Worker never implemented it; verifier never machine-parsed it.
2. **Register recall is upstream-fatal**: instruction states a missing hard
   requirement in constraint_register.csv fails families. Ours captured 19% of
   hard constraints (12/63 rows matched) — constraints live scattered across
   hundreds of pages of project docs, and the planner's shallow grep never had
   a chance. Extraction must be a deliberate per-document sweep.
3. **Instruction.md is a grading spec**: the task instructions themselves spell
   out exact scoring tolerances and comparison methods (10% energy, 1% flow,
   exact cell counts...). The verifier should treat the instruction's scoring
   section as its checklist verbatim.

Harness changes (commit 8f22c02): planner must enumerate + sweep all project
documents and name format-spec source documents; verifier now grades in strict
pipeline order (parseability → structure → values), machine-parses every
deliverable, and samples register coverage against 3 random source documents.

**Bonus realization**: grader source ships inside dev task packages
(tests/corrino/*/grading/verification/grader.py). Hidden-test graders differ,
but mechanism alignment transfers — and for dev iteration we can now diff the
internal verifier's checks against the real grader directly.

AGH batch economics final: $7.80 total spend, takeoff 0.070 (flash: 0.122 —
same ballpark), first verifier PASS on heat-rejection, pipeline validated at
scale (25M+ tokens zero marginal cost). Impact story submitted to AGH for
additional credits. Watchdog pattern validated: batch-complete termination +
harvest fired cleanly at 01:50 UTC.


## PLE eval box gotchas (batch 2, 2026-11-28)

- `submission.yaml` with `openai-compatible/<model>` REQUIRES a
  `model_base_url` field in the yaml itself, and it must be an `https://`
  placeholder (e.g. `https://placeholder.invalid/v1`) — the real local URL
  is passed at runtime via `--model-base-url http://172.17.0.1:8000/v1`.
  Missing or http:// in the yaml = instant validation failure, exit in ~1s.
- The dev-task dataset `google/physical-engineerings-last-exam` is GATED:
  eval/run.py needs HF_TOKEN (in env or --env-file) of an account with
  access. Batch 1's token lived only on the terminated box; it also lives
  in ~/Dev/products/tieout/.env locally.
- dpkg conffile prompts: the correct force flags are `--force-confdef` /
  `--force-confold` (hyphenated!). `--forceconfold` silently fails and the
  nvidia-driver-595 install dies on `nvidia-graphics-drivers-kms.conf`.
- harbor must be exactly `uv tool install harbor==0.20.0 --with websockets`.
- gpt-oss-120b weights download unauthenticated at ~5Gb/s+; budget 10-15min.


## PLE status checkpoint — 2026-11-28 (batch 2 complete)

**Scores**: memo 0.159 (was crash), takeoff 0.157 (was 0.070), heat-rejection
0.0 (but format layer now passes — see x-ray). Flash references: memo 0.370.
Cost: ~$4.20 of AGH grant; balance ~$7.04; no instance running.

**Harness state** (github.com/thisyearnofear/ple-harness, all pushed):
strict-parse verification, document-sweep extraction, instruction-scoring
validation, anti-hallucination designation check (verifier greps corpus for
every model/part/code the deliverables use — hallucinated identifiers are
fatal because grader truth is generated from the corpus), optimization
grounded in shipped simulation basis, CHECK_SHARE 0.35 + uniform opt-round
gate (PASS was arriving at ~90% of task time, optimization never fired).

**Offline oracle** (no GPU needed): dev task packages ship the real grader
at `tasks/<task>/tests/corrino/*/grading/verification/run_grade.py` —
`python run_grade.py candidate.zip --metrics-out m.json --artifacts-out a.json`.
Reproduces grader verdicts byte-exact (venv at /tmp/grader-venv, recreate with
`uv venv && uv pip install ezdxf openpyxl`; the harvested task trees were
deleted with the Nov 2026 scratch archive — re-fetch them from HF dataset
`google/physical-engineerings-last-exam` commit `9ca4de831267`, which ships
the same `tasks/<task>/tests/corrino/` and `grading/data/` files). Grader
itself runs only in the sealed verifier container during scored runs — oracle
is offline-only.

**Heat-rejection x-ray** (with hallucinated model patched out):
score = 0.30p² + 0.45G·O + 0.25A·O per plant; hard families gate everything.
H14_net_savings is HARD — design must be within 1% of best-known compliant
design's net savings. The grader recomputes the whole design with its own
physics (ctphys.py) + economics (econ.py), trusting no solver numbers.
Corpus ships EnergyPlus reference implementation + performance data as the
adopted simulation basis — the intended solve path is building a forward
model and genuinely optimizing. Remaining failures are pure engineering
correctness (wrong wetbulb extraction, 1 cell vs required redundancy,
invented LCC inputs — EC-01 never extracted: study period, UPV factors all
wrong). Register hard recall 0.33 vs 0.70 floor.

**Instrument calibration** (important): gpt-oss-120b is TEXT-ONLY.
Drawing-interpretation tasks (device takeoff — counts were 3-30x off, a
modality floor not a reasoning failure) under-predict what multimodal
google-cloud models achieve. Use document-heavy tasks (memo, heat-rejection)
as iteration signal; treat takeoff-class scores as floor, not signal.

**Batch 2 infra lessons** (cost ~15min of meter): submission.yaml with
openai-compatible requires model_base_url as an https placeholder IN THE
YAML (CLI --model-base-url overrides at runtime); task dataset is gated —
HF_TOKEN required (lives in ~/Dev/products/tieout/.env); dpkg force flags are
--force-confdef/--force-confold hyphenated or nvidia-driver-595 install
silently dies; harbor must be exactly 0.20.0 --with websockets.

**Next**: batch 3 on GPU when credits land (impact story submitted,
pending) — tests designation fix + simulation-basis optimization. Then the
google-cloud model selection analysis for the Dec 10-25 dev-set window
(free, not yet done). PLE submission deadline 2027-01-05.

---

## UGREEN AI NAS — additive Close Vault probe (2026-12-09)

Detailed plan: [UGREEN-NAS.md](UGREEN-NAS.md).

**Verdict:** a strong practical fit **if** the entry is framed as evidence
readiness plus correction memory, not generic invoice reconciliation. The
additive product seam is:

```text
authorized NAS finance folders
  → standalone Close Vault evidence packet
  → optional import into tieout / close-keeper
  → existing exception review, governed memory, and write-back path
```

The NAS Skill must not become a second write path into ledgers, workbooks,
H-MEM, SQLite memory, or accounting systems. It inventories and hashes scoped
files, extracts cited facts, groups duplicates, prepares candidate matches and
exceptions, captures correction candidates, and writes only approval-gated
Markdown/tag/archive artifacts. Tieout remains the system of judgment.

Differentiator to protect: **source-linked evidence + governed correction
memory**. Every extracted amount should carry SHA-256/path/citation lineage;
every correction candidate should carry exact tenant/entity/account/currency
scope and later pass through the existing `record_correction → propose_rule →
validate → activate` lifecycle. If the demo collapses into “AI extracted some
invoices”, it is not differentiated enough to choose over the EnigmaGift
Archive Trail entry.

Deadline outcome: as of 2026-12-10 the owner is treating the UGREEN prize cohort
as missed. Devpost still shows an editable December 16 deadline, but official
rules/updates say finalists had already been selected before the Archive Trail
submission existed. Do not spend further submission-specific effort unless
UGREEN confirms a valid second or corrected judging path.

## PLE provider-key setup — 2026-12-10

Baseten and Nebius were checked as funded upstreams for exact sponsored
open-weight local development (`gpt-oss-120b`, plus `glm-5.2` where the
serving variant is faithful). Keys are local-only in the gitignored
`tieout/.env`; no key is in the repo.

- **Baseten:** key created in the `tynf` org and verified end-to-end through
  a local LiteLLM PLE proxy. `gpt-oss-120b` returned the expected smoke-test
  response. Local proxy files: `~/Dev/research/ple/kit/model_proxy/config.baseten.yaml`
  and `start_baseten.sh`; Baseten is now reserved for `gpt-oss` because its
  vision-capable GLM serving is a derived variant.
- **Nebius:** an initial key under the wrong Google login returned
  `402 credit_balance_exhausted`. The correct funded Token Factory login was
  then opened under `ungethe@gmail.com`; the workspace showed a $210.31
  account balance. A fresh `ple-harness-dev-ungethe` key replaced the local
  `NEBIUS_API_KEY` and was verified both directly and end-to-end through a
  local LiteLLM PLE proxy. `gpt-oss-120b` returned the expected smoke-test
  response. Local proxy files: `~/Dev/research/ple/kit/model_proxy/config.nebius.yaml`
  and `start_nebius.sh`. The primary remote proxy is the combined variant
  (`config.combined.yaml`, `start_combined.sh`): Baseten for `gpt-oss`, Nebius
  for GLM.

Neither provider supplies the proprietary Gemini Flash model. They are valid
only for exact sponsored open-weight paths; a true Flash baseline still needs
SandBase/GCP or another upstream that genuinely serves Gemini.

### Provider coverage and model-selection probe — 2026-12-10

**Coverage verdict:** Baseten/Nebius do **not** offer everything needed for a
frontrunner model-selection sweep. Their catalogs cover exactly two sponsored
open-weight names, `gpt-oss-120b` and `glm-5.2`; they do not carry the
proprietary Gemini or Claude models, exact `gemma-4-26b`, or exact
`llama-4-maverick`. They are therefore valid for cheap mechanics, regression
checks, and open-model probes, but not for the decisive Gemini/Claude dev-set
baselines.

| sponsored model | funded local upstream | listed price/input/output per 1M | modality/context note |
|---|---|---:|---|
| `gpt-oss-120b` | Baseten preferred; Nebius fallback | Baseten $0.10/$0.50; Nebius $0.15/$0.60 | text-only, ~128-131K context |
| `glm-5.2` | Nebius preferred for evidence | $1.40/$4.40 | 1M context, tool calling; base model is text-only |

**GLM vision caveat:** Baseten's GLM endpoint did answer a small image probe,
and Baseten documents image input for GLM-5.2. However the upstream GLM-5.2
model card/chat template is text-only, and Baseten publishes a separate
`GLM-5.2-Vision` derived runtime that bolts a vision encoder/projector onto
the frozen text backbone. Treat Baseten GLM vision as a derived serving
variant, **not valid evidence** for `google-cloud/glm-5.2`. For evidentiary
GLM runs use Nebius' text-only `zai-org/GLM-5.2`; even then, provider
quantization/serving differences mean local evidence is approximate, not a
proof of the official endpoint's behavior.

**Operational state:** `nuncio-vultr` now runs the enabled systemd service
`litellm-proxy.service` on port 4000 using `config.combined.yaml`:
`gpt-oss-120b` -> Baseten (cheaper exact open weights) and `glm-5.2` ->
Nebius (cleaner exact text model). `~/restart-proxy.sh` defaults to
`combined`; baseten/nebius/sandbase variants remain available. All four proxy
aliases (`gpt-oss-120b`, `gpt-oss-120b-judge`, `glm-5.2`, `glm-5.2-judge`)
returned the smoke response after the systemd restart. `.ple-env` now carries
both provider keys, chmod 600; no keys are in either repo.

**Harness smoke validation** (small-cost probes only, not dev-set evidence):
the current remote harness diff was copied into throwaway repos and checked
without touching the canonical working tree.

- `google-cloud/gpt-oss-120b`: `kit check` passed submission/files/build/
  model/listen/smoke/MCP. Smoke+MCP used 12,370 input / 1,370 output tokens.
- `google-cloud/glm-5.2`: `kit check` passed the same stages through the
  initial Baseten GLM route. Smoke+MCP used 53,398 input / 2,599 output
  tokens. Because of the GLM vision-runtime caveat above, treat this as a
  harness-mechanics check, not evidentiary GLM model behavior. The combined
  proxy's Nebius GLM aliases were separately smoke-tested.
- artifacts are still absent, as expected; no dev-set task has been run in
  this round.

**Leaderboard/cost evidence scraped from the public PLE leaderboard:**
the important comparison is not list price alone but measured score and cost
per hidden task across reference harnesses.

| model | best public pair | cheapest public pair | implication |
|---|---:|---:|---|
| Gemini 4 Neon | 0.525 at $18.13/task | 0.484 at $8.78 | best score, expensive |
| Claude Opus 5.5 | 0.486 at $14.87 | 0.465 at $12.87 | strongest non-Google option |
| Gemini 4 Carbon | 0.468 at $7.16 | same | excellent score/cost if eligible |
| Gemini 4 Hydrogen | 0.437 at $7.74 | 0.388 at $4.01 | strong cheap-Gemini candidate if eligible |
| Gemini 4 Argon | 0.411 at $8.51 | 0.366 at $7.00 | strong but not cheap |
| Gemini 3.8 Flash | 0.282 at $3.21 | 0.259 at $2.45 | best low-cost serious baseline |
| GLM 5.2 | 0.250 at $12.57 | 0.240 at $10.83 | dominated by Flash on native-harness evidence |
| Gemini 3.1 Pro | 0.148 at $2.09 | same | weak for its cost |
| gpt-oss 120B | 0.046 at $0.14 | 0.042 at $0.11 | excellent mechanics probe; far below prize threshold |
| Gemma 4 26B | 0.045 at $0.61 | 0.007 at $0.20 | weak |
| Llama 4 Maverick | 0.007 at $0.18 | ~0 at ~$0.004 | not viable |

Caveats: these are reference harnesses, not our harness; a better harness can
move scores materially, and a leaner harness can reduce cost. They are still
the right prior. In particular, GLM is not a cheap substitute merely because
we can fund it: native evidence says it is lower-scoring and roughly 4x the
cost of Flash per task. `gpt-oss` is extremely cheap but needs roughly a 3x
harness/model lift just to reach the reported 0.138 prize-eligibility floor.

**Eligibility/rule discrepancies now visible:** the live competition guide
lists eight models (Argon but not Carbon/Neon/Hydrogen), while the current
kit's `models.py` accepts eleven including Carbon/Neon/Hydrogen. Resolve this
against the Kaggle/official rules before final model selection. Kaggle shows
226 teams and this account is not entered (`userHasEntered` false); the tiny
`NOTE.md` cannot even be downloaded until the rules are accepted. Do not
assume the entry is registered.

**Practical consequence:** use Baseten/Nebius for cheap harness mechanics and
limited open-model probes. Do not treat them as enough for the real phase-2
model decision. A credible prize path still needs funded SandBase/GCP (or an
officially equivalent upstream) for at least Gemini Flash/Argon and possibly
Claude Opus. Before any paid dev task, set an explicit dollar cap; a full
29-task run can cost tens to hundreds of dollars depending on model/harness,
and `nuncio` currently has only ~35 GB free, tight for the ~17 GB world
images plus run artifacts.

### Kaggle registration and official-rule correction — 2026-12-10

The Kaggle entry is now registered on the signed-in `papajams` account;
`kaggle competitions list -s physical-engineerings-last-exam` verifies
`userHasEntered=True`. The page displays a solo team with `papajams` as team
leader and warns that no writeup has been created yet. Final submission is
January 5, 2027 at 11:59 PM UTC; Stage 1 writeup judging completes January
19; Stage 2 evaluation/winners are due January 26.

The official Kaggle overview resolves the earlier model-list discrepancy in
favor of the kit: **11 sponsored models are currently eligible**, including
Gemini 4 Carbon/Neon/Hydrogen added post-launch. It also materially softens
the earlier provider-access concern: local experiments and `artifacts/` may
be generated with self-hosted open-weight models or personal LLM API keys,
then `submission.yaml` may be switched to the target `google-cloud/<id>`
before committing. Stage 2 injects the sponsored model key at no cost to the
competitor. Paid judge calls are not required for local dev runs if the local
judge setup is disclosed; organizers re-score artifacts with the official
judge. Therefore Baseten/Nebius do **not** need to serve Gemini/Claude for
valid local iteration, although they still cannot provide direct local
evidence of Gemini/Claude behavior.

Official submission requirements now confirmed:

- one Kaggle Writeup, at most 2,000 words, submitted rather than merely
  drafted;
- coverage of all five Stage 1 rubric criteria, a media-gallery cover image,
  and three figures: architecture diagram, score-vs-cost plot, and failure
  breakdown on the 29 dev tasks;
- GitHub repo URL under Project Links and the 40-character commit SHA at the
  top of the writeup;
- the commit root must include `submission.yaml`, `serve.py`/`harness.py`,
  an Apache-2.0 or MIT license, and unpacked `artifacts/` generated by
  `uv run python eval/run.py`;
- `uv run python -m kit check` and `uv run python -m kit artifacts` must
  pass;
- artifacts must be at most 512 MiB and 10,000 files, with no Git LFS or
  symlinks;
- if the repo is private during competition, the `ple-submission` GitHub App
  must be installed and the repo made public at close.

Stage 1 is a 100-point qualification gate: insight/failure analysis 25,
engineering reasoning 25, cross-model generalizability 15, efficiency/scaling
20, clarity/visuals 15. Cross-model generalizability explicitly expects dev
testing with at least two models, ideally across families. The top 100
advance. Stage 2 evaluates the committed harness live on 56 hidden tasks,
three independent runs per task, with Claude Opus 5.5 as judge for open-ended
deliverables. Prize eligibility requires mean Stage 2 score at least 0.138;
prizes go to the top three systems on the performance-cost Pareto frontier,
ranked by mean score. Since Gemini 4 Neon currently has the best public
reference-harness score, it is necessarily Pareto-relevant unless another
system matches its score at lower cost; the initial target prior should be
Neon unless our own evidence contradicts it.

Rule constraints to remember: maximum team size five; one submission per
team; competition data is competition-use only; winner harness code is
Apache-2.0 or MIT and writeup/docs CC BY 4.0. Direct registration on
`ple-bench.com` is closed; official entries are Kaggle Writeups.

A pre-existing artifact in the remote `ple-harness` repo shows an earlier
one-task `data-hall-mep-routing` experiment at commit `83bea49`, scored 0.0:
the agent spent 11,476,666 prompt / 129,263 completion tokens inspecting
drawing pixels, then stopped without replacing the stub `solution.py`. That
is useful failure evidence for the writeup, but it predates the current
uncommitted breadth-first/deliverable-gate harness changes and is not a
current-harness measurement.

### PLE fire-probe analysis and truthfulness fixes — 2026-12-10

The first capped post-registration probe, `gptoss-fire-probe`, completed on
`fire-test-validation-memo` using `google-cloud/gpt-oss-120b` through Baseten
and `gpt-oss-120b-judge` as the local judge. Result: **0.120192**, status `ok`,
1,643 seconds, 122 trajectory steps, 2,707,916 input tokens, 2,555,424 cached
input tokens, and 73,384 output tokens. The judge awarded **25/208 weighted
rubric points**. This is not dev-set evidence and not directly comparable with
the earlier Gemini/Flash iteration results; it is a cheap-model probe of the
current harness mechanics.

Cost has now been reconciled through Baseten's read-only Management API.
For 2026-12-10, Baseten reported **$0.3148960** for `openai/gpt-oss-120b`;
the day's usage was 2,736,215 input / 82,549 output tokens. That exactly
matches list pricing when **all input tokens, including cached input, are
charged at $0.10/1M** and output is charged at $0.50/1M. Applying the same
provider-confirmed accounting to the probe's exported token totals gives an
exact estimated probe cost of **$0.307484**; the remaining roughly $0.0074 was
the earlier smoke/kit-check traffic. Cached input therefore did not reduce
effective Baseten cost in this measurement. The run remained far below the
approved $25 cap.

Useful failure evidence extracted from the probe:

- the planner turned workspace-relative `output/` into root-level `/output`;
  the deterministic deliverable gate fired twice before the worker corrected
  course under `/app/files/output`;
- the worker initially wrote plain text/Markdown into a `.docx` path, then
  later produced a real ZIP-based Word file;
- the verifier eventually returned an empty verdict, which the probe-time
  harness treated as a PASS even though the artifact remained technically
  wrong;
- the final worker message claimed every criterion was satisfied, while the
  rubric showed major factual and causal misses: adoption of Bianca's
  unsupported 129 min figure, a nonsensical 10 min simulation crossing, a
  percentage rather than minute-based validation framework, wrong checklist
  disposition, and missing shared-through-wall/field-mean reasoning.

Harness response, now committed locally in `~/Dev/research/ple-harness` as
**9a9887a** (`verification: workspace-relative output handling and
deterministic artifact lint`):

- planner/worker/verifier prompts now require workspace-relative output
  resolution, real binary formats, machine parsing, and source-precedence
  disposition when project documents conflict;
- deliverable extraction normalizes relative paths against `workdir` and the
  missing-file gate accepts the workspace alias for mistaken `/output` paths;
- a deterministic pre-verifier lint detects empty or plain-text/non-zip
  `.docx`/`.xlsx`/`.pptx`/OpenDocument files, bad PDF/image/OLE/ZIP magic,
  and missing required Office package members;
- lint findings are sent back to the worker as format gaps before the model
  verifier runs. The empty-verifier acceptance bug had already been fixed in
  origin commit `00daaaf`, but the probe used the older dirty remote harness
  and therefore still exhibited it.

Verification performed locally without a paid probe: `py_compile`,
`git diff --check`, extraction of the embedded lint script against fixture
files, and a stubbed import/integration test of `deliverable_paths`,
`path_candidates`, `missing_files`, and `artifact_format_gaps`. The lint
correctly flagged a Markdown-bearing `.docx` and text-bearing `.pdf`, without
flagging valid minimal `.docx`/PDF controls. The commit is local-only for now;
it has **not** been pushed. A clean read-only snapshot was deployed for the
next probe at `nuncio-vultr:/home/linuxuser/ple-harness-truthfulness-9a9887a`
with matching local/remote `serve.py` SHA-256
`d51c0cd8a711cbf38fd68adc1df2d13dde2522b9bf65036f368dbd9e5095d467`.

Added `research/ple_probe_report.py` as the first experiment-ledger extractor.
It reads a run directory containing `results.json`, `grade.json`,
`capture.json`, `trajectory.json`, and `plan-verify.txt`, then emits JSON with
score, tokens/cache share, conservative cost estimates, rubric point totals,
artifact sizes, trajectory length, missing-deliverable rounds, empty-verifier
events, artifact-format events, and rate-limit events. Example:

```bash
python3 research/ple_probe_report.py /path/to/run \
  --input-price-per-million 0.10 --output-price-per-million 0.50 \
  --out research/data/ple-ledger.json
```

Operational caution: the canonical remote harness checkout
`nuncio-vultr:~/ple-harness` is still at probe-time commit `890c76f` with
uncommitted `serve.py`/`submission.yaml` changes. Do not pull or check out over
that dirty state blindly. Preserve it or deploy the new clean commit into a
separate remote snapshot/build directory. No additional paid probe or full
dev-set run has been started.

### PLE mixed-canary evidence and budgeted-harness patch — 2026-12-10

The approved mixed canary (`gptoss-truthfulness-canary3`) used the clean
truthfulness snapshot and the same cheap open-weight path
(`google-cloud/gpt-oss-120b` through Baseten, with
`gpt-oss-120b-judge`). It remained far below the approved **$3** cap. The
canary was deliberately stopped shortly after the second task started because
the measured burn rate made completion of `wind-diaphragm-shear` impossible
within the remaining budget; stopping early preserved the completed fire-task
measurement instead of spending the whole cap on an ungraded cancellation.

`fire-test-validation-memo` completed with score **0.139423** (**29/208**
weighted rubric points, 10/48 criteria) in **3,021 seconds**. Token usage was
**4,850,796 input / 175,843 output**, with **4,654,560 cached input**. At
Baseten's confirmed list-price accounting this is **$0.573001** when cached
input is charged as ordinary input. The minute-level budget watcher observed
**$0.616613** including the partially started wind task; exported wind tokens
imply a total of roughly **$0.63** before cancellation. The fire score was
only slightly better than the first probe (+0.01923, +4 weighted points),
while using about 1.8x the time and cost. This is the central canary finding:
truthful verification removed the false pass, but the harness then converged
slowly and expensively rather than becoming decisively better.

Positive validation results:

- **zero empty verifier verdicts** — the empty-verifier false-pass bug did not
  recur;
- only **one missing-deliverable round**, and it was legitimate: the worker
  had not yet created the declared files;
- the final `.docx` was a real ZIP-based Office package and the judge
  recognized it as readable;
- the memo now correctly retained the certified **118 min** value over
  Bianca's unsupported 129 min revision, a real improvement over the first
  probe.

Negative validation results:

- the verifier never passed the work; it produced eight increasingly narrow
  gap rounds until the round/time budget ended;
- deterministic artifact lint did **not** fire even though the verifier found
  a malformed `.docx` in intermediate rounds — the lint checked ZIP structure
  but not XML well-formedness;
- the worker left unpacked Office scratch trees (`tmpdoc*`, `memo_*`) in
  `output/`; 42 files/90 KB were captured, diluting the judged submission;
- one verifier gap was itself wrong: it treated the necessary XML entity
  `&amp;` as a missing literal ampersand instead of decoding XML before text
  comparison;
- the final artifact still missed most high-value causal/numerical rubric
  criteria, including the 13-minute lag, minute-based uncertainty/acceptance
  values, missing-run-record provenance, and the shared-through-wall physics
  explanation.

Harness response committed locally in `~/Dev/research/ple-harness` as **bbaf829**
(`harden artifact lint and add probe time budgeting`):

- ZIP Office lint now parses every `.xml` and `.rels` member and rejects
  malformed XML rather than merely checking package membership;
- when declared files live under an `output/` directory, lint scans that
  directory as well as exact files, and flags unpacked Office scratch trees;
- the worker prompt requires scratch under `/tmp` and cleanup of temporary
  package trees/intermediate duplicates before replying;
- the verifier prompt requires decoded XML text comparison so `&amp;` is not
  misread as a missing `&`;
- `PLE_HARNESS_BUDGET_SEC` optionally shortens the harness's internal time
  budget for local probes. It is unset by default, so the final competition
  harness can still use the full six-hour task limit. A probe-only snapshot
  sets `PLE_HARNESS_BUDGET_SEC=1800` and `RESULT_CHARS=8000`; those probe
  values are deliberately **not** committed as final harness defaults.

Raw copied run artifacts live only in gitignored `research/ple-runs/` because
they contain competition task data. They must not be committed or published.

### PLE budgeted canary completion & higher-level campaign plan — 2026-12-10

The budgeted validation canary (`gptoss-budgeted-canary`, clean snapshot
`bbaf829`, `PLE_HARNESS_BUDGET_SEC=1800`, `RESULT_CHARS=8000`,
`google-cloud/gpt-oss-120b` via Baseten + `gpt-oss-120b-judge`) finished both
tasks cleanly for **$0.574** (bringing cumulative spend against the approved
$3 canary budget to ~$1.19–$1.20):

| task | grading | score | seconds | tokens (in / cached / out) | key autopsy finding |
|---|---|---:|---:|---:|---|
| `fire-test-validation-memo` | `rubric` | **0.019231** (4/208) | 1,584 | 2.58M / 2.51M / 66.6k | Deterministic lint caught missing/malformed `word/document.xml` and output was clean (no scratch clutter), but final `.docx` was thin (2.7 KB) and missed all 10-point causal/quantitative reasoning criteria. |
| `wind-diaphragm-shear` | `checks` | **0.000000** | 1,503 | 2.39M / 2.23M / 125.3k | `parse_ok: true`, yet `register.rows_filed: 0`, `recall_hard: 0.0`, `installed_cost: Infinity`, `max_deflection_in: 146,038 in`, and all `G1-G15`/`F1-F13`/`D1-D8` failed; internal verifier still emitted a false `PASS — objective: 0.00003` on surface checks before later rounds. |

**Strategic diagnosis:** Basic file-format truthfulness now works, and further
prompt tweaks on text-only `gpt-oss-120b` (public leaderboard ~0.046) will not
produce a winning entry. Four structural bottlenecks govern the campaign:

1. **Zero vision support in `serve.py`:** `read_file` decodes UTF-8 text only
   and MCP image blocks are dropped; even on Gemini 4 Neon/Carbon or Claude
   Opus 5.5, the current harness is blind to drawings, PDFs, and DXF plots.
2. **Unstructured, lossy extraction:** facts live only in chat history, get
   clipped during long trajectories, and never populate a persistent evidence
   record before deliverable generation.
3. **Surface-level verification and quadratic token burn:** verifier passes
   placeholder physics while fix loops re-send 2.4–4.8M input tokens/task,
   directly hurting the Stage 2 performance–cost Pareto frontier.
4. **Unprobed MCP-app task class:** auditing `ple/eval/dev_set.yaml` shows 29
   dev tasks across 4 domains (Civil 9, Electrical 9, Mechanical 7, Structural
   4) and 5 deliverable contracts:
   - `rubric` + MCP apps (`/app/tools/.apps_data/`, `final_message: true`): **12 tasks (41%)** — previously untested;
   - `checks` → `submission.zip`: **9 tasks**;
   - `checks-judge` → `submission.zip`: **3 tasks**;
   - `checks` → `solution.py` (2) or `model.ifc` (1): **3 tasks**;
   - `rubric` workspace-only: **2 tasks**.

#### Campaign plan (2026-12-10 → 2027-01-05)

- **Stage 2 target prior:** `google-cloud/gemini-4-neon` or
  `google-cloud/gemini-4-carbon` (decided by Tier 2 empirical score/cost
  evidence), with Baseten `gpt-oss-120b` and funded Nebius `glm-5.2` used for
  cheap plumbing and cross-model generalizability evidence.
- **Fixed 6-task stratified canary slice (T1/T2):**
  1. `fire-test-validation-memo` (Mech · `rubric` workspace-only)
  2. `backfeed-energization-reply` (Elec · `rubric` + MCP apps)
  3. `engineers-estimate-check` (Civil · `rubric` + MCP apps + drainage plans)
  4. `wind-diaphragm-shear` (Struct · `checks` + optimization `submission.zip`)
  5. `data-hall-device-takeoff` (Elec · `checks` + drawing takeoff `submission.zip`)
  6. `mv-conveyance-study` or `data-center-site-model` (Elec/Civil · `checks`)
- **Generalization holdout (untouched until final 29-task run):**
  `seismic-diaphragm-shear`, `roof-deck-design`, `shoring-design-verification`,
  `permission-to-operate-memo`, `lv-cable-sizing`.

**Workstreams & gates:**

1. **Workstream 1 — Benchmark & ledger intelligence ($0, Dec 10–12):**
   extend `research/ple_probe_report.py` to parse both `grade.json` (rubric)
   and `metrics.json`/`paper_score.json` (checks/optimization), ingest all
   completed runs into `research/data/ple-ledger.json`, and save the 29-task
   dev catalog (`research/data/ple-dev-catalog.json`).
2. **Workstream 2 — Harness Architecture v2 ($0 build, Dec 11–15):**
   - `view_image` multimodal tool + MCP image passthrough (auto-gated by
     `SUPPORTS_VISION`, attached as user image message, old images pruned so
     at most 2 remain in context);
   - `edit_file` + line-bounded `read_file` + configurable `bash` timeout;
   - read-only MCP write-guard for Planner and Verifier (prevents accidental
     mutation of `/app/tools/.apps_data/`);
   - mandatory `/tmp/ple_work/evidence.json` + `/tmp/ple_work/calc_report.json`
     extraction/calculation phase (kept in `/tmp/ple_work`, never polluting
     captured `output/` or workspace deliverables);
   - proactive context compaction (`COMPACT_AT_TOKENS`, default 100k) to cut
     token burn for Stage 2 Pareto efficiency;
   - upgraded deterministic Tier-1 lint (recursively validates `.xlsx`/`.docx`/
     `.pdf`/`.dxf` inside `submission.zip`, AST-checks `.py` deliverables) +
     adversarial Tier-2 verifier (recomputes physics/costs, audits causal depth
     and source-precedence disposition) + anti-stall loop exit;
   - general task-family modes (`rubric_memo`, `rubric_mcp`, `checks_design_opt`,
     `drawing_takeoff`, `code_bim`).
3. **Workstream 3 — Tiered validation ladder (budget-gated):**
   - **T0 plumbing (~$1–2 Baseten `gpt-oss-120b`):** `fire` + `wind` +
     `backfeed-energization-reply`. **Gate 1 (Dec 15):** real extracted
     constraints on `wind` (`rows_filed > 0`), clean MCP execution on
     `backfeed`, and ≥40% token reduction vs the 4.8M-token canary.
   - **T1 open cross-model (~$15–35 funded Nebius `glm-5.2`):** 6-task canary
     vs `gpt-oss-120b` to confirm scaling and populate cross-model ledger.
   - **T2 frontier multimodal gate (target Dec 16, Vertex AI):** 6-task canary
     on `gemini-4-carbon` (~$40) + `gemini-4-neon` (~$60) to validate
     `view_image`, measure real Pareto score/cost, and pick Stage 2 `model_api`.
   - **T3 full 29-task dev benchmark + variance replicates (Dec 23–29):**
     generate clean committed `artifacts/` on our exact submitted `model_api`
     (satisfies strict `docs/rules.md` matching) + 3× replicates on 3–4 tasks.
     Recommended frontier Vertex AI budget: **$250–$300** (lean minimum
     $125–$150; no-compromise full Carbon/Neon 29-task ceiling $400–$450).
4. **Workstream 4 — Automated ledger & writeup figures (ongoing):**
   generate architecture diagram, score-vs-cost Pareto plot, and 29-task
   failure breakdown directly from `research/data/ple-ledger.json`.
5. **Workstream 5 — Stage 1 writeup & compliance freeze (Dec 15 → Jan 3):**
   draft the 2,000-word Kaggle Writeup against all 5 rubric sections, run
   `uv run python -m kit check` and `uv run python -m kit artifacts` weekly,
   and enforce a **48-hour freeze on 2027-01-03** ahead of the Jan 5 23:59 UTC
   deadline.

### Harness Architecture v2 & T0 plumbing check — 2026-12-10

Implemented Harness Architecture v2 in `ple-harness` commit **`c961089`**
(`serve.py` SHA-256
`423f2a1a01c2ca38922522c9ad6af93dff64e532feec957c43521b4859684cd`), upgraded
`research/ple_probe_report.py` for deterministic `checks`/`paper_score`
grading, generated the 29-task catalog (`research/data/ple-dev-catalog.json`)
and strict-JSON experiment ledger (`research/data/ple-ledger.json`), and
verified locally with **38/38 passing unit tests**
(`research/test_ple_harness_v2.py`) plus `ruff check`, `py_compile`, and
`git diff --check`.

Deployed clean snapshot `nuncio-vultr:/home/linuxuser/ple-harness-v2-c961089`
(`kit check`: **PASS** across build, model proxy, WebSocket listen, smoke task,
and 12-request MCP handshake) and launched T0 (`gptoss-v2-t0`) on
`google-cloud/gpt-oss-120b` + `gpt-oss-120b-judge` under a strict incremental
**$1.50** Baseten watcher cap (`PLE_HARNESS_BUDGET_SEC=1800`,
`RESULT_CHARS=8000`, `COMPACT_AT_TOKENS=80000`):

- **`fire-test-validation-memo` (completed in T0):** **0.197115**
  (**41/208** weighted points, 29,582 candidate chars, 2,576,253 input /
  2,077,248 cached / 98,520 output tokens, ~$0.307) — **10x** the matched
  30-min v1 budgeted canary (`0.0192`, 4/208) and **+41%** above the 50-min
  v1 run (`0.1394`, 29/208) while using **47% fewer input tokens** than the
  50-min run. Archetype tagging (`['rubric_memo']`), compaction, and deeper
  numeric verifier checks all fired cleanly. (Single draw; replicate discipline
  still applies.)
- **`wind-diaphragm-shear` (completed in T0):** `0.0000` (1,280s, 2.12M in /
  88.6k out, total T0 Baseten spend **$0.542**). Adversarial verifier
  eliminated v1's false PASS and caught the exact fatal gaps (missing `tiedown`
  column + voided register), but the worker skipped `/tmp/ple_work/evidence.json`
  (`rows_filed=2`, `recall_hard=0.030`, `precision=0.50`).
- **Operational blocker root-caused on `backfeed-energization-reply`:** Harbor
  image build failed (`nextcloud_browser/scripts/install.sh` exit code 8)
  solely because `www.collaboraonline.com` returned **HTTP 500** on its GPG
  keyring download. Auditing the other cached MCP tasks confirmed neither
  `engineers-estimate-check` nor `footing-settlement-verification` depends on
  Collabora.

### Harness v2.1–v2.3, dedicated `ple-runner`, and T1 `glm-5.2` validation — 2026-12-11

**Harness releases pushed to `thisyearnofear/ple-harness` (`master`):**
- **`87035df` (v2.1):** deterministic `$0` workspace pre-indexer
  (`WORKSPACE_INDEX_SCRIPT` → `/tmp/ple_work/workspace_index.json` +
  `/tmp/ple_work/extracted/*.txt` injected before Turn 1), verifier
  `evidence.json` presence check, bulleted/plural `archetypes` parsing.
- **`618a7ed`:** added required Apache-2.0 `LICENSE` at commit root.
- **`72a8e40` (v2.2):** strips `.zip:member`/`.zip!member` suffixes and
  deduplicates in `deliverable_paths()`; adds general deterministic
  register-sparsity lint (`<6` data rows in `*register*.{xlsx,csv}` across
  `>=10` indexed project documents).
- **`82161c1` (v2.3):** blocks optimization rounds on pure rubric tasks via
  `allows_optimization(plan)`, adds cache-preserving compaction cooldown
  (`COMPACT_COOLDOWN_TURNS=12`, 50% batch drop in `shorten()`), and adds
  heading-tolerant strict `is_verifier_pass()`. Verified locally with
  **71/71 unit tests** in `research/test_ple_harness_v2.py` (including
  `ple_figures.py` and `ple_budget_watch.py`).

**Infrastructure migration off `nuncio-vultr`:**
- During T0.5 (`gptoss-v2.1-t05b` on `nuncio-vultr`), `wind-diaphragm-shear`
  finished in **672s** at **$0.140** (**1.14M input tokens** — a **52% token
  drop** vs v1's 2.39M, confirming the `$0` pre-indexer's efficiency gain,
  while confirming `gpt-oss-120b`'s 26-doc reasoning ceiling at `0.0000`).
- Building `engineers-estimate-check`'s multi-stage MCP image grew Docker build
  cache past 42 GB on the shared 150 GB production box (`nuncio-vultr`). We
  halted T0.5b cleanly (`$0.140` total), reclaimed build cache on `nuncio-vultr`
  (**58 GB free**, zero services affected), and provisioned a dedicated Vultr
  CPU runner using expiring Vultr credits ($122.22 expiring ~Dec 15):
  - **`ple-runner`** (`149.28.50.36`, Vultr `vhp-8c-16gb`, New York): **8
    High-Performance vCPUs · 15 GiB RAM (+8 GiB swap) · 328 GB NVMe** (241 GB
    free after image builds), Ubuntu 24.04 LTS, Docker CE 29.10.2, Harbor
    0.20.0, `litellm-proxy.service` (Baseten + Nebius, UFW-scoped to Docker
    bridge `172.16.0.0/12 -> 4000`), and provider-agnostic
    `ple_budget_watch.py` (`research/ple_budget_watch.py`).

**T1 (`glm-v2.2-t1`, `google-cloud/glm-5.2` via Nebius + `gpt-oss-120b-judge`):**
- `ple_budget_watch.py` enforced the **$35.00** conservative uncached cap
  cleanly (`$35.15` → SIGINT/SIGTERM).
- **`fire-test-validation-memo` (completed):** **`0.370192`** (**77/208**
  weighted points, **30/48** criteria, 49 min, 14.67M in / 87% cached / 395k
  out, `$22.27` conservative est.) — nearly **2x** `gpt-oss` v2 (`0.1971`) and
  matching Flash's reference score (`0.370`), unlocking multiple 10-point
  causal criteria. Trajectory autopsy exposed two ~60% token-burn bugs (false
  rubric optimization rounds + per-turn compaction thrashing), both fixed in
  **v2.3 (`82161c1`)**.
- **`wind-diaphragm-shear` (terminated by cap mid-trial before verifier ran;
  offline `$0` deterministic grade of captured 45.9 KB `submission.zip`):**
  - **`paper_score`:** **`0.1556`** (already above the `0.138` Stage-2 prize
    floor on Draft 1 before a single verifier/repair round; kept as `not run`
    in `results.json`/`ple-ledger.json` for strict truthfulness).
  - **`register`:** **31 judged + 23 neutral rows, 0 wrong rows, `precision =
    1.000`, `recall_hard = 0.606`** (crushing Gate 1's `>0.4` target).
  - **Physics & cost:** `installed_cost = $211,015.50` vs `$171,415.15` bound
    (**`O_raw = 0.8123`**), `max_deflection_in = 0.479 in`, `mean_p = 0.3889`
    (`O_raw` unpaid only because `feasible_all = False` with 11 remaining
    checks unverified before termination).

**Active run — T1b (`glm-v2.3-t1b` on `ple-runner`, Harness v2.3 `82161c1`):**
- Clean snapshot `/root/ple-harness-v2.3-82161c1-glm-t1b` passed **`kit check`**
  across all stages (`glm-5.2` via Nebius in 0.9s, smoke, 32-request MCP).
- Running **`wind-diaphragm-shear` + `engineers-estimate-check`** (both images
  reused, zero rebuild, 241 GB free) under a hard **$30.00** conservative cap
  (`PLE_HARNESS_BUDGET_SEC=3600`, `COMPACT_AT_TOKENS=100000`,
  `COMPACT_COOLDOWN_TURNS=12`, `JUDGE_MODEL=gpt-oss-120b`; eval `PID 191047`,
  watcher `PID 192944`, completion watcher `PID 192945`). Next gate: Dec 16
  Vertex AI frontier access for **T2** (`gemini-4-carbon` vs `gemini-4-neon` +
  `view_image`).

### T1b outcome and Gate 1 status — 2026-12-12

**T1b (`glm-v2.3-t1b`) hit its $30 conservative cap inside
`wind-diaphragm-shear`** (2,779 s, 21.5M input / 20.4M cached / 413k output)
and never started `engineers-estimate-check`. The cap was deliberately
conservative: Nebius bills GLM-5.2 cached input at **$0.14/M** versus **$1.40/M**
uncached, so the run's list-price estimate was **$6.23**, not the watcher's
$31.95 uncached upper bound. The important v2.3 efficiency signal is positive:
compaction events fell from 65 on T1/fire to 21 on T1b/wind, cache share rose
from 87.1% to 94.9%, and uncached input fell to 1.10M tokens. The remaining
cost problem is not cache thrash alone; it is long verifier/repair trajectories
and the lack of live exact token accounting in the watcher (which still uses
conservative egress bytes while a trial is in flight).

The kit refuses to regrade a cancelled evaluator, so the captured 38 KB
`submission.zip` was replayed through the task's own deterministic verifier
image with no network and no model spend. This is diagnostic rather than an
official completed eval result: **paper score `0.136508`**, just below the
**0.138** prize floor; `combined_score 0.0467`; `parse_ok true`; `rows_filed
31`; `recall_hard 0.485`; `precision 0.806`; `wrong_rows 6`; `installed_cost
$296,862` against the `$171,415` bound (`O_raw 0.5774`); `mean_p 0.3413`;
`feasible_all_scenarios false`. Gate 1's wind mechanics are met (`rows_filed >
0`, recall > 0.4), but cost/register quality regressed against T1's captured
draft ($211k cost, recall 0.606, precision 1.000, diagnostic paper score
0.1556). Most importantly, the v2.3 verifier's final PASS was still a false
PASS: it claimed zero gaps and register precision 1.000 while the deterministic
grader found six wrong rows and hard-constraint failures in every scenario.
This is now the highest-priority harness failure mode, ahead of raw token
reduction.

**Gate 1 state:** wind mechanics met; the ≥40% token reduction was already met
on gpt-oss T0 (2.58M vs the 4.85M canary, −47%). `backfeed-energization-reply`
was retried on `ple-runner` 2026-12-12 with `gpt-oss-120b` under a $1.00 cap
after `www.collaboraonline.com` returned 200 again, but the launcher failed
before trial start because the shell could not find Harbor (`Harbor is not
installed`) after task download; spend stayed **$0.000000** and no run directory
or artifact was created. The failure is operational, not a task result.

### Measurement/access gate and no-frontier-spend decision — 2026-12-13

**Measurement infrastructure added (zero model spend):**
`research/ple_scorecard.py` now computes hidden-weighted dev proxies with
coverage guardrails; `research/data/ple-canary-hiddenmix8.json` defines the
8-task canary (3 mechanical, 3 electrical, 1 civil, 1 structural);
`research/ple_canary.py` dry-runs/executes validated canary subsets and merges
results into the ledger; `research/ple_prepare_substrates.py` materializes
substrate variants. Stage-A copies are staged at
`ple-runner:/root/ple-substrate-stageA` as `planverify-neon`, `agy-neon`, and
`hermes-neon`, but **no paid frontier run has been started**. Remote dry-run
plumbing is staged at `ple-runner:/root/ple-research/research`. PLE-related
unit tests: 82 passing before the later scorecard cost fix, and the focused
scorecard tests still pass after it.

**Important cost-accounting correction:** earlier scorecards summed cost only
over measured tasks, hiding cancelled/unmeasured spend. The scorecard now
counts every cataloged attempt. Consequence: `glm-v2.3-t1b` correctly appears
as **0 measured tasks, $31.95 conservative uncached cost** (about **$6.23**
at the provider cache-rate estimate), and the GLM configuration group's cost
per measured task becomes **$54.23**, not $22.27. This is the truthful
failure/cost signal: T1's 0.370 memo was real, but the GLM lane is not
affordable as an iteration substrate.

**Backfeed Gate-1 retry outcome:** the 2026-12-12 `gpt-oss` retry never
started a model task. Its run log ends with `Harbor is not installed: uv tool
install harbor==0.20.0 --with websockets`; the budget watcher exited at $0.
This was an orchestration/PATH failure, not a task result. Backfeed remains
unresolved; do not count the retry as evidence either way.

**Frontier provider audit (metadata only unless noted):**
- Baseten and Nebius catalogs expose open weights (`gpt-oss`, GLM, DeepSeek,
  Kimi, Qwen, etc.) but **no Gemini 4 Neon/Carbon/Hydrogen and no Claude
  Opus 5.5**. They cannot run the prize-lane substrate tournament, and `agy`
  cannot use them because `agy` is Gemini-only.
- SandBase metadata exposes the exact frontier models, but the org balance is
  **−$0.022847** locally and remotely. Live model-card prices per 1M
  input/output: Neon $3/$15, Carbon $4/$20, Hydrogen $1.5/$7.5, Opus 5.5
  $4/$20, Flash $1.5/$7.5; cache reads are charged, not free.
- OpenRouter metadata exposes the same exact frontier models at the same
  frontier prices (Flash cheaper: $0.75/$3.75), and the key has a $10 cap.
  However the account has never purchased credits. With explicit user approval
  for a ≤$1 preflight, minimal Neon/Opus chat/tool calls all failed with
  **HTTP 402 insufficient credits before generation**; no model spend occurred.
- `ple-runner` has no `gcloud`, no Vertex ADC, and no `VERTEXAI_PROJECT`.

**Decision:** the user selected **no frontier spend**. Full or reduced local
Neon substrate tournaments are frozen. Until access changes, use public
leaderboard substrate priors rather than paying to rediscover them: Hermes+Neon
is the high-score reference (about 0.525 at $18.13/task) and agy+Neon is the
efficient strong reference (about 0.507 at $10.13/task). Local work should be
offline analysis, writeup/measurement hardening, and explicitly approved
cheap open-model regression only. No frontier score claims from local runs.

### T1b verifier false-PASS autopsy — 2026-12-13

Offline deterministic replay of the cancelled `glm-v2.3-t1b` wind artifact is
now documented in `research/out/ple-t1b-autopsy.md`. This is diagnostic, not an
official measurement. The important new finding is the false-PASS mechanism:
the verifier checked positive facts (parseability, row counts, citation
existence, selected values, cost below cap) but never enumerated the full
scenario × constraint-family matrix. It treated citation existence as register
correctness and accepted worker-computed agreement quantities. Deterministic
replay found recall-hard `0.4848`, precision `0.8065`, hard failures in every
scenario, and pervasive unregistered constraint families. The highest-value
zero-cost harness work is therefore a general constraint-ledger /
verification-matrix control plane with explicit `unknown` states — not more
open-model probing.

### Harness v2.5 criterion-ledger contract — 2026-12-13

`ple-harness` commit **`96950b0`** implements the first control-plane fix from
the T1b autopsy, with **zero model spend**. Planner criteria are now extracted
as atomic lines and assigned stable `C###` IDs. The worker is instructed to tag
`/tmp/ple_work/evidence.json` and `calc_report.json` entries with
`criterion_id`, scenario/coverage scope, source citation, artifact evidence,
and `pass`/`fail`/`unknown`. The deterministic Tier-1 lint now audits that
coverage directly: missing IDs, fail/unknown states, unnumbered entries, and
out-of-range IDs become artifact gaps before verifier spend. A strict verifier
`PASS` is also machine-rejected unless the verdict contains exactly one
`C### | pass` disposition for every planner criterion; the first malformed
PASS triggers one verifier retry rather than an immediate worker rebuild.

Offline positive controls in `research/test_ple_harness_v2.py` cover the T1b
failure shape: a confident no-gap PASS without C-numbered dispositions is
rejected, valid complete dispositions pass, missing/duplicate/unknown/extra
rows fail, and deterministic evidence-ledger coverage is enforced. PLE-focused
suite: **103 tests passing**. Architecture figure updated to v2.5.

The watcher was hardened further after the kit validation briefly overlapped
with the backfeed image build: fallback Docker-egress accounting is now scoped
to the eval-generated `plebench.run=<id>` label once `attempt*/job.yaml`
exists, so an unrelated kit/eval stack cannot contaminate the pre-first-usage
fallback estimate. At the time, exported Harness v2.4+ usage frames were
expected to become the primary live path; the later backfeed autopsy below
shows why they could not appear soon enough and why v2.6 in-container usage
files were needed. The active backfeed watcher was restarted with this version;
no eval process was interrupted.

A full `kit check` of the `96950b0` `gpt-oss` snapshot passed submission parse,
build, model proxy, WebSocket listen, smoke, and MCP stages on 2026-12-13.
The trivial smoke/MCP tasks did **not** stall on the new evidence-ledger
contract: smoke completed in 7 s (7 requests, 9,516 input / 1,506 output /
1,472 cache-read tokens) and MCP in 49 s (12 requests, 16,560 input / 2,237
output / 6,400 cache-read tokens). This is protocol validation only, not task
quality evidence. The remaining kit warning is expected for a copied snapshot:
it is not the root of a git repository, so a final git-backed checkout at the
chosen submission SHA is still required. Any future substrate copy must be
regenerated because the staged Stage-A copies predate `96950b0`.

### Backfeed watcher false-cap autopsy and Harness v2.6 — 2026-12-13

The v2.4 `gpt-oss` backfeed retry did start successfully once the 5.54 GB task
image finished building. Environment setup completed at 08:57 UTC and the agent
ran from 09:01 to 09:37 UTC. It produced a plausible draft package — including
`/filesystem/Halbray_Backfeed_Reply.docx` (38 KB), `evidence.json`,
`calc_report.json`, a supplemental workbook, and an OpenProject work package —
but the budget watcher terminated the evaluator before verifier/official
grading. This remains **unmeasured**, not a task result.

The cancellation exposed a deeper accounting bug. Postmortem `plan-verify.txt`
contains 124 exact usage frames totalling **3,523,862 input**, **3,388,896
cache-read**, and **45,844 output** tokens across 119 serve requests. At
Baseten `gpt-oss` conservative list rates (`$0.10/M` input, `$0.50/M` output,
no published cache discount), actual cost was about **$0.3753**. The watcher
instead terminated at **$1.0126** because it was still using conservative
egress-byte estimation — a **2.70× overestimate**. The planned v2.4 exact path
did not activate live because Harbor only exports `agent/plan-verify.txt` when
the trial ends; the file is not visible in the run tree during the trial.

**Harness v2.6 (`658a7bd`)** fixes that control-plane gap. The harness now also
writes each exact usage frame as JSONL at `/tmp/ple_harness_usage.jsonl` inside
the live serve container. `research/ple_budget_watch.py` reads those files via
`docker exec`, scoped to the eval-generated `plebench.run=<id>` label, and adds
active-trial usage to completed-trial `result.json` usage. Exported
`plan-verify.txt` frames remain only a postmortem/older-harness fallback.
PLE-focused tests: **104 passing**. A v2.6 `gpt-oss` wind regression has been
launched under a **$1.00** hard cap to validate this path before further paid
experiments.

### Live exact-cost validation and v2.7 anti-placeholder hardening — 2026-12-13

The v2.6 wind regression validated the new accounting path while the trial was
still active: the watcher switched to `cost_source=exact_usage_log`, counted
nonzero usage events through `docker exec` on the running serve container, and
reported active in-flight cost separately from completed-trial cost. This is
the operability fix missing during the backfeed false-cap cancellation.

The same live regression exposed a new evidence-contract gaming mode before
verification. Within the first 15 minutes, `gpt-oss` produced real-format but
very shallow wind artifacts while `/tmp/ple_work/evidence.json` marked every
criterion pass with repeated text such as “All required artifacts satisfied”
and `/tmp/ple_work/calc_report.json` contained explicit `Placeholder calc for
C00x` entries with zero values and no units/formulas. This proves that
C-numbered coverage alone is insufficient.

That v2.6 wind regression later completed normally and is now an official
measurement, not merely a live negative control: score **0.0** after a 46.3
minute agent run, with exact usage accounting of **3,277,441 input**,
**3,104,384 cache-read**, and **90,827 output** tokens — conservative Baseten
cost **$0.373158**, cache share **94.7%**, zero compaction events, and six
rate-limit events. The verifier did **not** false-PASS: its one captured
verdict rejected the package for a concrete missing `tiedown` column. The
worker final nevertheless overclaimed readiness, and deterministic checks were
catastrophic (`rows_filed=0`, hard recall 0, infinite installed cost, all
seven scenarios infeasible). This simultaneously validates exact-cost
operability, confirms the gpt-oss engineering-capability ceiling on wind, and
shows why v2.7 anti-placeholder validation was necessary: the v2.6 ledger
still contained generic “all required artifacts satisfied” coverage rows.

Harness v2.7 (`dd5da11`, including `08e6f22`/`3996130`) therefore adds
deterministic anti-placeholder validation: pass coverage rows must carry
concrete citation/artifact/quantitative evidence; repeated generic claims are
gaps; clusters of zero, unitless, formula-less pass calculations are gaps; and
repair feedback now explicitly tells the worker to correct the ledgers rather
than only rebuild binary files. PLE-focused tests: **106 passing**. A
git-backed v2.7 checkout was prepared on the runner at
`/root/ple-harness-git-dd5da11` using a local git bundle (no push required),
removing the prior copied-snapshot kit warning for future validation.

Harness v2.8 (`7cf7eb4`) adds durable structured role tracing after an offline
verifier-corpus scan showed that legacy `plan-verify.txt` files usually contain
only hand-truncated 1,000-character role snippets. The harness now emits
bounded `ple_trace ` JSON log events for the full planner output, deterministic
artifact/evidence gaps, verifier verdicts, and initial/final worker summaries
(16,000 characters per event, with explicit `truncated` metadata). A
git-backed v2.8 checkout is prepared at `/root/ple-harness-git-7cf7eb4`.

### Offline verifier corpus and verdict-format instability — 2026-12-13

`tieout` commit `7c2b54a` adds `research/ple_verifier_corpus.py`, positive
controls, and generated corpus outputs. The scanner is offline only: it aligns
planner text, verifier verdict events, worker final claims, evidence-ledger
observability, and deterministic/rubric outcomes across already-paid Harbor
runs. It also understands v2.8 `ple_trace` events (including their real
`harness: ple_trace ` log prefix) and preserves full captured role text for
future replay/regression analysis.

The current corpus scan covers **11 trials / 43 verifier events**, including
the already-paid but unmeasured v2.4 backfeed cancellation and the completed
v2.6 wind regression harvested from the runner without starting or altering
any evaluation. Classifications:

- `consistent_reject_or_repair_loop`: 6
- `false_pass_deterministic`: 1 (`gptoss-v2.1-t05b` wind: final protocol PASS
  despite deterministic score 0 / infeasible register outcome)
- `false_pass_worker_claim`: 1 (`glm-v2.3-t1b` wind: worker final claimed
  clean completion while diagnostic deterministic checks failed and no
  protocol rejection was visible)
- `inconclusive_empty_verifier`: 1
- `inconclusive_text`: 1
- `unmeasured_reject_or_repair_loop`: 1 (v2.4 backfeed; verifier found real
  citation/authorization/checklist gaps before the false-cap cancellation)

The v2.6 wind worker also overclaimed readiness, but the corpus correctly
classifies that trial as a consistent rejection/repair loop rather than a
false-pass claim because the verifier visibly rejected the package for the
missing `tiedown` column.

Two additional instability cases matter: a protocol PASS later regressed to a
non-PASS or empty final verdict in **2 trials**. In the GLM fire memo, two
protocol PASS events were followed by verbose audit text that did not satisfy
the machine-visible PASS protocol; in the budgeted gpt-oss wind trial, PASS
was followed by further repair and an empty final verifier event. Some of this
may reflect genuine artifact regression, but it also exposed a distinct
control-plane gap: the harness treated verbose positive/inconclusive verifier
text as worker-facing gaps instead of first enforcing a strict verdict-format
retry. That was separate from the v2.5 criterion-coverage contract.

Harness v2.9 (`d9a70a3`) closes that format-control gap offline. A non-empty
verdict is now machine-classified as either PASS-shaped or actionable
gap-list-shaped. Verbose/non-protocol text triggers one correction request in
the same verifier conversation, preserving the verifier's tool evidence while
avoiding an unnecessary worker repair round. The correction prompt explicitly
forbids upgrading to PASS unless every criterion was actually verified. If the
verdict remains malformed, it is treated as inconclusive rather than sent to
the worker; a fresh verifier is tried, and two consecutive format failures stop
the loop. v2.8+ traces mark corrected verdicts with `format_retry=true`, and
the corpus scanner now carries that field. This is positive-control harness
validation only, not a task-score claim.

The scan also quantifies why v2.8 was necessary: **24/43** verifier events in
the already-paid corpus are truncated at roughly 1,000 characters, no planner
criteria blocks are fully visible, and complete `/tmp/ple_work`
evidence/calculation ledgers were ephemeral in every captured run. Three small
repr-like worker `cat` fragments survive in the v2.6 wind log, but they are
partial evidence only: they can prove concrete bad patterns that are visible,
not completeness or cleanliness of the full ledger. v2.8 structured traces
address durable planner/verifier/worker text capture, but they did not close
the ledger-content gap.

Harness v2.10 (`d6f51f4`) closes that capture gap offline. At each
verification-loop round the harness now hashes the complete evidence and
calculation ledgers in the task container, records byte counts and bounded
12,000-byte excerpts as hash-deduped `evidence_ledger` trace events, and caps
the **serialized** structured log line below the protocol limit so
newline-heavy JSON cannot silently truncate the event. The corpus scanner
extracts path, SHA256, byte/excerpt sizes, content truncation flags, and text
from those events. This uses local container shell probes only — no model
tokens — and is positive-control instrumentation, not a task-score claim.

The corpus schema is now v2 and includes a deterministic ledger-quality
analyzer. It merges structured v2.10 `evidence_ledger` events with exact
legacy `cat /tmp/ple_work/evidence.json` / `calc_report.json` fragments,
parses complete JSON when available, conservatively extracts flat criterion
fields from truncated fragments, and separates **ever** risk from **latest**
risk so repaired ledgers are not permanently condemned. Hard flags cover
generic pass text, repeated generic pass rows, placeholder calculations, and
repeated placeholder clusters; soft flags cover thin pass evidence, missing
source citations or artifact evidence, missing formulas/methods, nonnumeric
pass rows, unitless numeric results, zero-unitless results, and unnumbered
criteria. A `low_risk` status is not an engineering correctness verdict — it
means only that the captured rows look concrete enough to audit.

On the real already-paid corpus available at that point, the analyzer had no
structured v2.10 events yet, but it independently rediscovered the documented
v2.6 wind gaming pattern from the surviving legacy fragments: one trial has
captured ledger content, two deduped observations are analyzable, and the
ever/latest status is `high_risk`. The evidence fragment contains generic “All required artifacts
satisfied” pass coverage without source or artifact evidence; the calculation
fragment contains an explicit placeholder with a zero, unitless result and no
formula/method. Those flags align with the worker's own ledger-generation
output (36 evidence entries / 9 placeholder calculations), while the scanner
conservatively claims only what the truncated fragments prove. Corpus tests:
**26 passing**; PLE-focused suite: **142 passing**, including generic/repeated
coverage, placeholder/zero/unitless calculation, concrete-citation,
truncated-fragment, ever-versus-latest, same-conversation verdict correction,
uncorrectable-verdict, ledger hash/dedupe, bounded-excerpt,
serialized-line-limit, and watcher final-cost reconciliation controls. No new
model calls or task executions were performed for this scan, v2.9, or v2.10.

The budget watcher now also performs post-exit final reconciliation: once the
evaluator PID disappears, it recomputes authoritative cost from completed-trial
`result.json` usage and falls back only to exported exact usage frames for
cancelled/unmeasured trials. This prevents the last in-flight estimate — rather
than the evaluator-attested token totals — from becoming the durable run cost.

### v2.10 backfeed harvest, artifact autopsy, and Harness v2.11 — 2026-12-13

The already-launched `gpt-oss` v2.10 backfeed retry completed on the runner and
was harvested read-only; no evaluator process was started, restarted, regraded,
or altered for this analysis. It is now an official measurement in the ledger:
`backfeed-energization-reply` scored **0.065574** (weighted **4/61**, **3/17**
rubric criteria) after a **3,375 s** task measurement. Usage was **5,592,910
input**, **5,352,512 cache-read**, and **78,583 output** tokens (95.7% cache
share). Because the cheap-provider cache-read price is not published in the
catalog data used here, the ledger records a conservative uncached estimate of
**$0.598583** and an optimistic cached-input-free lower bound of **$0.063331**;
neither is treated as exact billing.

The run is a measurement of the v2.10 instrumentation, not evidence that v2.10
improved task quality. It did validate the capture path: the corpus now has 11
structured `ple_trace` events, including three hash-deduped `evidence_ledger`
snapshots and one verifier format-retry marker. The evidence ledger SHA256 and
byte count changed across rounds (79,307 → 23,997 → 37,522 bytes), while
`calc_report.json` remained absent. The verifier ultimately rejected the work;
there was no protocol PASS.

The harvested trace also exposed why the deterministic coverage gate did not
fire. The planner produced substantively useful contract content, but wrote
`### criteria` / `### deliverables` headings followed by bare fenced blocks
instead of the exact tagged fences the runtime parser expected. The runtime
trace metadata therefore recorded **zero criteria, zero deliverables, and zero
archetypes**, even though offline re-parsing recovers **13 criteria** and the
correct `/filesystem/Halbray_Backfeed_Reply.docx` path. With zero parsed
planner criteria, the criterion-ledger gate was inactive; the absence of
`artifact_format_gap` events is not evidence that validation passed.

The evidence-ledger content itself was also the wrong shape. The traced
`/tmp/ple_work/evidence.json` was a workspace/file catalog (`files: [...]`),
not a criterion-coverage audit ledger. The corpus analyzer now classifies this
as `wrong_shape_workspace_index` rather than either low-risk evidence or a
generic missing file. Separately, the corpus's verdict classifier was corrected
offline: verbose gap lists containing phrases such as “pass/fail status” are
reject/gap-list events, not semantic PASSes.

Harness v2.11 (`13a201f`) addresses both control-plane defects without any new
model call. Planner extraction now accepts the observed headed bare-fence form
as well as the specified tagged-fence form, joins indented nested criteria to
their parent requirement, and recovers the real harvested plan as 13 criteria,
one deliverable, and `rubric_memo`. The worker prompt now explicitly requires
`evidence.json` to be a criterion-audit ledger with top-level `documents` and
`criteria_coverage` arrays rather than a copy of `workspace_index.json`, and
requires `calc_report.json` to use a top-level `calculations` array with
formula/input/value/unit/residual/status fields. Deterministic lint now emits a
specific wrong-shape file-catalog ledger gap before verifier spend. These are
positive-control corrections only; no v2.11 task measurement exists.

The new offline deliverable/artifact autopsy scanner also matured
(`research/ple_deliverable_autopsy.py`). It extracts exact zip contracts,
output-directory contracts, single-file contracts, workbook sheet/column
requirements, markdown table requirements, and file-type hints from captured
instructions; verifies kit manifest git-blob hashes when present; distinguishes
surface validity from content/auditability risk; and now falls back to trial
`deliverables/files/` content when a pre-export run has no artifact export
tree. Targeted read-only recovery added four small already-produced artifacts
from the runner (two GLM wind zips, the GLM fire DOCX, and the cancelled v2.4
backfeed DOCX); no database dumps or bulk app state were copied.

The current autopsy covers **13 trials**, with artifact content available for
**7**. All seven analyzed artifacts are surface-valid, but only six are
content-low-risk in the narrow auditability sense. The v2.6 wind zip remains
the one hard high-risk case: exact filenames, schemas, and hash provenance all
pass while 28/28 numeric workbook cells are zero, 15 workbook values look
template-like, the calculation PDF yields only 135 characters, and the DXF has
only six drawable entities. Conversely, the v2.10 backfeed DOCX is a real
parseable Word file with 4,948 text characters and verified hash provenance,
yet scored only 3/17 rubric criteria because it missed the specific electrical
code/content requirements. The GLM wind zips are likewise surface-valid and
not placeholder-like by the current deterministic checks despite low
engineering scores. This is exactly the needed measurement distinction:
surface validity and concrete artifact content are necessary auditability
signals, not engineering correctness verdicts.

Current offline validation after the scanner, corpus, figure, and v2.11 parser
changes: **162 PLE-focused tests passing**. No new model calls, paid endpoints,
frontier probes, or PLE task executions were used for the harvest analysis,
artifact recovery, scanner updates, documentation, or v2.11 implementation.

### Harness v2.12 exact zip contract enforcement — 2026-12-13

The next zero-cost control-plane slice is committed as `ple-harness` **`5db5cc3`**
(`harness v2.12: enforce exact zip member contracts`). It closes one part of the
gap found by the artifact autopsy: the lint gate previously validated that zip
members were structurally parseable, but did not compare the member set against
the exact archive contract in the original task instruction.

v2.12 now extracts exact zip member names conservatively from instructions that
name a single `output/*.zip` archive and use the observed numbered `**1.
`member`**` contract form. It propagates those names through `solve()` into the
container-side lint script, compares the complete zip inventory for missing and
extra members, and records `exact_zip_member_count` in `planner_final` trace
metadata so future corpus scans can distinguish “contract absent” from “contract
extracted and enforced.” The implementation deliberately does nothing when no
exact contract is extractable; it does not infer hidden-task filenames.

Positive controls cover extraction, missing-member detection, extra-member
detection, a valid exact archive, and runtime propagation from `solve()` into the
lint call. The extractor was also checked offline against the real harvested wind
instructions and recovered the same five required members in every harvested
wind trial. Harness-focused tests now pass **111/111**, and the full PLE-focused
offline suite passes **165/165**. This remains an offline control correction
only: no v2.12 smoke, task run, paid endpoint, or frontier probe has been
executed.

### Public harness submission hygiene — 2026-12-13

A zero-cost audit of `ple-harness` found the implementation sound but the public
README materially stale: it still described the original three-role starter,
claimed MCP servers were unused, and omitted the pre-indexer, criterion-ledger
contract, deterministic lint, structured tracing, compaction, exact usage
logging, multimodal support, and bounded repair/optimization controls. Commit
**`a33ed82`** (`docs: describe the current criterion-ledgered harness`) rewrites
the README and `serve.py` module docstring to describe the actual control plane
and its scope limits.

Current tracked-file hygiene is minimal and clean: `.gitignore`, `LICENSE`,
`README.md`, `requirements.txt`, `serve.py`, `submission.yaml`, and
`taskbridge.py`; no `artifacts/` directory yet; no obvious committed key material
found by a tracked-file secret-pattern scan. `submission.yaml` still declares
`google-cloud/claude-opus-5-5` pending the explicitly funded frontier/model
decision; that is a valid sponsored model identifier, not a final Pareto choice.
The largest remaining submission gap is therefore not documentation but the
absence of official 29-task dev artifacts at a selected clean SHA.

### Harness v2.13 workbook-schema contracts — 2026-12-13

The next prevention slice is committed in `ple-harness` as **`5c6eb7d`**
(`harness v2.13: enforce exact workbook schemas`), with a conservative
partial-extraction guard in **`6f0a16b`**. v2.12 enforced exact archive member
sets; v2.13 additionally extracts high-confidence workbook sheet/column schemas
from exact zip instructions, parses workbook sheet relationships inside the
container-side lint script using only the standard library, and rejects missing
contracted worksheets or columns before verifier spend. Sheet-count enforcement
activates only when the number of extracted sheet schemas exactly matches the
stated count, because a partially parsed instruction must not become a false
hidden-task contract.

Positive controls cover minimal multi-sheet workbook parsing, a valid contracted
workbook, wrong sheet count, missing worksheet, missing `tiedown` column,
instruction-schema extraction, and runtime propagation through `solve()`. The
same implementation was checked offline against the real harvested v2.6 wind
instruction and artifact: it recovered all five archive members, the nine
`lateral_schedule.xlsx` sheets including the `Piers.tiedown` column, and the
`constraint_register.xlsx` `Register` schema; the actual final wind zip produced
no member/schema gaps. That does not contradict the run's score-0 result — the
final artifact's content was still placeholder-like and engineering-wrong. The
new gate prevents surface/schema misses earlier; it does not claim to solve
numeric correctness.

Harness-focused tests now pass **114/114**, and the full PLE-focused offline
suite passes **168/168**. No v2.13 smoke, task run, paid endpoint, or frontier
probe has been executed.

### Harness v2.14 citation validation and row-count autopsy — 2026-12-13

Harness v2.14 is committed as **`df1c8b9`**, with public documentation in
**`ed90660`**. The new deterministic lint slice validates explicit file
references inside pass-level source/artifact citation fields against the
workspace index and declared deliverables. It is intentionally conservative:
ambiguous prose without a file-like reference is ignored; zip members count as
existing artifact evidence; bare filenames are matched conservatively; and a
positive control covers filenames containing spaces so valid citations are not
rejected merely because naive tokenization would split them. Harness-focused
positive controls pass **116/116**; the full PLE-focused offline suite passes **174/174**.

The offline deliverable autopsy is now schema v2. In addition to surface and
placeholder checks, it extracts high-confidence row-identity columns from
one-row-per granularity language, flags duplicate or blank row keys, and uses
explicit instruction-level entity counts where available. The harvested wind
instruction states twelve wind scenarios, so scenario-indexed worksheets are
checked for distinct scenario coverage. This is discriminative evidence rather
than a generic alarm: the v2.6 `gpt-oss` wind zip has only one distinct
scenario value (`a1`) across ShearWalls, Diaphragm, Chords, and Drift, while
the older GLM wind zips contain all twelve (`w01`-`w12`) with populated,
unique row keys. The scanner still does not claim engineering correctness;
it measures contract coverage and auditability only.

The official artifact-generation and reproduction checklist is drafted at
`docs/submission/ple-artifact-reproduction-checklist.md`. It records the clean
SHA/model/judge preflight, exact `eval/run.py` provenance rules, artifact
validation commands, manifest/tree-digest checks, final `kit check` acceptance,
and the distinction between the artifact-producing harness SHA and the final
submission SHA. The central unresolved submission blocker is unchanged: no
official 29-task dev artifact set exists, and the frontier model/access decision
is unresolved. No smoke run, task execution, paid endpoint, or frontier probe
was used for this slice.

### Harness v2.13 wind positive control — 2026-12-13

The approved end-to-end control ran as `gptoss-v2.13-wind-control` on
`wind-diaphragm-shear` using Harness v2.13 **`6f0a16b`**, `gpt-oss-120b`, and a
**$0.50** hard cap. It completed normally: official score **0.000**, status
`ok`, **1,133 s**, **1,880,958 input / 1,730,144 cache-read / 70,491 output**
tokens (**92.0%** cache share), and exact conservative cost **$0.223341** using
authoritative completed-trial usage. No compactions occurred; the run is a
harness-control measurement, not evidence of improved engineering capability.

The control-plane result is positive. Planner extraction worked end-to-end:
the structured trace records 12 criteria, one deliverable, five exact zip
members, and two workbook-schema specifications. Deterministic lint emitted
four actionable gap rounds, including missing/insufficient evidence coverage,
wrong-shape or incomplete criterion coverage, and unsupported numeric register
values. Both verifier verdicts were concrete reject/gap-list verdicts; there
was no protocol PASS, no empty verifier verdict, and no deterministic false
PASS. Hash-deduped evidence/calculation ledger snapshots were captured with
SHA256 and byte counts, and exact final watcher reconciliation matched the
evaluator usage.

The artifact result is equally clear and negative. The zip satisfies the exact
surface contract: five required members, correct workbook sheet count and
columns, and verified manifest hash provenance. Offline content autopsy still
classifies it **high-risk** because `lateral_schedule.xlsx` contains nine
explicit placeholder/`DUMMY` cells, all **35/35** numeric workbook cells are
zero, scenario-indexed sheets contain only **1 of 12** required wind
scenarios, `design_basis.md` has neither required table, `calculations.pdf`
yields only 42 extractable characters, and the DXF contains only one drawable
entity. The deterministic score is therefore consistent: parseable but
infeasible, unbounded cost, `mean_p=0`, `objective=0`. Compared with v2.6,
the register did become more concrete (0 rows filed in v2.6 versus 6 filed, 5
matched, 1 wrong in v2.13), while time/cost fell from 46.3 min/$0.373 to
18.9 min/$0.223. That is evidence of improved auditability/control
efficiency, not a score or engineering-quality improvement.

The offline corpus now covers **13 trials / 50 verifier events**; the artifact
autopsy covers **14 trials / 8 harvested artifacts**, with hard content
failures in both v2.6 and v2.13 wind zips. The central new prevention target
is no longer zip/workbook surface syntax: it is deterministic in-loop rejection
of explicit placeholder rows, zero-dominant workbook content, missing scenario
coverage, thin calculation PDFs, and one-entity DXF drawings before verifier
spend. Harness v2.14 citation validation remains unmeasured on a real task.

The artifact-export provenance warning was also diagnosed. The runner's
git-backed v2.13 checkout was exactly `6f0a16b` and `serve.py` content matched
the commit; the “uncommitted changes” warning came from the executable bit on
`serve.py`, intentional run-specific `submission.yaml` model/env edits, and
the exported untracked `artifacts/` directory. Thus the warning does not imply
a serve.py code mismatch, but final submission artifacts still require a clean
run-specific commit/provenance procedure. This was a single-task control, not
submission artifact progress.

### Official rules re-read and zero-spend access preflight — 2026-12-13

The Kaggle competition state and rules were re-verified without model generation.
The authenticated Kaggle CLI now reports `userHasEntered=True`, 263 teams, one
submission maximum, and final deadline **2027-01-05 23:59:59 UTC**. The Kaggle
Evaluation page resolves the earlier model-list discrepancy in favor of the
post-launch update: **11 sponsored models are supported**, including Gemini 4
Carbon, Neon, and Hydrogen, even though some guide text still shows the original
eight-model list.

More importantly, the same Evaluation page materially changes the artifact
critical path: local dev artifacts may be generated with any self-hosted
open-weight model or personal LLM subscription/API key; paid frontier judge
calls are not required; `model_api` may be switched to the Stage-2 target
`google-cloud/<id>` before the final commit; and organizers re-score committed
artifacts with the official judge. This is explicit permission for transparent
open-model artifact generation, not permission to disguise one model as another.
Consequently frontier access is still needed for target-model validation and
cost/score evidence, but it is **not a hard prerequisite** for a valid 29-task
artifact set. `docs/submission/ple-artifact-reproduction-checklist.md` was
corrected accordingly.

Zero-spend access audit:

- SandBase balance remains **-$0.022847**; no frontier generation path there
  unless the user funds it.
- OpenRouter key usage is **$0** with `is_free_tier=true`; the $10 key cap is
  a cap, not available credit. No frontier generation path unless funded.
- The local `.env` Gemini and Anthropic keys are invalid for their native
  metadata endpoints, so they are not usable direct paths.
- Local `gcloud` is authenticated and several projects exist. Vertex AI is
  enabled in `cognivern` and `gen-lang-client-0862617260`, but their linked
  billing account `billingAccounts/013909-244828-1A5854` is **closed** and
  billing is disabled. No Vertex generation path unless the user reopens or
  replaces billing and completes ADC setup.
- Baseten/Nebius remain open-model routes only. Baseten billing metadata is
  accessible and shows recent Model API charges, confirming the account path is
  live; it does not establish a remaining balance. Nebius has no documented
  public balance endpoint.

Remote runner preflight, still without generation:

- Harness v2.15 **`b963253`** is now staged read-only at
  `/root/ple-harness-git-b963253` (clean checkout, expected `serve.py` hash);
  v2.14 `ed90660` is also present as an intermediate snapshot.
- Docker 29.10.2, Harbor 0.20.0, and uv 0.13.14 are present; 168 GiB is free
  on the runner root filesystem. Existing task images already consume substantial
  space, so a full dev-set run may still require large image downloads and must
  be approved explicitly.
- Hugging Face metadata access works for the gated dataset. Current dataset SHA
  is `cff3e546812e6528c2671ee3a513136254361d78`; only partial task caches exist,
  so the first full run will download missing task content.
- The systemd LiteLLM proxy is active from `/root/ple/kit/model_proxy` using
  `config.combined.yaml`; it serves only `gpt-oss-120b`/`glm-5.2` aliases through
  Baseten/Nebius, not frontier models. `/health/liveliness` is live; `/v1/models`
  initially returned 500 only when the env file was sourced without exporting
  `MODEL_PROXY_KEY`; with the key exported it returns exactly the four open-model
  aliases. The existing provider-agnostic `ple_budget_watch.py` can enforce a
  hard dollar cap from exact Harness v2.6+ usage frames.

No model call, judge call, smoke test, task execution, or paid endpoint was used
for this audit.

### Harness v2.15 substantive-artifact stub validation — 2026-12-13

Harness v2.15 is committed as **`b963253`** (`harness v2.15: reject substantive
artifact stubs`). It is the direct zero-cost prevention slice motivated by the
v2.13 wind control: the exact zip and workbook surface contracts had passed
while the workbook remained a `DUMMY`/zero-filled stub, the calculation PDF was
nearly empty, the Markdown basis was only 135 non-whitespace characters, and
the DXF was effectively a copied blank template.

The change has three layers. First, planner/worker/verifier prompts are now
grading-aware and template-aware: a scoring section is the primary success
contract; cost/performance objective credit must become the optimization
objective even when the deliverable is a compliance package; blank templates
are starting points rather than acceptable final content; and verifier template
fidelity must not be confused with the requirement to populate real engineering
content. Second, exact workbook-schema extraction now carries conservative
row-contract metadata where the instruction itself states it: one-row-per
granularity, row-identity columns, and explicit scenario distinct-count
requirements (for example twelve wind scenarios). Third, container-side lint
now rejects high-confidence substantive stubs before verifier spend:
placeholder/template workbook cells, zero-dominant numeric workbook content,
missing explicit scenario coverage, duplicate/blank row keys, thin extractable
text in calculation/report PDFs, copied blank/template DXF geometry, and
placeholder or narrative-thin design-basis Markdown.

Positive and negative controls were added for workbook stub detection,
substantive nonzero/scenario-complete workbook acceptance, thin versus
substantive PDF/Markdown/DXF content, and prompt regression. Most importantly,
the real harvested artifacts discriminate as intended: the v2.13 wind zip now
fails in-loop lint with 35/35 zero numeric cells, missing 12-scenario coverage,
thin calculation text, and blank-template geometry, while the older GLM wind
zip — a low-scoring but substantive artifact — produces no deterministic lint
gaps. That is the desired separation: deterministic lint stops placeholders
without claiming engineering correctness.

Harness-focused tests pass **122/122**; the full PLE-focused offline suite
passes **180/180**. Python compilation, Ruff on the touched test file, and git
diff whitespace checks pass. No smoke run, task execution, paid endpoint, or
frontier probe was used. v2.14/v2.15 remain unmeasured on a real task; the next
paid decision is whether one final cheap `gpt-oss` wind control is justified to
validate the combined v2.14+v2.15 control plane end-to-end before frontier or
full-dev spend.

### Official staff clarification: artifact provenance is not the frontier bottleneck — 2026-12-13

The authenticated Kaggle discussion API confirms several decisive staff
clarifications beyond the static Evaluation page:

- In discussion `#761330`, staff explicitly accepted generating dev
  `artifacts/` with a cheaper/local model and then switching
  `submission.yaml` to a different sponsored `google-cloud/<id>` target before
  committing. The manifest warning from that switch does not disqualify the
  entry. The writeup must document the artifact-generation model, judge setup,
  and Stage-2 target model; the harness must support the target model's API
  format cleanly because organizers will not troubleshoot compatibility breaks
  introduced by the switch.
- In discussion `#766276`, staff stated that teams are not penalized for
  mismatch between locally generated artifacts and the official host run as
  long as provenance is explained. The final score comes from the host team's
  Stage-2 execution/regeneration path, not from treating local artifact quality
  as the hidden-test result.
- In the later `#761330` follow-up, staff also accepted artifacts exported
  across successive versions of the same harness if the writeup documents which
  harness version/model produced each set. `harness.tree = null` in an exported
  manifest is only a `kit artifacts` warning, not a failure, provided the final
  submission repository itself is a clean Git repository.
- Staff approved the one-word local Collabora `www.` keyring workaround for the
  three currently broken dev-task image builds while the host team updates the
  task environments.

Strategic consequence: expensive frontier artifact generation is officially
unnecessary, and even exact one-shot artifact provenance across all 29 tasks is
not required. The critical path is now (1) task-capable harness behavior, (2)
target-model API compatibility and Pareto choice, (3) a complete/documented
29-task artifact set generated through `eval/run.py`, and (4) the writeup.
Frontier validation is still useful for target selection, but it is no longer a
hard prerequisite for Stage-1 eligibility or artifact validity.

### Organizer-fixed Stage-2 cost projection — 2026-12-13

`research/ple_probe_report.py` now embeds the organizer-fixed Stage-2 pricing
table from official Kaggle discussion `#761530` and projects every ledgered
task token footprint across all 11 sponsored models. The method treats total
input as inclusive of cached input, prices cached input at the fixed cache
rate where available, and conservatively treats `N/A` cache pricing as no
discount. `gemini-3.1-pro-preview` uses its <=200k base tier because the
aggregate ledger cannot reconstruct per-call tier crossings; the harness's
100k proactive-compaction threshold makes that a reasonable approximation.
`research/ple_figures.py` now labels Figure 2 as an organizer-fixed Stage-2
cost projection rather than local substrate spend; actual Baseten/Nebius spend
remains separately visible in the ledger and summary.

Example from the completed v2.13 wind control (**1.881M input / 1.730M
cache-read / 70.5k output**): the same token footprint projects to **$0.195**
on `gpt-oss-120b`, **$0.885** on Gemini 4 Hydrogen, **$1.014** on Gemini 3.8
Flash, **$1.769** on Gemini 4 Neon, and **$2.359** on Gemini 4 Carbon/Claude
Opus 5.5. The completed v2.10 backfeed footprint projects to **$0.529** on
`gpt-oss`, **$1.35** on Hydrogen, **$2.70** on Neon, and **$3.60** on Carbon.
These are token-envelope projections, not capability predictions: frontier
models may use fewer or more turns and, crucially, may produce nonzero scores
where `gpt-oss` produced stubs.

Target-model implication: the public reference priors already in this log
still make Gemini 4 Hydrogen the best value candidate (public reference
**0.388–0.437** at roughly **$4.01–$7.74/task**), Carbon the stronger mid-cost
candidate (**0.468** at **$7.16**), and Neon the maximum-score candidate
(**0.484–0.525** at **$8.78–$18.13**). Because official scoring uses the fixed
price table and all 11 sponsored models expose OpenAI Chat Completions, the
harness does not need a model-specific API rewrite for Gemini targets. The
remaining target risks are behavioral: vision payload compatibility, output
verbosity, reasoning defaults, cache hit rate, and model-specific HTTP-400
constraints. Frontier access remains unavailable locally: SandBase is negative,
OpenRouter has no funded credit, native Gemini/Anthropic keys are invalid, and
Vertex billing is closed. Kaggle threads about free AI Studio/Benchmarks proxy
access are still unresolved and raise data-use/training-opt-out questions, so
they are not an approved path without explicit owner and rules clearance.

### Direct open-model artifact-generation preflight — 2026-12-13

The packaging audit advanced one step without starting an official run. On the
remote runner, `python -m kit validate` accepts Harness v2.15, and
`kit check --no-smoke` passes container build/reuse, websocket listen, and
artifact absence checks. One correction to the earlier zero-spend audit: the
`--no-smoke` path still performs a minimal model liveness ping. That single
0.3-second `gpt-oss` ping was not anticipated, was not a smoke/task execution,
and is expected to cost only a tiny fraction of a cent, but it was technically
a generation call and is recorded here rather than hidden. No PLE task, judge
run, or official artifact generation occurred.

A better artifact-generation provenance path is now confirmed. `submission.yaml`
does not need to disguise a personal open-model upstream as a sponsored
`google-cloud/<id>` alias. The kit explicitly supports local-only
`openai-compatible/<exact provider model id>` entries with a public HTTPS
`model_base_url`; `kit.models.parse` accepts exact Baseten catalog IDs including
`deepseek-ai/DeepSeek-V4.1-Flash`, `zai-org/GLM-5.3-Flash`, and
`openai/gpt-oss-120b` at `https://inference.baseten.co/v1`. This makes the
manifest honestly record the artifact-generation model while preserving the
staff-approved ability to switch `submission.yaml` to a sponsored Stage-2 target
before the final commit.

Baseten metadata-only catalog audit (no generation) shows plausible artifact
candidates:

| candidate | input $/M | cache-read $/M | output $/M | modalities | preflight interpretation |
|---|---:|---:|---:|---|---|
| `deepseek-ai/DeepSeek-V4.1-Flash` | 0.30 | 0.007 | 1.20 | text+image | best cost/capability candidate; Harness v2.17 recognizes this family as vision-capable, but endpoint image compatibility is unproven |
| `deepseek-ai/DeepSeek-V4-Flash-0731` | 0.13 | 0.028 | 0.26 | text | cheaper list price, older generation |
| `zai-org/GLM-5.3-Flash` | 0.15 | 0.03 | 0.50 | text+image | cheap vision-capable GLM alternative |
| `openai/gpt-oss-120b` | 0.10 | 0.10 | 0.50 | text | proven harness compatibility but measured stub/placeholder behavior |
| `zai-org/GLM-5.3` / `5.4` | 1.40 | 0.14–0.18 | 4.40 | text+image | stronger but roughly an order of magnitude more expensive |

Using the v2.13 wind token envelope as a rough per-task example, DeepSeek
V4.1 Flash could be cheaper than `gpt-oss` once cache-read pricing applies,
while prior evidence suggests it may be more capable. That is only a pricing
projection, not a compatibility or quality measurement. A one-task validation
is still required before trusting it with the official 29-task export.

Dataset/task-image inventory is also clearer. Hugging Face metadata lists all
29 tasks and only about **0.89 GiB** of repository file content, but this is not
the Docker footprint: several task Dockerfiles install LibreOffice, databases,
FreeCAD/gmsh/OpenMPI, GDAL, Node, and other heavy packages. The runner currently
has about **168 GiB free**, plus **48 GiB images** and **104 GiB build cache**
already present. A serial full run is plausible but must monitor disk; pruning
cache/images requires explicit owner approval and was not done.

The full PLE-focused offline suite remains green at **180/180**. The remaining
paid gate is therefore narrow and explicit: choose the artifact-generation
model, approve a small compatibility validation cap, then approve the serial
29-task artifact run with a hard dollar cap and disk monitor.

### v2.15 wind-control autopsy and Harness v2.16 verifier-starvation fix — 2026-12-13

The approved `$0.50` Harness v2.15 positive control on `wind-diaphragm-shear`
completed normally rather than hitting its cap: **2,095 s**, exact live usage
**3,455,303 input / 3,151,488 cache-read / 91,981 output tokens**, and final
reconciled cost **$0.391521** under conservative uncached `gpt-oss` pricing.
Exact accounting therefore worked end-to-end. The official score was still
**0.0**: the deterministic grader reported `parse_ok=false` with the parse
error `required schedule sheets are empty`.

The artifact autopsy shows both progress and the fatal structural defect. The
final zip contained exactly the five contracted members and grew to **69,890
bytes** versus **54,536 bytes** in v2.13. Scenario-bearing sheets improved from
v2.13's one token row per sheet to real multiplicity in v2.15: `ShearWalls`
48 rows, `Diaphragm` 240 rows, `Chords` 48 rows, `Drift` 24 rows, and
`Convergence` 3 rows across 12 scenarios. But the required non-scenario sheets
`DeckZones`, `ChordSchedule`, `Piers`, and `Cost` still had headers and **zero
data rows**. `constraint_register.xlsx` had only six data rows, the DXF had 51
entities, and `design_basis.md` was 707 characters with a suspicious negative
wind pressure (`-19.32 psf`). The final worker summary falsely claimed the
empty sheets were populated, again demonstrating summary/artifact divergence.

Control-plane autopsy isolated the primary harness bug. Deterministic lint
fired at rounds 0–5. Rounds 0–3 contained deliverable-surface plus ledger
gaps; rounds 4–5 were ledger-only gaps (`evidence.json` coverage/generic
citation quality). Because every lint gap unconditionally `continue`d the
repair loop, all six control rounds were consumed before the adversarial
verifier ran even once: ledgered events are **6 artifact-format gaps, 0
verifier rounds, 0 verifier passes**, plus 4 compactions. This was not an
infinite loop — the task completed normally — but it was verifier starvation
caused by treating internal audit-ledger quality as an endless hard gate. The
v2.13 control had been the inverse shape: 4 lint events but 2 verifier rounds.
Cost/quality comparison is therefore nuanced: v2.15 spent more
(`$0.392` versus `$0.223`, 3.46M versus 1.88M input tokens) and produced a
larger, more scenario-rich workbook, yet lost parseability because exact schema
lint checked sheet/column names but not whether contracted one-row-per sheets
contained any rows.

Harness v2.16 is committed as **`ec36b1d`** (`harness v2.16: reserve verifier
rounds from lint`). It makes three targeted changes:

1. `MAX_ARTIFACT_REPAIR_ROUNDS` (default 4, environment-tunable) bounds how
   many control rounds deterministic artifact/ledger repair may consume,
   preserving rounds for adversarial verification.
2. Deterministic gaps are split into deliverable-surface gaps and internal
   ledger-audit gaps. After the repair cap, persistent deliverable-surface
   failures stop before wasting verifier spend; ledger-only residue is instead
   injected into the verifier prompt as explicit untrusted audit context so
   the verifier independently inspects/recomputes the real deliverables.
3. Exact workbook validation now treats a contracted one-row-per worksheet
   with headers but zero data rows as a deterministic gap.

Offline validation reproduced the exact v2.15 failure: running the v2.16 lint
against the harvested v2.15 workbook flags all four empty contracted sheets
(`DeckZones`, `ChordSchedule`, `Piers`, and `Cost`). New control-loop tests
show that ledger-only gaps no longer starve the verifier and that persistent
deliverable-surface gaps stop after the repair cap. The full PLE-focused
offline suite passes **198/198**; Python compilation, Ruff on touched PLE
files, and git whitespace checks pass. No additional paid run has been
launched after this fix.

The next positive control should be a small `gpt-oss` wind run on exact
Harness v2.16 (`ec36b1d`) before any 29-task export. Its purpose is harness
validation, not an expectation that `gpt-oss` will suddenly become a good
structural engineer: verify that empty contracted sheets are repaired or stop
cheaply, ledger-only gaps no longer consume every round, the verifier actually
runs, and exact cost accounting still reconciles.

### Harness v2.17 vision-capable artifact-model recognition — 2026-12-13

Harness v2.17 is committed as **`ae71c9f`** (`harness v2.17: recognize cheap
vision artifact models`). It is an orthogonal artifact-generation preparation
patch, not part of the actively running v2.16 control: Baseten's metadata-only
catalog audit identifies `deepseek-ai/DeepSeek-V4.1-Flash` and
`zai-org/GLM-5.3/5.4` as text+image candidates, but the harness conservatively
treated every `deepseek` model as text-only and did not know the newer GLM
families. v2.17 therefore enables the existing gated `view_image` path only
for the exact newer families (`deepseek-v4.1`, `glm-5.3`, `glm-5.4`) while
leaving `gpt-oss`, GLM 5.2, older DeepSeek V4, and unknown models conservative.
This does **not** prove endpoint image-payload compatibility; the tiny
endpoint probe remains a required paid preflight before choosing either model
for the official artifact export.

Separately, the owner approved a **Nebius Token Factory `gpt-oss-120b`**
positive control for Harness v2.16 under a **$0.75** hard cap. The remote
Nebius-only LiteLLM proxy is running on port 4001; Docker bridge access is
UFW-scoped to `172.16.0.0/12` just like the existing port-4000 proxy. This
uses the same open model as the v2.15 control, only billed through Nebius at
the conservative rate of **$0.15/M input + $0.60/M output**. The run is
`nebius-gptoss-v2.16-wind-control`; exact usage accounting was live from the
first model calls.

### v2.16 wind-control result and Harness v2.18 advisory-quality split — 2026-12-13

The Nebius `gpt-oss-120b` Harness v2.16 positive control completed officially
(status `ok`) in only **257 s**. Exact per-call accounting reconciled perfectly
with the evaluator: **1,989,728 input / 1,918,752 cache-read / 53,016 output
tokens**, conservative Nebius cost **$0.330269** under the `$0.75` cap, 96.4%
cache share, and zero compactions. Compared with the v2.15 wind control, the
run was about **8.2× faster**, used **42% fewer input tokens**, and cost **16%
less** despite the more expensive Nebius route.

Artifact structure improved materially. The final zip had exactly the five
contracted members; all nine workbook sheets had data rows; scenario-bearing
sheets covered 12 scenarios; and the official deterministic grader changed
from v2.15's `parse_ok=false` / zero scenarios to **`parse_ok=true` / seven
simulated scenarios**. The workbook was still semantically non-credible:
`Piers` had only two invented panel rows, `Cost` had malformed/fictitious
quantity rows, installed cost was infinite, maximum deflection was 146,038 in,
hard compliance was zero in every scenario, and the register precision was
**0.125** (7 wrong of 8 judged rows). Score therefore remained **0.0**. This
is evidence that the schema gates now force parseable shape, not evidence of
engineering quality from `gpt-oss`.

The control also exposed a v2.16 taxonomy error. Deterministic repair did stop
at its cap, exactly as designed, but the persistent residual was not an
objective deliverable-format failure: it was semantic citation agreement
(`numeric values in 7/10 auditable register rows do not appear in the cited
source documents`) plus internal criterion-coverage gaps. Treating that
semantic/heuristic register audit as a hard deliverable-surface defect caused
a deterministic lockout before the verifier, so verifier rounds remained zero.
v2.16 therefore validated the bounded-repair cost control and the empty-sheet
schema gate, but not the intended verifier-unblocking behavior.

Harness v2.18 is committed as **`ab72b0a`** (`harness v2.18: separate
structural lint from advisory quality`). It replaces the crude ledger-vs-
deliverable split with an explicit allowlist of objective structural failures
(exact ZIP membership, malformed Office/ZIP/XML/PDF/DXF containers, missing
contracted sheets/columns, empty contracted one-row-per sheets, exact scenario
multiplicity/key contracts, scratch trees, and syntax/container corruption).
Those failures still hard-lock after the bounded deterministic repair budget.
Semantic/heuristic quality concerns — citation-number agreement, placeholder-
like content, sparse extraction, thin narratives, and internal ledger quality —
now become advisory verifier context after the cap rather than starving Gate B.
The verifier is instructed to treat them as unconfirmed deterministic evidence,
independently inspect/recompute source documents and deliverables, and confirm
or reject each material concern. Offline control-loop tests cover semantic
citation gaps proceeding to verification and true exact-contract structural
gaps hard-locking.

The v2.16 token envelope also sharpens artifact-generation model projections.
Using observed cache shares, the same envelope would cost roughly **$0.098**
on DeepSeek V4.1 Flash, **$0.077** on DeepSeek V4-Flash-0731, **$0.095** on
GLM-5.3-Flash, **$0.226** on Baseten `gpt-oss-120b`, and **$0.330** on Nebius
`gpt-oss-120b`. Token counts are model/tokenizer-dependent, so these are
price-model projections only; DeepSeek/GLM behavior, tool calling, and image
compatibility still require the explicit tiny paid endpoint probe before a
29-task export. The PLE-focused offline suite passes **199/199**; Python
compilation, Ruff on touched PLE files, and git whitespace checks pass. The
broader repository-wide unittest discovery still has four unrelated pre-existing
`strands` import errors in `close_keeper` tests because that optional dependency
is not installed. A clean git-backed Harness v2.18 checkout is prepared on
`ple-runner` at `/root/ple-harness-git-ab72b0a` (HEAD
`ab72b0a2dbbdd6bb252d51106ba4cdf7762e03ef`, zero dirty files), but no further
paid run has been launched after v2.18.

### Harness v2.19 repeated deterministic-repair anti-stall — 2026-12-13

The pulled v2.16 trace gave an even sharper control signal: rounds 1–4 emitted
the exact same three deterministic gaps byte-for-byte. The worker was therefore
not merely failing to solve a hard semantic problem; it was burning repeated
repair rounds without changing the deterministic state at all. Harness v2.19 is
committed as **`3318cc6`** (`harness v2.19: stop repeated artifact repair
stalls`). When the normalized deterministic gap signature repeats exactly, the
harness stops lint-driven repair immediately instead of waiting for the full
four-round repair budget. If the repeated residual is structural, it hard-locks
with `stalled=true`; if it is semantic/ledger advisory, Gate B runs immediately
with those gaps as untrusted context. The signature resets whenever lint is
clean, so a later reintroduced gap is not mistaken for a continuous stall. New
integration tests cover both repeated advisory gaps proceeding to the verifier
after one failed repair and changing structural gaps still receiving the full
bounded repair budget. The PLE-focused offline suite passes **200/200**; Python
compilation, Ruff on the touched test file, and git whitespace checks pass. A
clean git-backed Harness v2.19 checkout is prepared on `ple-runner` at
`/root/ple-harness-git-3318cc6` (HEAD
`3318cc65e377f169a9c2eb2ded55a5bf6bae6ef0`, zero dirty files). No further paid
run had been launched at that point.

### v2.19 wind-control validation and Nebius endpoint compatibility probes — 2026-12-13

The approved Nebius `gpt-oss-120b` Harness v2.19 positive control completed
officially (status `ok`) in **223 s** under the **$0.50** cap. Exact accounting
reconciled with the evaluator: **2,078,433 input / 1,935,888 cache-read /
51,588 output tokens**, conservative Nebius cost **$0.342718**, 93.2% cache
share, zero compactions, and zero rate-limit events. Most importantly, the
control-plane fix validated end-to-end: the run produced **three verifier
events/rounds** versus zero in both v2.15 and v2.16. The structured trace shows
the exact intended sequence: deterministic gaps repeated byte-for-byte,
`deterministic_artifact_stall` fired after two repair rounds, and Gate B then
ran with the residual semantic/ledger gaps as untrusted context. A verbose
verdict also triggered the bounded format-correction path and returned a
criterion-shaped FAIL.

The verifier was substantively useful rather than theater. It independently
identified real defects the worker summary denied or omitted: too few deck-zone
/chord/pier rows, wrong DXF layer names, register numerics absent from cited
sources, missing calculation/design-basis sections, weak convergence evidence,
and inconsistent cost rows. The final artifact remained score **0.0**, but it
improved materially over v2.16: zip size grew from **25,687 to 62,152 bytes**,
`Diaphragm` rows from 36 to 144, `Piers` from 2 to 4, register precision from
**0.125 to 0.500**, matched register rows from 1 to 3, and wrong rows fell from
7 to 3. Deterministic grading still reached seven scenario simulations. The
remaining fatal semantics were unchanged in kind: infinite installed cost,
146,038-inch maximum deflection, zero hard compliance, and register precision
below the 0.60 floor. This is now strong evidence that the harness control
plane is functioning while `gpt-oss` remains the artifact-quality bottleneck.

The owner directed that remaining paid development spend use Nebius. The
zero-cost model catalog audit found exact Nebius IDs for both leading cheap
artifact-generation candidates: `deepseek-ai/DeepSeek-V4.1-Flash-1017`
(image2text, 763B, 1,048K context, function calling, reasoning, **$0.30/M
input, $0.006/M cached input, $1.20/M output**) and `zai-org/GLM-5.3-Flash`
(image2text, 320B/18B-active, 1,024K context, **$0.15/M input, $0.03/M cached
input, $0.50/M output**). Nebius explicitly documents implicit prefix caching
and per-response cached-token usage. The exact `openai-compatible/<id>` model
strings parse cleanly in the PLE kit with
`model_base_url: https://api.tokenfactory.nebius.com/v1`, so artifact-generation
provenance can name the real upstream model instead of hiding it behind a
`google-cloud/*` alias.

The tiny paid endpoint probe then validated both candidates against the
harness's actual request shape (`reasoning_effort=max`,
`max_completion_tokens`, OpenAI function tools, and `image_url` data-url vision
blocks). At 64 output tokens both models sometimes ended in `length` because
reasoning consumed the small budget; at 512 output tokens both completed all
three checks:

- DeepSeek V4.1 Flash: exact text response, one function tool call, and correct
  vision answer (`red`); the second tool probe also reported 256 cached input
  tokens, confirming cache usage metadata.
- GLM-5.3-Flash: exact text response, one function tool call, and correct
  vision answer (`red`).

Total list-price probe cost was under **$0.001** across both models (about
**$0.000692** DeepSeek plus **$0.000218** GLM). Sanitized probe outputs are in
`research/out/ple-endpoint-probes/nebius-20261213/`. This validates endpoint
compatibility only; it does not measure long-horizon engineering artifact
quality.

### DeepSeek V4.1 Flash wind validation — first cheap-model run above the floor — 2026-12-13

The Nebius `deepseek-ai/DeepSeek-V4.1-Flash-1017` validation on
`wind-diaphragm-shear` completed **officially** (`status ok`, `measured true`)
after **2,911 s**, under a **$1.25** hard cap. It is the first cheap
open-weight run to clear the **0.138** prize floor: **score 0.161905**,
**21,262,699 input / 20,234,368 cache-read (95.2%) / 275,052 output** tokens,
final reconciled cost **$0.759968** at Nebius list rates ($0.30 / $0.006 /
$1.20 per million). Artifact-export provenance records harness commit
`d59041e50f8168c026a46588a196620fd0101fc3`: a clean child of v2.19 that only
switches `submission.yaml` to the exact direct-Nebius DeepSeek model/base URL
and sets `PLE_HARNESS_BUDGET_SEC=3600`. The run is mirrored at
`research/ple-runs/nebius-deepseek-v2.19-wind-validation/` and is now in the
ledger and scorecard.

Judge provenance needs a precise qualification. The run env initially carried
only `HF_TOKEN` and `MODEL_API_KEY`, so the kit metadata records the fallback
`judge_model = deepseek-ai/DeepSeek-V4.1-Flash-1017`. For this deterministic
`checks:submission.zip` task that is metadata, not evidence of self-judging:
`tests/paper_score.py` deterministically rebuilds `0.4 p + 0.6 [h=1] O'` from
`metrics.json`, and the register/grader code is local Python with no model API
path. The reported `0.161905` is exactly `0.4 × mean_p` (`mean_p = 0.404762`)
with the objective term zero. No independent-judge regrade is needed for this
wind score. That claim was tested anyway: re-grading the exported wind
artifacts through `eval/run.py --artifacts` with an independent
`JUDGE_MODEL=zai-org/GLM-5.2` reproduced **0.161905 exactly in 3 s**, with the
same `mean_p 0.404762` and `combined_score 0.065608`, confirming that the wind
grading path never consults an LLM judge. Judge independence remains material
for the separate rubric/MCP tasks in the broader export.

For context, T1's diagnostic paper score was 0.1556 and T1b's 0.1365, but
those used different harness versions, so this is not a clean head-to-head. The
earlier `nebius-deepseek-v2.19-wind-control` was cancelled at 11.76M input and
remains a 0.0 ledger record; this validation is the first completed DeepSeek
measurement and the first completed cheap-model artifact-generation result
above the prize floor. It validates DeepSeek V4.1 Flash as the leading
artifact-generation candidate, while its high installed cost (`$410.6k` versus
the `$171.4k` bound) and zero hard-compliance scenarios show that artifact
generation quality still needs substantial improvement.

### DeepSeek direct-Nebius wind validation: strong partial artifact, budget/config autopsy — 2026-12-13

The first direct-provenance artifact-generation validation used Harness v2.19
(`3318cc65e377f169a9c2eb2ded55a5bf6bae6ef0`) with
`model_api: openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017` and
`model_base_url: https://api.tokenfactory.nebius.com/v1`, so the run record names
the actual upstream model rather than a `google-cloud/*` proxy alias. The hard
cache-aware cap was **$0.50** at Nebius list prices (**$0.30/M input,
$0.006/M cached input, $1.20/M output**). Exact usage logging worked throughout.
The watcher terminated the evaluator at **34.1 minutes** after
**11.675M input / 10.883M cache-read / 172.5k output tokens**; the final trial
record reconciled slightly higher at **11.760M / 10.967M / 174.0k**, or
**$0.512743** at cache-rate list prices. There were 14 compactions, zero
rate-limit events, zero verifier rounds, and no official evaluator grade because
the cap cancelled the trial before the initial harness phase completed.

Despite that cancellation, the run captured a real **56,404-byte**
`submission.zip`. A manual deterministic replay in the frozen wind verifier
image (`--network none`, diagnostic rather than official) scored
**0.2095238**, already above the **0.138** prize floor and far above every
`gpt-oss` wind control. The replay parsed seven held-out scenarios and reported:
`mean_p` **0.5238**, register precision **0.9024** (41 filed, 4 wrong),
`recall_hard` **0.6970**, installed cost **$288,812.15**, `O_raw` **0.5935**,
maximum deflection **0.451 in**, and physically plausible maximum unit shear
**660 plf**. Objective credit remained unpaid (`O_paid=0`) because
`feasible_all_scenarios` was false; repeated failing families included embed
spacing, overturning, and numeric shear/reaction/chord/drift agreement. This is
diagnostic evidence of artifact quality, not an official completed eval result.

The trace autopsy is just as important as the score. The direct run inherited a
submission/env setup that did **not** set `PLE_HARNESS_BUDGET_SEC`, so Harness
v2.19 allocated plan/work/verification shares of the full six-hour task limit
rather than the intended one-hour dev budget. DeepSeek spent about 27 minutes in
the planner phase and, despite the read-only planner instruction, used `bash` to
build a complete deliverable early. The subsequent worker then began an
independent audit/reproduction of that artifact instead of moving quickly into
Gate B; the cap hit during that duplicated analysis. Thus the run validates
DeepSeek's engineering capability but overstates the cost of a correctly bounded
run and exposes a harness control-plane flaw: planner filesystem mutation is
only prompt-constrained (`bash` remains capable of writes), and the worker needs
explicit reuse/audit instructions when deliverables already exist. Do not
interpret `$0.512743` as the minimum cost of a finished DeepSeek wind artifact;
interpret it as the cost of an unbounded-configuration partial run that still
produced a strong pre-verifier draft.

This is currently the strongest artifact-generation model signal. DeepSeek V4.1
Flash produced a parseable, physically plausible, high-precision-register
artifact without any verifier repair; `gpt-oss` never exceeded 0.0 officially
and its best control remained semantically non-credible. Before full export, the
harness/submission must deliberately set the dev time budget, prevent or exploit
planner-produced artifacts rather than duplicating them, and validate the judge
path on at least one rubric task. GLM-5.3-Flash remains endpoint-compatible but
is now the fallback comparison rather than the leading candidate.

At **21:46 UTC** the offline deliverable/artifact autopsy artifact was refreshed
in place at `research/out/ple-deliverable-autopsy.json` alongside its markdown
companion. The canonical evidence artifact now covers **18 trials**, **17**
with captured instructions, and **12** with locally analyzable artifact content;
the older 14-trial/8-artifact count earlier in this log is historical context,
not the current artifact state. This refresh was offline evidence organization
only — no model calls or spend.

### Harness v2.20-v2.21 evidence-quality hardening — 2026-12-13

Two small deterministic-validation hardening commits landed while the DeepSeek
autopsy was underway. Harness v2.20 (`c2c9029`) prevents negated requirements
such as "no blank or placeholder cells" from being misclassified as explicit
placeholder content. Harness v2.21 (`c52f607`) tightens evidence-ledger quality:
pass rows now need traceable project-source citations plus artifact or
quantitative payload rather than circular references to the deliverable being
justified, and calculation rows that merely say "see report" without method,
inputs, or computed results are rejected when they dominate the ledger.
Harness v2.22 (`c4c20fe`) then addressed the DeepSeek duplication autopsy: if
declared deliverables already exist before the worker phase, the worker is
explicitly instructed to machine-parse and audit them, preserve valid content,
and surgically repair defects rather than independently reproduce them. Harness
v2.23 (`8ccb435`) adds `PLE_HARNESS_BUDGET_SEC=3600` to `submission.yaml`, so
dev artifact generation now uses the intended one-hour planner/worker/verifier
allocation instead of silently inheriting the full six-hour task limit. The
PLE-focused offline suite passes **205/205** after these changes. The completed
DeepSeek wind validation had already exercised the one-hour budget through a
v2.19-child artifact commit; the broader export below exercises the v2.22
reuse/evidence controls directly rather than spending on another single-task
control first.

### DeepSeek v2.22 28-task artifact-export run launched — 2026-12-13

Following the completed wind validation, the owner-approved broad artifact
export started on `ple-runner` at **22:08 UTC** as
`/root/ple/runs/nebius-deepseek-v222-dev28-60346b9`. It covers the **28
catalog tasks other than `wind-diaphragm-shear`**; the separately completed
wind run is intended to supply the 29th artifact through the official kit
exporter/merge path if validation accepts it. The artifact-generation harness
is commit **`60346b9`**, a clean child of Harness v2.22 (`c4c20fe`) that changes
only `submission.yaml` to `openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017`,
`model_base_url: https://api.tokenfactory.nebius.com/v1`, and
`PLE_HARNESS_BUDGET_SEC=3600`. The exact commit has been fetched back into the
local harness repository under the artifact-v222 ref for provenance. This is a
documented successive-version artifact set: wind comes from the v2.19-child
`d59041e`, while the remaining tasks are intended to come from the v2.22-child
`60346b9`; final artifacts must still be merged only through
`uv run python -m kit artifacts <submission-dir> --from <run-dir>`.

Spending controls are explicit: cache-aware hard cap **$35.00** at Nebius list
rates (**$0.30/M input, $0.006/M cached input, $1.20/M output**), 30-second
watcher polling, and a separate disk watcher. The judge is independent direct
Nebius `openai/gpt-oss-120b`; unlike harness calls, those direct judge calls
are not yet in exact per-call watcher accounting, so the run record must
reserve/document judge spend separately. The local port-4001 proxy has since
been upgraded with the sanitized `usage_jsonl` callback for future runs, but
this already-launched export does not use it. At **22:17 UTC** the run was
still in the Hugging Face task-download phase (about 69% of 30,164 files, with
429 retries), had **zero model tokens and zero model cost**, and the runner had
about **164 GiB free**. No artifact quality or completion result should be
inferred yet.

### 28-task export attempt died in task download — 2026-12-13

The export did not reach a model call. The run log is dominated by Hugging Face
**HTTP 429** retries against the `cff3e546812e…` task revision; the evaluator
exited at **23:22 UTC** without writing `results.json`. The budget watcher's
final reconciliation is **`total_usd=0.000000`, 0 completed trials**, so the
attempt cost nothing in model spend. The run directory retains a partially
populated `tasks/` tree, and `~/.cache/plebench/tasks` now holds most of the
30,164 files; a retry should resume from that cache rather than redownload
everything. The failure is download pacing/rate limiting, not a harness or
model result. The owner approved a retry, which relaunched at **23:38 UTC** as
`/root/ple/runs/nebius-deepseek-v222-dev28-retry` (eval `PID 963091`) with the
same 28-task set, Harness commit `60346b9`, independent `openai/gpt-oss-120b`
judge, **$35** cap and a **15 GiB** disk floor. It reuses the partial task
cache; no model spend occurred during the retry's download/image-build phase.

By **2026-12-14 00:25 UTC**, the retry had entered actual model execution on
the first serial task, `data-hall-mep-routing`: Harbor reported **1 running /
27 pending / 0 completed**. Exact harness usage was still small —
**464,100 input / 378,624 cache-read / 35,116 output tokens**, or about
**$0.0701** inflight at cache-rate list prices — and the runner had about
**60 GiB free**. No task artifact, score, or completion result exists yet.

### 28-task DeepSeek artifact export completed — 2026-12-16 status checkpoint

The stale 2026-12-14 note above is superseded. The retry run
`/root/ple/runs/nebius-deepseek-v222-dev28-retry` completed at
**2026-12-15 00:23:56 UTC**, eight days before the planned T3 full-benchmark
window. It measured all **28** non-wind catalog tasks with Harness commit
`60346b9ece53eac26ad66d2b5ebc889113c1dda0` (the v2.22-child artifact
configuration), direct Nebius
`openai-compatible/deepseek-ai/DeepSeek-V4.1-Flash-1017`, independent direct
Nebius `openai/gpt-oss-120b` judging, and `PLE_HARNESS_BUDGET_SEC=3600`.
Exactly reconciled harness-side spend was **$22.391307** against the approved
**$35** cap: **533,338,701 input**, **496,373,504 cached-input**, and
**6,936,256 output** tokens. Direct judge calls remain outside that exact
watcher total and must be reserved/documented separately. The compact local
evidence bundle is `research/out/ple-v222-dev28-artifact-export/`; the raw run
remains on `ple-runner`.

Scores on the 28-task run: mean **0.350964**; zero scores only on
`data-hall-mep-routing`, `data-hall-mep-routing-offset`, and
`data-center-site-model`; strongest results were
`emergency-spillway-check` **1.000**, `landscape-sheet-revision` **0.883117**,
`fire-test-validation-memo` **0.745192**, `fire-solve-convergence`
**0.728682**, and `pre-application-capacity-response` **0.589744**. Combining
those 28 with the separately completed official wind artifact
(`wind-diaphragm-shear` **0.161905**, Harness commit `d59041e`) gives current
29-task artifact evidence of:

| metric | value |
|---|---:|
| raw 29-task mean | **0.344445** |
| hidden-weighted proxy | **0.331659** |
| Mechanical domain mean (hidden weight 23/56) | **0.321081** |
| Electrical domain mean (hidden weight 18/56) | **0.331935** |
| Civil domain mean (hidden weight 9/56) | **0.426145** |
| Structural domain mean (hidden weight 6/56) | **0.229650** |
| cache-rate artifact-generation cost incl. wind, excluding unmeasured judge calls | **approximately $23.151** |
| mean wall time per measured task | **48.4 min** |

`kit artifacts --json` now reports the artifact tree as accepted, with **28 ok
/ 1 empty / 0 refused / 0 missing**, about **168.68 MiB** of grader-readable
payload and no file over the per-file limit. The one empty task is
`data-center-site-model`: its folder contains only `final_message.md` and
`trajectory.json`, no `files/` payload readable by the IFC grader. The one
warning is wind's earlier-harness provenance. Staff has explicitly said
successive-version artifact provenance is acceptable when documented, so the
current recommendation is to **document wind rather than pay to rerun it solely
to remove that warning**. The artifacts remain uncommitted in the remote
harness repository pending the remaining validation/rerun decision.

The data-center failure is a decode/control failure rather than a normal
semantic zero. DeepSeek's planner produced a strong 37-criterion IFC plan, but
the max-reasoning worker repeatedly consumed the 32k completion budget without
emitting usable actions, never wrote `/tmp/ple_work/evidence.json` or
`calc_report.json`, never modified `submission/model.ifc`, and exhausted the
one-hour budget after 19 requests. It cost only **$0.387777** at cache rates
but emitted **311,055 output tokens** against just **239,542 input tokens** —
the clearest evidence that hidden reasoning/output allocation can starve the
artifact contract. Do **not** rerun this task unchanged. The harness already
supports `REASONING_EFFORT` and `MAX_OUTPUT_TOKENS`; a bounded rerun should use
an explicit decode control such as `REASONING_EFFORT=high` (matching the
frontier-Gemini default more closely) and requires separate owner approval
because it is paid inference.

Artifact hygiene scan: 622 artifact files / about 176.98 MB were scanned on the
runner for common provider-key patterns. There were no OpenAI-style, Google,
Hugging Face, Slack, or GitHub token hits. Four encrypted RSA private-key blocks
were found inside task-fixture `wiki_dump.sql` captures. They appear to be encrypted
scenario data inside `.apps_data`, not provider credentials; confirm and
document that false-positive class before submission rather than hand-editing
artifact payloads.

Current target decision: **provisional `google-cloud/gemini-4-hydrogen`** for
Pareto value, not yet final. Projecting the measured 29-task token envelopes
onto organizer-fixed Stage-2 prices gives approximate total/per-task costs of
**$149.82 / $5.17** for Hydrogen, **$299.64 / $10.33** for Neon, and
**$399.52 / $13.78** for Carbon/Opus. Hydrogen therefore sits inside its public
reference cost band, while Carbon is already above its public reference cost
before any behavioral difference. Neon remains the fallback if frontier access
shows a large quality lift. This is a token-envelope projection, not frontier
behavior evidence. The T2 frontier gate is still blocked: a read-only recheck
on 2026-12-16 showed both visible GCP billing accounts closed.

Updated critical path:

1. **Dec 16 (done, zero spend):** preserve compact run evidence locally, ingest
   the run into `research/data/ple-ledger.json`, refresh scorecard/figures,
   validate artifact counts/sizes/provenance, and update this campaign log.
2. **Dec 16–17:** decide whether to approve a bounded data-center decode-control
   rerun. Prior cache-rate cost for the failed task was **$0.387777**; propose a
   conservative hard cap of **$1.00** for one task, with no wind rerun unless a
   separate reason emerges. Do not start this without explicit approval.
3. **Dec 17–20:** complete artifact acceptance work — offline `--artifacts`
   regrade where cost is approved, final secret/size/provenance documentation,
   and commit the artifact-bearing harness only after validation. Judge/model
   cost for regrade or `kit check` is not pre-approved.
4. **Dec 18–22:** finish the writeup below 2,000 words using the refreshed
   ledger/figures; decide final `model_api`; document both generation and final
   target models exactly.
5. **Dec 23–29:** use the original T3 window for frontier validation/replicates
   or targeted harness fixes if access is resolved; the broad open-model
   artifact baseline is already complete, so do not repeat it by default.
6. **Jan 3:** 48-hour freeze begins. **Jan 5 23:59:59 UTC:** final deadline.

No PLE evaluation process is currently active on the runner, and no paid rerun
or final `kit check` has been started.

### Zero-spend progress recheck — 2026-12-18

This recheck started no model inference, regrade, `kit check`, or artifact rerun.
Canonical local paths were corrected in the campaign docs and PLE helper tooling:
the upstream kit is `~/Dev/research/ple`; the entry harness is
`~/Dev/research/ple-harness`.

Read-only Kaggle CLI state: `userHasEntered=True`, deadline **2027-01-05
23:59:59 UTC**, **325 teams**, no ranked score yet. Standard competition
submissions are empty, which is expected for the writeup/repo-style entry but
does not prove that the required Kaggle Writeup has been created or submitted.
Browser verification of the writeup page remains intentionally unrun.

Local harness state: `research/ple-harness` is clean at **`8ccb435` / v2.23**,
but it is **27 commits ahead** of the private GitHub `origin/master`. GitHub
still has master at **`82161c1` / v2.3**, pushed 2026-12-11; the
`artifact-nebius-deepseek-*` branches are not on GitHub. Do not treat the
post-v2.3 harness or artifact-generation commits as protected until they are
pushed through the authenticated owner account or otherwise backed up.

Runner state: `ple-runner` is up, with no eval, watcher, Harbor, or Docker
container processes active. Disk is tighter than the last checkpoint: **62 GiB
free / 81% used**. The 172 MiB artifact tree still exists only as uncommitted
`?? artifacts/` inside `/root/ple-harness-artifact-60346b9`; no validation,
rerun, regrade, or artifact-commit files have appeared since the 2026-12-15
completion/2026-12-16 evidence preservation. The raw artifact tree therefore
remains both uncommitted and concentrated on the remote runner.

Offline verification after the path corrections: the PLE unit suite passes
**205/205** with no skips when run through
`uv run --no-project --with openpyxl==3.1.5 --with pdfminer-six==20260107 python -m unittest discover -s research -p 'test_ple*.py' -v`.
Two caveats matter: the documented `research/.venv` is currently absent on this
Mac, and `ple-harness/requirements.txt` does not declare `pdfminer-six` or
`openpyxl`; review deliberately whether the final harness should declare those
parse dependencies before any future artifact/harness commit. Do not silently
change the submission harness while artifact provenance is unresolved.

Frontier access state: a read-only 2026-12-18 `gcloud billing accounts list`
recheck still shows both visible GCP billing accounts closed, so the Gemini/Vertex
frontier-validation gate remains blocked.

Writeup state: `docs/submission/ple-stage1-writeup.md` is approximately
**1,531 words in narrative sections 1–5** and **1,835 words including
metadata/checklist** by a rough local count, with **4 TBDs** remaining.
Figures 1–3 exist under `research/data/ple-figures/`.
The remaining gated decisions are unchanged: approve or reject the bounded
**$1** data-center decode-control rerun, decide whether to pay for offline
`--artifacts` regrade and final `kit check`, choose final `model_api`, protect
or push the harness/artifact commits, resolve repository visibility/GitHub App
access, and finish/submit the writeup.

### 2026-12-18 research synthesis and protection checkpoint

GitHub identity was switched back to `udirobert` (`gh auth switch --user
udirobert`). The private backup repository is confirmed as
`udirobert/ple-harness`, visibility `PRIVATE`, default branch `master`, with
master at v2.23 `8ccb435` and the full dev-artifact insurance branch
`artifact-backup/ple-v222-dev29` at
`2504187a01708c3689403c4fd4855d641f3ec89f`. That branch protects the 622-file /
about-168.78-MiB artifact tree inside the official 512-MiB/10,000-file ceiling,
but it is still not necessarily the final official submission commit.

A zero-spend rules/leaderboard/prior-art review changed the campaign priority:
`docs/PLE-STRATEGY.local.md` §20 is now the strategy of record. Key facts:

1. Final deadline remains **2027-01-05 23:59 UTC**; target first complete
   submission is **2027-01-02**, feature freeze **2027-01-03**.
2. Staff explicitly confirmed the artifact-generation allowance: local/open or
   personal-API models may generate committed dev artifacts; `model_api` may be
   switched to the sponsored Stage-2 target afterward; documented successive
   harness versions and null manifest tree warnings are acceptable. This means
   the existing DeepSeek/Nebius artifact set is legally useful and a full
   frontier regeneration is unnecessary.
3. The writeup instructions explicitly name a root `harness.py`; the current
   submission repo does not have one. Add a thin compatibility shim before the
   final SHA even though `serve.py` remains the executable entrypoint.
4. The live hidden-test leaderboard matrix makes **Gemini 4 Neon** the default
   prize lane: Neon/Hermes **0.525 @ $18.13/task**, Neon/Claude Code
   **0.519 @ $10.71**, Neon/agy **0.507 @ $10.13**. Opus 5.5's best lanes are
   lower-scoring and/or costlier; Carbon/agy **0.468 @ $7.16** is the best
   fallback; Hydrogen is an efficiency probe rather than the first-place lane.
5. Hidden discipline decomposition matters: mechanical+electrical are 73.2% of
   hidden mass. Neon/Claude Code leads mechanical (**0.472**) and is strong in
   electrical (**0.472**); Opus/Hermes leads electrical (**0.490**);
   Neon/OpenHands leads civil (**0.782**); Opus/OpenHands leads structural
   (**0.576**). The design target is therefore not a generic agent tournament —
   it is mechanical/electrical hard-constraint closure on a Neon substrate.
6. The PLE paper's failure analysis says 23.2% of runs score zero; among zeros,
   70.4% deliver files the grader scores zero. Even the strongest reference
   satisfies most constraints but only about 41.3% of items satisfy every hard
   constraint. Winning work should prioritize executable second-method checking,
   constraint-complete candidate search, and objective optimization over more
   surface lint.
7. Public prior art (notably PE-VeriFlow) already claims deterministic cold-read
   artifact verification, document precedence, independent cross-solve, and
   bounded remediation. Our differentiation must be measured constraint coverage,
   candidate optimization, cost/time scaling, and honest negative results — not
   merely “we validate artifacts.”
8. Reasoning effort is an unresolved compatibility risk: staff says Neon/Hydrogen
   default to `xhigh`, while the kit proxy/docs still treat `high` as Gemini's
   maximum and map `xhigh` down. Current plan-verify explicitly sends `high`.
   The deliberate design should omit effort unless configured, then validate the
   evaluation/proxy behavior with a tiny probe.
9. Frontier access remains unfunded. SandBase metadata works but had a negative
   organization balance; OpenRouter lists the exact frontier models but has zero
   credits and prior preflights failed; native Gemini/Anthropic keys return 401;
   visible GCP billing accounts are closed. A confident prize lane requires the
   user to fund SandBase or OpenRouter. Recommended initial hard cap: **$150**
   for compatibility smoke plus a small substrate/wrapper screen. If no access
   exists by **2026-12-22**, stop waiting, choose stock/minimally modified
   agy-Neon from public evidence, and shift the calendar to compliance/writeup.
10. Small paid artifact/compliance actions still need explicit approval:
    data-center decode-control rerun <= **$1**, plus offline `--artifacts`
    regrade and final `kit check` inside a combined **$10-15** microbudget.

### 2026-12-18 compatibility, artifact-candidate, and offline-regrade checkpoint

Owner decisions after the strategy reset: use neon.com AI Gateway as the first
frontier funding path; approve artifact/compliance validation inside a combined
**$10-15** hard cap; do not treat the separate <=**$1** data-center decode-control
rerun as approved; if no frontier measurement becomes possible, use current
**plan-verify + Neon** rather than switching wholesale to stock agy/Hermes.

Zero-cost compatibility work is complete in `ple-harness` commit **`dbbb034`**
(`harness.py` root shim plus deliberate reasoning-effort omission). Tieout's
positive-control suite passed 149/149 when that change was made. The immutable
artifact-bearing merge candidate is now protected on private
`udirobert/ple-harness`:

- `artifact-candidate/ple-v223-dbbb034-dev29` =
  **`03f76ba35823258dcc5c302664672b767433f535`**, merging compatibility-fixed
  harness `dbbb034` with artifact backup `2504187`;
- `artifact-candidate/ple-v223-neon-dev29` =
  **`c365a1268188afbdbff606b1fed7d2751f5931c3`**, a metadata-only descendant
  declaring `model_api: google-cloud/gemini-4-neon`;
- both preserve artifact tree digest
  **`939e0fbf102ee582ca9f841b15618e8704cc5508`**, exactly matching the backup.
  These are pre-final candidates, not the final submission SHA, because Neon
  compatibility and the data-center decision remain open.

The first offline `--artifacts` regrade attempt exposed an infrastructure hazard:
Harbor rebuilt large task images because staged task copies receive fresh build
contexts, dropping runner free disk from about 62 GiB to 25 GiB before the run
was deliberately stopped. The fix is `research/ple_regrade_prebuilt.py`, copied
to the runner as `eval/ple_regrade_prebuilt.py`: it reuses exact
content-addressed cached `plebench-task-*` images where present and fails closed
if the staged `task.toml` cannot be updated. Its unit tests pass, and a one-task
`engineers-estimate-check` smoke exactly reproduced **0.086957** in 75 seconds
with flat disk.

The full prebuilt-image regrade then completed on 2026-12-18 at 20:02 UTC:
**29/29 rows measured**, raw mean **0.328109** versus generation-time claimed
**0.344445**, hidden-weighted full-dev proxy **0.312144** versus **0.331659**.
The run took about 48 minutes serially, cost an estimated **$0.12-0.13** in
judge usage at list/upper-bound rates, and ended with runner disk stable at
about **68 GiB free**. Compact evidence is committed locally under
`research/data/ple-regrade-20261218/`; the bulky 1.4 GiB verifier working tree
remains only on the runner for now.

Interpretation is important:

1. Replay infrastructure is valid. Every usable deterministic checks task
   reproduced exactly (**11/11**; `data-center-site-model` remained the known
   empty zero). Checks-judge was also nearly stable (**2/3 exact**, one
   +0.0125 change).
2. Rubric judging is the variance surface: **6/14 exact**, **8/14 changed**,
   net -0.486243 task-points across the 14 tasks. Largest movements:
   `fire-solve-convergence` **0.729→0.426**, `emergency-spillway-check`
   **1.000→0.730**, `footing-settlement-verification` **0.306→0.548**, and
   `shoring-design-verification` **0.443→0.254**.
3. Manual comparison found the consequential rendered evidence identical; the
   only byte differences in auxiliary comments/style metadata were random
   temporary paths. Thus the movement is judge strictness/stochasticity, not
   artifact mutation. In fire, several originally credited items are not in fact
   direct statements in the memo (for example compass-vector correction,
   six-patch coverage, no-contingency, and no-overhead statements), so the lower
   replay is plausibly the stricter/more accurate audit. In footing, the replay
   correctly credited explicit statements the first judge missed.
4. Actionable lesson: deliverables need direct rubric-salient statements, not
   merely nearby inferential evidence. This is now a central failure class in
   the writeup and a candidate harness-verifier tightening experiment.

A second judged-task-only offline replicate was launched at 20:06 UTC over the
17 rubric/checks-judge tasks (`--trials 2 --attempts 1`) inside the same
approved microbudget. It is intended to produce a three-sample view together
with generation-time grading and the first replay; it is not frontier inference
and does not mutate artifacts. Compact evidence should be copied back when it
finishes.

Secret-review closure: the only PEM strings in the artifact tree are encrypted
Wiki.js fixture certificate keys inside captured application state — four files
but only two unique encrypted blocks, both `Proc-Type: 4,ENCRYPTED`. They are
scenario/application data and an expected warning class, not provider
credentials; do not hand-edit them out of artifact payloads.

Remaining owner-gated critical path is unchanged but sharper:

1. Create/fund the neon.com AI Gateway credential in the browser console and
   place it only in `/root/.ple-neon.env` on the runner; then run the tiny
   proxy preflight before any representative Neon task.
2. Decide the <=**$1** data-center decode-control rerun separately.
3. After the variance replicate and Neon preflight, freeze the final artifact-
   bearing SHA, run final `kit check`, resolve repository visibility/GitHub App,
   and submit the writeup before the 2027-01-02 target rather than the deadline.

### 2026-12-18 final-message evidence-brief correction

Inspection of the task grader contract showed why several rubric outcomes are
so sensitive: for rendering-bound rubric tasks the judge input deliberately
includes `FINAL_MESSAGE.md` before the rendered deliverable. Existing
plan-verify final messages often spent that high-salience space on ledger
repair, lint counts, and process narration rather than the engineering result.
Harness v2.24 **`6f4c2599042e2c4be970f59b1b41133efcb4d5ef`** therefore changes
the worker closeout contract: the final reply must be a concise engineering
evidence brief with governing conclusions, units, explicit negative/scope
findings, MCP actions, and deliverable section/page locators, not a process
log. This is a quality hypothesis grounded in the replay evidence; it is not
yet a measured frontier improvement. Tieout's harness positive-control suite
passes **149/149** under the documented `openpyxl==3.1.5` +
`pdfminer-six==20260107` test environment, and the new prompt requirement is
pinned in `research/test_ple_harness_v2.py`.

The v2.24 branch is protected on private `udirobert/ple-harness` master.
Immutable artifact-bearing candidates now exist without mutating any payload:

- `artifact-candidate/ple-v224-6f4c259-dev29` =
  **`7001528df628bbf01df91b169e364b73e3356980`**;
- `artifact-candidate/ple-v224-neon-dev29` =
  **`cd79f6b914991fedff4fc680d8b5a933c9ddb889`**, differing only in
  `model_api: google-cloud/gemini-4-neon`;
- both preserve artifact tree digest
  **`939e0fbf102ee582ca9f841b15618e8704cc5508`** exactly.

Choose v2.23 versus v2.24 only after validation or an explicit schedule-risk
decision; do not silently conflate the artifact-generation harness with either
final candidate.

### 2026-12-18 exact v2.24 Neon candidate zero-spend compliance validation

The exact Git object for provisional Neon candidate
**`cd79f6b914991fedff4fc680d8b5a933c9ddb889`** was streamed with `git archive`
to `/root/ple-harness-candidate-cd79f6b` on the runner — no payload rebuild or
hand edit — and checked with the current kit:

- `kit validate`: **ok** — `plan-verify`, `google-cloud/gemini-4-neon`, egress
  `none`;
- `kit artifacts --json`: **accepted**, zero top-level problems/warnings,
  **28 ok / 1 empty / 0 refused / 0 missing**; the only empty task remains
  `data-center-site-model` and its artifact problem is still the known zero-score
  payload gap, not a new compliance failure;
- `kit build`: **pass**, bundle **115 MiB** in 23 s, serve image
  `plebench-serve:6fd29f1304d824d5`;
- inside that exact image, `py_compile` passed for `serve.py`, `harness.py`,
  and `taskbridge.py`; with dummy model environment variables and no model
  call, the server reached `listening on 8765` before the deliberate five-second
  timeout.

Evidence is copied to `research/data/ple-final-candidate-cd79f6b/`. This closes
the zero-cost candidate validation layer only. It is **not** `kit check`: the
official model-probe/listen/smoke/MCP sequence still requires the Neon credential
or an explicit fallback decision. The writeup's concise lineage-comparison table
was also filled from ledger records rather than left as a fabricated ablation.

### 2026-12-18 data-center decode-control rerun prepared, not started

No paid inference was run. A dedicated artifact-generation branch is ready for
the separate owner decision: **`3c4ad71`** on
`artifact-nebius-deepseek-v224-dc-control`, a child of v2.24 that changes only
`submission.yaml` to direct-Nebius DeepSeek plus `REASONING_EFFORT: "high"`.
It is protected on private `udirobert/ple-harness` and extracted at
`ple-runner:/root/ple-harness-dc-control-3c4ad71` (240 KiB, no artifact
payload). `kit validate` returns ok with the expected local-only notice for an
`openai-compatible` artifact-generation model; small evidence files are in
`research/data/ple-dc-control-3c4ad71/`.

The decision value is unusually clear: `data-center-site-model` is deterministic
Civil evidence and currently empty/zero. A perfect replacement would add at most
**+0.034483** raw mean and **+0.017857** hidden-weighted proxy (one of nine dev
Civil tasks; Civil carries 9/56 hidden mass), while the hard cost cap is
**$1.00** and the prior failed attempt cost **$0.387777**. Partial credit is
unknown; the decode starvation may recur. The existing artifact tree is immutable
in Git, so the experiment cannot overwrite evidence unless the official exporter
output is deliberately merged afterward.

Prepared command template — **do not run until the owner explicitly approves the
paid rerun**:

```bash
cd /root/ple
out=/root/ple/runs/nebius-deepseek-v224-dc-control-3c4ad71
setsid uv run python eval/run.py /root/ple-harness-dc-control-3c4ad71 \
  --tasks data-center-site-model --trials 1 --attempts 1 \
  --env-file /root/.ple-nebius-direct.env --out "$out" \
  >/root/ple-dc-control-3c4ad71-eval.log 2>&1 &
pid=$!
# Must print the same pid before the watcher starts; otherwise stop and do not watch.
ps -o pgid= -p "$pid"
python3 /root/ple/ple_budget_watch.py --pid "$pid" --run-dir "$out" \
  --cap-usd 1.00 --input-price-per-million 0.30 \
  --cached-input-price-per-million 0.006 --output-price-per-million 1.20 \
  --log /root/ple-dc-control-3c4ad71-budget.log --poll-sec 30 \
  >/root/ple-dc-control-3c4ad71-watch.out 2>&1 &
wait "$pid"
```

`setsid` is intentional: `ple_budget_watch.py` treats the watched pid as the
process-group id. The task is deterministic `checks`, so no judge spend is
expected inside the cap.

### 2026-12-18 judged-variance replicate closure

The judged-task-only replicate completed at 20:28 UTC: **17/17** rubric/checks-judge
rows measured, no unmeasured rows, in about 22 minutes. It adds a second offline
judge sample to the generation-time sample and first full replay. Compact evidence
is now under `research/data/ple-regrade-20261218/` including original and replay
criterion-level grade JSONs, score-level reports, pairwise flip reports, stability
analysis, and full-dev hybrid estimates.

Key score results:

| sample/estimate | judged-17 mean | raw 29 mean | hidden-weighted proxy |
|---|---:|---:|---:|
| generation-time + separate wind | 0.464622 | **0.344445** | **0.331659** |
| first full offline replay | 0.436755 | **0.328109** | **0.312144** |
| second judged replay, hybrid full-dev estimate | 0.460585 | **0.342078** | **0.325632** |
| mean of three judge samples, hybrid estimate | 0.453987 | **0.338210** | **0.323145** |

The hybrid construction is justified because every usable deterministic checks
task reproduced exactly; it substitutes only the 17 judged rows and holds the 12
nonjudged rows fixed. Interpretation: the first replay's low mean was not a new
artifact-quality measurement. The defensible current local estimate is a range,
roughly **0.328–0.344 raw / 0.312–0.332 hidden-weighted**, centered near
**0.338 / 0.323** under three local `gpt-oss` judge samples. This is not evidence
about the official hidden Claude Opus judge.

Criterion-level analysis is more actionable than the means:

- across 323 portable-rubric criterion decisions sampled three times,
  **195 always passed**, **89 always failed**, and **39 were mixed**;
- mixed criteria are **12.1%** of count but **16.2%** of weight;
- pairwise samples flip 24–28 decisions and 121–133 weighted points;
- instability concentrates in `fire-solve-convergence` (11 mixed criteria),
  `fill-compaction-acceptance` (8), and `shoring-design-verification` (7);
- manual examples include both pure recognition error (a direct footing
  hold/delay statement missed in one sample) and legitimate strictness (missing
  direct fire statements about patch count, compass-vector correctness, overhead,
  and contingency). The design lesson remains explicit, redundant, locator-rich
  engineering communication rather than inferential evidence.

Cost closure: all 49 logged validation judge calls, including the aborted first
regrade attempt and one smoke, cost **$0.295243** at list/upper-bound rates
(**$0.198259** cache-rate estimate). The completed full replay plus second judged
replicate alone cost **$0.268562** upper / **$0.171629** cache-rate. This is far
below the approved **$10–15** validation cap; no frontier inference and no
data-center rerun has started. The runner ended stable at about **67 GiB** free.

### 2026-12-18 final presentation assets refreshed, no inference spend

The Stage-1 presentation layer is now aligned with the v2.24 candidate and the
variance evidence; no model inference or paid validation was run. Canonical
assets in `research/data/ple-figures/` were regenerated and visually inspected:

- Figure 1 now says **Harness Architecture v2.24** and records the
  evidence-brief final-message contract;
- Figure 2 uses the current public hidden-reference lanes (Neon/Hermes
  **0.525**, Neon/Claude Code **0.519**, Neon/agy **0.507**, Opus/OpenHands
  **0.486**, Carbon/agy **0.468**, Hydrogen lanes **0.437/0.430**) and plots
  measured local runs against a consistent Gemini-4-Neon projection of the same
  token envelope rather than mixing open-model invoice prices with sponsor
  prices;
- Figure 3 now shows three-local-judge-sample means with min/max whiskers where
  judge-sensitive, while deterministic rows remain exact;
- a media-gallery cover was generated at
  `research/data/ple-figures/cover.png` (1200×630, 8-bit PNG, about 71 KiB)
  with reproducible SVG source `cover.svg` and generator
  `research/ple_cover.py`; high-resolution PNG renderings of all three required
  figures were also exported for Kaggle upload compatibility.

The writeup is compressed to **1,892 regex-counted words**
(**1,773 whitespace-separated**) before the internal checklist section. After
rechecking the official rubric, Section 3 now includes a concrete
`wind-diaphragm-shear` trajectory-versus-licensed-engineer walkthrough and
Section 4 explicitly states the control-plane plateau/headroom interpretation.
The checklist is explicitly marked as not part of the Kaggle paste body, leaving
only the final submission SHA as the single deliberate TBD. Figure-generator defaults are now
path-independent under both repository-root and `research/` working directories.
The full local suite passed **356 tests / 0 failures / 4 skips** in the
documented `openpyxl==3.1.5` + `pdfminer-six==20260107` environment.
This closes presentation readiness, not official validation: `kit check`,
Neon credentials, the data-center rerun decision, repository visibility, and
Kaggle upload remain open.

### 2026-12-18 git-backed final-check path prepared, still no model spend

A compliance-relevant operational defect in the earlier validation setup is now
corrected: `/root/ple-harness-candidate-cd79f6b` was an archive-only extraction,
but `kit check` evaluates committed Git state and artifact committedness. The
candidate branch was therefore copied into the runner's existing harness object
repository and locally cloned to **`/root/ple-harness-check-cd79f6b`**. That
checkout is exactly `cd79f6b914991fedff4fc680d8b5a933c9ddb889`, has an empty
`git status --porcelain`, contains root `submission.yaml`, `serve.py`,
`harness.py`, `LICENSE`, and committed `artifacts/`, and passes zero-spend
`kit validate` plus `kit artifacts` (**28 ok / 1 empty / 0 refused / 0
missing**). Evidence is in `research/data/ple-final-candidate-cd79f6b/` as
`ple-candidate-cd79f6b-gitbacked-*`; runner disk remained about **66 GiB** free.

The final validation runbook is now explicit in
`docs/submission/ple-artifact-reproduction-checklist.md`: use proxy port **4002**
because 4000/4001 are occupied, run the two tiny endpoint probes only after
`/root/.ple-neon.env` exists, and only then run model-connected
`uv run python -m kit check /root/ple-harness-check-cd79f6b`. No Neon credential
was present and no model-connected check or paid inference was started.

### 2026-12-18 data-center decode-control negative result and model probes

The owner-approved bounded data-center rerun sequence first falsified the
original DeepSeek decode-control hypothesis. The archive-only v2.24 control was
stopped almost immediately because it could not produce correct Git provenance;
its measured cost was **$0.017738**. The git-backed v2.24 control at `3c4ad71`
then reproduced the failure cleanly: no workspace writes, cancellation after
504 s, **130,326 input / 99,328 cached / 98,051 output** tokens, final
reconciled cost **$0.127557**. Harness v2.25 (`256398d`) added the explicit
sub-16k-character chunked-write instruction, but the git-backed rerun still
showed exact/near-exact 32k completion-budget exhaustion before useful tool
emission. It was stopped after 553 s with no evidence, calculation, or candidate
writes beyond the pre-indexed workspace extraction: **133,933 input / 102,784
cached / 127,655 output** tokens, final reconciled cost **$0.163147**. The three
cancelled rerun attempts therefore cost **$0.308442** in total and established
that prompt-level chunking alone does not bind when hidden reasoning consumes
the completion allocation.

A small direct-probe matrix on the real data-center prompt (about 24.5k input
characters, saved in `research/data/ple-dc-decode-probes-20261218/`) isolated
the model/controller interaction for less than about **$0.10** conservatively:

- DeepSeek V4.1 Flash `low` and `high` each consumed the full 12k completion
  probe budget as reasoning and emitted no tool call. `none` emitted immediate
  tool calls on simple prompts, but on the realistic IFC-generator prompt the
  response again exhausted the cap before usable script content; adding
  `chat_template_kwargs: {"thinking": false}` did not change that behavior.
  The v2.26 `REASONING_EFFORT: "none"` branch (`e36d004`) was therefore
  protected for provenance but **not launched**.
- GLM-5.3-Flash default/`none`/low consumed the full 4k or 8k probe budgets as
  reasoning (`reasoning_tokens` equaled completion tokens) and emitted no tool
  call. This is consistent with the upstream note that GLM-5.3-Flash has no
  reasoning-off level; it is not a decode-compatible cheap artifact generator
  for this task shape.
- Nebius `openai/gpt-oss-120b` was the only probed cheap model that reliably
  emitted a complete generator-script tool call on the realistic prompt. At
  `reasoning_effort=low` it used **2,592** completion tokens and produced a
  **7,440-character** syntactically valid Python script. At `medium` it used
  **5,897** completion tokens and produced a more detailed **10,571-character**
  script, although that one-shot script still had a syntax error — exactly the
  kind of defect the iterative harness worker can compile and repair. `high`
  consumed the full 8k probe budget as reasoning and emitted no tool call.

This evidence motivated Harness v2.27 artifact-generation branch
**`ccd790e` (`artifact-nebius-gptoss-v227-dc-medium`)**: direct Nebius
`openai/gpt-oss-120b`, `REASONING_EFFORT: "medium"`, and
`MAX_OUTPUT_TOKENS: "8000"` on top of the v2.25 chunked-write worker contract.
This is strictly an artifact-generation experiment; the final submission target
remains Gemini Neon. The branch is protected on private `udirobert/ple-harness`
and in the runner object repository, cloned cleanly at
`/root/ple-harness-dc-gptoss-git-ccd790e`, and passes zero-spend `kit validate`
with the expected local-only openai-compatible notice.

At **22:30 UTC** the bounded v2.27 data-center run started at
`/root/ple/runs/nebius-gptoss-v227-dc-medium-ccd790e` under a **$0.45** hard
watcher cap using exact Nebius gpt-oss list rates (**$0.15/M input, $0.10/M
cached input, $0.60/M output**). It completed officially in **211 s** for
**$0.242360** — far below cap — with **1,961,628 input / 1,840,080 cached /
66,867 output** tokens and no decode starvation. This is the first control
result: the decode failure is solvable. The run wrote and captured a real
**9,596-byte** `submission/model.ifc` (`sha256
2c4a7a95d0188680ccd567f235425c39d0573a59dbd7ff408c7642bb76e36c84`) and the
official deterministic verifier returned a measured row rather than an
unmeasured cancellation. However the score remained **0.0** because the IFC
hard gate failed: `IFC_INVALID / file:parse_error` (`parser crashed (signal
11)`). Compact evidence is in `research/data/ple-dc-gptoss-v227-ccd790e/`.

The autopsy also exposed two harness control-plane defects independent of model
quality. First, gpt-oss incorrectly declared `/tmp/ple_work/evidence.json` as
a deliverable, so deterministic ledger-quality lint consumed repair rounds
before the actual IFC artifact was verified. Second, both planner and worker
substituted domain-intuitive IFC entities/property names instead of treating
`docs/example.ifc` as the authoritative serialization skeleton; the verifier
correctly caught the initially empty model, but the final repaired file was
produced only at the end of the fix-round budget and never received another
internal review before the official parse failure. Harness v2.28 (`68970ea`,
`artifact-nebius-gptoss-v228-dc-template`) therefore makes two general fixes:
scratch paths under `/tmp/ple_work` are no longer accepted as declared
deliverables, and planner/worker instructions require shipped machine-readable
examples to control entity/property names, argument ordering, relationship
patterns, quoting, and schema idioms. The regression test
`test_scratch_paths_are_not_declared_deliverables` passes locally.

At **22:43 UTC** one final bounded v2.28 attempt started at
`/root/ple/runs/nebius-gptoss-v228-dc-template-68970ea` under a **$0.25** hard
cap. The 30-second watcher poll crossed the cap between samples and sent SIGINT
at **$0.289346**, just as the agent phase completed; the evaluator nevertheless
continued through verification and produced a complete measured row in **223
s**. No further inference was charged after the interrupt. Exact usage was
**2,450,619 input / 2,345,504 cached / 65,047 output** tokens. The run wrote a
**10,451-byte** `model.ifc` (`sha256
9439d5b8f841767a689a4f9c05220ccea1d5c112dcedfe56a3d4ccf8f4e0ce70`) but again
scored **0.0** with `IFC_INVALID / file:parse_error` (`parser crashed (signal
11)`). Compact evidence is in `research/data/ple-dc-gptoss-v228-68970ea/`.
Controlled reruns therefore cost **$0.840148** in total; even with the
conservative sub-$0.10 direct-probe allowance the campaign remains below the
owner-approved **$1.00**. No artifact replacement is justified: both measured
artifacts are hard-zero diagnostics, not improvements over the frozen final
candidate.

The v2.28 autopsy was more important than the rerun itself. Scratch filtering
worked only partly: `/tmp/ple_work` was no longer a declared deliverable, but
the deterministic lint still treated missing/imprecise internal evidence
ledgers as repair work. Rounds 0–5 were again dominated by ledger quality; the
verifier fixated on the planner's hallucinated evidence-ledger criterion and
never gave the final IFC a meaningful adversarial review. Meanwhile the actual
IFC contained obvious machine-checkable corruption: duplicate STEP entity ids,
literal `#{storey_id+1}` template lines, invalid root GUIDs, and zero-depth
extrusions. v2.27 had a different but equally checkable shape: `IFCPROPERTYSET`
arity 6 instead of 5, `IFCRELAGGREGATES` arity 5 instead of 6, and invalid root
GUIDs. Thus the cheap-model experiment isolated a harness validation gap, not
merely a model-capability gap.

Harness v2.29 is committed on master as **`7846826` (`harness v2.29: verify
artifacts before ledger repair`)** and protected on private GitHub plus the
runner object repository. It makes the control-loop correction explicit:
deterministic repair rounds are reserved for objective structural artifact
failures, while advisory ledger/semantic concerns go directly to the adversarial
verifier as untrusted context; structural repair prompts exclude advisory noise.
It also prevents planners from making `/tmp/ple_work` process ledgers into
deliverables or numbered criteria, keeps the template-oracle and chunked-write
instructions, and adds conservative IFC STEP lint for duplicate entity ids,
unexpanded template entities, known IFC4 arity violations, malformed root GUIDs,
zero-depth extrusions, and missing STEP terminators. Positive/negative offline
controls are sharp: the canonical `docs/example.ifc` passes cleanly, while the
real captured v2.27 and v2.28 artifacts are both flagged with exactly the
defect classes that preceded their official parser crashes. The focused lint,
control-loop, prompt, and path tests pass; the full PLE harness test file passes
**154/154**. This is a zero-cost master improvement, but it is **not yet** a
validated final-artifact revision: the artifact-bearing final candidate remains
v2.24 `cd79f6b` until a separate validation/freeze decision.

### Harness v2.29 artifact-bearing validation candidate prepared — 2026-12-18

Using Git plumbing only (no 172 MiB checkout or payload mutation), v2.29 master
`78468262eb35fc15299ecae73d96c74d7c59c580` was merged with the protected dev-29
artifact backup as **`6970092aa1a829b959c3bcf91debff96422ed144`** on
`artifact-candidate/ple-v229-7846826-dev29`. A metadata-only Neon descendant
**`36789bd235f2f40c82d9c8898a2c335a47e4c8c4`** now exists on
`artifact-candidate/ple-v229-neon-dev29`; it changes exactly one line to
`model_api: google-cloud/gemini-4-neon`. Both preserve artifact tree digest
`939e0fbf102ee582ca9f841b15618e8704cc5508` exactly and are protected on private
GitHub plus the runner object repository. Zero-spend validation of the Neon
candidate passes `kit validate` (`ok: plan-verify, google-cloud/gemini-4-neon`)
and `kit artifacts` remains **28 ok / 1 empty / 0 refused / 0 missing**, with the
expected harness-changed-after-artifact warning. Evidence is in
`research/data/ple-v229-candidate-36789bd/`. This is a prepared validation
candidate only; the frozen final candidate is still v2.24 Neon `cd79f6b` until
the v2.24/v2.29 Neon bakeoff or an explicit schedule-risk decision.

2026-12-19: [Public harness teardown and v2.30 offline controls](submission/ple-v230-research.md). No paid model run or candidate change. The revised writeup separates matched-task evidence from full-sweep coverage; the strict Neon probe tests the return leg before a full task.

Routing follow-up: both generators passed schema validation but collapsed placement coordinates by 1,000x. A read-only mesh experiment isolated the rack overlaps without changing the exports. See [routing evidence](submission/ple-v230-research.md#routing-failure-autopsy) and the [second-model budget proposal](submission/ple-v230-research.md#second-model-experiment). Only the two-task GLM pilot is approved and launched, with a shared $5 inference ceiling. The separate v2.30 geometry checker reproduced both rack-overlap counts in isolated replay and is not part of that pilot.

2026-12-19 GLM pilot closed: [routing autopsy and accounting](submission/ple-v230-research.md#pilot-outcome-stop-do-not-expand). Measured 0.0000, unchanged starter script; $1.150049 estimated or $2.983603 without cache discounts. The stop rule prevented the fire trial. No rerun or expansion. The experimental v2.30 Python lint now catches the explicit starter failure before verifier spend.
