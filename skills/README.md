# Skill catalog

The catalog is an explicit set of single-skill definitions. There is no
filesystem auto-discovery: every definition is listed in
[`registry/skills.yaml`](../registry/skills.yaml).

## Rules

1. **No placeholder skills.** A skill enters the catalog only with a
   definition, a provider, at least one binding, tests and an evidence mapping.
   A directory with a name and no semantics is not a skill.
2. **One intent, one physical postcondition.** A definition that needs two
   postconditions is two skills or a future composite, not one skill with an
   ambiguous outcome.
3. **Atomic only in v0.2.0.** No step list, branch, guard, retry loop, task
   success condition or evaluation threshold. Composition belongs to
   `jcheng-applications`.
4. **No hardware specifics.** No vendor name, joint count, joint index, camera
   index, TCP offset, control rate or safety threshold. Capability requirements
   and semantic frames carry the adaptation.
5. **Units are literal.** SI units in the contract; the invocation must send the
   declared unit. There is no implicit conversion.
6. **Failure codes are flat and declared.** A provider may only emit a code in
   the definition's taxonomy or the engine's core set.
7. **Evidence states its true scope.** A failed or incomplete trial stays
   failed; external evidence does not verify a mock implementation.
8. **Version any semantic change.** A changed input, output, unit, frame,
   postcondition or failure code is a new skill version.

## Categories

| Category | Meaning | Shipped |
|---|---|---|
| `perception` | Observe or estimate state | None |
| `manipulation` | Grasp, lift, transport, move to pose, place, release, regrasp | `pick`, `transport`, `move_to_pose`, `place` |
| `precision` | Align, seat, insert, contact-aware motion | `align`, `insert` |
| `mobile` | Navigate, approach, dock, align a base | None |
| `recovery` | Reobserve, retreat, replan, recover a grasp | `retreat` |
| `verification` | Verify a grasp, retention, placement, insertion or task result | `verify_insertion`, `verify_grasp`, `verify_retention` |

Planned IDs for the empty categories are listed in
[`docs/SKILL_MODEL.md`](../docs/SKILL_MODEL.md) §4. They are roadmap entries,
not files.

## Adding a skill

1. Choose the category and a stable `<category>.<name>` ID.
2. Write the definition against
   [`schemas/skill-definition.v1.schema.json`](../schemas/skill-definition.v1.schema.json).
3. Add a provider handler or declare a planned provider kind (no handler means
   no provider entry).
4. Add at least one binding that selects the required roles and maps the
   frames.
5. Add tests for success, every failure code and the rejection paths.
6. Record evidence with its real scope.
7. Register the skill and update the binding registry.
8. Run `jcheng-skills validate --root .` and the repository gate.

## Shipped definitions

| Skill | Lifecycle | Verification | Summary |
|---|---|---|---|
| `manipulation.pick` | experimental | Unverified | Acquire one object at an observed pose and close the end effector |
| `manipulation.transport` | experimental | Unverified | Move a held object from a start pose to a goal pose with a declared retention source |
| `manipulation.move_to_pose` | experimental | Unverified | Request a bounded pose and report the requested arrival |
| `manipulation.place` | experimental | Unverified | Release a held object at a target; seating is a separate observation |
| `precision.align` | experimental | Unverified | Report the five-point rigid correction and residuals against caller tolerances |
| `precision.insert` | experimental | Unverified | Admit or reject a geometric insertion; never claim a physical seat |
| `verification.verify_insertion` | experimental | Unverified | Turn a depth or side-contour measurement into a seating verdict |
| `verification.verify_grasp` | experimental | Unverified | Classify close travel against an expected band; not retention |
| `verification.verify_retention` | experimental | Unverified | Classify a supplied in-hand observation; no observer exists yet |
| `recovery.retreat` | experimental | Unverified | Compute a bounded linear retreat pose |

## Related

- [README](../README.md)
- [Roadmap](../ROADMAP.md)
- [Acceptance](../ACCEPTANCE.md)
