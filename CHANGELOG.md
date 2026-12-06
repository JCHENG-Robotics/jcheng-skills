# Changelog

All notable changes to this repository are documented here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/). English only.

## [Unreleased]

Generation-1, `0.2.0` candidate, untagged. Offline only; no hardware session
and no production runtime.

### Added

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

- `manipulation.pick` and `manipulation.transport` move to 0.2.0: pick's
  physical grasp is verified by `verification.verify_grasp`; transport requires
  a declared retention source and references `verification.verify_retention`.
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

- The five-point alignment reference values are reproduced to floating-point
  tolerance, including the 2026-12-05 operator-annotation record.
- A tampered replay record is rejected against the manifest, not just against
  the invocation's self-declared hash.
- An offline insert admission no longer has a path to `succeeded`.

## [0.1.0 candidate]

The initial untagged admission-only scaffold: six reference skills, eight
schemas, capability matching, result classification, a deterministic mock
provider, three mock bindings and the repository gate.
