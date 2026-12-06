# Candidate embodiment profile — PiPER X fixed cell

> **Status: candidate, not admitted.** The authoritative candidate is
> `profiles/embodiments/candidate.piper_x_cell.yaml`. It is not loaded by the
> skill catalog and is not a device fact.
> `embodiment-profile.v1.schema.json` fixes `simulated: true` and
> `verification: Unverified`; it cannot represent a real unit. Admission needs a
> reviewed v2 profile schema (owner: skills maintainers; unblock condition:
> schema review plus the measured facts below).

## 1. Identity and provenance

| Item | Value |
|---|---|
| JCR identity | `JCR-ARM-002` (single PiPER X arm) |
| Device refs | `agilex.piper-x`, `agilex.agx-gripper` |
| Roles | `arm`, `gripper` |
| Profile verification | `Partially verified` (cell frame and hand-eye only) |
| Admission | `not_admitted` |

Sources: system `cb3b471` (robot profile), `e39d4dc` (kinematics), `5e583ed`
(deploy); perception `9807464` (cell registry), `adb0bb3` (cell-frame
evidence). The device registry still marks `agilex.piper-x` as `candidate` /
`unverified` and carries a dirty 0.3.1 profile in its own checkout; this
candidate does not overwrite that repository.

## 2. Facts and status

| Fact | Value | Status | Why |
|---|---|---|---|
| Cell → base translation | `(-0.056, 0, 0.01058) m` | Partially verified | 4-point fit, 4.7 mm RMS, 8.83 mm held-out worst |
| Cell → top camera | `(0.60946, 0, 0.46286) m` | Partially verified | plane 0.293 mm RMS; the +27 mm bias was withdrawn |
| Wrist hand-eye | j4-band package | Partially verified | 4.31 mm RMS / 4.8 mm held-out max |
| Joint limits | J1 ±150°, J2 0–180°, J3 −170–0°, J4/J5 ±89°, J6 ±165° | Unverified | URDF/vendor intersection, not measured at extremes |
| TCP 150 mm | flange → fingertip | Unverified | caliper length; jaw axis/tilt unmeasured |
| Gripper stroke | 101.13 mm measured, 100 mm vendor | Unverified | command scale and effort uncalibrated |
| Reach | 669.59 mm | Unverified | vendor-published |
| Max joint velocity | 1.5 rad/s | Unverified | profile limit, not measured at speed |

## 3. Unknown facts

`arm.workspace_plane`, `arm.joint_extremes`, `arm.velocity_at_speed`,
`arm.acceleration_at_speed`, `gripper.command_to_mm`, `gripper.effort_and_slip`,
`tool.jaw_axis_and_tilt`, `place.seating_metrology`, `stop.latency`,
`runtime.domain_41_dds`.

These are listed in the YAML `unknown_facts` and must stay Unknown/Unverified;
no provider may infer them from the vendor profile or from a mock fixture.

## 4. What would admit it

1. A v2 profile schema with per-fact `verification`, `source` and
   `unknown_facts`.
2. A measured unit record: joint extremes, gripper command↔mm, TCP jaw axis.
3. A cell/workspace plane and a stop-latency measurement.
4. A reviewed binding registry entry and a catalog load; until then the
   candidate cannot be selected by a provider.

## Related

- [PiPER X binding candidate](PIPER_X_BINDING_CANDIDATE.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [Algorithm ownership](ALGORITHM_OWNERSHIP.md)
