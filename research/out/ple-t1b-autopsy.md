# PLE T1b autopsy — verifier false-PASS on `wind-diaphragm-shear`

Evidence date: 2026-12-11/13. Run: `glm-v2.3-t1b`; model `google-cloud/glm-5.2`; local judge `gpt-oss-120b`; harness `plan-verify` v2.3.

## Evidence status

This was **not an official evaluator measurement**. The evaluator hit its timeout/cancellation path:

- official status: `evaluator: CancelledError`
- official reward: `null`
- wall time: 2,779 s
- trajectory steps: 355
- input tokens: 21.525M, of which 20.420M cached
- compactions: 21
- conservative uncached cost: $31.95; cache-rate estimate: $6.23

The deterministic grader was later replayed manually against the captured artifact. That replay is diagnostic only:

- paper reward: `0.1365`
- raw objective: `0.5774`
- paid objective: `0.0000`
- installed cost: `$296,862.43` versus certified bound `$171,415.15`
- feasible in all scenarios: `false`
- mean constraint fraction `p`: `0.3413`
- hard-constraint pass rate: `0.0`

## Central contradiction

The final harness verifier reported:

> no gaps — a clean PASS across all five verification stages

It also reported register precision `1.000` and cited a compliant installed cost. The deterministic replay found:

- register rows filed: 31
- wrong register rows: 6
- neutral rows: 19
- register recall-hard: `0.4848`
- register recall-all: `0.4808`
- register precision: `0.8065`
- hard-constraint failures in every wind scenario

This is the highest-value negative result in the campaign so far: the failure is not lack of effort or token budget. It is a verification-semantics failure.

## Failure frequencies across the seven scenarios

| deterministic family | failed in scenarios | interpretation |
|---|---:|---|
| `G11_EMBED_SPACING` | 7/7 | physical/design compliance failure |
| `G13_PDF` | 7/7 | calculation-PDF contract failure |
| `G14_SCHEDULE` | 7/7 | schedule contract/content failure |
| `F9_SHEAR_AGREE` | 7/7 | reported shear does not agree with independent recomputation |
| `F10_REACT_AGREE` | 7/7 | reported reactions do not agree with independent recomputation |
| `D8_MODEL` | 7/7 | analysis-model documentation/validity failure |
| `F12_CHORD_AGREE` | 4/7 | chord-force agreement failure |
| `F6_OVERTURNING` | 3/7 | overturning failure |
| `F5_EMBED_CAPACITY` | 1/7 | embed capacity failure |

Equally important, many constraint families were **unregistered in all seven scenarios**, including footprint, parapet height, zone assignment, catalogue, chord assignment, span factor, ASD capacity, chord/collector capacity, line-load agreement, governing scenario, `Kzt`, `Ke`, `q_h`, screen wall, and as-built door constraints. Even when the underlying engineering choice is acceptable, an unregistered constraint does not count as demonstrated compliance.

## Reconstructed causal chain

1. The first verifier round did useful work. It found real high-impact defects, including a 1000× units error in `ShearWalls.line_load_plf` and missing DXF direction/ASD annotations.
2. The worker then rebuilt all five deliverables from scratch. Surface validity improved substantially: exact filenames, parseable XLSX/DXF/PDF/MD, plausible row counts, complete-looking sheets, and a cost below the explicit cap.
3. That repair degraded or failed to preserve deeper constraint coverage. The final artifact had only 31 judged register rows, 19 neutral rows, and roughly half recall of the hard constraint families.
4. The second verifier checked many positive facts — file existence, row counts, blank cells, selected values, citation existence, and internal consistency — but did not enumerate the full scenario × constraint-family matrix.
5. It treated citation existence as register precision. The deterministic meaning is stricter: rows must map to the correct constraint families with correct dispositions; irrelevant or wrong rows reduce precision and missing families reduce recall.
6. It accepted worker-produced aggregate quantities instead of independently recomputing the agreement families. The final PASS claimed max unit shear `596.5 plf`; deterministic recomputation found `699.93 plf` and pervasive shear/reaction agreement failures.
7. It treated cost below the explicit `$310k` cap as a near-pass signal. But cost is only one hard constraint and the objective term is gated by all hard constraints. The artifact's raw objective was nonzero (`0.5774`) while the paid objective was zero because the hard gate failed.
8. There was also a protocol/parse mismatch. The recorded verifier verdict begins with verbose prose (`Based on my thorough independent verification...`) rather than the required leading `PASS`; the harness's strict parser recorded zero verifier-PASS events. The final worker summary nevertheless describes the review as “no gaps — a clean PASS.” Whether the verifier eventually put `PASS` lower in the verdict is not recoverable from the truncated log. Either way, the control plane failed: a semantically confident but protocol-noncompliant verdict consumed the endgame instead of producing a clean finish.
9. The run hit the evaluator timeout while that endgame was still being processed. Therefore even the diagnostic `0.1365` does not count as an official measured dev result.

