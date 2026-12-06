# Generation-1 independent audit

> Status: **completed** as of 2026-12-06. Auditor: independent ZCode session,
> read-only against the Generation-1 branch and GitHub. No robot was started,
> no motion was authorized, and no private plan or dataset was used.
>
> Baseline audited: `jcheng-skills` PR #2 head `b75ef8c`, based on `main`
> `adcf70d`. The Generation-2 fixes in this branch are based on `b75ef8c`, not
> on merged `main`.

> **Delivery note:** this branch is based on the Generation-1 PR #2
> (`b75ef8c`) and is retargeted to `main` so the repository gate runs. The
> merge order is #2 → #3 → #4; after #2 lands, retarget or update through the
> approved process. The diff before #2 merges includes the Generation-1 stack.

## 0. SGC Generation-1 convergence status (2026-12-06)

The audited stack was merged before SGC: skills #2 → #3 → #4, benchmark #13,
interfaces #38 (proposal only), perception #87. SGC is based on merged
`main` `f97f1b7`; research #40 remains open.

| Finding | SGC status | Evidence |
|---|---|---|
| H-04 single-version catalog | **Fixed** | `Catalog.skill_versions` keyed by `(id, version)`; archived 0.1.0 definitions; exact resolution; `tests/test_multiversion.py` |
| H-06 0.1→0.2 migration | **Fixed for resolution/migration** | `docs/MIGRATION_0_1_TO_0_2.md`, archived definitions, 10 tests; the v1 result-schema mutation remains a contract note |
| H-03 side middle band | **Fixed** | optional `band_calibration`; `uncalibrated` returns `unknown`, not `rim_blocked`; test in `tests/test_traditional.py` |
| H-07 algorithm ownership | **Resolved offline** | `docs/ALGORITHM_OWNERSHIP.md` + 3 reference vectors from perception `9fb3910`; `tests/test_algorithm_conformance.py` at 1e-12 |
| C-03 / C-04 / C-05 / H-08 / H-10 | **Open, contract-level** | interfaces #38 proposal defines `claim_scope`, per-postcondition results, `ObservationReference`, historical scope and run evidence consistency; not accepted/tagged. The skills runtime cannot adopt it unilaterally; the review dossier and §8.1 are in interfaces PR #40 |
| H-05 correlated benchmark samples | **Fixed at the benchmark level** | benchmark PR #15 adds `sample_unit: trial`, macro per-trial aggregation and a 3-group report; the result stays `inconclusive` because no threshold is registered. The 8 rows are still 3 independent groups |
| Real PiPER X binding candidate | **Documented, not admitted** | `docs/PIPER_X_BINDING_CANDIDATE.md`, `docs/PIPER_X_PROFILE_CANDIDATE.md`; v1 schemas are mock-only (`simulated: const true`), so the candidate is outside the registry |
| Hardware validation protocol | **Written, not executed** | `docs/HARDWARE_VALIDATION_PROTOCOL.md`; all ten skills are `No` in the admission matrix because the real binding is not admitted |
| Replay expansion | **Attempted, Inconclusive** | `docs/REPLAY_CORPUS_EXPANSION.md`; six candidate sources audited, none hash-pinnable without inventing an outcome, corpus stays at 12 |
| Applications consumer adapter | **Candidate, not wired** | applications PR #35; 12 contract tests; no CLI/supervised/tree import |

## 1. Audit method

1. Re-read the three Generation-1 PRs from GitHub: state, head SHA, base SHA,
   mergeability, reviews and comments.
2. Re-ran the skills test suite and the replay regression on a clean worktree at
   `b75ef8c`; did not trust the previous report.
3. Read the definitions, schemas, providers, replay records and tests, and
   compared the algorithms with the pinned perception/system sources.
4. Looked for false success, self-asserted observations, correlated replay
   samples, duplicated facts, missing guards and version drift.
5. Classified every finding Critical / High / Medium / Low, and either fixed it
   in this branch or assigned it to a named Generation-2 PR.

## 2. Generation-1 claim verification

