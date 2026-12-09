# Roadmap

> Status: **v0.2.0 candidate** as of 2026-12-06. Last updated 2026-12-06.
> M0–M3 and the Generation-1 offline work are delivered; M4 design is complete
> and the production adapter is blocked on review; no hardware milestone is
> started. No milestone in this file authorizes motion.

## Main branch (2026-12-07)

Main now pins `jcheng-interfaces` v0.9.0 (`sha256:e2688e93…`) in [capability.yaml](capability.yaml) ([#9](https://github.com/JCHENG-Robotics/jcheng-skills/pull/9), 2026-12-07). Existing release and hardware evidence keeps its original scope. The upstream v1 skill-consumer contract was accepted in [#42](https://github.com/JCHENG-Robotics/jcheng-interfaces/pull/42). The v0.2.0 library remains an untagged offline candidate. The production adapter and physical evidence remain open.

## Current state

| Item | State | Evidence |
|---|---|---|
| Architecture audit and boundary decision | Complete (L0) | [docs/ARCHITECTURE_AUDIT_20261205.md](docs/ARCHITECTURE_AUDIT_20261205.md), [ADR-0001](docs/adr/0001-skills-layer-and-authority.md) |
| Repository admission (`.github` #60, `jcheng-ops` #54, `jcheng-skills` #1) | Complete — merged 2026-12-05 | GitHub PR records |
| Skill registry, eleven schemas, loader, matcher, CLI | Complete (L0/L1) | [evidence/20261206_gen1_offline/gate.txt](evidence/20261206_gen1_offline/gate.txt) |
| Ten active skills, five archived 0.1.0 versions, mock/traditional/replay providers | Complete (L1/L2/L4) | [docs/GENERATION_1.md](docs/GENERATION_1.md), [docs/MIGRATION_0_1_TO_0_2.md](docs/MIGRATION_0_1_TO_0_2.md) |
| Twelve hash-pinned replay records and a regression report | Complete (L4) | [docs/REPLAY_PROVIDER.md](docs/REPLAY_PROVIDER.md) |
| Applications consumer port and reference flow | Complete locally (L1); production adapter blocked | [docs/APPLICATIONS_INTEGRATION.md](docs/APPLICATIONS_INTEGRATION.md) |
| Cross-embodiment matrix (mock/offline/replay) | Complete (L1/L2/L4) | [docs/CROSS_EMBODIMENT_MATRIX.md](docs/CROSS_EMBODIMENT_MATRIX.md) |
| Hardware validation of this library | Not started — no authorization | No session, no provider, no claim |

## Milestones

| Milestone | Scope | State | Evidence / exit criterion |
|---|---|---|---|
| M0 — Architecture and admission | Audit the ecosystem, choose the layer and authority boundary, write the admission plan, register the repository in `.github` and `jcheng-ops` | Complete | Admission PRs #60/#54/#1 merged 2026-12-05 |
| M1 — Skill registry and contract | Registry, repository-local schemas, loader, relationship validation, capability matcher, CLI, contract tests, repo gate | Complete | Gate and test evidence; v0.2.0 offline core |
| M2 — Offline reference skills | Ten skill definitions, mock provider, failure taxonomy, result classification and lab evidence mapping | Complete | `skills/`, `tests/test_mock_provider.py`, [docs/LAB_REFERENCE.md](docs/LAB_REFERENCE.md) |
| M3 — Cross-embodiment mock validation | Same declarations bound to 5-DoF and 6-DoF mock shapes; arm-only rejection | Complete | `tests/test_cross_embodiment.py` |
| M4 — Applications integration | A reviewed consumer contract and a `jcheng-applications` adapter that composes skills without moving orchestration into this repository | Design complete; local mock consumer and reference flow complete; production adapter blocked | Upstream v1 contract accepted; production adapter needs an applications design review; no motion |
| M4.1 — Replay and historical regression | Hash-pinned records, manifest, regression report and failure replay | Complete (L4) | 12 records; 8 match, 0 regression, 4 replay-only |
| M4.2 — Traditional offline providers | Five-point fit, clearance admission, seating verdicts, close-travel band | Complete (L2) | `tests/test_traditional.py` |
| M5 — Supervised hardware validation | Per-skill supervised trials on the PiPER X cell under a separate safety admission | Not started | Prerequisites: independent safety review, stop path acknowledged, per-session operator authorization, measured completion per trial |
| M6 — Cross-embodiment hardware transfer | Repeat validated skills on a second robot and report reuse and adaptation cost | Not started | Prerequisites: M5 evidence; a second robot with a measured cell |
| M7 — Learned and hybrid providers | Add learned and hybrid providers behind the same semantics and compare them under benchmark conditions | Not started | Prerequisites: a learning provider contract, model provenance, benchmark suite |
| M8 — Lifecycle and continuous improvement | Version governance, replay regression, historical-experience reuse and quality monitoring | Partially complete (replay regression) | A released skill version and at least one accepted hardware validation are still missing |

## Next

1. **Release review.** Generation-1 is on main; review its recorded offline evidence before tagging the skills library.
2. **Applications design review.** Review the production adapter against the accepted upstream skill-consumer v1 contract.
3. **Retention observer.** The feature-level observer exists (perception #87) and
   the skills provider consumes it; a labelled PiPER in-hand capture is the next
   physical gap.
4. **Contact insert safety review.** `precision.insert` remains geometric
   admission; a real contact controller needs a system-layer review and a
   physical stop path.
5. **Benchmark suite.** Pre-register a skill suite in `jcheng-benchmark` with a
   fixed sample size; an underpowered run is Inconclusive.

## Out of scope

- Task sequencing, branching, retries or supervision (applications).
- Motion execution, lease issuance, limits or stop (system).
- Device drivers, CAN/serial/Ethernet I/O or vendor SDK calls.
- Perception, pose estimation, tracking or scene state.
- Dataset creation, training, policy hosting or model weights.
- A second device capability source, a second task-success definition or a
  second evaluation authority.
- DDS topics, ROS 2 nodes, runtime services or a plugin framework.
- Benchmark suites, ecosystem measurements or cross-device success rates in
  this repository.

## Dependencies

| Dependency | Version / pin | Use |
|---|---|---|
| `jcheng-interfaces` | `>=0.8,<0.9`, hash `sha256:bbaf1edc…` | Contract pin only; no message or schema is consumed |
| `jcheng-system` API | `>=0.3,<0.4` | Declared authority reference; no runtime client |
| `jcheng-devices` JCR standard | `JCR-NAMING-001`, read at `e9be887` (2026-12-06) | JCR IDs in bindings; no device profile is parsed |
| `jcheng-scenarios` `reagent_transfer` | 0.1.0, read at `aa2d211` (2026-12-06) | Reference task only; no runtime consumption |
| Python | >=3.10, CI 3.12 | Runtime |

The repository is not in `ecosystem.lock.yaml` and has no runtime edge to any
repository. A future runtime edge needs a reviewed contract and a new admission
decision.
