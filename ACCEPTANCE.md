# Acceptance report

> Status: **pass** as of 2026-12-05 for the v0.1.0 candidate.
> Operator: automated ZCode session. Reviewer: pending.
> Scope: repository structure, eight repository-local schemas, registry and
> content validation, capability matching, result classification, the mock
> provider, the CLI, the repository gate and relative links.
> No motion command was sent; the repository has no device, DDS, gateway or
> executor path.

## 1. Gates

| Gate | Command | Level | Result | Evidence |
|---|---|---|---|---|
| Repository gate | `bash scripts/check_repo_gate.sh` | L0 | pass | [evidence/20261205_m0_m3_scaffold/gate.txt](evidence/20261205_m0_m3_scaffold/gate.txt) |
| Catalog validation | `jcheng-skills validate --root .` | L0 | pass — 6 skills, 1 provider, 3 bindings, 0 errors | [evidence/20261205_m0_m3_scaffold/validate.txt](evidence/20261205_m0_m3_scaffold/validate.txt) |
| No-hardware boundary | `python3 -m pytest -q tests/test_no_hardware.py` | L0 | pass | [evidence/20261205_m0_m3_scaffold/pytest.txt](evidence/20261205_m0_m3_scaffold/pytest.txt) |
| Unit, content and result tests | `python3 -m pytest -q` | L1 | pass — count recorded in the evidence log | [evidence/20261205_m0_m3_scaffold/pytest.txt](evidence/20261205_m0_m3_scaffold/pytest.txt) |
| Capability matching | `jcheng-skills compatibility --root .` | L1 | pass — 15 declared pairs | [evidence/20261205_m0_m3_scaffold/compatibility.txt](evidence/20261205_m0_m3_scaffold/compatibility.txt) |
| Mock execution | `jcheng-skills test-mock …` for every reference skill | L1 | pass — 7 simulated runs, 0 hardware | [evidence/20261205_m0_m3_scaffold/test-mock.txt](evidence/20261205_m0_m3_scaffold/test-mock.txt) |
| Documentation links | `python3 -m pytest -q tests/test_docs.py` | L0 | pass | [evidence/20261205_m0_m3_scaffold/pytest.txt](evidence/20261205_m0_m3_scaffold/pytest.txt) |
| Mock integration | Not applicable | L2 | Not applicable | No consumer exists in v0.1.0 |
| Mock end-to-end | Not applicable | L3 | Not applicable | No runtime graph exists |
| Replay | Not applicable | L4 | Not applicable | No recorded skill run exists |
| Hardware | Not applicable | L5 | Not applicable | No device, executor or motion authorization |

## 2. Verified claims

| Claim | Level | Evidence |
|---|---|---|
| The repository ships the admission and documentation set required by `.github`. | L0 | `tests/test_contract.py`, gate output |
| Every JSON Schema is a valid Draft 2020-12 document with local `$ref`s only. | L0 | `tests/test_schemas.py` |
| The registry, six skills, one provider and three bindings validate with zero errors. | L0 | `tests/test_registry.py`, `validate` evidence |
| Duplicate IDs, wrong paths, missing files, version drift, unknown providers, unknown binding skills, missing profiles and verified simulated bindings fail closed. | L1 | `tests/test_registry.py` |
| Required capabilities, numeric measures, units and frame mappings are matched; an arm-only binding rejects grasp and insert skills. | L1 | `tests/test_capability.py` |
| Units are compared literally and no implicit conversion happens; wrong units and frames are rejected. | L1 | `tests/test_mock_provider.py`, `tests/test_invocation.py` |
| A stale or invalid observation is rejected before execution. | L1 | `tests/test_mock_provider.py`, `tests/test_invocation.py` |
| Execution and physical outcome are separate; a completed execution with an unverified physical outcome is not success. | L1 | `tests/test_results.py` |
| A mock success uses `simulated_success` and can never be `succeeded`. | L1 | `tests/test_results.py`, `tests/test_mock_provider.py` |
| `UNKNOWN` requires manual recovery and never auto-retries. | L1 | `tests/test_results.py` |
| Every provider-emitted failure code belongs to the skill taxonomy or the engine's core set. | L1 | `tests/test_results.py`, `tests/test_mock_provider.py` |
| The same skill declaration binds to a 5-DoF and a 6-DoF mock profile without changing the definition. | L1 (mock) | `tests/test_capability.py`, `tests/test_mock_provider.py` |
| Local evidence references are path-contained and hash-checked; external references are commit-pinned and never verify this implementation. | L1 | `tests/test_evidence.py` |
| The package imports only the standard library, PyYAML and jsonschema; the module graph is acyclic. | L0 | `tests/test_dependencies.py` |
| Root and `docs/` relative links resolve; the English and Chinese READMEs agree on the core facts. | L0 | `tests/test_docs.py` |