| Claim | Verdict | Evidence |
|---|---|---|
| 10 skill definitions | **True on PR #2**, false on `main` (still 6) | `registry/skills.yaml` at `b75ef8c`; `adcf70d` |
| 11 JSON Schemas | **True on PR #2**, false on `main` (still 8) | `schemas/` at `b75ef8c` |
| 3 providers | **True on PR #2**, false on `main` (still 1) | `registry/providers.yaml` at `b75ef8c` |
| 12 historical replay records | **True on PR #2**, none on `main` | `replay/records/`, `replay/manifest.yaml` |
| 207 skills tests | **True**, independently re-run | `pytest -q` on `b75ef8c` = 207 passed |
| 62 benchmark tests | **Time-bound true**: 62 when PR #13 was opened; after `main` gained the OCU protocol the same branch has 75 | benchmark PR #13, commits `de79789` → `a3a1631` |
| 8 match / 0 regression / 4 incomparable | **True**, independently re-run | `replay verify` on `b75ef8c` = 8/0/4 |
| All three Generation-1 PRs merged | **False** | skills #2, benchmark #13, research #40 are all open; no reviews, no comments |
| `.github` Skills admission | **True** | `.github` main taxonomy line 15/47; PR #60 merged 2026-12-05 |
| `jcheng-ops` Skills registration | **True** | PR #54 merged 2026-12-05; `configs/engineering.yaml` |

**Process finding P-01 (Critical for delivery):** `main` is still v0.1.0. Every
Generation-2 claim must name the Gen-1 SHA it depends on; a Gen-2 PR cannot be
described as landed on `main` while PR #2 is open.

**Process finding P-02 (High):** benchmark PR #13 was `dirty` because `main`
advanced with the OCU unified protocol. It was converged by merging `origin/main`
into the PR branch and re-running the gate: 75 tests pass, CI green, the PR is
now mergeable but `blocked` by the review requirement.

## 3. Critical findings

### C-01 — `pick` physical postcondition was verified by close travel only

**Impact:** `manipulation.pick` declared `grasp_established` and named
`verification.verify_grasp` as its verifier. `verify_grasp` only checks that the
close width is inside a caller-declared band; it cannot distinguish a held
object from a closed-on-nothing or a slipping object. A consumer could report a
physical grasp success from a close-travel check. That is a false-success path
and contradicts the Generation-1 rule that a command is not a physical result.

**Fix (this branch):** `pick` now declares two postconditions:
`grasp_closed` (close travel consistent, verified by `verify_grasp`) and
`grasp_established` (physically retained without slip, verified by the
operator until a retention observer exists). The verification policy is
`operator`; close travel is supporting evidence, not the physical claim.

**Verification:** `tests/test_skill_content.py` still passes; the new
postconditions are registered references. The audit does not claim a physical
grasp; the operator or a future retention observer remains the verifier.

### C-02 — `transport` policy did not require the retention postcondition

**Impact:** `manipulation.transport` declared `object_held_at_goal` verified by
`verification.verify_retention`, but its `verification_policy.mode` was
`provider`. A provider could return a success without the retention
postcondition being evaluated. The result schema has only one `physical` field,
so the two postconditions could not be distinguished.

**Fix (this branch):** the policy is `operator`; `object_at_goal` is
operator-verified and `object_held_at_goal` keeps the retention verifier as the
declared intent. A real success now needs operator confirmation, not a mock
provider.

### C-03 — the result has no per-postcondition verification or claim scope

**Impact:** a skill with two postconditions (`transport`) produces one
`physical` value. A consumer cannot tell which postcondition was verified, and
`precision.align`/`verification.*` reuse the action-success vocabulary
(`succeeded`) for measurement claims. This is the root semantic gap behind
C-01/C-02.

**Status:** **open** by design; it requires the interfaces consumer contract
(PR-B). The contract must carry a `claim_scope` (measurement/action), a
`postcondition_results` map (postcondition ID → physical status + evidence) and
a rule that `succeeded` requires every required postcondition to be verified.
Changing only the repository-local schema would create a second contract.

### C-04 — observation freshness is self-asserted

**Impact:** the invocation carries `observation.age_ms` and the provider trusts
it. A caller can claim a fresh observation for a stale frame; there is no source
timestamp, generation or consumer-computed age. This is a false-success path
for stale data.

**Status:** **open**; the interfaces contract must define
`ObservationReference` with a source stamp, a received stamp, a generation and a
consumer-computed age. The skills provider should reject a mismatched or
missing source stamp.

### C-05 — a replay reuses the current physical vocabulary

**Impact:** a `replayed` result carries `physical: verified` when the historical
record was verified. `status: replayed` and `evidence.class: replay` are the
only guards; a consumer that reads only `physical` can treat a historical
outcome as current. This is a semantic risk, not a code bug.

**Status:** **open**; the interfaces contract must add a `claim_scope` or
`historical` marker and require a consumer to branch on the evidence class. The
replay provider already rejects a record whose origin is itself a replay
(added in this branch, see H-09).

