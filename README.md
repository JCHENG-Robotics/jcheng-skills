# jcheng-skills

**English** | [简体中文](README.zh-CN.md)

Hardware-agnostic, composable, versioned and evidence-backed robotic skill
library. It defines what a single reusable robot skill means — inputs, outputs,
units, frames, preconditions, physical postconditions, failure taxonomy,
recovery and verification — validates those declarations offline, matches them
against an embodiment binding, and runs a deterministic mock, a traditional
offline algorithm or a hash-pinned historical replay. It is a L3 capability
repository with the `SKILL` role; it is outside the runtime dependency graph
and has no path to motion.

> Status: **Experimental** as of 2026-12-06, v0.2.0 candidate (untagged). Ten
> reference skills exist with mock, traditional and replay providers and three
> mock bindings; every result is simulated, offline or replayed. No skill is
> verified on hardware, no task is executed and the repository is not in the
> runtime graph.
> English canonical; the Chinese README is a translation.

## Main branch (2026-12-07)

Main now pins `jcheng-interfaces` v0.9.0 (`sha256:e2688e93…`) in [capability.yaml](capability.yaml) ([#9](https://github.com/JCHENG-Robotics/jcheng-skills/pull/9), 2026-12-07). The upstream v1 skill-consumer contract was accepted in [#42](https://github.com/JCHENG-Robotics/jcheng-interfaces/pull/42). The v0.2.0 library remains an untagged offline candidate.

## Scope and boundary

| Item | This repository |
|---|---|
| Layer | L3 capability repository, role `SKILL` (see [`.github` taxonomy](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-taxonomy.md)) |
| Inputs | `registry/*.yaml`, `skills/**/*.yaml`, `profiles/embodiments/`, `profiles/bindings/`, `replay/records/`, the eleven repository-local JSON Schemas, an invocation document |
| Outputs | A validated skill catalog, a deterministic compatibility report, a mock/offline/replay result document, a replay regression report and a process exit code |
| Hardware access | `none` (`capability.yaml`) |
| Owned devices | None. No CAN, serial, Ethernet, GPIO, camera or USB device. |
| Motion authority | `none`; no lease, no `ExecuteMotion`, no intent publication and no runtime node |
| Forbidden | DDS or ROS 2 nodes, device access, motion execution, task orchestration, perception or learning algorithm copies, a second device capability source, a second scene state, fabricated parameters or results |

This repository is **not** a task orchestrator. `jcheng-applications` owns step
order, branching, retries and supervision. This repository is **not** a motion
authority: `jcheng-system` owns the lease, deadman, limits and stop latch. A
skill declares what it needs and what physically must be true; it does not
execute.

## What v0.2.0 defines

| Component | Purpose |
|---|---|
| Skill registry | Stable skill IDs, versions, categories, lifecycle and verification state |
| Skill definition | Intent, capabilities, measures, frames, observation, inputs, outputs, preconditions, postconditions, authority, timeouts, cancellation, failure taxonomy, recovery and verification policy |
| Versioned catalog | Active definitions plus archived 0.1.0 versions, exact `(id, version)` resolution and a migration record |
| Provider registry | Explicit providers, their kind, simulated flag, supported skills and authority |
| Embodiment profile | Repository-local mock shape: roles, capabilities, fixture measures and workspace |
| Embodiment binding | Role selection and semantic-to-embodiment frame mapping for one robot shape |
| Invocation | One call with typed, unit-bearing, frame-bearing inputs and an observation age |
| Result | Separate execution and physical outcomes; distinct `simulated_success` and `replayed` statuses |
| Traditional provider | Offline five-point fit, clearance admission, depth/side verdicts and close-travel band |
| Replay provider | Hash-pinned historical record, manifest and regression comparison |
| Consumer port | Applications-facing resolve/invoke/fail-closed contract; no orchestration |
| Evidence reference | Local hash-checked files or external commit-pinned references |

The field model is in [docs/SKILL_MODEL.md](docs/SKILL_MODEL.md). The provider
architecture is in [docs/PROVIDER_CONTRACT.md](docs/PROVIDER_CONTRACT.md). The
Generation-1 scope is in [docs/GENERATION_1.md](docs/GENERATION_1.md). The
replay rules are in [docs/REPLAY_PROVIDER.md](docs/REPLAY_PROVIDER.md). The
source-of-truth and hashing rules are in
[docs/SOURCE_OF_TRUTH.md](docs/SOURCE_OF_TRUTH.md).

## Repository layout

```text
jcheng-skills/
├── capability.yaml            # canonical v1 manifest: offline, no hardware
├── registry/                  # explicit skill, provider and binding registries
├── skills/                    # ten active definitions + five archived 0.1.0 definitions
├── profiles/
│   ├── embodiments/           # two mock shapes: 5-DoF and 6-DoF
│   └── bindings/              # three bindings, including an arm-only fixture
├── replay/                    # records/ and the hash-pinned manifest.yaml
├── schemas/                   # eleven repository-local Draft 2020-12 schemas
├── src/jcheng_skills/         # loader, schema, registry, matcher, providers, replay, consumer, CLI
├── tests/                     # contract, content, capability, result, replay, consumer, flow, boundary, docs
├── docs/                      # architecture, model, provider, replay, validation, matrix, ADRs
├── evidence/                  # offline gate and test evidence only
└── scripts/                   # check_repo_gate.sh, build_replay_manifest.py
```

## Requirements

- Python 3.10 or newer (CI targets 3.12, the Jazzy/Ubuntu 24.04 default).
- PyYAML 6.0.2 and jsonschema 4.26.0; pytest 8.3.4 for tests.
- No ROS distribution, no DDS middleware, no GPU and no robot.

## Quick start

```bash
python3 -m pip install -e '.[test]'
jcheng-skills validate --root .
jcheng-skills list --root .
jcheng-skills show precision.insert --root .
jcheng-skills explain precision.insert --root .
jcheng-skills compatibility --root .
jcheng-skills test-mock --root . \
  --skill manipulation.pick --binding binding.mock.armpi5 \
  --invocation tests/fixtures/invocations/pick_armpi5_small_object.yaml
jcheng-skills test-provider --root . \
  --skill verification.verify_grasp --binding binding.mock.piper6 \
  --provider traditional.geometric \
  --invocation tests/fixtures/invocations/verify_grasp_piper6_close58.yaml
jcheng-skills replay --root . verify --provider traditional.geometric
python3 scripts/build_replay_manifest.py --check
python3 -m pytest -q
bash scripts/check_repo_gate.sh
```

A `test-mock` exit code of 0 means the mock reported `simulated_success`. A
`test-provider` exit code of 0 means the provider reported `succeeded`,
`simulated_success` or `replayed`. Neither means a robot succeeded. A rejected,
failed or unknown result exits non-zero and keeps its failure code.

## Validation status

| Claim | Level | Status | Evidence |
|---|---|---|---|
| Repository gate, schemas, registries, CLI and relative links | L0 | Verified | [evidence/20261206_gen1_offline/gate.txt](evidence/20261206_gen1_offline/gate.txt) |
| Unit, content, capability and result-classification tests | L1 | Verified | [evidence/20261206_gen1_offline/pytest.txt](evidence/20261206_gen1_offline/pytest.txt) |
| Ten skills validate and bind to two different mock DOF classes | L1 | Verified (mock) | [evidence/20261206_gen1_offline/compatibility.txt](evidence/20261206_gen1_offline/compatibility.txt) |
| Every reference skill runs through the mock provider | L1 | Verified (mock) | [evidence/20261206_gen1_offline/test-mock.txt](evidence/20261206_gen1_offline/test-mock.txt) |
| Traditional five-point, seating and close-travel algorithms reproduce the historical values | L2/L4 | Verified (offline/replay) | [evidence/20261206_gen1_offline/replay.txt](evidence/20261206_gen1_offline/replay.txt) |
| Same declaration on a 5-DoF and a 6-DoF mock shape | L1 | Verified (mock) | `tests/test_cross_embodiment.py` |
| Real cross-embodiment transfer | L5 | Unverified | No second robot, no hardware run |
| Hardware execution, task success or benchmark result | L5 | Not applicable | No device, executor, task or suite path |

A schema pass is not a safety certification, a device-compatibility statement
or a task acceptance result. Full report: [ACCEPTANCE.md](ACCEPTANCE.md).

## Related repositories

| Repository | Layer | Relationship |
|---|---|---|
| [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces) | L1 | Contract source. The skill schemas are repository-local and are not contracts. The existing `SkillIntent` is a learned-policy action proposal and is neither reused nor redefined here. |
| [`jcheng-system`](https://github.com/JCHENG-Robotics/jcheng-system) | L2 | Sole motion authority. A skill holds no lease and never executes; the system applies lease, deadman, limits and the stop latch. |
| [`jcheng-applications`](https://github.com/JCHENG-Robotics/jcheng-applications) | L4 | Task orchestrator and the intended composer of these skills. The consumer contract is designed and locally tested; a production adapter is blocked on an interfaces proposal. |
| [`jcheng-scenarios`](https://github.com/JCHENG-Robotics/jcheng-scenarios) | SCEN | Task goals and success conditions. The `reagent_transfer` task remains the task owner. |
| [`jcheng-perception`](https://github.com/JCHENG-Robotics/jcheng-perception) | L3 | Source of the five-point, side-view and tray/pose evidence referenced by the lab mapping. No code is copied. |
| [`jcheng-devices`](https://github.com/JCHENG-Robotics/jcheng-devices) | L3 | Device identity and JCR naming. Bindings reference JCR IDs; no device fact is copied. |
| [`jcheng-learning`](https://github.com/JCHENG-Robotics/jcheng-learning) | L3 | Future learned provider. No policy, dataset or weight is present. |
| [`jcheng-benchmark`](https://github.com/JCHENG-Robotics/jcheng-benchmark) | BENCH | Future measurement owner. No skill suite or ecosystem result exists yet. |
| [`jcheng-ops`](https://github.com/JCHENG-Robotics/jcheng-ops) | OPS | Engineering inventory. This repository adds no service or watchdog. |
| [`.github`](https://github.com/JCHENG-Robotics/.github) | L0 | Governance, documentation standard, taxonomy and boundary specification. |

## License

MIT; see [LICENSE](LICENSE). Third-party dependencies keep their own
licenses; the inventory is in [LICENSE-REVIEW.md](LICENSE-REVIEW.md).

## Related

- [Generation-1](docs/GENERATION_1.md)
- [Generation-1 independent audit](docs/GENERATION_1_INDEPENDENT_AUDIT.md)
- [SGC findings register](docs/SGC_FINDINGS_REGISTER.md)
- [Owner decisions 2026-12-07](docs/OWNER_DECISIONS_20261207.md)
- [Historical evidence forensics](docs/HISTORICAL_EVIDENCE_FORENSICS.md)
- [Observation dataset protocol](docs/OBSERVATION_DATASET_PROTOCOL.md)
- [First physical validation](docs/FIRST_PHYSICAL_VALIDATION.md)
- [Experiment readiness](docs/EXPERIMENT_READINESS.md)
- [Evidence review cards](docs/EVIDENCE_REVIEW_CARDS.md)
- [First physical evidence campaign](campaign/README.md)
- [Algorithm ownership](docs/ALGORITHM_OWNERSHIP.md)
- [Migration 0.1 → 0.2](docs/MIGRATION_0_1_TO_0_2.md)
- [Capability inventory](docs/SKILL_CAPABILITY_INVENTORY.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Architecture audit](docs/ARCHITECTURE_AUDIT_20261205.md)
- [Admission plan](docs/ADMISSION_PLAN.md)
- [Skill model](docs/SKILL_MODEL.md)
- [Provider contract](docs/PROVIDER_CONTRACT.md)
- [Replay provider](docs/REPLAY_PROVIDER.md)
- [Replay corpus expansion](docs/REPLAY_CORPUS_EXPANSION.md)
- [Validation protocol](docs/SKILL_VALIDATION_PROTOCOL.md)
- [Hardware validation protocol](docs/HARDWARE_VALIDATION_PROTOCOL.md)
- [Physical evidence plan](docs/PHYSICAL_EVIDENCE_PLAN.md)
- [PiPER X binding candidate](docs/PIPER_X_BINDING_CANDIDATE.md)
- [PiPER X profile candidate](docs/PIPER_X_PROFILE_CANDIDATE.md)
- [Applications integration](docs/APPLICATIONS_INTEGRATION.md)
- [Cross-embodiment](docs/CROSS_EMBODIMENT.md)
- [Cross-embodiment matrix](docs/CROSS_EMBODIMENT_MATRIX.md)
- [Generation-2 roadmap](docs/GENERATION_2_ROADMAP.md)
- [Source of truth](docs/SOURCE_OF_TRUTH.md)
- [Dependencies](docs/DEPENDENCIES.md)
- [Safety boundaries](docs/SAFETY_BOUNDARIES.md)
- [Laboratory reference mapping](docs/LAB_REFERENCE.md)
- [Benchmark integration](docs/BENCHMARK_INTEGRATION.md)
- [Schema ownership](SCHEMA_OWNERSHIP.md)
- [Roadmap](ROADMAP.md)
- [Acceptance](ACCEPTANCE.md)
- [Changelog](CHANGELOG.md)
