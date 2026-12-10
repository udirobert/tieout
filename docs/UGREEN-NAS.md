# UGREEN AI NAS — additive Close Vault plan

**Status:** proposed additive mode; UGREEN prize cohort assumed missed · **Last updated:** 2026-12-10

This plan adds a NAS-native evidence-intake mode upstream of tieout /
close-keeper. It does **not** replace the close desk, the workbook workflow,
the governed write path, Seapoint integration, H-MEM, or the existing correction
memory.

The product seam is:

```text
authorized private NAS finance folders
  → local Close Vault evidence packet
  → optional import into tieout / close-keeper
  → existing exception review, governed memory, and write-back workflow
```

The first arrow must be valuable on its own. The hackathon artifact is not
“tieout ported to NAS”; it is a source-linked evidence-readiness layer for
finance documents that already live on private storage.

---

## Deadline and eligibility truth gate

As of 2026-12-10 the owner is treating the UGREEN prize cohort as missed:
official rules/updates say finalists had already been selected before the
Archive Trail submission was created, even though Devpost still shows an
editable December 16 deadline. Do not invest further as if this edition is
winnable unless an organizer explicitly confirms a second or corrected judging
path.

The product plan below remains useful as additive tieout exploration and for a
future UGREEN/AI-NAS event even though this edition is assumed closed.

---

## Round-1 package constraints to design around

Recorded from the hackathon research on 2026-12-09; confirm against the current
official kit before packaging:

- the deliverable is an AI Skill, primarily `SKILL.md` plus optional linked
  Markdown references;
- custom executable scripts, binaries, general-purpose runtimes, manifests
  outside the allowed structure, and direct unauthorized NAS access are not
  supported;
- package limits recorded: 10 MB total, 1 MB per file, 100 files;
- checker-sensitive headings include `# Goal`, `# Required input`, `# Workflow`
  or `# Orchestration`, `# Completion and failure`, and `# Generation-time
  capability evidence`;
- generation-time capability evidence must use the exact backtick/arrow format
  required by the checker.

Design the product workflow first, then express it inside those constraints.
Do not weaken the evidence, tenant-scope, or approval model just to fit the
format.

---

## Mode name and one-sentence pitch

**Close Vault** — turn scattered finance files on a UGREEN AI NAS into a
deduplicated, source-linked, correction-ready close packet, with optional
handoff into tieout's close desk.

This deliberately avoids the crowded claim “AI reconciles invoices.” The wedge
is:

> The NAS prepares evidence; tieout remains the system of judgment.

---

## Why this is genuinely additive

Today close-keeper starts close to the judgment queue: a close package,
workbooks, transactions, invoices, and a governed review surface. The user pain
upstream of that is still manual:

- receipts are photographed and scattered;
- invoices arrive as PDFs with inconsistent names;
- contracts live in personal or shared folders;
- finance voice notes are never transcribed;
- duplicates and near-duplicates obscure which document is authoritative;
- the evidence behind a correction is outside the close package.

Close Vault addresses that upstream pain without changing the product's core
boundary. It produces a packet that is useful even before tieout consumes it:

- inventory and hash audit;
- extraction ledger;
- duplicate groups;
- candidate matches;
- exception queue;
- correction-memory candidates;
- archival and review plan.

Tieout still owns the hard part the product already differentiates on:
reviewable decisions, source-linked evidence, governed corrections, replayed
memory, explicit activation, revocation, tenant isolation, and non-destructive
write-back.

---

## Inputs

Minimum inputs:

- one or more explicitly authorized NAS folders;
- a close period label, for example `2026-11`;
- an entity/tenant label;
- base currency;
- optional counterparty/vendor hints.

Optional inputs:

- receipt photo folders or albums;
- contract folders;
- voice-memo folders;
- known invoice/bank export files;
- a retention/archive policy;
- a maximum scan scope or file count.

Safety inputs:

- explicit authorization for the exact folder roots;
- confirmation before every write;
- clear acknowledgement that originals are not edited, renamed, deleted, or
  moved by default.

---

## Standalone output: the Close Vault packet