## 4. High findings

### H-01 — `precision.align` had no degeneracy or planarity guard

**Impact:** a collinear, duplicate or zero-extent point set can produce a
plausible rigid fit because the 2-D Procrustes solution is not identifiable.
A shape whose points lie on different z planes is silently projected onto the
cell plane, so a tilted tray can look aligned. No test covered either path.

**Fix (this branch):** `geometry.shape_guard` rejects duplicate, collinear or
zero-extent shapes (`degenerate_point_set`) and, when the optional
`plane_tolerance_m` is supplied, rejects a within-shape z spread above it
(`point_plane_mismatch`). The guard is applied by both the traditional and the
mock provider. Tests cover collinear points, a tilted shape with and without the
optional bound.

**Residual risk:** the guard is a shape-quality check, not a full 3-D pose
check; a small tilt below the tolerance is still projected. The `point_source`
and the optional bound are the caller's declaration.

### H-02 — `precision.insert` used a centroid-only clearance model

**Impact:** the admission compared the Euclidean centroid distance with
`min(clearance_x, clearance_y)`. A residual on the short axis can consume the
short-axis clearance while the Euclidean distance looks acceptable; a yaw error
sweeps an object corner into the slot wall and was ignored. The model was weaker
than the ecosystem's `slot_zone` footprint gate.

**Fix (this branch):** `geometry.insert_admission` resolves the pre-insert
offset along the slot axes, checks each axis against its own clearance and
charges the yaw corner sweep. The result now carries
`clearance_x_m`/`clearance_y_m`, `residual_x_m`/`residual_y_m`,
`yaw_error_rad` and `corner_sweep_m`. Tests cover a short-axis residual and a
yaw sweep.

**Residual risk:** the model is still rectangular and centroid-based; it does
not model the actual tray corners or the slot's chamfer. It remains an offline
admission, never an insertion.

### H-03 — the side-contour middle band is an inference

**Impact:** the side classifier labels a drop between the empty and seated
bounds as `rim_blocked`. The four historical frames strongly separate 68 px
(seated) from 44/24 px (rim) and 0 px (empty), but the 33 px pre-insert frame is
not labelled; a drop in that band is an inference, not a labelled observation.

**Status:** **partially fixed / open.** The four record notes now state the
threshold derivation (54 = round(0.8 × 68); 15 = cover tolerance). The verdict
is still `rim_blocked` for the labelled 24/44 frames. A future contract should
carry a `calibration_id`/`band_source`; an uncalibrated middle band should be
`unknown`. This is a Generation-2 observation-schema item (PR-C/PR-B), not a
silent claim.

### H-04 — the catalog cannot hold two versions of one skill

**Impact:** `Catalog.skills` is keyed by skill ID. A 0.2.0 → 0.3.0 change
replaces the old definition; an old replay record or an old consumer cannot
resolve the previous version. The applications "version resolver" cannot work
against the current catalog. This is a real limitation for a versioned skill
contract.

**Status:** **open**; PR-B/PR-D. The registry must key by `(id, version)` and
the consumer must resolve an exact version without silently falling back. This
audit does not claim the version resolver exists.

### H-05 — replay records are correlated, not independent samples

**Impact:** the 12 records are not 12 independent trials. The four side frames
come from one camera session, the three close readings come from one 2026-12-01
trial (with retries), and the two place records come from one trial. The
benchmark suite's `min_samples: 8` counts records, not independent groups; a
future threshold could treat correlated frames as independent evidence.

**Status:** **open**; benchmark PR. The executable dataset must carry a
`sample_group`/`trial` and the suite must report the group count. The suite is
currently threshold-free/informational, which limits the damage but does not
remove the design flaw.

### H-06 — the 0.1.0 → 0.2.0 change is breaking and the v1 result schema changed in place

**Impact:** `precision.align` replaced `current`/`target` with `tray_points`/
`slot_points` and `residual_m` with residual outputs; `precision.insert`
replaced `clearance_m`/`residual_m` with sizes; `verify_insertion` requires
`verification_mode`. The `skill-result.v1` schema added the `replayed` status
and a replay block without a new schema version. A 0.1.0 consumer cannot load
0.2.0; a strict external validator of v1 would reject `replayed`.

**Status:** **open**; the migration table is in §7. The repository is untagged,
so the schema is still a candidate; before an external consumer, the interfaces
contract must publish a versioned schema and the skills repo must keep the old
version resolvable (H-04).

