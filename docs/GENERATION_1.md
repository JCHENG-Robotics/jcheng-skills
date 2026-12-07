# Generation-1

> Status: **offline candidate v0.2.0** as of 2026-12-06, untagged. Generation-1
> adds real offline algorithms, a replay provider and an applications consumer
> contract. It does not add a runtime node, a device path or motion authority.

## 1. What changed from v0.1.0

| Area | v0.1.0 | Generation-1 |
|---|---|---|
| Skill catalog | 6 definitions | 10 definitions: adds `move_to_pose`, `place`, `verify_grasp`, `verify_retention`; refines `pick`, `transport`, `align`, `insert`, `verify_insertion` |
| Input model | pose/scalar/boolean/enum/text | adds `pose_list` and `scalar_list` for the five-point fit and per-point residuals |
| Providers | mock only | mock, traditional and replay; learned/hybrid remain declarations only |
| Real algorithms | none | five-point rigid fit, slot clearance admission, depth and side-contour verdicts, close-travel band |
| History | external references only | 12 hash-pinned replay records with a manifest, provenance and regression report |
| Applications | none | a transport-neutral consumer port and a local reference flow; no production adapter |
| Schemas | 8 | 11: adds replay record, manifest and report |
| Tests | 138 | 219 across unit, contract, replay, consumer, flow and cross-embodiment |

The repository remains `Experimental`. No skill is `Verified`; no hardware
session was run and none is authorized by this document.

## 2. Skill catalog

| Skill | Version | Lifecycle | Providers | Physical postcondition |
|---|---|---|---|---|
| `manipulation.pick` | 0.2.0 | experimental | mock | grasp established; verified by `verification.verify_grasp` |
| `manipulation.transport` | 0.2.0 | experimental | mock | object at goal and still held; retention verified by `verification.verify_retention` |
| `manipulation.move_to_pose` | 0.1.0 | experimental | mock | pose requested; arrival is operator-verified |
| `manipulation.place` | 0.1.0 | experimental | mock | object released at the target; seating is a separate observation |
| `precision.align` | 0.2.0 | experimental | mock, traditional | rigid correction and residuals measured |
| `precision.insert` | 0.2.0 | experimental | mock, traditional | inserted to depth; verified by `verification.verify_insertion` |
| `verification.verify_insertion` | 0.2.0 | experimental | mock, traditional | seating verdict recorded |
| `verification.verify_grasp` | 0.1.0 | experimental | mock, traditional | close travel consistent with the object |
| `verification.verify_retention` | 0.2.0 | experimental | mock, traditional | observer state mapped to retained/not-retained/unknown; no real in-hand sequence |
| `recovery.retreat` | 0.1.0 | experimental | mock | bounded retreat pose requested; no latch/lease change |

Every skill keeps `authority: none`, `holds_lease: false`,
`lease: required_for_motion` and `stop: jcheng-system`. The lease field is a
schema const and a statement about the system layer, not a lease request.

## 3. Provider support

| Provider | Kind | Evidence | Supports |
|---|---|---|---|
| `mock.geometric` | mock | L1 | all 10 |
| `traditional.geometric` | traditional offline | L2 | `align`, `insert`, `verify_insertion`, `verify_grasp`, `verify_retention` (feature-level, synthetic) |
| `replay.recorded` | replay | L4 | all 10 (records exist for 6 skill IDs) |
| learned / hybrid | not admitted | — | declaration only |

A traditional provider never executes motion. `precision.insert` returns
`unknown` with `physical_outcome_not_observed` when the geometry is admitted;
it does not pretend the insertion happened. A replay result has status
`replayed`, never `succeeded`.

## 4. What Generation-1 actually verified

| Claim | Level | Evidence |
|---|---|---|
| The five-point rigid fit reproduces the reference algorithm to floating-point tolerance | L2 | `tests/test_traditional.py`; replay record `rec.align.five-point-20261205` |
| The side-contour classifier reproduces seated 68 px, rim 44/24 px and empty 0 px | L2/L4 | 4 replay records; `tests/test_replay.py` |
| The close-travel classifier reproduces 58.1 mm good and 54.1/47.1 mm bad | L2/L4 | 3 replay records; `tests/test_traditional.py` |
| The geometric insert admission refuses to claim a physical insertion | L1/L2 | `tests/test_traditional.py`, reference flow |
| The retention observer state maps to retained/not-retained/unknown without turning occlusion into absence | L1/L2 | `tests/test_traditional.py`, `tests/test_retention_observer.py` (perception PR #87) |
| A replay result is never a new execution or a success | L1 | `tests/test_replay.py` |
| The consumer fails closed on unknown, timeout, cancellation and stale observation | L1 | `tests/test_consumer.py`, `tests/test_reagent_transfer_flow.py` |
| The same definitions bind to 5-DoF and 6-DoF mock profiles unchanged | L1 | `tests/test_cross_embodiment.py` |
| The arm-only profile rejects the four gripper skills explicitly | L1 | `tests/test_cross_embodiment.py` |
| No hardware, DDS, device or execution path exists | L0 | `tests/test_no_hardware.py`, `tests/test_dependencies.py` |

## 5. What Generation-1 did not verify

- Any skill on a physical robot.
- Retention during transport.
- Contact-aware insertion, jam recovery or spiral descent.
- Lateral alignment from the side view.
- Arrival accuracy or repeatability.
- Cross-robot transfer, including ArmPi Ultra, AR5 or JCR-MMR-002.
- A learned or hybrid provider.
- A production applications adapter or a scenario run.

The system 2026-12-01 evidence is recorded as `S` in the cross-embodiment
matrix, not as a verification of this library.

## 6. Boundaries

This repository does not orchestrate tasks, own task success, acquire
perception, host a model, drive a device, hold a lease or execute motion.
`manipulation.pick` and `manipulation.place` are atomic skills; the
`reagent_transfer` sequence is applications' responsibility. The local
reference flow in `tests/test_reagent_transfer_flow.py` is a contract test, not
a second orchestrator.

## Related

- [Capability inventory](SKILL_CAPABILITY_INVENTORY.md)
- [Replay provider](REPLAY_PROVIDER.md)
- [Applications integration](APPLICATIONS_INTEGRATION.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [Generation-2 roadmap](GENERATION_2_ROADMAP.md)
