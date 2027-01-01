# Changelog

All notable changes to this repository are documented here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/). English only.

## [Unreleased]

Generation-1, `0.2.0` candidate, untagged. Offline only; no hardware session
and no production runtime.

### Added

- PiPER X fixed-cell binding/profile **candidate**
  (`docs/PIPER_X_BINDING_CANDIDATE.md`,
  `docs/PIPER_X_PROFILE_CANDIDATE.md`, `profiles/*/candidate.piper_x_cell.yaml`)
  with per-fact verification, provenance and `unknown_facts`. Not admitted: the
  v1 mock schemas fix `simulated: true`; `tests/test_piper_candidate.py` pins
  the admission blocker and the unknowns.
- Chinese laboratory runbook (`LAB_SKILL_EXPERIMENT_RUNBOOK.zh-CN.md`):
  A/B/C/D experiment classes, exact evaluation commands, data layout, labels,
  evidence paths, success/stop conditions and authorization gates.
- First physical evidence campaign (`campaign/`, 2026-12-06): per-skill
  templates, session/trial/label formats, pre-registered evaluation configs and
  four plans for align, insertion, grasp and retention. No data captured.
- Evidence review cards (`docs/EVIDENCE_REVIEW_CARDS.md`): the five unresolved
  physical-evidence questions, what history can still answer, and what new
  static/supervised data must be collected.
- Offline measurement toolkit (`jcheng_skills measure`, 2026-12-06): ten
  analyzers for TCP, camera, cell frame, workspace, gripper fit, stop latency,
  pose arrival, seating, retention dataset validation and evidence hashing.
  All consume JSON; none opens a device, camera, DDS or network path.
- Observation dataset protocol, first physical validation candidates (align,
  verify_insertion, verify_grasp, verify_retention) and the A/B/C/D experiment
  readiness package. Protocols only; no capture and no motion.
- Historical evidence forensics (`docs/HISTORICAL_EVIDENCE_FORENSICS.md`):
  the 57.8/54.1 conflict, the missing 56.3 bundle, 6/7 failure regression,
  four incomparable records, the depth/calibration conflicts and the
  command-completed/physical-failed case, each with source and SHA-256.
- SGC findings register (`docs/SGC_FINDINGS_REGISTER.md`): Critical/High
  status with evidence, including the distinction between FIX IMPLEMENTED,
  VERIFIED, MERGED, CLOSED and BLOCKED.
- Physical evidence plan (`docs/PHYSICAL_EVIDENCE_PLAN.md`): the System
  #156 contact-tolerant code is separated from a real contact validation; the
  no-motion tasks (calibration, gripper sweep, retention capture) are ordered
  before any motion, with the evidence each postcondition needs.
- Hardware validation protocol and safety admission matrix
  (`docs/HARDWARE_VALIDATION_PROTOCOL.md`): per-skill steps, preconditions,
  abort conditions and an evidence record. Not executed; all ten skills are
  `No` today because the real binding is not admitted.
- Replay-corpus expansion audit (`docs/REPLAY_CORPUS_EXPANSION.md`): six real
  candidate sources, none hash-pinnable without inventing an outcome; the
  corpus stays at 12. Inconclusive, with owners and unblock actions.
- Generation-1 `(skill_id, version)` multi-version catalog: archived 0.1.0
  definitions under `skills/archive/0.1.0/`, exact resolution and a dedicated
  migration record (`docs/MIGRATION_0_1_TO_0_2.md`). The active definition is
  still the highest version; the archived versions are not re-certified.
- Algorithm-ownership record (`docs/ALGORITHM_OWNERSHIP.md`) and a
  three-vector conformance fixture produced by the perception five-point
  reference at `9fb3910`; `tests/test_algorithm_conformance.py` compares at
  `1e-12`.
- `verification.verify_insertion` optional `band_calibration`; an uncalibrated
  middle band returns `unknown` instead of `rim_blocked`.
- Generation-2 independent audit `docs/GENERATION_1_INDEPENDENT_AUDIT.md`,
  with Critical/High/Medium/Low findings and a fix map.
- `geometry.py`: one pure planar-geometry module for the mock and traditional
  providers (ordering, rigid fit, shape guards, slot admission).
- Shape guards for `precision.align` (`degenerate_point_set`,
  `point_plane_mismatch` with an optional `plane_tolerance_m`) and per-axis,
  yaw-aware admission for `precision.insert`.
- Generation-1 skill catalog: `manipulation.move_to_pose`,
  `manipulation.place`, `verification.verify_grasp` and
  `verification.verify_retention`, alongside the six v0.1.0 skills.
- `pose_list` and `scalar_list` input/output types for the five-point shape and
  per-point residuals; `min_items`/`max_items` bounds.
- `traditional.geometric` provider: five-point least-squares rigid fit
  (standard library only), slot clearance admission, depth and side-contour
  seating verdicts, and the close-travel band check.
- `replay.recorded` provider, `replayed` result status and replay provenance
  block; twelve hash-pinned records and a deterministic manifest builder.
