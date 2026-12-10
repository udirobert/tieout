# Sponsor technology — Open Agent Hackathon 2026 wildcard entry

Written for the submission form's sponsor-tech explanation. Each section says
what was integrated, where it lives in the repo, and how it was verified. The
wildcard is scored on new work; everything below is on branch
`open-agent-2026` — the diff against `main` is the entry.

## Zetaris — federated read path for the judgment queue

**What it is.** The close package used to be one provider's export. It is now
three genuinely separate sources — `bank_feed`, `corvus_le_reference`,
`gl_movements` — federated under the `close_federation` Lightning database on
a real Zetaris instance (docker-compose bundle, installed on a Vultr host
22 Oct; reached over an SSH tunnel, JDBC :10000 / REST :3300).

**How it's integrated.** `harness/zetaris_client.py` speaks Lightning SQL
over the instance's REST API (`POST /api/proxy/sql-editor/sqls/run`) and is
**read-only by construction** — non-SELECT statements are refused before the
wire, the same structural stance as the withheld Seapoint write tools.
`query_close_source` joins the agent's toolset only when the instance answers
`SELECT 1`; the system prompt carries a live/offline block so the agent cannot
claim a federated read it doesn't have. Source SQL is in `zetaris/sql/`;
`scripts/export_close_sources.py` splits the package into the three feeds.
FILESTORE rejects local paths, so the bridge is a SeaweedFS container
(anonymous S3, nothing public) and `isS3BucketPublic` keeps credentials out
of the committed SQL.

**Verified.** `close_federation` registered under a close-keeper-scoped API
key; row counts verified 15 / 84 / 12 across the three tables; a live
`query_close_source` call returned federated rows. (The instance is
self-hosted; if it's down when you read this, the agent degrades honestly and
says so — that degrade path is itself tested.)

**A fourth source, deliberately heterogenous.** The bank feed turned out to
be DKK + EUR against a GBP reporting currency, so we registered **live FX
rates as a fourth source** — `FX_RATES`, three `CREATE LIGHTNING REST TABLE`s
against a date-indexed public rates API (`@fawazahmed0/currency-api` on
jsDelivr), cached, flattened to `close_fx.fx_rates_eur`. The load-bearing
query restates every staging line in GBP at its value-date rate — one SELECT
that crosses object-storage CSVs and a live public REST API
(`zetaris/sql/close_sources_fx_*.sql`; verified output captured in
`docs/submission/zetaris-live-capture.json`, 15 rows, 26 Oct 2026). This is
the honest answer to "does this work outside one provider's export": the
judgment queue now reads three storage/transport types at once.

## Meterless — H-MEM as the governed-memory substrate

**What it is.** Meterless is an Apache-2.0 local-first context stack; we
integrated **H-MEM**, its three-tier memory engine (provenance, append-only
trust ledger, preview-first "sleep" consolidation), as the substrate under
close-keeper's governed memory.

**How it's integrated.** `harness/hmem/` vendors the reference engine
(`vendor/`, unmodified) plus a tenant-scoped `src/index.ts` and an HTTP
sidecar `src/server.ts` on :8737 — one HMEM instance per tenant, `x-tenant`
on every call. `harness/hmem_client.py` is the only Python path in;
`MemoryStore(path, hmem=...)` keeps SQLite as the system of record for the
correction → propose → validate → activate lifecycle, and the engine adds
what SQLite does not: hybrid-scored **recall** on `suggest` (advisory
evidence, never the decision), layered **promotion** on activation, and
`superseded` marking on revoke — penalized in ranking, never deleted. The
engine's own append-only trust ledger independently logs every substrate
action, so governed memory now has **two audit trails that must agree**. The
agent opts in via `HMEM_SIDECAR_URL`/`CLOSE_KEEPER_HMEM`; a mismatched-tenant
client raises `CrossTenantWrite`; a dead sidecar degrades every operation to
pre-engine behaviour.

**Verified.** 13/13 on the engine's own conformance suite against our
`src/index.ts`. 68/68 project tests including 7 engine-seam tests. Live
end-to-end: the engine ledger logged create/promote/read/update alongside
the SQLite event trail. On 26 Oct a full Strands session ran with recall
live: the agent executed `record_correction` → `propose_rule` (rule
`051f5630`, status `candidate`, correctly inert pre-validation), then called
the engine-native ops — `list_memory_conflicts` and `memory_sleep_preview` —
and used the federated `query_close_source` path to corroborate the
correction against bank_feed narratives: both sponsors' tech inside one
agent action. (Meterless's other engines — World Model, Markovian, Scout,
Runtime — are not integrated; H-MEM is the fit for this product and we say
so rather than decorate the count.)

## Cursor — development environment

Per the hackathon's requirement that teams build in Cursor: the integration
work on this branch was developed with AI-assisted editors including Cursor
during the build window, and remaining polish on this entry is being done in
Cursor. We state this plainly rather than claim an all-Cursor build — parts
of the branch were built with other agent tooling, and the prior project
predates the window entirely (declared on the form).

## NVIDIA — Nemotron running the agent loop (exercised)

The agent loop's model is pluggable over OpenAI-compatible endpoints
(`CLOSE_KEEPER_BASE_URL` / `CLOSE_KEEPER_MODEL`). On 26 Oct we ran a full
agent session on **NVIDIA Nemotron 3 Ultra 550B** (`nvidia/nemotron-3-ultra-
550b-a55b:free` via OpenRouter's free tier): it drove the tie-out pipeline,
listed the exception queue, and produced a clean decision briefing — tool
calls, sequencing, and the honest "nothing was written" framing all held up
on the Nemotron model. NVIDIA's own `integrate.api.nvidia.com` endpoint works
through the same path; we used OpenRouter because no NVIDIA key was in this
build's keyring — stated plainly rather than claimed otherwise.
