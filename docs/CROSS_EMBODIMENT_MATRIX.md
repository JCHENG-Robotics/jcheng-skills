# Cross-embodiment compatibility matrix — Generation-1

> Status: **offline only** as of 2026-12-06. No real cross-robot transfer has
> been performed. The matrix separates mock compatibility, offline algorithm
> compatibility, replay support and system-level hardware evidence. It never
> upgrades one into another.

## 1. Device authority

Device facts are read from `jcheng-devices` at
`e9be887ccf1c1e73947ad90410eace590a0c66e5` (2026-12-06). This repository
does not add a device fact, a limit or a measurement.

| Platform | JCR | Registered components | DOF | Device status |
|---|---|---|---|---|
| ArmPi Ultra | `JCR-MMR-001` | `hiwonder.armpi-ultra`, `hiwonder.armpi-ultra-gripper`, chassis | 5 | `reference`, `partially_verified`; platform frozen 2026-11-28 |
| PiPER X dual-arm | `JCR-MMR-003` | one `agilex.piper-x`, one `agilex.agx-gripper` role | 6 | `candidate`, `data_status: partial`, `unverified`; vendor data only in the profile |
| AR5 / JCR-MMR-002 | `JCR-MMR-002` | `rokae.ar5l`, `rokae.ar5r` | 7 (vendor data) | `planned`, `partial`, `unverified`; no local unit, controller session or calibration |

The ArmPi Ultra is frozen and is not a target for new hardware work. The AR5
and JCR-MMR-002 data are vendor-published and were not measured locally; they are not a
transfer target in Generation-1. Only the PiPER X cell has supervised system
evidence from 2026-12-01/02, and that evidence belongs to `jcheng-system`.

## 2. Compatibility levels used in the matrix

| Code | Meaning | Evidence class |
|---|---|---|
| `M` | Mock compatibility: the definition, binding, capability and frame match and the deterministic mock predicts an outcome | L1 |
| `O` | Offline compatibility: the traditional provider reproduces a historical offline verdict | L2 |
| `R` | Replay: a hash-pinned historical record exists and replays | L4 |
| `S` | System-level hardware evidence exists for the action, but it does **not** validate this skill implementation | L5 (system) |
| `—` | Explicitly rejected: the binding does not declare the skill or the capability matcher rejects it | negative test |
| `?` | Not assessed: no binding, record or hardware evidence | none |

## 3. The matrix

| Skill | ArmPi Ultra 5-DoF + gripper | PiPER X 6-DoF + gripper | Arm-only 5-DoF | AR5 / JCR-MMR-002 7-DoF |
|---|---|---|---|---|
| `manipulation.pick` | M | M, R, S | — (no gripper) | ? |
| `manipulation.transport` | M | M, R, S | — (no gripper) | ? |
| `manipulation.move_to_pose` | M | M, S | M | ? |
| `manipulation.place` | M | M, R, S (one success and one failure) | — (no gripper) | ? |
| `precision.align` | M, O | M, O, R | M, O | ? |
| `precision.insert` | M, O (admission only) | M, O (admission only), R (failure record) | — (no gripper) | ? |
| `verification.verify_insertion` | M, O | M, O, R | M, O | ? |
| `verification.verify_grasp` | M, O | M, O, R | M, O | ? |
| `verification.verify_retention` | M | M | M | ? |
| `recovery.retreat` | M | M, S | M | ? |

`S` is deliberately not a skill verification. For example, `manipulation.pick`
has system evidence of one supervised grasp (58.1 mm close, lifted and seated),
but the mock and the skill library have not been validated on hardware. The
ArmPi column has no `S`: the platform is frozen and no new session was run.

## 4. Capability differences and explicit rejection

