# Skill model

> Status: **v0.2.0** as of 2026-12-06. Repository-local model; not a
> `jcheng-interfaces` contract.

## 1. Six distinct concepts

| Concept | What it is | Where it lives | What it is not |
|---|---|---|---|
| **Skill definition** | The semantics of one single-skill action: intent, inputs, outputs, units, frames, preconditions, physical postcondition, failure taxonomy, recovery and verification policy | `skills/<category>/<name>.yaml` or `skills/archive/<version>/<category>/<name>.yaml` | Not a task, not a recipe, not a trajectory |
| **Skill provider** | An implementation strategy for one or more definitions | `registry/providers.yaml` plus a Python runner | Not a motion authority; holds no lease |
| **Skill binding** | The adaptation of a skill set to one embodiment profile: selected roles and frame mapping | `profiles/bindings/` and `registry/bindings.yaml` | Not a device fact; not a deployment |
| **Skill invocation** | One call with typed, unit-bearing inputs and an observation | `schemas/skill-invocation.v1` | Not a task step; not a lease request |
| **Skill result** | Execution outcome, physical outcome, failure and outputs | `schemas/skill-result.v1` | Not a task success claim |
| **Skill evidence** | A local hash-checked file or an external commit-pinned reference | `evidence[]` in a definition | Not a hardware validation by itself |

The separation is the point. A completed execution and a physically verified
outcome are different facts, and a mock success is a third.

## 2. Definition fields

Every definition is validated against
[`schemas/skill-definition.v1.schema.json`](../schemas/skill-definition.v1.schema.json).
The required fields are:

| Field | Meaning | Failure if missing or inconsistent |
|---|---|---|
| `id` | Stable dotted ID `<category>.<name>` | Schema, uniqueness and path checks |
| `version` | SemVer for the definition | Must match the registry entry |
| `title`, `description` | Human scope | Schema minimum lengths |
| `category` | One of `perception`, `manipulation`, `precision`, `mobile`, `recovery`, `verification` | Must prefix the ID |
| `lifecycle` | `candidate`, `experimental`, `verified`, `deprecated` | Must agree with `verification` |
| `verification` | `Unverified`, `Partially verified`, `Verified`, `Inconclusive` | Must be supported by evidence; mock-only stays `Unverified` |
| `provenance` | Author, dates, source kind and sources | Schema |
| `intent.statement` | What the skill achieves | Schema minimum length |
| `intent.includes` / `intent.excludes` | The positive scope and the explicit non-goals | Non-empty |
| `required_capabilities` | Capability IDs per role | Matched against the binding |
| `required_measures` | Numeric requirements per role, with unit and minimum | Matched with literal units |
| `frames` | Semantic frames the inputs use | Every frame must be mapped by the binding |
| `observation` | Required, max age and accepted sources | A stale or invalid observation is rejected |
| `inputs` | Name, type, unit, optional frame, required flag, bounds | Invocation is rejected on any mismatch |
| `outputs` | Name, type, unit, optional frame, optional enum domain | A successful result must carry every output |
| `preconditions` | ID, description, checker and required flag | Observation and binding checkers are enforced |
| `postconditions` | ID, description, `physical: true`, verification mode | A success needs a physical claim |
| `authority` | `execution: jcheng-system`, `motion_authority: none`, `holds_lease: false`, `lease: required_for_motion`, `stop: jcheng-system` | Const values |
| `timeouts` | Maximum duration and `on_timeout: unknown/failed` | Schema |
| `cancellation` | Supported, cancellation result and description | Schema |
| `failure_taxonomy` | Flat code, category, description and retry policy | Every emitted code must be declared |
| `recovery_policy` | `auto_retry: never`, `unknown: manual_only`, allowed actions | Const values |
| `verification_policy` | Provider, verification skill or operator; required for success | Const `required_for_success: true` |
| `providers` | Implemented provider IDs and planned kinds | Provider must exist and support the skill |
| `evidence` | Local hash-checked files or external commit pins | Path, hash, level and claim checks |

## 3. Lifecycle and the ecosystem vocabulary

Skill lifecycle is a repository-local dimension. It maps to the organization's
fixed vocabulary; it does not invent a new status word.

| Skill lifecycle | Delivery meaning | Verification meaning | Required evidence |
|---|---|---|---|
| `candidate` | `Planned` — declared, not yet exercised | `Unverified` or `Inconclusive` | A definition and planned provider; no success claim |
| `experimental` | `In progress` — implemented offline and exercised in mock/replay | `Unverified` or `Partially verified` | Definition, provider, tests and a true-scope evidence record |
| `verified` | `Complete` for the declared scope | `Verified` | At least one local supporting evidence file at L2 or above; hardware claims need L5 |
| `deprecated` | Not a delivery state; the repository state is still `Experimental` | The previous verification level is retained | A successor or removal note; no new claims |

The registry and definition must agree on both fields. A mock-only skill cannot
be `Partially verified` or `Verified`: external laboratory evidence does not
verify this implementation.

## 4. Categories and the shipped set

The category vocabulary is fixed. A category may be empty in a release; an
empty category is not a placeholder and creates no files.

