# Applications integration — M4 consumer contract

> Status: **design complete, local mock consumer implemented, read-only export
> available, production adapter blocked**. As of 2026-12-06 the skills schemas
> are repository-local; a production adapter in `jcheng-applications` must wait
> for a reviewed `jcheng-interfaces` proposal. The local `SkillConsumer`, the
> reference flow and the `export-catalog` view are contract/integration tests,
> not a deployed integration.

## 1. Ownership

| Concern | Owner | Not the owner |
|---|---|---|
| Skill semantics, capability requirements, physical postconditions, failure taxonomy | `jcheng-skills` | applications, system |
| Task sequencing, execution supervision, branches, task-level recovery | `jcheng-applications` | skills |
| Sole motion authority, lease, safety arbitration, `ExecuteMotion` | `jcheng-system` | skills, applications |
| Observation, target pose, scene state, side-view measurement | `jcheng-perception` | skills |
| Learned policy, dataset, model provenance | `jcheng-learning` | skills |
| Device identity, capability facts, registered limits | `jcheng-devices` | skills |
| Task goal and success conditions | `jcheng-scenarios` | skills, applications |
| Independent evaluation | `jcheng-benchmark` | skills |
| Health, deployment, governance | `jcheng-ops` | skills |

The skill library must never become a second orchestrator, a motion controller
or a device fact source. A skill result is an input to a task run, not a task
success.

## 2. The consumer port

`src/jcheng_skills/consumer.py` implements the reference port:

```python
consumer = SkillConsumer(root=Path("."), provider_id=None)  # None = skill's first provider
resolved = consumer.resolve("precision.align", "0.2.0", "binding.mock.piper6")
result = consumer.invoke(resolved, invocation, deadline_s=None, cancelled=None)
# or
result = consumer.invoke_skill("precision.align", "0.2.0", "binding.mock.piper6", invocation)
```

| Step | Rule |
|---|---|
| Resolution | The skill ID and exact version must be loaded; the binding must declare that version; the provider must implement the skill. A failure is a `SkillResolutionError`, not a silent fallback. |
| Preconditions | The invocation schema, observation freshness/validity, units, frames and binding roles are enforced by `prepare_invocation`; a stale or invalid observation is rejected before execution. |
| Invocation | Exactly one provider runs one skill. The consumer holds no lease, opens no device and calls no gateway. |
| Result validation | The result must satisfy `skill-result.v1` and the execution/physical classification. A malformed result raises `SkillContractError`; it is never accepted. |
| Timeout | `deadline_s` is an absolute monotonic deadline. A provider that returns after it is downgraded to `unknown` with failure `timeout`. |
| Cancellation | A cancellation observed before or after the call returns a `cancelled` result. No retry. |
| Unknown | An `unknown` result stays `unknown`, with `manual_recovery_required: true` and `auto_retry: false`. The applications runner must fail closed. |

## 2.1 Read-only catalog export

`jcheng_skills export-catalog --root . --output catalog.json` writes the
resolution view a consumer candidate needs:

- every `(skill.id, skill.version, binding.id)` pair (38 in Generation-1);
- the canonical binding hash, profile id/version, provider id/version/kind and
  evidence class;
- the claim scope and the required postcondition IDs.

It contains no replay record and no mutable state; the replay record stays in
the hash-pinned manifest and is supplied by the consumer. The export is a
repo-local integration aid, not an accepted cross-repository contract.

## 3. Result classification applications must honour

| Execution | Physical | Status | Applications action |
|---|---|---|---|
| `not_attempted` | `not_assessed` | `rejected` | Do not run the next step; evaluate the failure code |
| `completed` | `verified` | `succeeded` | Continue only if the pre-registered branch allows it |
| `completed` | `not_verified` | `failed` | Stop or take the declared recovery branch |
| `completed` / `failed` | `unknown` | `unknown` | Fail closed; request an operator |
| any | any | `cancelled` | Stop; do not retry |
| — | — | `replayed` | Never treat as a new execution; it is a historical read |

A `simulated_success` is a mock success and must never satisfy a hardware task
condition.

## 4. Reference flow: reagent_transfer

`jcheng-scenarios` owns the task goal and success conditions. The applications
recipe owns the order and branches. The Generation-1 reference sequence is:

```text
Observe target
  -> Pick
  -> Verify grasp
  -> Transport
  -> Verify retention
  -> Precision align
  -> Precision insert
  -> Verify insertion
  -> Complete / operator intervention / authorized retreat
```

| Branch | Trigger | Action |
|---|---|---|
| Target missing | Observation invalid or stale | Reject the run; operator |
| Pick rejected/failed | `target_out_of_workspace`, `grasp_width_out_of_range`, `grasp_not_verified` | Operator; no transport |
| Grasp failed | `verification.verify_grasp` failed | Operator; no transport |
| Transport rejected/unknown | missing retention source, object lost, timeout | Fail closed; no align/insert |
| Retention unknown | `verification.verify_retention` unknown | Fail closed; operator |
| Align failed | residual/yaw outside tolerance | Operator; no insert |
| Insert rejected | clearance, depth or geometry | Authorized retreat, then operator |
| Insert unknown | offline admission only, no physical outcome | Fail closed; no claim of insertion |
| Verify insertion failed | rim, empty, partial, unknown | Operator; no completion |
| Cancelled | operator cancel | Stop; do not retry |
| Timeout | deadline exceeded | Unknown; fail closed |

The local reference flow is `tests/test_reagent_transfer_flow.py`. It runs the
sequence over the mock and the traditional provider and asserts every branch.
It is a test harness: it must not be imported by a production orchestrator.

## 5. Contract status and the interfaces proposal

The consumer contract is currently **repo-local**:

- `skill-invocation.v1`, `skill-result.v1` and the replay schemas live in this
  repository; `SCHEMA_OWNERSHIP.md` marks them `repo-local` and `none` for real
  consumers.
- A production `jcheng-applications` adapter that parses them would be the
  first external consumer. Before that, `jcheng-interfaces` must accept a
  proposal covering at least: skill ID/version, binding ID, observation,
  inputs with units/frames, result status/execution/physical, failure record,
  evidence class and replay provenance.
- Until the proposal is accepted, the adapter stays isolated: a local mock
  consumer, contract tests and no production dependency.
- The proposal must not make `jcheng-skills` a motion origin, a lease holder or
  a task-success authority. Those remain system/scenarios concerns.

## 6. What is not built

- No HTTP/WS client, no DDS participant, no gateway call.
- No production recipe or task tree in this repository.
- No applications adapter merged in `jcheng-applications`.
- No scenario run; `reagent_transfer` remains declarative.
- No real-robot flow; no motion authorization is implied.

## Related

- [Generation-1](GENERATION_1.md)
- [Skill model](SKILL_MODEL.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [`jcheng-applications` architecture](https://github.com/JCHENG-Robotics/jcheng-applications/blob/main/docs/ARCHITECTURE.md)
- [`jcheng-scenarios` reagent transfer](https://github.com/JCHENG-Robotics/jcheng-scenarios/tree/main/scenarios/reagent_transfer)