| Difference | Effect on the definitions | Observed in |
|---|---|---|
| Arm DOF 5 vs 6 | `precision.align` and `precision.insert` require at least 5 joints; `pick`, `transport`, `move_to_pose`, `place` and `retreat` require at least 4. The same definition binds to both full profiles. | compatibility tests, `compatibility` CLI |
| Gripper present vs absent | `pick`, `transport`, `place` and `insert` require `end_effector.position_control` and an aperture measure. The arm-only binding does not declare them, so resolution rejects them; it is not a silent downgrade. | `binding.mock.armpi_arm_only` |
| Workspace | Mock envelopes are fixtures (`armpi5` ±0.25 m, `piper6` ±0.45 m), not device facts. A target outside the fixture envelope is rejected. | `target_out_of_workspace` |
| Frames | Every skill uses the semantic `cell` frame; each binding maps it to `mock_cell`. A real binding needs a measured cell frame, not a rename. | `frame_map`, `input_frame` |
| Aperture | An 86 mm grasp succeeds on the 6-DoF fixture (0.125 m) and is rejected on the 5-DoF fixture (0.06 m). | `grasp_width_out_of_range` |
| Verification source | A close travel is not retention; a side contour is not lateral alignment; an offline admission is not an insertion. The result vocabulary carries the difference. | `verification.*`, `precision.insert` |

## 5. Reuse and adaptation cost

| Measure | Value | Scope |
|---|---|---|
| Definition reuse on the two full mock profiles | 10/10 skills bind unchanged | Mock (L1) |
| Definition reuse on the arm-only profile | 6/10 skills; 4 rejected for the missing gripper | Mock (L1) |
| Offline algorithm reuse | 4/10 skills have a traditional provider; 4/4 reproduce their historical offline verdict | Offline (L2) |
| Replay coverage | 12 hash-pinned records; 8 comparable to the traditional provider, 4 replay-only | Replay (L4) |
| Hardware transfer | 0 skills validated by this library on a real robot | none |
| AR5/JCR-MMR-002 transfer | Not assessed: no local hardware, controller session, calibration or permission | none |

The adaptation cost for a new arm is therefore **not** a YAML edit. It is a
measured cell, a measured tool, a real binding, a provider that observes the
physical outcome and a supervised per-session authorization. The mock matrix
only proves that the contract is not hard-coded to one vendor or joint count.

## 6. Provider support by embodiment

| Provider | ArmPi 5-DoF | PiPER 6-DoF | Arm-only | AR5/JCR-MMR-002 |
|---|---|---|---|---|
| `mock.geometric` | all 10 | all 10 | 6 declared | none |
| `traditional.geometric` | align, insert, verify_insertion, verify_grasp, verify_retention (feature-level) | align, insert, verify_insertion, verify_grasp, verify_retention (feature-level) | align, verify_insertion, verify_grasp, verify_retention (feature-level) | none |
| `replay.recorded` | no ArmPi records | all records | no arm-only records | none |
| `learned` / `hybrid` | not admitted | not admitted | not admitted | not admitted |

A provider is admitted only when its module exposes a handler for every skill
it declares. A learned or hybrid provider needs a model-provenance contract and
a reviewed runner before it can appear in this table.

## 7. What would count as a real transfer

1. A measured cell and tool for the target platform, recorded in its own
   repository.
2. A real binding with `simulated: false` and a measured `cell` mapping.
3. A supervised, per-session operator authorization.
4. A physical result observed by an independent measurement, not by the command
   that produced it.
5. A pre-registered protocol and a sample size large enough to report a bound;
   a single trial stays a single trial.

Until all five exist, the matrix reports `S` for system-level evidence and `?`
for every unmeasured platform.

## Related

- [Cross-embodiment model](CROSS_EMBODIMENT.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [Skill model](SKILL_MODEL.md)
- [`jcheng-devices` identity index](https://github.com/JCHENG-Robotics/jcheng-devices/blob/main/registry/identity.yaml)
- [`jcheng-devices` device registry](https://github.com/JCHENG-Robotics/jcheng-devices/tree/main/registry/devices)
