# PiPER X missing measurements — admission checklist

> Status: **not admitted**, 2026-12-06. Every row is a real gap. A vendor
> number or a mock value does not fill a row. The candidate profile is
> `profiles/embodiments/candidate.piper_x_cell.yaml`; the v2 schema is a draft
> proposal, not an admitted contract.

## 1. Blocking facts

| # | Fact | Current status | Value in the candidate | Why it blocks | Needed evidence | Owner |
|---|---|---|---|---|---|---|
| 1 | TCP flange→tip and jaw axis | measured length, Unverified chain | 150 mm, translation `(0, -0.007, 0.150)` | Pick/place/insert depth and orientation depend on the jaw axis; the 150 mm is a caliper length | Jaw-axis and tilt measurement; independent pose check at two heights | system + operator |
| 2 | Workspace / table plane | unknown | none | The system profile has no workspace; pose and approach checks fail closed | Cell/table plane with a measured height and residual | system |
| 3 | Joint extremes | derived from URDF, not measured | J1 ±150°, J2 0–180°, J3 −170–0°, J4/J5 ±89°, J6 ±165° | A derived limit is not a measured stop; the arm may differ | Slow supervised sweep at each extreme, bus read, operator clearance | operator |
| 4 | Velocity and acceleration at speed | derived from profile, not measured | 1.5 rad/s, 1.0 rad/s² | The profile limit is not a measured tracking bound | Supervised ramp with bus tracking error | system |
| 5 | Gripper command↔mm | unverified | command max 0.0995 m; measured gaps 25.4 / 126.53 mm, stroke 101.13 mm | A command scale is not a millimetre calibration; the vendor says 100 mm | Command-vs-travel sweep with `0x2A8`, multiple commands | system + operator |
| 6 | Gripper effort and slip | unknown | none | Close travel alone does not prove a retained grasp | Force/effort measurement and a labelled slip series | system + perception |
| 7 | Stop latency | unknown | none | The software stop has no measured response time | Timed stop from a supervised motion, bus and gateway timestamps | system |
| 8 | Domain-41 DDS runtime | unknown | gateway is HTTP loopback; no runtime DDS claim | A DDS path is not proven | A supervised domain-41 run with a read-only observer | system |
| 9 | Cell→base absolute trust | Partially verified | 4.7 mm RMS, 8.83 mm held-out worst | Partially verified is not a 2 mm placement bound | More touch points and a held-out validation | perception + operator |
| 10 | Cell→top camera bias | Partially verified | plane 0.293 mm RMS; +27 mm bias withdrawn | The constant-bias model cannot represent a sign change | Multipoint plane at the working height | perception |
| 11 | Place seating metrology | unknown | none | A gateway `COMPLETED` is not a seat | Independent seating sensor or a labelled side/top series | perception + operator |
| 12 | Retention observation | synthetic only | observer states implemented | No real labelled in-hand sequence exists | Tagged object, top/side/wrist frames, held/not-held/slipped labels | perception + operator |

## 2. Admission consequences

| Skill | Blocking rows |
|---|---|
| `manipulation.pick` | 1, 3, 4, 5, 6, 12 |
| `manipulation.transport` | 1, 3, 4, 6, 12 |
| `manipulation.move_to_pose` | 1, 2, 3, 4, 7 |
| `manipulation.place` | 1, 3, 4, 5, 11 |
| `precision.align` | 9, 10 |
| `precision.insert` | 1, 2, 3, 4, 5, 11 |
| `verification.verify_insertion` | 10, 11 |
| `verification.verify_grasp` | 5, 6 |
| `verification.verify_retention` | 6, 12 |
| `recovery.retreat` | 1, 2, 3, 7 |

A row is cleared only by a recorded measurement with a source, date, method and
residual; changing a number in the profile is not a clearance.

## 3. What can be done without motion

- Camera intrinsics/extrinsics at the working height (rows 9–10).
- A static gripper command sweep with the arm stationary and the cell clear
  (row 5), if the operator authorizes it.
- A tagged-object in-hand capture with no arm motion (row 12).
- A stop-latency bench measurement is **not** no-motion; it needs a supervised
  move and a separate authorization.

## Related

- [PiPER X binding candidate](PIPER_X_BINDING_CANDIDATE.md)
- [PiPER X profile candidate](PIPER_X_PROFILE_CANDIDATE.md)
- [Embodiment profile v2 proposal](proposals/embodiment-profile-v2.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