### H-07 — algorithm duplication and drift risk

**Impact:** the five-point fit, close-travel band and slot clearance are
re-implemented in `jcheng-skills`; the reference implementations live in
`jcheng-perception`/`jcheng-system`. The Generation-1 conformance test uses one
historical five-point vector; the side/close bands are four/three records. A
change in the reference tool would not automatically fail the skills tests.

**Fix (partial, this branch):** the internal duplication between the mock and
traditional providers is removed: both use `geometry.py` for ordering, the rigid
fit, guards and slot admission. The cross-repository reference is still
duplicated by design (no runtime dependency), bounded by the historical
conformance vectors.

**Open:** add a shared conformance-vector file (or an interfaces test fixture)
with several shapes and bands so both repositories can check the same values.
This is a PR-B/PR-C item; it is not a reason to add a runtime dependency.

### H-08 — no run-level provider/evidence consistency

**Impact:** `SkillConsumer` resolves one provider per call. A caller can run a
mock `pick` and a traditional `verify_grasp` in the same task and obtain a
`verified` verification result for a simulated action. The consumer does not
carry a run-level evidence class or reject a mixed run.

**Status:** **open**; PR-B/PR-F. The contract needs an `ExecutionContext` with a
single evidence class (or an explicit mixed-run prohibition) and a run ID that
ties every invocation and evidence reference together.

### H-09 — a record of a replay was accepted

**Impact:** the replay record schema allows `recorded.evidence_class: replay`.
A record whose origin is itself a replay is a second-hand observation, not an
independent label. The provider accepted it.

**Fix (this branch):** `replay.run` rejects a record whose
`recorded.evidence_class` is `replay` with `replay_record_invalid` and an
explicit message. A test covers it.

### H-10 — measurement success uses action-success vocabulary

**Impact:** `precision.align` and `verification.*` return `succeeded` when the
measurement predicate passes. The reason text says it is a measurement, but a
consumer that branches on `status` alone can read it as a physical action
success.

**Status:** **open**; C-03/PR-B. The contract needs `claim_scope` and
`postcondition_results`; renaming the status in a repo-local schema would not
solve the cross-repository ambiguity.

## 5. Medium findings

| ID | Finding | Status |
|---|---|---|
| M-01 | Side records did not state the 54/15 threshold derivation | **Fixed**: record provenance notes now state 54 = round(0.8 × 68), 15 = cover tolerance; manifest rebuilt |
| M-02 | No NaN/Inf tests for scalar and pose-list inputs | **Fixed**: `test_non_finite_scalar_is_rejected`, `test_non_finite_pose_list_component_is_rejected` |
| M-03 | `correspond(strategy="index")` accepts a caller-forced match without a shape-check; a reflected shape has no explicit chirality check | Open; the residual catches large errors, but a symmetric shape can alias. Add a match-cost/chirality output in PR-D |
| M-04 | Mock align uses index residuals/centroid translation; traditional uses the rigid fit/cyclic correspondence | Documented; the mock is a fixture, not an algorithm; both now share the guards and shape checks |
| M-05 | `predicted_contact` has only `none`/`side`/`unknown`; the model now exposes yaw/corner data but cannot name a rim | Partially fixed; the new `corner_sweep_m`/axis fields are the evidence; a richer contact taxonomy is PR-D |
| M-06 | `SkillConsumer` checks the deadline after the provider returns; it cannot interrupt a long provider | Open; the offline core has no wall-clock interrupt; the transport adapter must implement it (PR-B/PR-F) |
| M-07 | `replay verify --record` checks the manifest only when the record ID is in the manifest; an ad-hoc record is accepted | Open; document the ad-hoc path or require `--manifest` in PR-D |
| M-08 | Benchmark `min_samples` counts correlated records | Open; PR-G |
| M-09 | The five-point `point_source=operator_annotation` is a real measurement but not an automatic detection; the docs say so, but a consumer must read the output | Open; `claim_scope`/evidence provenance in PR-B |

## 6. Low findings

| ID | Finding | Status |
|---|---|---|
| L-01 | `binding.mock.armpi_arm_only` evidence pointed at a non-existent `tests/test_compatibility.py` | **Fixed** to `tests/test_cross_embodiment.py` |
| L-02 | `ACCEPTANCE`/README test-count wording can drift after the Gen-2 tests | Update the evidence/count when PR-A is final |
| L-03 | `replay.HANDLERS` maps every skill to a stub `_replay` that raises; the registry only checks the keys | Open; harmless, but a future direct caller would trip it. Use an explicit "use run()" message |
| L-04 | `provider_modules.module_for` returns `object` | Cosmetic; no runtime effect |
| L-05 | The Generation-1 docs sometimes say "200+ tests" | Replace with the exact count at the Gen-2 PR |

