# Acceptance report

> Status: **pass** as of 2026-12-06 for the v0.2.0 Generation-1 candidate.
> Operator: automated ZCode session. Reviewer: pending.
> Scope: repository structure, eleven repository-local schemas, ten skill
> definitions, three provider kinds, twelve replay records, the consumer port,
> the reference flow, the cross-embodiment matrix, the repository gate and
> relative links.
> No motion command was sent; the repository has no device, DDS, gateway or
> executor path.

## Main branch (2026-12-07)

Main now pins `jcheng-interfaces` v0.9.0 (`sha256:e2688e93…`) in [capability.yaml](capability.yaml) ([#9](https://github.com/JCHENG-Robotics/jcheng-skills/pull/9), 2026-12-07). The repository CI passed on the updated main commit. The dated evidence below retains its original contract version and scope.

## 1. Gates

| Gate | Command | Level | Result | Evidence |
|---|---|---|---|---|
| Repository gate | `bash scripts/check_repo_gate.sh` | L0 | pass | [evidence/20261206_gen1_offline/gate.txt](evidence/20261206_gen1_offline/gate.txt) |
| Catalog validation | `jcheng-skills validate --root .` | L0 | pass — 10 skills, 3 providers, 3 bindings, 0 errors | [evidence/20261206_gen1_offline/validate.txt](evidence/20261206_gen1_offline/validate.txt) |
| No-hardware boundary | `python3 -m pytest -q tests/test_no_hardware.py` | L0 | pass | [evidence/20261206_gen1_offline/pytest.txt](evidence/20261206_gen1_offline/pytest.txt) |
| Unit, content, replay, consumer and flow tests | `python3 -m pytest -q` | L1/L2/L4 | pass — count recorded in the evidence log | [evidence/20261206_gen1_offline/pytest.txt](evidence/20261206_gen1_offline/pytest.txt) |
| Capability matching | `jcheng-skills compatibility --root .` | L1 | pass — 26 declared pairs | [evidence/20261206_gen1_offline/compatibility.txt](evidence/20261206_gen1_offline/compatibility.txt) |
| Mock execution | `jcheng-skills test-mock …` for every reference skill | L1 | pass — 11 simulated runs, 0 hardware | [evidence/20261206_gen1_offline/test-mock.txt](evidence/20261206_gen1_offline/test-mock.txt) |
| Traditional execution | `jcheng-skills test-provider --provider traditional.geometric` | L2 | pass — align/seating/grasp/retention verdicts; insert is `unknown` by design | [evidence/20261206_gen1_offline/traditional.txt](evidence/20261206_gen1_offline/traditional.txt) |
| Replay manifest | `python3 scripts/build_replay_manifest.py --check` | L4 | pass — 12 records, hashes current | [evidence/20261206_gen1_offline/replay.txt](evidence/20261206_gen1_offline/replay.txt) |
| Replay regression | `jcheng-skills replay verify --provider traditional.geometric` | L4 | pass — 8 match, 0 regression, 4 incomparable | [evidence/20261206_gen1_offline/replay.txt](evidence/20261206_gen1_offline/replay.txt) |
| Documentation links | `python3 -m pytest -q tests/test_docs.py` | L0 | pass | [evidence/20261206_gen1_offline/pytest.txt](evidence/20261206_gen1_offline/pytest.txt) |
| Mock integration | Not applicable | L2 | Not applicable | No external consumer exists |
| Mock end-to-end | Not applicable | L3 | Not applicable | No runtime graph exists |
| Replay | pass — 12 records | L4 | pass | Replay evidence above |
| Hardware | Not applicable | L5 | Not applicable | No device, executor or motion authorization |

## 2. Verified claims

| Claim | Level | Evidence |
|---|---|---|
| The repository ships the admission and documentation set required by `.github`. | L0 | `tests/test_contract.py`, gate output |
| Every JSON Schema is a valid Draft 2020-12 document with local `$ref`s only. | L0 | `tests/test_schemas.py` |
| The registry, ten skills, three providers and three bindings validate with zero errors. | L0 | `tests/test_registry.py`, validate evidence |
| Duplicate IDs, wrong paths, missing files, version drift, unknown providers, unknown binding skills, missing profiles and verified simulated bindings fail closed. | L1 | `tests/test_registry.py` |
| Required capabilities, numeric measures, units and frame mappings are matched; an arm-only binding rejects grasp and insert skills. | L1 | `tests/test_capability.py`, `tests/test_cross_embodiment.py` |
| `pose_list` and `scalar_list` inputs enforce element type, item count, frame and unit. | L1 | `tests/test_invocation.py` |
| A stale or invalid observation is rejected before execution. | L1 | `tests/test_mock_provider.py`, `tests/test_consumer.py` |
| Execution and physical outcome are separate; a completed execution with an unverified physical outcome is not success. | L1 | `tests/test_results.py` |
| A mock success uses `simulated_success` and can never be `succeeded`. | L1 | `tests/test_results.py`, `tests/test_mock_provider.py` |
| A traditional result uses evidence class `offline` and cannot turn an unobserved action into success. | L1/L2 | `tests/test_traditional.py` |
| The five-point rigid fit reproduces the reference values to floating-point tolerance. | L2 | `tests/test_traditional.py` |
| The side-contour and close-travel classifiers reproduce the historical records. | L4 | `tests/test_replay.py` |
| A replay result is `replayed`, never `succeeded`, and carries provenance. | L1 | `tests/test_replay.py` |
| A tampered record fails the manifest hash; a wrong invocation hash fails closed. | L1 | `tests/test_replay.py` |
| The consumer fails closed on unknown, timeout, cancellation and stale observation. | L1 | `tests/test_consumer.py`, `tests/test_reagent_transfer_flow.py` |
| The reference reagent-transfer flow branches correctly for every failure case. | L1 | `tests/test_reagent_transfer_flow.py` |
| The same skill declarations bind to 5-DoF and 6-DoF mock profiles unchanged. | L1 | `tests/test_cross_embodiment.py` |
| The package imports only the standard library, PyYAML and jsonschema; the module graph is acyclic and has no dynamic import. | L0 | `tests/test_dependencies.py` |
| Root and `docs/` relative links resolve; the English and Chinese READMEs agree on the core facts. | L0 | `tests/test_docs.py` |

## 3. Not verified

| Item | Reason | Risk |
|---|---|---|
| Any skill on hardware | No device access, no executor, no per-session motion authorization and no safe stop path in this repository. | A mock or offline pass says nothing about reach, accuracy, force, slip, latency or safety. |
| Physical task success | The library does not execute tasks; applications and system own execution. | A skill result is not a task result. |
| Retention during transport | No verified in-hand or lift-slip observer exists; `verification.verify_retention` is definition-only. | Transport can lose the object without a verdict. |
| Contact-tolerant insert | Contact control, spiral descent and jam recovery are not implemented; system PR #156 is not part of this repository. | A 1 mm clearance needs contact or self-centring. |
| Lateral alignment from the side view | No lateral estimator produced a usable signal. | A seated verdict does not prove lateral alignment. |
| Arrival accuracy | `manipulation.move_to_pose` and `place` do not measure arrival. | A completed command is not a measured pose. |
| Cross-embodiment transfer | The two full profiles are mock fixtures; AR5/JCR-MMR-002 have no local hardware or calibration. | Reuse ratio and adaptation cost on hardware are unknown. |
| Learned or hybrid provider | Not admitted; no model provenance or policy contract. | The provider architecture is untested beyond mock/traditional/replay. |
| Production applications adapter | Blocked on an interfaces proposal and an applications review. | A repo-local contract may change before a consumer. |
| Benchmark result | No skill suite is pre-registered in `jcheng-benchmark`. | No independent measurement exists. |

## 4. Limitations

- A schema pass is not a safety certification, a device-compatibility statement
  or a task acceptance result.
- Every mock result is a geometric fixture check. It is not a simulation of
  robot dynamics, contact, slip, latency or failure recovery.
- The traditional provider computes from supplied measurements; it does not
  acquire them. An operator annotation is not an automatic detection.
- A replay is a historical read, not a new hardware experiment; it never
  becomes `succeeded`.
- The 2026-12-01 system evidence is system-level. The cross-embodiment matrix
  marks it `S` and does not validate this library on hardware.
- The failed tray place from 2026-12-01 stays failed; a completed command is not
  a seated tray.
- The repository is not in `ecosystem.lock.yaml` and has no runtime edge. A
  future runtime edge requires an interfaces proposal and a new admission
  decision.
- The software stop on the laboratory robot is not an e-stop; the platform has
  no brake, encoder or self-collision model. Nothing in this repository changes
  that fact.

## 5. Sign-off

| Role | Name | Date | Result |
|---|---|---|---|
| Operator | automated ZCode session | 2026-12-06 | pass at L0/L1/L2/L4 |
| Reviewer | pending | — | pending |

The repository remains `Experimental` until a real reviewer accepts the
evidence. The single organization account cannot self-approve.

## 6. Machine-readable reports

`jcheng-skills validate --root . --json` emits a deterministic catalog report.
`jcheng-skills replay --root . verify --json` emits a `replay-report.v1`
document. Neither is an `acceptance-report.v1` document and neither is
published as one.

## Related

- [README](README.md)
- [Generation-1](docs/GENERATION_1.md)
- [Capability inventory](docs/SKILL_CAPABILITY_INVENTORY.md)
- [Replay provider](docs/REPLAY_PROVIDER.md)
- [Validation protocol](docs/SKILL_VALIDATION_PROTOCOL.md)
- [Cross-embodiment matrix](docs/CROSS_EMBODIMENT_MATRIX.md)
- [Architecture audit](docs/ARCHITECTURE_AUDIT_20261205.md)
- [Laboratory reference mapping](docs/LAB_REFERENCE.md)
- [Safety boundaries](docs/SAFETY_BOUNDARIES.md)
- [`.github` documentation standard](https://github.com/JCHENG-Robotics/.github/blob/main/docs/documentation-standard.md)
