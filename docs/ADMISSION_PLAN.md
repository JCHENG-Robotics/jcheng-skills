# Repository admission plan — `jcheng-skills`

> Status: **Proposed → Admitted (Experimental)**, 2026-12-05, v0.1.0.
> The repository was created on 2026-12-05 after confirmation that it did not
> exist. This plan maps the organization admission checklist to files in this
> repository and to the cross-repository changes that must be reviewed
> separately. It does not authorize a release, a tag or any hardware action.

## 1. Proposed position

| Item | Proposal |
|---|---|
| Layer | L3 capability repository, role `SKILL` |
| Runtime graph | Outside the runtime dependency graph in v0.1.0; no DDS domain, no ROS 2 node, no device, no motion |
| Package | `jcheng_skills`, `src/` layout, Python ≥3.10, stdlib + PyYAML + jsonschema |
| Version | `0.1.0` candidate, untagged until Owner release approval |
| State | `Experimental` |
| Contract | interfaces `>=0.9,<0.10`, hash `sha256:e2688e93…`; no contract change requested |
| Safety class | `offline`; `hardware_access: none`; no lease, no executor, no intent publisher |

The proposal deliberately does **not** add an L5 or a new top-level class:
`jcheng-devices` and `jcheng-scenarios` show that an offline capability
repository fits L3, and the taxonomy's dependency rule already permits L3
repositories with no runtime edge.

## 2. Why this is not a duplicate

| Existing owner | Existing responsibility | What skills adds | What skills must not do |
|---|---|---|---|
| `jcheng-scenarios` | Task goal, environment, success/failure conditions | A single skill's semantics, inputs, postcondition and failure taxonomy | Redefine task success or evaluation thresholds |
| `jcheng-applications` | Recipe, ordering, branching, retries, supervision | A reusable, versioned unit that a recipe can call | Run a task, sequence a task, retry a task |
| `jcheng-system` | Lease, arbitration, execution, stop latch | A declaration of what a skill needs and what it means to succeed | Execute motion, hold a lease, publish a motion command |
| `jcheng-perception` | Acquisition, detection, pose, scene state | A consumer contract for an observation | Produce perception or a second scene state |
| `jcheng-learning` | Datasets, training, policy artifacts | A provider slot for a learned policy | Train, host or evaluate a policy |
| `jcheng-devices` | Device identity and capability facts | Requirements matched against a binding | Define a device, limit or second capability fact |
| `jcheng-benchmark` | Ecosystem measurement and reports | Nothing in v0.1.0 | Claim a benchmark result or a cross-device success rate |
| `jcheng-ops` | Deployment, probes, self-healing | Nothing | Add a service, timer or watchdog |

## 3. Admission checklist mapping

| `.github` requirement | Where it is satisfied |
|---|---|
| Responsibility does not overlap | [ARCHITECTURE.md](ARCHITECTURE.md) §2–§3, [ARCHITECTURE_AUDIT_20261205.md](ARCHITECTURE_AUDIT_20261205.md) §3 |
| Registered in the ownership and source-of-truth matrices | Cross-repository PR to `.github/docs/repo-boundaries.md` and `repo-taxonomy.md` |
| Cross-repository contracts only in interfaces | [SCHEMA_OWNERSHIP.md](../SCHEMA_OWNERSHIP.md) — all eight schemas `repo-local` |
| `hardware_access: none` | [capability.yaml](../capability.yaml), `tests/test_no_hardware.py` |
| `capability.yaml`, CI, failure semantics, handshake test | `capability.yaml`, `.github/workflows/ci.yml`, `tests/test_contract.py`, `tests/test_results.py` |
| `SCHEMA_OWNERSHIP.md` | [SCHEMA_OWNERSHIP.md](../SCHEMA_OWNERSHIP.md) |
| Four-document set | `README.md`, `README.zh-CN.md`, `ROADMAP.md`, `CHANGELOG.md`, `ACCEPTANCE.md` |
| Supervised hardware evidence (only if motion) | Not applicable: no motion path; `Unverified` is stated |
| Declarative IDs, versions and provenance | `registry/skills.yaml`, every `skills/**/*.yaml`, `tests/test_skill_content.py` |
| Parameter labels `design_target` / `measured` / `derived` / `assumed` | Required only for scenario declarations; skill measures are requirements, mock values are labelled `fixture` |

## 4. Cross-repository changes

Only these changes are required for admission. Each is a separate PR in its
own repository; none is combined with product code.

| Repository | Change | Required now? |
|---|---|---|
| `.github` | Add the repository to `docs/repo-taxonomy.md`, the ownership/source-of-truth/runtime-authority/schema matrices in `docs/repo-boundaries.md`, the organization profile, ecosystem `ROADMAP.md`, `CHANGELOG.md`, `ACCEPTANCE.md` and the report-only boundary checker's product list | Yes |
| `jcheng-ops` | Add `jcheng-skills` to `configs/engineering.yaml` `registry` with `layer: L3`, `lifecycle: experimental`, `roles: [skill-library]` | Yes |
| `jcheng-system` | None: no lock entry, no runtime edge, no code change | No |
| `jcheng-interfaces` | None: no contract, message, schema or hash change | No |
| `jcheng-scenarios` | None: the `reagent_transfer` task remains the task owner; skills do not edit it | No |
| `jcheng-applications` | None in v0.1.0. M4 will need a design proposal and a consumer contract before code | No |
| `jcheng-benchmark` | None in v0.1.0. A suite would be required before any measurement claim | No |
| `jcheng-perception` | None: its merged evidence is referenced, not modified | No |
| `jcheng-devices` | None: JCR identities are referenced; no device profile is copied or changed | No |
| `jcheng-manipulation` | None: the frozen v1.0.0 baseline is not read, edited or re-tagged | No |

An `.github` and an ops PR cannot merge without a real reviewer. The single
account cannot self-approve, so the expected state after this work is: product
PR open, admission PRs open, branch protection intact. A green local gate is
not an admission decision.

## 5. Release posture

- `VERSION` is `0.1.0` and `CHANGELOG.md` keeps the work under `[Unreleased]`.
- No tag, no GitHub release, no lockfile entry and no deployed baseline.
- A tag and a release are Owner decisions under
  [`.github` release train](https://github.com/JCHENG-Robotics/.github/blob/main/docs/release-train.md).
- The repository stays `Experimental` until an independent reviewer accepts the
  evidence and the Owner admits it.

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Skills drift into a second task orchestrator | The schema has no step list, branch, retry or guard field; composition is documented as an applications responsibility; a static test forbids orchestration keys |
| A completed command is reported as physical success | `SkillResult` separates `execution` from `physical`; `succeeded` requires `physical: verified`; mock success has its own status |
| Mock embodiment values are mistaken for device facts | Profiles are `simulated: true`, provenance `mock_fixture`; docs repeat the limitation; no device profile is parsed or copied |
| A skill ID becomes a de-facto cross-repo contract | All schemas `repo-local`; first external consumer triggers an interfaces proposal |
| Contract pin drift | `tests/test_contract.py` pins interfaces 0.8.0 and the exact hash used by the ecosystem lock |
| Lab evidence is overstated | [LAB_REFERENCE.md](LAB_REFERENCE.md) records merged/offline/hardware/failed status per capability; no failed bound is promoted |

## Related

- [Architecture audit](ARCHITECTURE_AUDIT_20261205.md)
- [Architecture](ARCHITECTURE.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [`.github` repository taxonomy](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-taxonomy.md)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
