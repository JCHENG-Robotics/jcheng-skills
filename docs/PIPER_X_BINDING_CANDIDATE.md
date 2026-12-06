# PiPER X binding candidate

> Status: **candidate, not admitted**, 2026-12-06. The binding file is
> `profiles/bindings/binding.candidate.piper_x_cell.yaml`; it is **not** in
> `registry/bindings.yaml`, is not loaded by the catalog and cannot be selected
> by a provider. It exists so the real-cell facts are recorded, testable and
> reviewable without pretending the v1 mock schemas can represent hardware.

## 1. What it selects

| Field | Value |
|---|---|
| Binding id | `binding.candidate.piper_x_cell` |
| JCR identity | `JCR-ARM-002` |
| Profile | `candidate.embodiment.piper_x_cell` |
| Roles | `arm`, `gripper` |
| Frame mapping | `cell` → `cell` |
| Simulated | `false` |
| Verification | `Partially verified` |
| Admission | `not_admitted` |

The profile is documented in
[PiPER X profile candidate](PIPER_X_PROFILE_CANDIDATE.md).

## 2. Why it is not admitted

`embodiment-binding.v1.schema.json` and `embodiment-profile.v1.schema.json`
encode a mock fixture: `simulated` is `const true`, the profile verification is
`const Unverified`, and the provenance kind is `mock_fixture`. A real binding
must not be forced through that shape; doing so would either falsify
`simulated` or lose the per-fact verification and unknown facts. The v2 draft
proposal is `docs/proposals/embodiment-profile-v2.md`; it is not reviewed or
admitted, and the candidate stays outside the registry.

## 3. Applicability today

| Skill | Can the candidate serve it? | Missing fact |
|---|---|---|
| `manipulation.move_to_pose` | No | Admitted binding, workspace/table plane |
| `manipulation.pick` | No | Gripper command↔mm, jaw axis, retention labels |
| `manipulation.transport` | No | Retention observer real labels |
| `manipulation.place` | No | Seating metrology |
| `precision.align` | No | Admission + a fixed top-camera session |
| `precision.insert` | No | Real insert-depth model |
| `verification.verify_insertion` | No | More labelled side frames |
| `verification.verify_grasp` | No | Object-specific close band |
| `verification.verify_retention` | No | Real in-hand sequence |
| `recovery.retreat` | No | Admitted binding |

The answer is No for all ten because the binding is not admitted, even where
the measured cell frame would be sufficient for a measurement-only trial. A
measurement-only hardware session still needs a per-session authorization and
an admitted binding; neither exists.

## 4. What would unblock it

1. Review and accept a v2 profile/binding schema with per-fact verification,
   provenance and `unknown_facts`.
2. Clear the blocking rows in
   [`PIPER_X_MISSING_MEASUREMENTS.md`](PIPER_X_MISSING_MEASUREMENTS.md), then
   add the candidate to `registry/bindings.yaml` with the skills it may serve
   and the exact versions.
3. Run the hardware validation protocol per skill, starting with the
   measurement-only skills, and record L5 evidence.
4. Keep every missing fact Unknown/Unverified; do not fill a gap with a vendor
   number or a mock value.

## Related

- [PiPER X profile candidate](PIPER_X_PROFILE_CANDIDATE.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [Cross-embodiment matrix](CROSS_EMBODIMENT_MATRIX.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
