# Profiles

`profiles/` contains repository-local mock fixtures. It contains no device
profile, no measured calibration and no deployment configuration.

## Embodiments

| Profile | JCR reference | DOF | Fixture purpose |
|---|---|---|---|
| `mock.embodiment.armpi5` | `JCR-MMR-001` | 5 | Five-joint shape with a small aperture |
| `mock.embodiment.piper6` | `JCR-MMR-003` | 6 | Six-joint shape with a larger aperture |

Every profile has `simulated: true`, `verification: Unverified` and
`provenance.kind: mock_fixture`. Workspace and aperture values are chosen for
test coverage; they are not device facts, declared limits or measurements. The
JCR reference names the modeled assembly only.

## Bindings

| Binding | Embodiment | Roles | Skills |
|---|---|---|---|
| `binding.mock.armpi5` | `JCR-MMR-001` | arm, gripper | All ten |
| `binding.mock.piper6` | `JCR-MMR-003` | arm, gripper | All ten |
| `binding.mock.armpi_arm_only` | `JCR-MMR-001` | arm | move_to_pose, align, verify_insertion, verify_grasp, verify_retention, retreat |

The arm-only binding exists to prove that capability matching rejects grasp and
insert skills when the gripper role is absent. It is not a second device and
does not claim that this configuration exists on hardware.

## Rules

1. A binding selects roles from one profile and maps every semantic frame the
   skill uses. It does not add a capability or a measure.
2. A simulated binding may not claim `Verified`.
3. A profile measure uses a literal unit and a numeric fixture value.
4. A real embodiment needs a measured profile, a real binding and supervised
   evidence; do not edit a mock fixture to look real.
5. An unknown JCR reference or an unknown profile ID fails binding validation.

See [docs/CROSS_EMBODIMENT.md](../docs/CROSS_EMBODIMENT.md) for the four
compatibility levels.

## Related

- [README](../README.md)
- [Roadmap](../ROADMAP.md)
- [Acceptance](../ACCEPTANCE.md)