## 7. 0.1.0 → 0.2.0 migration table (open item H-06)

| Skill | 0.1.0 | 0.2.0 | Consumer action |
|---|---|---|---|
| `precision.align` | `current`, `target`, `residual_m` | `tray_points[5]`, `slot_points[5]`, `point_source`, residuals per point | Rebuild the invocation; do not map `residual_m` to `residual_max_m` silently |
| `precision.insert` | `clearance_m`, `residual_m` | slot/object sizes; per-axis outputs | Recompute clearance from sizes; treat `admitted` as a prediction, not a seat |
| `verification.verify_insertion` | depth only | `verification_mode`, `verdict` enum, side contour | Add the mode; map `not_seated` to a specific verdict |
| `manipulation.pick` | one `grasp_established` postcondition | `grasp_closed` + `grasp_established`; operator policy | Do not treat close travel as a retained grasp |
| `manipulation.transport` | provider policy | operator policy; retention postcondition | Require operator/retention evidence |
| Result schema | no `replayed` | `replayed` + replay block | A v1-only validator must be upgraded; do not feed a replay into an action-success branch |

## 8. What the audit did not find

- No device, CAN/serial, DDS/ROS node, network client, lease or `ExecuteMotion`
  path in the skills package.
- No mock result reported as `succeeded`; no test raised a mock to a physical
  claim.
- No deleted test, relaxed threshold, fabricated sample or secret/weight in the
  repository.
- No raw dataset, image or bag copied into git; the replay records are small
  derived documents with source hashes.
- No explicit claim that the five-point translation is a physical accuracy; the
  docs distinguish translation, per-point residual and operator annotation.
  The remaining ambiguity is the status vocabulary (C-03/H-10), not a false
  numeric claim.

## 9. Precision-claim clarification

The 2026-12-05 five-point record is:

| Quantity | Value | Meaning |
|---|---|---|
| `dx_m` | −0.935 mm | Rigid translation on cell x |
| `dy_m` | −1.928 mm | Rigid translation on cell y |
| `yaw_error_rad` | 0.185° | Rigid yaw correction |
| `residual_max_m` | 5.237 mm | Largest per-point residual after the fit |
| `residual_rms_m` | 3.357 mm | RMS per-point residual |
| `point_source` | `operator_annotation` | A human annotation, not an automatic detection |

The translation is **not** a measurement accuracy, and the residual is **not**
a physical error. The 2 mm residual tolerance fails on this frame; the record is
a failure, not a 0.9 mm accuracy success. The Generation-2 skill documentation
must keep this distinction.

## 10. Fix map for Generation-2

| Finding | Fix PR |
|---|---|
| C-01, C-02, H-01, H-02, H-09, L-01, M-01, M-02 | **PR-A** (this branch) |
| C-03, C-04, C-05, H-04, H-06, H-08, H-10, M-03, M-04, M-06, M-09 | PR-B interfaces consumer contract |
| H-03, retention observation | PR-C perception observer + PR-D skills provider |
| H-05, M-08 | PR-G executable benchmark |
| H-07 | PR-B/PR-C conformance vectors |
| L-03 | PR-D |
| L-02, L-05 | PR-A evidence update |

## 11. Verification after the fixes

| Check | Result |
|---|---|
| `pytest -q` on the Gen-2 branch | **215 passed** (207 Generation-1 + 8 audit/fix tests) |
| `replay verify` | 8 match / 0 regression / 4 incomparable (manifest rebuilt) |
| Repository gate | **pass** (`evidence/20261206_gen1_audit/gate.txt`) |
| No hardware / DDS / device path | `test_no_hardware.py` and `test_dependencies.py` pass |
| New guards | collinear/tilted align rejection, short-axis/yaw insert rejection, NaN/Inf rejection, replay-chain rejection all covered |

The fixes in this branch do **not** close C-03, C-04, C-05, H-04, H-06, H-08 or
H-10; those are contract-level items for PR-B and are not claimed as fixed.

## Related

- [Generation-1](GENERATION_1.md)
- [Skill model](SKILL_MODEL.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [Replay provider](REPLAY_PROVIDER.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [Applications integration](APPLICATIONS_INTEGRATION.md)
- [Acceptance](../ACCEPTANCE.md)
