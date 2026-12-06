# Provider contract

> Status: **v0.2.0** as of 2026-12-06. Three providers are implemented: the
> deterministic mock, a traditional offline geometry provider and a hash-pinned
> replay provider. Learned and hybrid are declared strategies, not code.

## 1. What a provider is

A provider is an implementation strategy for one or more skill definitions. It
turns a validated invocation into a result. The definition owns the semantics;
the provider owns the method. Two providers for the same skill must agree on
inputs, outputs, units, frames, success criteria and failure codes, because
those are properties of the definition, not of the provider.

A provider:

- receives a validated invocation and a binding/profile pair;
- returns execution and physical facts, outputs and a failure record;
- never acquires a lease, opens a device, calls a gateway, publishes a message
  or becomes a second motion origin;
- never silently converts units or frames;
- never upgrades a mock, offline or replay outcome to a physical claim.

## 2. Provider kinds

| Kind | Method | Evidence class | Admitted in v0.2.0 |
|---|---|---|---|
| `mock` | Deterministic geometric fixture | Mock | Yes — `mock.geometric` |
| `traditional` | Deterministic geometry from supplied measurements | Offline | Yes — `traditional.geometric` |
| `replay` | Read a hash-pinned historical invocation/outcome pair | Replay | Yes — `replay.recorded` |
| `learned` | A trained policy (for example ACT, SmolVLA, pi0.5) | Replay or hardware | No — needs model provenance and a policy contract |
| `hybrid` | Learned decision plus deterministic feedback control | Replay or hardware | No — needs both parent contracts |

Declaring a planned kind in a skill's `providers.planned_kinds` is a roadmap
statement. It creates no provider, no code and no capability.

## 3. Manifest

`registry/providers.yaml` is validated against
[`schemas/provider-registry.v1.schema.json`](../schemas/provider-registry.v1.schema.json).
Each entry declares:

| Field | Rule |
|---|---|
| `id` | Stable dotted ID; unique |
| `kind` | One of the five kinds |
| `version` | SemVer |
| `description` | What the provider does and does not do |
| `simulated` | True for a mock only; traditional and replay are not simulated |
| `requires_hardware` | Must be false: the repository is offline |
| `supported_skills` | Every ID must have a handler in the implementation module |
| `authority` | `motion_authority: none`, `holds_lease: false` |
| `implementation` | Module and entrypoint; the module must be in the static `provider_modules` map |
| `evidence_level` | Mock L0/L1; traditional L0–L3; replay L4 |

The registry validator rejects an unadmitted kind, a mock that is not
simulated, a traditional provider that is simulated, a replay provider without
L4 evidence and any provider with a missing handler.

## 4. Result obligations

Every provider returns a document validated against
[`schemas/skill-result.v1.schema.json`](../schemas/skill-result.v1.schema.json)
and checked by `results.validate_result`:

1. `execution` and `physical` are independent.
2. A `succeeded` result requires a non-simulated, physically verified outcome.
3. A `simulated_success` requires simulated evidence and `physical: simulated`.
4. A `failed`, `rejected`, `unknown` or `cancelled` result carries a failure
   record whose code is in the skill taxonomy or the engine's core set.
5. `auto_retry` is always false; `unknown` requires manual recovery.
6. A successful result carries every declared output; a failed result may carry
   a subset but no undeclared output.
7. The evidence class is `mock`, `offline`, `replay` or `hardware`.
8. A `replayed` result has execution `not_attempted`, evidence class `replay`,
   a `replay` provenance block and no top-level failure; it is never
   `succeeded`.

## 5. Mock provider behaviour

`mock.geometric` checks the binding envelope and the invocation, then predicts
an outcome. It does not model dynamics, contact, slip, latency or recovery.

