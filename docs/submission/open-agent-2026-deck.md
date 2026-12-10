# Open Agent Hackathon 2026 — deck content

Wildcard [Tinkerer]: Bring Your Own Project. 10 slides. Rubric-weighted: Impact 30,
Technical 20, Innovation 15, Demo 15, Product & UX 10, Sponsor Tech 10 — Impact
leads, ties break on Impact. Paste-ready: one `##` per slide, bullets sized for
16:9. Speaker notes in `<!-‑ ->` where the number needs defending.

---

## 1 — close-keeper

**The agent that shows its refusals.**

Month-end close for the company with no controller. It reads the books through
federated sources, ties out what the evidence supports, and hands back only the
rows a human must decide — each with its evidence attached.

Wildcard [Tinkerer] entry · Open Agent Hackathon 2026
Built on tieout (pre-existing components declared on the form).

## 2 — The workflow it sits inside

Month end at a ~12-person company. Six steps, run tonight:

1. **Pull the data** — bank + invoices land in the ledger tool. Solved.
2. **Match invoice to bank** — rules/ML clear the clean majority. Solved by the
   provider, not by us.
3. **Work the unmatched list** — a person picks a GL code per row: *"what did we
   code it as last month?"* **The guess enters here — and nothing records that
   it was a guess.** The code becomes next month's pattern.
4. Post recurring journals — breaks often; not our scope.
5. Tie out balances — evidence is a folder of PDFs and one person's memory.
6. Package and approve — waits on a busy human. Median close: 6.0 days
   (APQC, Aug 2026, n=10,198).

**Step 3 is ours. The improvement is not speed — it is that a guess stops being
invisible.**

## 3 — What the agent does

- Reads the close package as **three genuinely separate sources** — bank feed,
  invoice reference, GL movements — through one federated query layer.
- Runs the tie-out pipeline: classify → generate → verify → repair ≤3 →
  **blank**. A cell that doesn't clear verification is not filled; it is routed.
- Surfaces the **judgment queue only**: cell, proposed value, reason, source
  rows. A human reviews 14 rows, not 2,664.
- Decisions write through **one governed path**: preview → evidence required →
  audit record returned.

## 4 — The number, measured

On a live pull of a real workspace (20 Oct 2026):

- **2,664** transactions read
- **14** could not be tied — the judgment queue
- **10 of 14 refused outright** — the evidence contradicted itself

Those are the cells it won't fill, with the rows that say why. Not a model
benchmark — an audit trail. That is the difference between an agent a fund
lets near a ledger and one it won't.

<!-‑ Numbers are counted off the 20 Oct live Seapoint pull. Fixture counts are
kept separate and labelled as fixture. -‑>

## 5 — Architecture: executor, evaluators, shared memory, trace

```
Finance professional ←—— only real decisions ——→ close-keeper (Strands loop)
        │                                                  │
   exception queue ←—— tieout pipeline —— governed tools ——┘
   (evidence model)    classify → generate → verify        │
                       → repair ≤3 → blank                 │
        │                                                  │
   ONE write path: apply_decisions → ledger first, then workbook
   Governed memory: record → propose → validate → activate → revoke
```

- **Executor + evaluator:** the verify→repair→blank loop; a cell the evaluator
  rejects routes to a human.
- **Governance evaluator:** a learned rule must pass a 7-case replay — positive,
  hard-negative, scope-boundary, conflict — zero regressions, before it can
  fire again.
- **Shared memory:** SQLite store (system of record) + H-MEM engine (hybrid
  recall on suggest — advisory evidence, never the decision).
- **Reasoning trace:** append-only decision ledger + the engine's trust ledger.
  Two trails that must agree.

## 6 — The write path is structural, not prompted

- Mutating provider tools are **withheld from the model** — never attached.
- The only way to change ledger data: a governed wrapper that **previews**
  (transaction → before → after), **refuses a confirmed write with no
  evidence**, and returns the provider's own audit `change_id`.
- Same stance on every new capability: the federated query tool is read-only
  **by construction** — non-SELECT statements are refused before the wire.
- Cedar policies (`close_keeper/policies/`) restate the gate at the
  AgentCore Gateway boundary: a compromised loop still cannot write a
  decision or activate a rule.

## 7 — The new work (what this entry adds)

Wildcard scores the new work; the branch is the diff.

**Zetaris — the judgment queue reads federated, across three storage
types.** `bank_feed`, `corvus_le_reference`, `gl_movements` are FILESTORE
CSVs in object storage; `fx_rates_eur` is a **live public REST API** — and
one SELECT crosses both, restating every staging line in GBP at its
value-date rate (verified output captured 26 Oct). FILESTORE via a SeaweedFS
bridge keeps credentials out of the SQL. `query_close_source` is a read-only
agent tool — non-SELECT refused before the wire.

**Meterless — H-MEM as the governed-memory substrate.** The Apache-2.0
engine vendored as a tenant-scoped TypeScript sidecar (`harness/hmem/`),
13/13 on its own conformance suite. SQLite stays the system of record; the
engine adds hybrid-scored recall on `suggest`, layered promotion on
activate, and `superseded` on revoke — penalized, never deleted. Its
independent trust ledger means the memory now has **two audit trails that
must agree**. A dead sidecar degrades every call to pre-engine behaviour.

## 8 — Sponsor technology

- **Zetaris:** federated read path — `harness/zetaris_client.py`,
  `zetaris/sql/`, `scripts/export_close_sources.py`. `close_federation` +
  three FILESTORE tables (15/84/12 rows verified) **plus `FX_RATES` — live
  FX over `CREATE LIGHTNING REST TABLE`**, with the cross-source GBP
  restatement join verified live.
- **Meterless:** H-MEM engine — `harness/hmem/` (vendor + tenant-scoped
  `src/index.ts` + HTTP sidecar on :8737), `harness/hmem_client.py` the only
  Python path in. Conformance 13/13; lifecycle mapped: correction→working,
  propose→derived, activate→long_term, revoke→superseded.
- **Cursor:** development environment for the build on this branch, per the
  hackathon requirement.
- **NVIDIA:** a full agent session ran on **Nemotron 3 Ultra 550B** via its
  OpenAI-compatible path (`CLOSE_KEEPER_BASE_URL`/`_MODEL`) — real tool
  calls, real queue briefing, 26 Oct.

## 9 — Verified, not asserted

- 68/68 unit tests, incl. 7 engine-seam tests
- 13/13 on the H-MEM conformance suite against our `src/index.ts`
- Live end-to-end: engine trust ledger logged create/promote/read/update
  alongside the SQLite event trail
- Real Strands run: the model used recall and described it as corroborating
  evidence, not the decision
- A mismatched-tenant client raises `CrossTenantWrite`; a dead sidecar
  degrades cleanly — both tested

## 10 — Honest scope

- Steps 1–2 of the close are the provider's, not ours.
- Steps 4–5 are not implemented.
- No days-saved number exists — there is no customer; we say so.
- Multi-entity, FX, payroll: out of scope.
- Every number spoken is measured and shown; every capture is labelled with
  its provenance.

**Repo:** github.com/udirobert/tieout · branch `open-agent-2026`
**Demo:** [video link] · **Key-free walkthrough:** `close_keeper/demo_app.py` on molab