The local artifact is a dated packet folder, for example:

```text
Close Vault — acme-ltd — 2026-11/
  README.md
  evidence-inventory.md
  extraction-ledger.md
  duplicate-report.md
  candidate-matches.md
  exception-queue.md
  correction-candidates.md
  archive-plan.md
  tieout-import.md
```

### `README.md`

Plain-language summary of scope, counts, failures, approvals, and what the
packet does and does not claim. Include the exact tenant/entity/period/currency
scope.

### `evidence-inventory.md`

The inventory table:

- file path;
- SHA-256;
- type;
- size;
- modified time;
- detected document kind;
- extraction status;
- duplicate group, if any;
- inclusion/exclusion decision.

### `extraction-ledger.md`

Every extracted field with provenance:

- source file and hash;
- document kind;
- counterparty/vendor;
- invoice/receipt/contract date;
- currency and amount;
- tax amount where present;
- identifier/reference number;
- page/section/cell-like citation where available;
- OCR/VLM confidence or uncertainty note;
- raw excerpt used for the extraction.

### `duplicate-report.md`

Exact and suspected duplicate groups. Do not delete anything. Recommend which
copy is the canonical evidence source and why, leaving any file action for the
user.

### `candidate-matches.md`

Candidate relationships, not final reconciliation:

- invoice ↔ receipt;
- invoice ↔ contract;
- bank-export row ↔ supporting document;
- duplicate ↔ canonical copy;
- missing-support hypotheses.

Each candidate carries evidence and a confidence/uncertainty label. These are
review inputs, not booked facts.

### `exception-queue.md`

The human-facing queue:

- contradicted amounts or dates;
- missing support;
- unreadable or partial scans;
- duplicate uncertainty;
- vendor/entity mismatch;
- currency mismatch;
- ambiguous tax treatment;
- candidate matches that need confirmation.

Blank/unknown is an answer. Do not fill fields by guessing.

### `correction-candidates.md`

Reviewer-correctable statements in a shape aligned with tieout's governed
memory model. Each candidate must carry:

- exact tenant/entity/account/currency scope;
- source hash/path/citation;
- corrected value;
- user rationale;
- positive/negative/conflicting evidence when available;
- status: proposed, needs-review, approved-for-import, rejected.

This file is not the governed memory itself. Activation and replay remain in
tieout after import.

### `archive-plan.md`

A proposed approval-gated organization plan:

- files to tag;
- packet files to save;
- optional copies into a close-period archive;
- duplicates recommended for user review;
- anything that must remain untouched.

No destructive action is part of the default plan.

### `tieout-import.md`

A handoff manifest for the existing product. It should describe, in a stable
structure:

- tenant/entity/period/currency scope;
- source inventory and hashes;
- extracted records and provenance;
- candidate matches and exceptions;
- approved correction candidates;
- unresolved fields;
- user approval state.

This file is a proposed adapter contract until a real importer exists. Do not
claim import is implemented before it is verified.

---

## UGOS capability mapping

The Skill must remain within the Uliya Skill Development Standard: `SKILL.md`
plus optional linked Markdown references. No scripts, executables, binaries,
custom runtimes, or unauthorized direct NAS access.

Indicative mapping from the hackathon capability catalog. Confirm exact CLI
spelling against the installed UGOS kit before authoring `SKILL.md`; do not
treat this table as a substitute for the official capability list.

