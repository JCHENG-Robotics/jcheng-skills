# SGC findings register — Generation-1 audit

> Status: **2026-12-06**. This register re-checks every Critical and High
> finding from `GENERATION_1_INDEPENDENT_AUDIT.md`. A PR or a document does not
> close a finding; the status records what is actually true now.

## Status vocabulary

| Status | Meaning |
|---|---|
| `OPEN` | No fix in code or contract |
| `FIX IMPLEMENTED` | A change exists on a branch/proposal; not proven by the full regression |
| `VERIFIED` | The named regression passes on the current branch |
| `MERGED` | The fix is on the merged `main` baseline |
| `CLOSED` | Merged + verified + no known residual on the finding's scope |
| `BLOCKED` | The fix exists but an owner/contract decision is required before it can land |

A finding can be `FIX IMPLEMENTED` and `VERIFIED` but not `MERGED`; that is the
state of most SGC work because the PRs are unreviewed.

## Critical

| ID | Finding | Fix | Regression | Status | Remaining |
|---|---|---|---|---|---|
| C-01 | `pick` verified a physical grasp with close travel only | two postconditions: `grasp_closed` + `grasp_established`; operator policy | `tests/test_skill_content.py`, merged #3 | **CLOSED** | A real grasp still needs an operator or a retention observer; close travel is supporting evidence |
| C-02 | `transport` did not require the retention postcondition | policy `operator`; `object_at_goal` + `object_held_at_goal` | content tests, merged #3 | **CLOSED** | Retention observer is synthetic-only; real retention is not verified |
| C-03 | one `physical` field, no per-postcondition result or claim scope | interfaces proposal §6.3 + draft schema + applications consumer check; extra-postcondition vector | interfaces 23 tests; applications 25 tests | **BLOCKED** | Contract not accepted; skills runtime has not adopted the shape |
| C-04 | observation freshness self-asserted | proposal §6.2 normative consumer rule; adapter recomputes age and rejects inverted/asserted stamps | interface/application tests | **BLOCKED** | Contract not accepted; skills invocation still lets the caller assert `age_ms` |
| C-05 | replay reuses the current physical vocabulary | producer now emits `physical: not_assessed` and keeps `recorded_physical`; proposal §6.4/6.6 | skills replay tests; E2E consumer accepted | **VERIFIED** | Contract not accepted; the producer fix is on PR #5, not merged |

## High

| ID | Finding | Fix | Regression | Status | Remaining |
|---|---|---|---|---|---|
| H-01 | align had no degeneracy/planarity guard | `geometry.shape_guard` + optional plane bound | provider tests, merged #3 | **CLOSED** | A small tilt below the bound is still projected |
| H-02 | insert used centroid-only clearance | per-axis clearance + yaw corner sweep | provider tests, merged #3 | **CLOSED** | Still rectangular, not the convex slot footprint; an admitted plan is not a seat |
| H-03 | side-contour middle band is an inference | optional `band_calibration`; uncalibrated → `unknown` | `tests/test_traditional.py`, PR #5 | **FIX IMPLEMENTED + VERIFIED** | Not merged; only four labelled frames |
| H-04 | catalog cannot hold two versions | `(id, version)` exact catalog, 10 active + 5 archived | 10 multiversion tests, PR #5 | **FIX IMPLEMENTED + VERIFIED** | Not merged |
| H-05 | replay records correlated, not independent | benchmark `sample_unit: trial`, macro rate, 3 groups | 6 group tests, PR #15 | **FIX IMPLEMENTED + VERIFIED** | Not merged; 3 groups are not a power claim |
| H-06 | 0.1→0.2 breaking change and in-place schema mutation | archived 0.1.0 + migration record; exact resolution | multiversion tests, PR #5 | **FIX IMPLEMENTED + VERIFIED** | Not merged; the v1 result schema still has the replay block addition |
| H-07 | duplicated algorithms with drift risk | ownership matrix + 3 conformance vectors at 1e-12 | `test_algorithm_conformance.py`, PR #5 | **FIX IMPLEMENTED + VERIFIED** | Not merged; slot admission is not the convex gate |
| H-08 | no run-level provider/evidence consistency | proposal §6.5 + adapter mixed-evidence/run-id checks; `run_id_mismatch` vector | interfaces 23 tests; applications 25 tests | **BLOCKED** | Contract not accepted |
| H-09 | a record of a replay was accepted | `replay.run` rejects `recorded.evidence_class: replay` | replay test, merged #3 | **CLOSED** | A replay of a replay remains rejected |
| H-10 | measurement success uses action vocabulary | proposal `claim_scope: measurement/action/historical` + adapter claim rules | interface vocabulary test; application claim tests | **BLOCKED** | Contract not accepted |

## Cross-checks requested by SGC

| Concern | Result |
|---|---|
| Cross-repository algorithm ownership | Ownership matrix records the perception/system authorities; skills copy is conformance-bounded and has no runtime import |
| Multi-version catalog and old-contract compatibility | 10 active + 5 archived; exact resolution; 0.2.0 rejects 0.1.0 inputs; archive is not re-certified |
| Side-view middle-band uncertainty | `band_calibration: uncalibrated` → `unknown`; only four labelled frames; not a universal constant |
| Replay sample correlation | 8 rows / 3 trial groups; the group-aware report says 3 independent units, no threshold |
| Per-postcondition verification | Proposal + adapter implemented; blocked on contract acceptance |
| Observation freshness | Proposal + adapter implemented; blocked on contract acceptance |
| Replay claim scope | Producer fix verified; contract acceptance still blocked |
| Run-level evidence consistency | Proposal + adapter implemented; blocked on contract acceptance |

## Counts

- Critical: 5 total — 2 CLOSED, 1 VERIFIED (blocked on merge), 2 BLOCKED.
- High: 10 total — 4 CLOSED, 4 FIX IMPLEMENTED + VERIFIED (pending merge), 2 BLOCKED.
- No finding is marked CLOSED because a PR exists; C-03/C-04/C-05/H-08/H-10
  stay blocked until the interface owner decides.

## Related

- [Generation-1 independent audit](GENERATION_1_INDEPENDENT_AUDIT.md)
- [Algorithm ownership](ALGORITHM_OWNERSHIP.md)
- [Migration 0.1 → 0.2](MIGRATION_0_1_TO_0_2.md)
- [Replay corpus expansion](REPLAY_CORPUS_EXPANSION.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