| Skill | Checks | Success output | Predicted failure |
|---|---|---|---|
| `manipulation.pick` | Target in the workspace; grasp width in the fixture aperture | `target`, `grasp_width_m`, `grasp_state: closed` | `target_out_of_workspace`, `grasp_width_out_of_range` |
| `manipulation.transport` | Start, goal and midpoint in the workspace; retention source declared | `midpoint`, `path_length_m`, `retention_source` | `target_out_of_workspace`, `retention_not_verified` |
| `manipulation.move_to_pose` | Current and target in the workspace | `target`, `planned_distance_m`, `motion_kind`, `arrival` | `target_out_of_workspace` |
| `manipulation.place` | Target in the workspace | `target`, `release_state`, `placement_state` | `target_out_of_workspace` |
| `precision.align` | Indexed five-point residual and yaw against caller tolerances | `dx_m`, `dy_m`, `yaw_error_rad`, residuals, `aligned` | `alignment_residual_exceeded`, `provenance_unknown` |
| `precision.insert` | Derived clearance, planar residual and depth bound | `admitted`, `clearance_m`, `residual_m`, margin | `insertion_clearance`, `insertion_depth_exceeded`, `insertion_geometry_invalid` |
| `verification.verify_insertion` | Depth or side-contour verdict against caller thresholds | `verdict`, `verification_mode`, features | `insertion_not_verified`, `insertion_slot_empty`, `insertion_unclassified` |
| `verification.verify_grasp` | Close width against the expected band | `verdict: verified` | `grasp_not_verified` |
| `verification.verify_retention` | Supplied present/slip observation | `retention: retained` | `retention_not_verified`, `slip_detected`, `measurement_missing` |
| `recovery.retreat` | Computed retreat pose in the workspace | `retreat_pose`, `distance_m` | `retreat_out_of_workspace` |

A mock success is `simulated_success`, never `succeeded`. A mock may not claim
a real physical outcome.

## 6. Traditional provider behaviour

`traditional.geometric` reproduces algorithms that already exist in the
ecosystem and uses only the standard library:

| Skill | Method | Result |
|---|---|---|
| `precision.align` | Angle sort, cyclic corner correspondence, least-squares planar rigid fit, per-point residuals | `succeeded`/`failed` with `physical: verified`/`not_verified` from the supplied measurement |
| `precision.insert` | Per-side clearance from slot/object sizes, planar residual and depth bound | `rejected` on a bound/geometry failure; `failed` on predicted contact; `unknown` (`physical_outcome_not_observed`) on admission, because no motion occurred |
| `verification.verify_insertion` | Depth error or side-contour bands | `seated` → `succeeded`; `partial_insertion`/`rim_blocked`/`empty` → `failed`; unclassified → `unknown` |
| `verification.verify_grasp` | Close-width error against the caller's band | `succeeded`/`failed` |
| `verification.verify_retention` | Retention-observer state mapping (HELD/NOT_HELD/SLIPPING/OCCLUDED/UNKNOWN/INVALID) | `succeeded`/`failed`/`unknown`; `INVALID` rejected |

The five-point fit matches the reference implementation to floating-point
tolerance on the historical 2026-12-05 frame. The side-contour bands come from
the four labelled frames (seated 68 px, rim 44/24 px, empty 0 px). The
close-travel bands come from the PiPER gate (58.1 mm good; 54.1/47.1 mm bad;
57.0–59.5 mm band). The provider never claims a physical action it did not
observe and never treats an operator annotation as an automatic detection.

## 7. Replay provider behaviour

`replay.recorded` reads a record supplied in the invocation's `replay` block,
checks its canonical hash, and returns a `replayed` result. It does not run a
robot, does not re-execute the historical action and never upgrades the record.
The full format, hash chain and regression report are in
[REPLAY_PROVIDER.md](REPLAY_PROVIDER.md).

## 8. Learned and hybrid contract (design only)

A learned provider must add, before it can be registered:

1. A model-provenance record: dataset ID, training commit, weight hash, licence
   and evaluation report; no weight in this repository.
2. A policy adapter that maps the skill invocation to the model's observation
   and action space, and maps the output back to the skill's declared outputs.
3. The same result obligations: a policy output is not a physical success; an
   unobserved outcome is `unknown`.
4. A replay or hardware evidence record per skill and per model version.
5. An interfaces decision if the action chunk crosses a repository boundary.
   `SkillIntent` is a policy action chunk, not this skill contract.

A hybrid provider additionally needs the traditional feedback controller and a
documented arbitration rule between the learned decision and the controller.

## 9. Adding a real provider

1. Write the runner outside the mock module and keep it ROS-free if possible.
2. Register the module in `src/jcheng_skills/provider_modules.py`.
3. Declare the provider in `registry/providers.yaml` with the real kind and the
   admitted evidence level.
4. Implement the same definition semantics; do not add a provider-specific
   input or output.
5. Add tests for success, every failure code, deterministic output and the
   evidence class.
6. Add a reviewed evidence record. A learned or hardware provider needs model
   provenance or per-session authorization.
7. A hardware provider stays behind `jcheng-system`; it submits intent and
   never executes motion itself.

## Related

- [Skill model](SKILL_MODEL.md)
- [Architecture](ARCHITECTURE.md)
- [Replay provider](REPLAY_PROVIDER.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
