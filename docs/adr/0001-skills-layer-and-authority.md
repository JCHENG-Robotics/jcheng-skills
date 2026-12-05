# ADR-0001: Skills are an offline L3 capability with no motion authority

- Status: Accepted (repository-local), 2026-12-05
- Deciders: JCHENG Robotics architecture review (pending external reviewer)
- Related: `.github/docs/repo-taxonomy.md`, `.github/docs/repo-boundaries.md`

## Context

The ecosystem has L0 governance, L1 contracts, L2 system, L3 capabilities, L4
application layers, plus the `OPS`, `BENCH`, `SCEN`, `SIM` and `RESEARCH`
classes. It has no owner for single-skill semantics. Task goals belong to
scenarios, sequencing to applications, motion to system, device facts to
devices, perception to perception and measurement to benchmark.

Adding a new layer (for example L5) would change the dependency graph and
require a governance decision that the task does not authorize.

## Options considered

| Option | Why rejected / accepted |
|---|---|
| L4 application layer | Skills are not a task orchestrator and do not call the gateway. L4 would duplicate applications. |
| New L5 skill layer | Changes the layer model without evidence; forbidden by the task and the taxonomy's review rule. |
| L2 system | Skills are not privileged, hold no lease and must not execute motion. |
| L3 capability, offline in v0.1.0 | Fits the existing taxonomy; devices and scenarios are already offline L3/SCEN repositories; no new layer. **Accepted.** |

## Decision

`jcheng-skills` is an **L3 capability repository** with the `SKILL` role. In
v0.1.0 it is outside the runtime dependency graph:

- `hardware_access: none`, `safety.class: offline`;
- no DDS domain, ROS 2 node, device, gateway client or executor;
- no lease and no motion authority;
- no entry in `ecosystem.lock.yaml`.

A future runtime surface requires an interfaces contract, a reviewed manifest
change and a separate admission decision. A future edge does not change this
ADR retroactively; it needs a new ADR.

## Consequences

- Skills can be developed, validated and reviewed without a robot.
- A skill result is not a system execution result; the two must be joined by a
  future consumer, not by this repository.
- The repository can be admitted without L5 evidence because it does not
  command motion; every physical claim stays `Unverified`.
- A future provider that runs on a robot must submit intent through the system
  boundary and must not execute motion itself.

## Related

- [README](../../README.md)
- [Roadmap](../../ROADMAP.md)
- [Acceptance](../../ACCEPTANCE.md)