- `replay verify` regression report: match, regression, improved, incomparable
  and integrity failure; `inconclusive` with no comparable match.
- Applications consumer port (`SkillConsumer`) with resolution, fail-closed
  unknown, timeout and cancellation, plus a local `reagent_transfer` reference
  flow.
- Three replay schemas (record, manifest, report) and a fifth provider/consumer
  component in the architecture.
- Generation-1 documents: capability inventory, generation overview, replay
  provider, validation protocol, applications integration, cross-embodiment
  matrix and Generation-2 roadmap.
- Tests for traditional providers, replay integrity and regression, the
  consumer, the reference flow and cross-embodiment compatibility.

### Changed

- **2027-01-01 — Test dependency: `pytest` 8.3.4 → 9.0.3** (GHSA-6w46-j5rx-g56g,
  temporary-directory handling). Tests only; no runtime change.
- Interface pin moved to `jcheng-interfaces` `v0.9.0` (`>=0.9,<0.10`,
  `sha256:e2688e93…`). This is a declaration pin only: skills has no runtime
  gateway and does not consume the candidate consumer schema until a separate
  adoption PR. Applications/system migration follows the system gateway.
- Owner decisions (2026-12-07): the skill consumer contract v1 is accepted
  (interfaces acceptance PR #42, repo `0.9.0`, new contract hash), the v2
  profile/binding schema is accepted, skills #6 and research #44 are merged,
  and Category C/D hardware work has program-level authorization with a
  per-session gate. The real PiPER binding remains **not admitted** until the
  12 blocking measurements are recorded.
- Replay result producer contract (2026-12-06): a replayed result now reports
  `physical: not_assessed` instead of copying the recorded physical, and its
  replay block carries the canonical `record_sha256` plus the manifest
  `dataset_sha256`. The recorded physical stays in `recorded_physical`. This
  closes the Research #42 producer gaps. The new hashes are **optional** in the
  v1 schemas, so an existing v1 document still validates; the consumer contract
  requires them for a replay. `docs/REPLAY_PROVIDER.md` is updated.
- `export-catalog` (2026-12-06): a read-only 38-entry resolution view for the
  applications consumer candidate, with exact versions, binding hashes,
  provider identity, claim scope and required postconditions.
- `verification.verify_retention` moves to 0.2.0 and gains a
  `traditional.geometric` provider: it consumes the `jcheng-perception`
  observer state (`HELD`/`NOT_HELD`/`SLIPPING`/`OCCLUDED`/`UNKNOWN`/`INVALID`)
  and maps it to `retained`/`not_retained`/`unknown`. Occlusion is not absence;
  a gripper close is not a held object; the observer is feature-level and
  synthetic-tested only, with no real in-hand sequence.
- `manipulation.pick` separates `grasp_closed` (close travel, verified by
  `verify_grasp`) from `grasp_established` (retention, operator-verified until
  an observer exists); its policy is operator. `manipulation.transport` also
  uses the operator policy; provider success no longer bypasses the retention
  postcondition.
- `precision.insert` reports per-axis clearance/residual, yaw error and corner
  sweep; the admission is no longer a centroid-only comparison.
- `precision.align` accepts an optional within-shape `plane_tolerance_m`.
- `manipulation.pick` and `manipulation.transport` move to 0.2.0: transport
  requires a declared retention source and references
  `verification.verify_retention`.
- `precision.align` moves to 0.2.0: five points per shape, provenance and
  correspondence, translation/yaw/residual outputs.
- `precision.insert` moves to 0.2.0: clearance is derived from slot/object
  sizes, and an admitted offline plan returns `unknown` rather than a physical
  success.
- `verification.verify_insertion` moves to 0.2.0: depth and side-contour
  modes, six-value verdict vocabulary and `lateral_assessed: false`.
- Provider registry admits mock, traditional and replay; learned and hybrid
  remain declarations only.
- The provider implementation map is static; the package still has no dynamic
  import and no runtime module.
- Repository version is `0.2.0` (untagged).

### Fixed

- `precision.align` rejects collinear/duplicate/zero-extent shapes and, when
  requested, a shape whose z spread exceeds the plane tolerance.
- `precision.insert` rejects a short-axis residual or a yaw corner sweep that
  consumes the clearance, even when the centroid distance looks acceptable.
- A replay record whose origin is itself a replay is rejected as not an
  independent observation.
- The arm-only binding evidence points at the real compatibility test.
- The side-contour record notes state the 54/15 threshold derivation.
- Non-finite scalars and pose-list components are covered by rejection tests.
- The five-point alignment reference values are reproduced to floating-point
  tolerance, including the 2026-12-05 operator-annotation record.
- A tampered replay record is rejected against the manifest, not just against
  the invocation's self-declared hash.
- An offline insert admission no longer has a path to `succeeded`.

## [0.1.0 candidate]

The initial untagged admission-only scaffold: six reference skills, eight
schemas, capability matching, result classification, a deterministic mock
provider, three mock bindings and the repository gate.
