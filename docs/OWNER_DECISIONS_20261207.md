# Owner decisions — 2026-12-07

> Record of the owner's decisions after the Generation-3B report. This record
> is documentation, not a motion authorization.

## Decisions

| # | Decision | Status | Effect |
|---|---|---|---|
| 1 | Accept the skill consumer contract v1 | **Accepted** | interfaces acceptance PR #42 (`feat/skill-consumer-v1-acceptance-20261207`) moves the schema to `schemas/skill-consumer.v1.schema.json`, bumps the repo to `0.9.0` and changes the contract hash to `sha256:e2688e93…`; tag after merge |
| 2 | Review/merge skills #6 and research #44 | **Merged** | skills `ca989ca`; research `c7ca71c` |
| 3 | Accept the v2 profile/binding schema | **Accepted** | v2 schemas are the schema for real units; no real binding admitted |
| 4 | Admit the PiPER X binding | **Approved in principle, NOT admitted** | the 12 blocking measurements are still missing; the candidate stays outside `registry/bindings.yaml` |
| 5 | Authorize Category C/D hardware work | **Program-level authorization** | a separate, explicit, per-session operator authorization is still required at the bench; no hardware was run |
| 6 | Resolve historical evidence conflicts | **Open** | see `docs/EVIDENCE_REVIEW_CARDS.md`; no value chosen |
| 7 | Accept a real retention capture plan | **Open** | capture plan is in `campaign/retention/PLAN.md`; no data |

## What this record does not authorize

- It does not start a robot, connect a camera or send motion.
- It does not replace the per-session operator authorization.
- It does not clear the 12 missing measurements or admit a real binding.
- It does not push to `main`, tag a release or bypass branch protection.

## Contract migration

The acceptance PR is open; after it merges:

1. create the `v0.9.0` tag in the release workflow;
2. re-pin the consumers in separate reviewed PRs;
3. skills/applications adopt the accepted schema after the tag.

The contract remains a data contract only; motion authority stays in the
system layer.

## Binding admission

The owner approved admission in principle. The technical admission rule still
requires measured facts. The candidate profile lists:

`arm.workspace_plane`, `arm.joint_extremes`, `arm.velocity_at_speed`,
`arm.acceleration_at_speed`, `gripper.command_to_mm`, `gripper.effort_and_slip`,
`tool.jaw_axis_and_tilt`, `place.seating_metrology`, `stop.latency`,
`runtime.domain_41_dds`, and the cell/camera trust facts.

Until they are measured, the binding is **not admitted**.

## Related

- Generation-3B report: workspace root `GENERATION_3B_EXPERIMENT_READINESS.md` (not committed)
- [Evidence review cards](EVIDENCE_REVIEW_CARDS.md)
- [PiPER X missing measurements](PIPER_X_MISSING_MEASUREMENTS.md)
- [Embodiment profile v2](proposals/embodiment-profile-v2.md)
