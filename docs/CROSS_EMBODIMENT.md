# Cross-embodiment compatibility

> Status: **v0.2.0** as of 2026-12-06. Mock and offline validation only. No
> real cross-robot transfer has been performed. The per-skill matrix is
> [CROSS_EMBODIMENT_MATRIX.md](CROSS_EMBODIMENT_MATRIX.md).

## 1. Four compatibility levels

The word "compatible" is too coarse. This repository reports four separate
levels and never collapses them:

| Level | Question | Evidence | v0.2.0 result |
|---|---|---|---|
| Software contract | Do the definition, invocation and result documents validate? | L0 schema and registry tests | Verified |
| Capability declaration | Does the binding provide the required roles, capabilities, measures, units and frames? | L1 capability matcher | Verified for declared pairs |
| Mock validation | Does the mock provider produce the expected simulated outcome? | L1 mock tests | Verified (mock) |
| Hardware validation | Does a real robot perform the skill under supervision? | L5 per-session trials | Unverified — none exists |

A pass at one level says nothing about the next. A mock pass is not evidence
that a real robot can reach, grasp, insert or stop.

## 2. Device identity

Bindings use the `jcheng-devices` JCR naming standard (`JCR-NAMING-001`, v0.2.0,
read 2026-12-03). The JCR ID names the modeled platform; it is not a new device
identity and does not assert a limit.

| Role | JCR ID used by the mock | Registered components |
|---|---|---|
| Five-degree-of-freedom shape | `JCR-MMR-001` | `hiwonder.armpi-ultra`, `hiwonder.armpi-ultra-gripper` |
| Six-degree-of-freedom shape | `JCR-MMR-003` | one `agilex.piper-x` arm and one `agilex.agx-gripper` role of the dual-arm assembly |

The ArmPi Ultra platform is frozen (2026-11-28); it is a mock shape only, not a
target for new hardware work. The PiPER X profile in `jcheng-devices` is
unverified and records two conflicting official joint-range families. Neither
fact is copied into a skill definition.

No JCR ID is invented in this repository. An unknown JCR reference or an unknown
embodiment profile is rejected by binding validation.

## 3. The two mock shapes

| Property | `mock.embodiment.armpi5` | `mock.embodiment.piper6` |
|---|---|---|
| JCR reference | `JCR-MMR-001` | `JCR-MMR-003` |
| Arm DOF | 5 | 6 |
| Reach measure | 0.35 m (fixture) | 0.60 m (fixture) |
| Gripper aperture | 0.02–0.06 m (fixture) | 0.025–0.125 m (fixture) |
| Workspace | x/y ±0.25 m, z 0.02–0.30 m (fixture) | x/y ±0.45 m, z 0.02–0.50 m (fixture) |
| Simulated | true | true |
| Verification | Unverified | Unverified |

Every value is a fixture chosen for test coverage. None is a device fact, a
declared limit or a measurement. The profiles are self-labelled
`provenance.kind: mock_fixture`.

## 4. What the mock proves

The same ten declarations bind to both shapes without editing the definition:

- `manipulation.pick`, `manipulation.transport`, `manipulation.place` and
  `precision.insert` require at least four arm joints, 0.25 m reach and a
  gripper; both shapes satisfy them.
- `manipulation.move_to_pose`, `precision.align`, `verification.verify_insertion`,
  `verification.verify_grasp`, `verification.verify_retention` and
  `recovery.retreat` declare their own role and measure requirements; both
  shapes satisfy them.
- A 30 mm grasp width succeeds on both. An 86 mm width succeeds on the 6-DoF
  shape and is rejected on the 5-DoF shape by its smaller fixture aperture.
- An arm-only binding selects the arm role without a gripper; the four
  gripper-requiring skills are not declared and resolution rejects them rather
  than silently downgrading the action.

This demonstrates that the declarations are free of a hard-coded joint count,
vendor, joint index, camera index, TCP offset, control rate or safety threshold.
It does not demonstrate that either robot can perform the skill.

## 5. What the mock cannot prove

- Reachability, accuracy, repeatability, payload, force or slip.
- That the JCR platform has the fixture's workspace or aperture.
- That a real cell frame maps to `cell` or that a camera observes it.
- That a real provider produces the same failure or recovery behaviour.
- That a skill transfers across vendors with a measured reuse ratio.

The ArmPi Ultra platform is frozen; a future transfer target needs its own JCR
identity, measured cell and supervised evidence. It is not enough to add a YAML
profile.

## 6. Adding a real embodiment

1. Confirm the device and platform identity in `jcheng-devices`; do not invent a
   JCR ID.
2. Measure the cell, the workspace and the tool; do not reuse a mock fixture.
3. Create a real provider and binding outside the mock registry; keep
   `simulated: false` only when the provider is offline or hardware and the
   evidence class supports it.
4. Keep the skill definition unchanged unless the semantics genuinely change;
   a semantic change is a new version.
5. Add supervised, per-session evidence with the operator's authorization.
6. Report reuse and adaptation cost separately for each skill and each robot.

## Related

- [Per-skill compatibility matrix](CROSS_EMBODIMENT_MATRIX.md)
- [Skill model](SKILL_MODEL.md)
- [Laboratory reference](LAB_REFERENCE.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [`jcheng-devices` JCR naming](https://github.com/JCHENG-Robotics/jcheng-devices/blob/main/docs/JCR_NAMING_STANDARD.md)
- [`jcheng-devices` identity index](https://github.com/JCHENG-Robotics/jcheng-devices/blob/main/registry/identity.yaml)
