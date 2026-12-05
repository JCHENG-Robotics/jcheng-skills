# Provider contract

> Status: **v0.1.0** as of 2026-12-05. One provider is implemented: the
> deterministic mock. The other kinds are declared strategies, not code.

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
- never upgrades a mock or offline outcome to a physical claim.

## 2. Provider kinds

| Kind | Method | Evidence class | Admitted in v0.1.0 |
|---|---|---|---|
| `traditional` | Deterministic geometry, planning or control | Offline or hardware | No — needs a reviewed runner and evidence |
| `learned` | A trained policy (for example ACT, SmolVLA, pi0.5) | Replay or hardware | No — needs model provenance and a policy contract |
| `hybrid` | Learned decision plus deterministic feedback control | Replay or hardware | No — needs both parent contracts |
| `mock` | Deterministic geometric fixture | Mock | Yes — `mock.geometric` |
| `replay` | Replay a recorded invocation/result pair | Replay | No — needs a provenance format and a recorded set |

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
| `simulated` | True for a mock; a mock may not be non-simulated |
| `requires_hardware` | Must be false in v0.1.0 |
| `supported_skills` | Every ID must have a handler |
| `authority` | `motion_authority: none`, `holds_lease: false` |
| `implementation` | Module and entrypoint; v0.1.0 accepts `jcheng_skills.providers:run` only |
| `evidence_level` | A mock may claim only L0 or L1 |

The registry validator rejects a non-mock kind in v0.1.0. That is deliberate:
an entry with no runner would be a capability claim without an implementation.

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
7. The evidence class is `mock`, `offline`, `replay` or `hardware`. A mock
   provider uses `mock` and a note that no device was used.

## 5. Mock provider behaviour

`mock.geometric` checks the binding envelope and the invocation, then predicts
an outcome. It does not model dynamics, contact, slip, latency or recovery.

| Skill | Checks | Success output | Predicted failure |
|---|---|---|---|
| `manipulation.pick` | Target inside the workspace; grasp width inside the fixture aperture | `target`, `grasp_width_m`, `grasp_state: closed` | `target_out_of_workspace`, `grasp_width_out_of_range` |
| `manipulation.transport` | Start, goal and midpoint inside the workspace | `midpoint`, `path_length_m` | `target_out_of_workspace` |
| `precision.align` | Planar residual and yaw against caller tolerances | `residual_m`, `yaw_error_rad`, `aligned: true` | `alignment_residual_exceeded` |
| `precision.insert` | Poses inside the workspace; residual < clearance; depth ≤ maximum | `residual_margin_m`, `depth_m`, `predicted_contact` | `insertion_clearance`, `insertion_depth_exceeded` |
| `verification.verify_insertion` | Absolute depth error against tolerance | `verdict: seated`, `error_m` | `insertion_not_verified` |
| `recovery.retreat` | Computed retreat pose inside the workspace | `retreat_pose`, `distance_m` | `retreat_out_of_workspace` |

`target_out_of_workspace`, `grasp_width_out_of_range` and
`retreat_out_of_workspace` are rejections: execution is `not_attempted` and the
physical outcome is `not_assessed`. `alignment_residual_exceeded`,
`insertion_clearance`, `insertion_depth_exceeded` and `insertion_not_verified`
are predicted physical failures: execution is `completed`, physical is
`not_verified`, and the status is `failed`.

## 6. Adding a real provider

1. Write the runner outside the mock module and keep it ROS-free if possible.
2. Declare the provider in `registry/providers.yaml` with the real kind and
   `requires_hardware` as appropriate.
3. Implement the same definition semantics; do not add a provider-specific
   input or output.
4. Add tests for success, every failure code, deterministic output and the
   evidence class.
5. Add a reviewed evidence record. A learned or hardware provider needs model
   provenance or per-session authorization.
6. Update the registry validator only through a reviewed change; a new kind is
   not admitted by editing YAML alone.
7. A hardware provider stays behind `jcheng-system`; it submits intent and
   never executes motion itself.

## 7. Why no plugin framework or runtime

The library has one mock provider and six skills. A plugin loader, service,
message bus or ROS 2 node would add failure modes without a consumer. The
registry-plus-callable design is enough for M0–M3 and keeps the boundary easy to
audit. A runtime provider framework is an M4+ decision that needs a contract and
a reviewed design.

## Related

- [Skill model](SKILL_MODEL.md)
- [Architecture](ARCHITECTURE.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
