# Roadmap

> Status: **v0.1.0 candidate** as of 2026-12-05. Last updated 2026-12-05.
> M0–M3 are delivered offline; repository admission and M4+ are not started.
> No milestone in this file authorizes motion.

## Current state

| Item | State | Evidence |
|---|---|---|
| Architecture audit and boundary decision | Complete (L0) | [docs/ARCHITECTURE_AUDIT_20261205.md](docs/ARCHITECTURE_AUDIT_20261205.md), [ADR-0001](docs/adr/0001-skills-layer-and-authority.md) |
| Repository admission plan and cross-repo change list | Complete (L0) | [docs/ADMISSION_PLAN.md](docs/ADMISSION_PLAN.md) |
| Cross-repository admission PRs | In progress — reviewer required | `.github` and `jcheng-ops` PRs; branch protection prevents self-approval |
| Skill registry, eight schemas, loader, matcher, CLI | Complete (L0/L1) | [evidence/20261205_m0_m3_scaffold/gate.txt](evidence/20261205_m0_m3_scaffold/gate.txt) |
| Six reference skills and deterministic mock provider | Complete (L1, mock) | [evidence/20261205_m0_m3_scaffold/test-mock.txt](evidence/20261205_m0_m3_scaffold/test-mock.txt) |
| Cross-embodiment mock validation (5-DoF vs 6-DoF) | Complete (L1, mock) | [evidence/20261205_m0_m3_scaffold/compatibility.txt](evidence/20261205_m0_m3_scaffold/compatibility.txt) |
| Real provider, applications consumer, hardware run | Not started | No code, consumer or authorization exists |

## Milestones

| Milestone | Scope | State | Evidence / exit criterion |
|---|---|---|---|
| M0 — Architecture and admission | Audit the ecosystem, choose the layer and authority boundary, write the admission plan, register the repository in `.github` and `jcheng-ops` | In progress — artifacts complete, admission PRs pending review | Audit and plan links above; exit when a reviewer accepts both admission PRs |
| M1 — Skill registry and contract | Registry, eight repository-local schemas, loader, relationship validation, capability matcher, CLI, contract tests, repo gate | Complete | Gate and test evidence; exit met by the v0.1.0 offline core |
| M2 — Offline reference skills | Six skill definitions, mock provider, failure taxonomy, result classification and lab evidence mapping | Complete | `skills/`, `tests/test_mock_provider.py`, [docs/LAB_REFERENCE.md](docs/LAB_REFERENCE.md) |
| M3 — Cross-embodiment mock validation | Same declarations bound to a 5-DoF and a 6-DoF mock shape; arm-only capability rejection | Complete | `tests/test_capability.py`, `tests/test_mock_provider.py`, compatibility evidence |
| M4 — Applications integration | A reviewed consumer contract and a `jcheng-applications` adapter that composes skills without moving orchestration into this repository | Planned | Prerequisites: M0 admission, interfaces proposal if a cross-repo format is needed, applications design review; no motion |
| M5 — Supervised hardware validation | Per-skill supervised trials on the PiPER X cell under a separate safety admission | Planned | Prerequisites: independent safety review, physical stop capability acknowledged, per-session operator authorization, measured completion and evidence per trial |
| M6 — Cross-embodiment hardware transfer | Repeat validated skills on a second robot and report reuse and adaptation cost | Planned | Prerequisites: M5 evidence on the first robot; a second robot with a measured cell |
| M7 — Learned and hybrid providers | Add learned and hybrid providers behind the same skill semantics and compare them under benchmark-owned conditions | Planned | Prerequisites: a learning provider contract, model provenance, benchmark suite |
| M8 — Lifecycle and continuous improvement | Version governance, regression suites, historical-experience reuse and quality monitoring | Planned | Prerequisites: a released skill version and at least one accepted hardware validation |

## Next

1. **Admission.** Get a real reviewer for the `.github` taxonomy/boundary change
   and the `jcheng-ops` inventory change. The product PR stays open until then.
2. **M4 design.** Write the applications consumer proposal before any adapter
   code: what an applications recipe consumes, how a skill result is recorded,
   and why composition stays in applications.

## Out of scope

- Task sequencing, branching, retries or supervision (applications).
- Motion execution, lease issuance, limits or stop (system).
- Device drivers, CAN/serial/Ethernet I/O or vendor SDK calls.
- Perception, pose estimation, tracking or scene state.
- Dataset creation, training, policy hosting or model weights.
- A second device capability source, a second task-success definition or a
  second evaluation authority.
- DDS topics, ROS 2 nodes, runtime services or a plugin framework in v0.1.0.
- Benchmark suites, ecosystem measurements or cross-device success rates.

## Dependencies

| Dependency | Version / pin | Use |
|---|---|---|
| `jcheng-interfaces` | `>=0.8,<0.9`, hash `sha256:bbaf1edc…` | Contract pin only; no message or schema is consumed |
| `jcheng-system` API | `>=0.3,<0.4` | Declared authority reference; no runtime client |
| `jcheng-devices` JCR standard | `JCR-NAMING-001`, v0.2.0 (read 2026-12-03) | JCR IDs in bindings; no device profile is parsed |
| `jcheng-scenarios` `reagent_transfer` | 0.1.0 (read 2026-11-29) | Reference task only; no file is consumed at runtime |
| Python | >=3.10, CI 3.12 | Runtime |

The repository is not in `ecosystem.lock.yaml` and has no runtime edge to any
repository. A future runtime edge needs a reviewed contract and a new admission
decision.