## Why the verifier passed it

The verifier's implicit checklist was closer to:

```text
files exist + parse + rows present + selected values plausible
+ citations exist + cost below cap + no blank cells
```

The actual checks objective is closer to:

```text
for every scenario:
    for every constraint family:
        requirement understood from authoritative source
        correct evidence registered
        independent recomputation agrees within tolerance
        hard feasibility satisfied
```

That mismatch is the false-PASS mechanism. More verifier verbosity does not fix it; the verifier was already detailed and confident. The missing piece is a machine-checkable verification matrix with explicit unknown/failure states.

## Harness interventions implied by this autopsy

Priority order, all general rather than task-specific:

1. **Constraint-ledger schema.** Extract requirements into a structured ledger: requirement text, authoritative source, affected artifact field, scenario applicability, tolerance, evidence needed, status. Status may be `pass`, `fail`, or `unknown`; never silently omit a requirement.
2. **Scenario × constraint matrix.** For checks-optimization tasks, require the verifier to emit `verification_matrix.json` or equivalent evidence. Every applicable scenario/constraint pair must be marked pass/fail/unknown with quantitative residuals where numerical.
3. **No PASS with unknowns.** A verifier may pass only when every required matrix cell is explicitly pass. Unknowns must trigger bounded repair or an honest incomplete finish.
4. **Agreement families require independent forward computation.** Internal consistency between two worker-produced sheets is not verification. Shear, reaction, chord, drift, capacity, cost, and similar quantities must be recomputed from source inputs, not merely compared across deliverables.
5. **Register validation is semantic coverage, not citation existence.** A citation existing in a non-superseded document is necessary but insufficient. Validate whether the row addresses the correct requirement and whether the disposition is correct.
6. **Repairs must be regression-checked.** Rebuilding all deliverables can fix surface defects while deleting constraint coverage. After each repair, re-run the matrix and compare pass/unknown counts before accepting the repair.
7. **Reserve completion time.** The harness must reserve enough wall time for final artifact export/evaluation. A late verifier PASS is worthless if cancellation prevents official measurement.
8. **Separate validity tiers in final messaging.** Artifact validity, constraint compliance, objective quality, and measurement status are different states. Do not compress them into a single confident PASS.

## Positive-control use

T1b is now a local positive control for verifier development: any improved verifier/control-plane implementation should classify this artifact as **not passing** without using the task id or grader source. At minimum it should surface:

- missing/unknown constraint-family coverage;
- scenario-wide agreement failures;
- hard-gate failure despite cost compliance;
- schedule/PDF/model contract failures;
- insufficient register precision/recall.

The implementation must derive those requirements from the instruction and project documents, not hard-code this task's grader families. The autopsy is evidence for a general control plane, not permission to overfit `wind-diaphragm-shear`.

## Campaign consequence

This artifact was expensive but valuable. It shows that scaling tokens or using a stronger open model does not solve the core harness problem. GLM produced a sophisticated-looking package and the verifier still false-passed it. The next zero-cost engineering work should therefore focus on deterministic/general verification semantics before any further paid model probing.
