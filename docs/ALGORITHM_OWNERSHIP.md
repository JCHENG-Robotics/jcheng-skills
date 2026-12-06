# Algorithm ownership and conformance

> Status: **resolved for the offline skills layer**, 2026-12-06. The skills
> repository re-implements pure geometry for its own provider, but it does not
> become the authority for a perception or system algorithm. The reference
> implementations stay in their owning repositories; the skills copy is bounded
> by a conformance fixture and never imported at runtime.

## 1. Ownership matrix

| Algorithm | Authority | Skills implementation | Conformance evidence | Runtime dependency |
|---|---|---|---|---|
| Five-point planar rigid fit | `jcheng-perception/scripts/five_point_align.py` at `9fb3910` | `src/jcheng_skills/geometry.py` (`order`, `correspond`, `rigid_fit`) | `tests/fixtures/conformance/five_point_reference.json` + `tests/test_algorithm_conformance.py` (3 vectors, 1e-12 tolerance) | None |
| Slot placement gate | `jcheng-perception/scripts/slot_zone.py` (convex footprint + z window) | `geometry.insert_admission`: per-axis residual, per-axis clearance, yaw corner sweep | `tests/test_traditional.py` (`insert` cases) | None |
| Side-view seating | `jcheng-perception/scripts/side_slot_check.py` (acquisition, contour drop) | `verification.verify_insertion` consumes a caller-supplied drop; no OpenCV in the provider | Replay records 68/44/24/0 px; `tests/test_replay.py` | None |
| Close-travel gate | `jcheng-system/deploy/piper-cell/grasp_mve.py` (device band 57.0–59.5 mm) | `verification.verify_grasp` consumes the caller's expected width/tolerance; no hard-coded band | Replay records 58.1/54.1/47.1 mm; `tests/test_traditional.py` | None |
| Retention observation | `jcheng-perception` `jcheng_perception_core/retention.py` (PR #87) | `verification.verify_retention` maps the observer state; it does not acquire | `tests/test_traditional.py` retention cases; perception's synthetic tests | None |

## 2. Why the skills copy exists

The skill library is an offline L3 repository. A provider may not import
`jcheng_perception`, open a camera or call a system gateway. The pure geometry
is therefore copied into `geometry.py` so the provider can run in-process
without a cross-repository runtime edge.

That copy is **not** a second source of truth:

- the reference tool and its commit are recorded in the conformance fixture;
- the fixture values are produced by the reference, not by the skills code;
- a change to the skills geometry that diverges fails the conformance test;
- a change to the reference requires a new fixture and a reviewed update.

## 3. What is deliberately not duplicated

- Image acquisition, contour extraction and camera calibration stay in
  `jcheng-perception`; the skills provider consumes scalar features.
- The device close-travel band stays a system/device calibration; the skills
  provider takes the expected width and tolerance as caller inputs.
- The convex placement gate stays in perception; `precision.insert` is a
  stricter offline admission with per-axis and yaw terms, not the gate, and it
  never claims a seated insertion.
- The retention observer stays in perception; the skills provider maps its
  state and never re-derives presence or slip from images.

## 4. Conformance procedure

```bash
# Reference (perception worktree at 9fb3910)
python3 scripts/five_point_align.py \
  --tray-seed case.tray.json --slot-seed case.slot.json \
  --tray-size-mm 128 86 --slot-size-mm 130 88 --json

# Skills
python3 -m pytest -q tests/test_algorithm_conformance.py
```

The fixture stores the reference points, translation, yaw and per-point
residuals. The skills test runs the same points through `geometry.order`,
`geometry.correspond` and `geometry.rigid_fit` and compares at `1e-12`.

## 5. Remaining gaps

- The slot admission is not the convex `slot_zone` footprint; it is a
  rectangular per-axis model. A future shared geometry contract would need an
  interfaces review; it is not introduced here.
- The side-view middle band is only labelled on four frames; `band_calibration:
  uncalibrated` returns `unknown` instead of `rim_blocked`.
- The close-travel band is device-specific; the skill cannot validate a band it
  did not receive.
- The retention observer is feature-level and synthetic-tested; it does not
  measure force or real slip.

## Related

- [Generation-1 independent audit](GENERATION_1_INDEPENDENT_AUDIT.md)
- [Skill model](SKILL_MODEL.md)
- [Cross-embodiment matrix](CROSS_EMBODIMENT_MATRIX.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [Migration 0.1 → 0.2](MIGRATION_0_1_TO_0_2.md)