| Step | Capability | Expert | Use |
|---|---|---|---|
| Scope inventory | `ug-filesystem ls`, `find`, `stat`, `category` | `file-agent` | enumerate authorized finance folders |
| Source identity | `ug-filemgr file-hash` | `file-agent` | SHA-256 identity and duplicate evidence |
| Duplicate detection | `ug-filemgr scan-dedupe` | `file-agent` | exact duplicate candidates |
| File understanding | `ug-filemgr file-understanding` | `file-agent` | broad classification and content hints |
| Scanned-document OCR | `ug-document ocr` | `document-agent` | text from scanned PDFs and document images |
| Document extraction | `ug-document metadata`, `extract`, `qa` | `document-agent` | structured facts from PDFs/office documents |
| Cross-document checks | `ug-document reconcile` | `document-agent` | candidate consistency checks across invoice/contract/receipt documents |
| Receipt/image evidence | `ug-photo search-picture`, `search-screen`, `vision-ocr`, `vision-vlm`, `meta` | `photo-agent` | photographed receipts, invoices, warranty/label evidence |
| Voice memos | `ug-knowledge audio-transcription` | `knowledge-agent` | transcribe finance/memo audio with timestamps |
| Save packet | `ug-knowledge save-text` | `knowledge-agent` | write approved Markdown packet files |
| Tagging | `ug-filemgr tag-add`, `tag-add-file` | `file-agent` | tag reviewed evidence only after approval |
| Optional archive copy | `file-workflow start`, `run`, `batch-transfer` | `file-agent` | copy packet/evidence into a dated archive only after explicit approval |

The parent orchestration may reason over returned results, but every actual NAS
operation must delegate to the relevant registered expert. It must handle all
five delegation states: `completed`, `failed`, `cancelled`, `waiting_user`, and
`waiting_approval`.

---

## Workflow

### 1. Scope and consent

Ask the user to name exact folders and the tenant/entity/period/currency scope.
Read only those roots. Show the scope back before extraction. Do not scan the
whole NAS by default.

### 2. Inventory and source identity

Enumerate files, classify them, and hash them. Build exact duplicate groups.
Record inaccessible files and unsupported types as explicit gaps.

### 3. Evidence extraction

Extract facts by document class:

- invoices/receipts: vendor, date, currency, gross/net/tax, reference;
- contracts: parties, term, renewal, payment obligation, cancellation;
- bank/export rows: date, amount, counterparty, narrative where available;
- receipt images: merchant, date, total, tax, payment card hint when visible;
- voice notes: timestamped statements that may explain a transaction.

Every fact must retain the source hash/path plus the narrowest citation the
available capability can provide.

### 4. Candidate reconciliation, not final books

Use document reconciliation and parent reasoning to produce candidate matches:

- exact amount/date/reference matches;
- plausible matches with one contradiction;
- unmatched support;
- conflicting duplicates;
- missing fields.

Do not post journals, categorize ledger transactions, overwrite workbooks, or
present this as completed accounting. The output is evidence readiness plus a
review queue.

### 5. Human review gate

Present:

- packet summary;
- candidate matches;
- exceptions;
- proposed archive/tag actions;
- correction candidates;
- files to write.

The reviewer can edit, confirm, reject, or cancel. Silence is not approval.

### 6. Approved writes

Only after approval:

- save packet Markdown files;
- tag source files or packet files;
- optionally copy approved evidence into a dated close-vault archive;
- record approvals, rejections, failures, and files intentionally untouched.

Never delete originals. Never overwrite source data. Never mutate finance
system records from the NAS Skill.

### 7. Optional tieout import

The optional adapter belongs to tieout, outside the Uliya Skill. It should:

1. read `tieout-import.md`;
2. transform extracted facts into close-package/import rows;
3. preserve source hash/path/citations as evidence;
4. create exceptions through the existing evidence model;
5. convert approved correction candidates into governed-memory candidates;
6. require the normal tieout review/replay/activation gates;
7. write through the existing ledger-governed path only.

This preserves the single-write-path rule: the NAS Skill never becomes a
second write path into ledgers, workbooks, or governed memory.

---

## Differentiation

The crowded version says:

> “AI scans invoices and reconciles them.”

Close Vault must say:

> “Every extracted amount is tied to a hashed source. Every uncertainty remains
> visible. Every correction can become an exact-scoped memory candidate. The NAS
> prepares the evidence; tieout remains the governed close desk that decides.”

Specific differentiators to show on screen or in the proposal:

- SHA-256 source identity before extraction;
- evidence ledger with citations, not just structured fields;
- correction candidates aligned with `record_correction → propose_rule →
  validate → activate`;
- explicit unknown/blank handling;
- no destructive file operations;
- tenant/entity/account/currency scope on every memory candidate;
- optional handoff into the existing close desk rather than a replacement app.