## 3. Not verified

| Item | Reason | Risk |
|---|---|---|
| Any skill on hardware | No device access, no executor, no per-session motion authorization and no safe stop path in v0.1.0. | A mock pass says nothing about reach, accuracy, force, slip, latency or safety. |
| Physical task success | The library does not execute tasks; applications and system own execution. | A skill result is not a task result. |
| Cross-embodiment transfer | The two profiles are mock fixtures, not measured robots. | Reuse ratio and adaptation cost are unknown. |
| `precision.insert` contact behaviour | Contact-tolerant insert is an open system PR (#156); the merged perception `insert_servo` was not run on hardware. | A 1 mm clearance insertion needs contact or self-centring; the mock only predicts geometry. |
| `verification.verify_insertion` lateral accuracy | The merged side-view check separates down from not-down; no lateral estimator works. | A seated verdict does not prove lateral alignment. |
| Real provider (traditional, learned, hybrid, replay) | Only the mock provider is implemented; other kinds need a reviewed runner. | Provider architecture is untested beyond the mock. |
| Applications, benchmark or ops integration | M4+ is planned; no consumer contract exists. | The repository-local schemas may change before a consumer. |
| Device compatibility | No device profile is parsed; mock measures are fixtures. | A JCR reference in a binding is not a compatibility claim. |

## 4. Limitations

- A schema pass is not a safety certification, a device-compatibility statement
  or a task acceptance result.
- Every mock result is a geometric fixture check. It is not a simulation of
  robot dynamics, contact, slip, latency or failure recovery.
- Mock embodiment values are chosen for test coverage. They are not device
  facts, declared limits or measurements.
- The six reference skills are `Experimental` and `Unverified`. External lab
  evidence is recorded with its true scope and `supports_claim: false`.
- The failed place trial from 2026-12-01 stays failed. A completed command is
  not a seated tray.
- The repository is not in `ecosystem.lock.yaml` and has no runtime edge. A
  future runtime surface requires an interfaces proposal and a new admission
  decision.
- The software stop on the laboratory robot is not an e-stop; the platform has
  no brake, encoder or self-collision model. Nothing in this repository changes
  that fact.

## 5. Sign-off

| Role | Name | Date | Result |
|---|---|---|---|
| Operator | automated ZCode session | 2026-12-05 | pass at L0/L1 |
| Reviewer | pending | — | pending |

The repository remains `Experimental` until a real reviewer accepts the
evidence and the Owner admits it. The single organization account cannot
self-approve.

## 6. Machine-readable report

`jcheng-skills validate --root . --json` emits a deterministic catalog report.
It is **not** an `acceptance-report.v1` document and is not published as one:
no cross-repository acceptance-report contract is consumed in v0.1.0.

## Related

- [README](README.md)
- [Roadmap](ROADMAP.md)
- [Architecture audit](docs/ARCHITECTURE_AUDIT_20261205.md)
- [Laboratory reference mapping](docs/LAB_REFERENCE.md)
- [Safety boundaries](docs/SAFETY_BOUNDARIES.md)
- [`.github` documentation standard](https://github.com/JCHENG-Robotics/.github/blob/main/docs/documentation-standard.md)