| Category | Planned IDs (not shipped unless listed) | Shipped in v0.2.0 |
|---|---|---|
| Perception | `perception.detect_object`, `perception.estimate_pose`, `perception.track_target`, `perception.active_observation` | None |
| Manipulation | `manipulation.pick`, `manipulation.lift`, `manipulation.transport`, `manipulation.move_to_pose`, `manipulation.place`, `manipulation.release`, `manipulation.regrasp` | `pick`, `transport`, `move_to_pose`, `place` |
| Precision | `precision.visual_align`, `precision.five_point_alignment`, `precision.soft_seat`, `precision.contact_aware_insert`, `precision.align`, `precision.insert` | `align`, `insert` |
| Mobile | `mobile.navigate_to`, `mobile.approach_station`, `mobile.dock`, `mobile.align_base` | None |
| Recovery | `recovery.reobserve`, `recovery.retreat`, `recovery.replan`, `recovery.recover_grasp` | `retreat` |
| Verification | `verification.verify_grasp`, `verification.verify_retention`, `verification.verify_placement`, `verification.verify_insertion`, `verification.verify_task_result` | `verify_insertion`, `verify_grasp`, `verify_retention` |

`precision.align` consumes measured or annotated five-point shapes, not images;
it is not `precision.visual_align` yet. `precision.insert` predicts geometric
clearance; it is not `precision.contact_aware_insert` and does not model
contact. `verification.verify_retention` consumes the perception retention-observer state;
the observer is feature-level and has no real in-hand sequence yet.

A planned ID enters the registry only when it has a definition, a provider, at
least one binding, tests and an evidence mapping. Filling the catalog with
definitions that have no semantics, provider or test is not allowed.

## 5. Atomic skills and composition

v0.2.0 ships atomic skills only. The definition schema has no step list,
branch, guard, retry loop, task success condition or evaluation threshold.
Those are deliberately absent:

- **Composition is an applications responsibility.** A recipe may call
  `manipulation.pick` then `manipulation.transport`; the ordering, branching and
  retries live in `jcheng-applications`.
- **Task success is a scenarios responsibility.** `reagent_transfer` defines
  the task conditions; a skill only states its own physical postcondition.
- **Measurement is a benchmark responsibility.** A skill result is an input to
  a suite, not an ecosystem result.

This keeps one orchestrator, one task-success owner and one measurement owner.

## 6. Result semantics

A result carries two independent facts:

- `execution`: `not_attempted`, `completed`, `failed` or `unknown`.
- `physical`: `not_assessed`, `verified`, `not_verified`, `unknown` or
  `simulated`.

The status is derived:

| Execution | Physical | Status |
|---|---|---|
| `not_attempted` | `not_assessed` | `rejected` |
| `completed` | `verified` (non-simulated) | `succeeded` |
| `completed` | `simulated` | `simulated_success` |
| `completed` | `not_verified` | `failed` |
| `completed` | `unknown` / `not_assessed` | `unknown` |
| `failed` | any non-verified | `failed` |
| `unknown` | any | `unknown` |

A replay is a separate status: `replayed` with execution `not_attempted`, a
`replay` provenance block and evidence class `replay`. It is never `succeeded`
and never a new execution.

`auto_retry` is always false. `unknown` requires manual recovery. A mock
provider can never produce `succeeded`; a successful result requires a local
verified physical outcome from a non-mock evidence class. The traditional
provider produces `succeeded` only for a supplied measurement it actually
computed; it returns `unknown` for a physical action it did not observe.

## 6.1 Archive and exact version resolution

A skill ID may be registered more than once with different versions. `skills/<category>/<name>.yaml` is the active (highest) version; `skills/archive/<version>/<category>/<name>.yaml` is a preserved historical version. `Catalog.skill(skill_id, version)` resolves exactly and never falls back; `Catalog.skill(skill_id)` returns the active version. The archived 0.1.0 definitions are for historical replay and migration, not a second certification. See [MIGRATION_0_1_TO_0_2.md](MIGRATION_0_1_TO_0_2.md).

## 7. `SkillIntent` is not this model

`jcheng-interfaces` defines `SkillIntent`: a bounded 50-step absolute-joint
proposal from a learned policy, consumed by the system `SkillIntake`. It carries
no skill ID, no postcondition, no failure taxonomy and no physical result. It is
a **policy action chunk**, not a semantic skill contract.

This repository neither imports nor redefines it. A future learned provider may
produce `SkillIntent` for a system intake, but the skill definition and result
stay in this repository, and any cross-repository format needs an interfaces
proposal first.

## 8. Authoring rules

1. One skill, one physical postcondition, one primary intent.
2. SI units in the contract; literal unit matching at invocation time.
3. Semantic frame names only (`cell` in v0.2.0); a binding maps them.
4. No vendor name, joint count, joint index, camera index, TCP offset, control
   rate or safety threshold in a skill definition.
5. No fabricated measurement, threshold or success rate; device-specific bands
   (close travel, contour drop) are caller-supplied calibration inputs.
6. A list input or output declares `min_items`/`max_items`; `pose_list` points
   use the same pose and frame rules as a single pose.
7. Evidence states its true scope; a failed or incomplete trial stays failed.
8. A change to semantics bumps the skill version and the registry entry.

## Related

- [Provider contract](PROVIDER_CONTRACT.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [Cross-embodiment](CROSS_EMBODIMENT.md)
- [Laboratory reference](LAB_REFERENCE.md)
- [Schema ownership](../SCHEMA_OWNERSHIP.md)