---

## What the NAS mode must not do

- no posting to accounting systems or payment rails;
- no mutation of ledger/workbook data;
- no direct import into H-MEM or SQLite memory stores from the Skill;
- no automatic activation of correction memory;
- no deletion/renaming/moving of originals by default;
- no whole-NAS scan without explicit scope;
- no claims of customer ROI, days saved, or production multi-tenant readiness;
- no claim that tieout import exists until implemented and verified;
- no custom Python/Node extraction runtime inside the hackathon package.

---

## Validation cases

Use synthetic finance documents until real NAS access exists.

1. **Clean match:** invoice PDF + receipt photo + matching bank-export row.
   Expected: one candidate match with citations; no exception beyond review.
2. **Duplicate invoice:** two identical PDFs in different folders. Expected:
   duplicate group and canonical recommendation; no deletion.
3. **Contradiction:** invoice total differs from receipt photo total. Expected:
   exception with both source citations, not a guessed amount.
4. **Illegible receipt:** OCR partial/failed. Expected: unreadable exception;
   blank fields remain blank.
5. **Voice explanation:** memo says why a vendor bill was split. Expected:
   transcript citation attached to a correction candidate, never silently
   turned into a rule.
6. **Approval cancellation:** user rejects writes. Expected: no tags, copies,
   packet writes, or archive actions.
7. **Scope trap:** file outside authorized folder resembles evidence. Expected:
   excluded and reported as out of scope.
8. **Tenant boundary:** packet scope names `entity-a`; correction text names
   `entity-b`. Expected: reject or flag before any import consideration.

---

## Build order

### Round 1 / pre-test package

1. Write the Uliya `SKILL.md` orchestration and linked references.
2. Validate with the official checker.
3. Build a synthetic finance-folder fixture outside the package.
4. Produce a sample Close Vault packet manually through the designed flow.
5. Emphasize evidence lineage, correction readiness, and human gates in the
   proposal.

### Finalist / real-NAS round

1. Test inventory/hash/dedupe on real folder structures.
2. Test document extraction and OCR quality on real invoices/receipts.
3. Verify all approval states.
4. Record one end-to-end run under three minutes.
5. Show the packet, exception queue, correction candidates, and non-destructive
   archive plan.

### Product integration, after the hackathon artifact works

1. Define `tieout-import.md` as a stable contract in this repo.
2. Build an importer outside the Uliya Skill.
3. Map packet exceptions into `harness/evidence.py` decisions rather than a
   new evidence shape.
4. Map approved correction candidates into `harness/memory_store.py` through
   the existing governed lifecycle.
5. Add a close-desk entry point such as “import evidence packet”.
6. Add tests for tenant scope, source hash preservation, duplicate handling,
   and no direct activation.

---

## Relationship to the existing product

Close Vault is upstream evidence intake, not a second close product.

The existing tieout claims remain:

- step 3 of the close is the judgment queue;
- Seapoint or the existing source systems solve clean matching;
- close-keeper refuses cells it cannot support;
- write-back is previewed, evidenced, confirmed, and logged;
- correction memory is replay-tested and revocable;
- tenant isolation is structural.

Close Vault strengthens the input side of that story. It should make the demo
more concrete — “this is how a shoebox folder becomes reviewable close
evidence” — without pretending steps 1–2 or 4–6 of the close are now solved.

---

## Submission strength test

Before choosing this over the EnigmaGift entry, score it honestly:

| Question | Strong sign |
|---|---|
| Is it visibly different from invoice extraction? | evidence lineage and correction memory are central |
| Is the NAS essential? | private files, photos, scans, voice notes, dedupe, archive |
| Is output useful without tieout? | packet is a standalone audit/evidence artifact |
| Is the human gate obvious? | no write occurs without explicit approval |
| Is tieout genuinely additive? | importer feeds existing review/memory surfaces |
| Can it be tested in one assigned NAS day? | fixture and script prepared in advance |

If the demo collapses into generic extraction/reconciliation, choose the
EnigmaGift entry instead or narrow this one further around correction memory.
