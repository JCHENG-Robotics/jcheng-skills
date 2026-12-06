# Hardware validation protocol and safety admission matrix

> Status: **not executed**, 2026-12-06. This document defines what a future
> per-skill hardware validation would require. It does not authorize motion, it
> was not run on a robot, and no result in this repository is L5 for these
> skills. Every real-robot session needs separate, explicit, per-session
> operator authorization.

## 1. Non-negotiable preconditions

| Gate | Requirement | Current status |
|---|---|---|
| Authorization | Written per-session operator authorization for the named skill and cell | Not present for this protocol |
| Binding | An admitted real binding; the current `binding.candidate.piper_x_cell` is `not_admitted` | Blocked |
| Lease | System lease with the correct scope; the skill holds no lease itself | Available in the system, not requested |
| Deadman | 300 ms provisional heartbeat; a lost lease holds at the measured pose | Provisional |
| Measured state | Bus read (`GetBusServoState` / `0x2A8`) is the truth; `/joint_states` is a command cache | Available |
| Stop | Software stop holds at measured; the platform has no e-stop, brake or encoder | Software only |
| Cell | Operator confirms the path and the cell are clear | Per session |
| Observation | Fresh observation with source, stamp and generation; no fabricated TF or depth | Required |
| Evidence | Run record, bus reads, camera frames, operator notes, hashes | Required |

A missing gate stops the session. A green offline suite is not a substitute for
any row.

## 2. Safety admission matrix

| Skill | Motion | Lease scope | Measured state required | Observation | Physical verification | Admissible today |
|---|---|---|---|---|---|---|
| `manipulation.pick` | Arm + gripper | `arm` + `gripper` | Yes, bus read after close and lift | Top/wrist scene | Close travel + operator/retention | **No** — no admitted binding, no gripper scale |
| `manipulation.transport` | Arm | `arm` | Yes, bus read at start and goal | Scene at start/goal | Retention observer + operator | **No** — retention observer has no real labels |
| `manipulation.move_to_pose` | Arm | `arm` | Yes, bus read at the goal | Current pose | Operator pose check | **No** — no admitted binding, no measured plane |
| `manipulation.place` | Arm + gripper | `arm` + `gripper` | Yes, bus read after release | Tray/slot view | Observed release + seating check | **No** — seating metrology unresolved |
| `precision.align` | None (measurement) | None | No | Top camera five points | Per-point residual | **No** — real binding admission and camera session |
| `precision.insert` | Arm + gripper | `arm` + `gripper` | Yes, bus read | Side/top view | Insertion verdict | **No** — no real insert-depth model |
| `verification.verify_insertion` | None (measurement) | None | No | Side view | Side-contour drop | **No** — only four labelled frames |
| `verification.verify_grasp` | None (measurement) | None | Gripper feedback | `0x2A8` close travel | Close-travel band | **No** — band is session-specific |
| `verification.verify_retention` | None (measurement) | None | Gripper feedback | In-hand camera sequence | Observer state | **No** — no real labelled sequence |
| `recovery.retreat` | Arm | `arm` | Yes, bus read | Current pose | Operator clearance | **No** — no admitted binding |

`No` means the protocol exists and the prerequisites do not. It is not a
negative result about the robot.

## 3. Per-skill protocol

Each step is a separate supervised trial; none may be scripted or run from CI.

### 3.1 `manipulation.pick`

1. Clear the cell; confirm the object pose and the approach path.
2. Record the object pose, grasp width and the chosen approach.
3. Command the pre-grasp, descend, close and a short lift at the declared
   speed; keep the deadman active.
4. Read the bus after close and after lift; record `0x2A8` travel and the
   measured joint positions.
5. Verify: close travel in the declared band, object held per the retention
   observer or operator, no slip.
6. Abort on: unexpected contact, close travel outside the band, a bus mismatch,
   a lease loss, or any operator stop.
7. Evidence: run record, bus reads, top/wrist frames, close travel, operator
   note. One trial is not repeatability.

### 3.2 `manipulation.transport`

1. Start from a verified held object (3.1 complete).
2. Record start and goal poses and the retention source.
3. Move at the declared speed; sample the retention observer and bus state.
4. Verify: object still held at the goal and no slip event.
5. Abort on any retention `NOT_HELD`/`SLIPPING` or unknown state; hold at
   measured and ask the operator.

### 3.3 `manipulation.move_to_pose`

1. Record the current and target poses and both tolerances.
2. Command the bounded move; do not exceed the profile step/velocity limits.
3. Read the bus at the goal; record the distance and the motion kind.
4. Verify: operator confirms the physical pose; `arrival: commanded` alone is
   not a physical success.
5. Abort on a workspace/plane unknown, a planner cap, or a bus mismatch.

### 3.4 `manipulation.place`

1. Record the target, the release plan and the seating check.
2. Move to the place hover, descend, open and retreat.
3. Verify: object released at the target and the seating observation is
   recorded; a gateway `COMPLETED` is not a seat.
4. Abort on a tray miss, an unexpected contact, or an unverified release.

### 3.5 `precision.align`

1. Capture a top image with the fixed camera; label or detect the five points.
2. Record the point source (`operator_annotation` vs detector) and the frame.
3. Compute the rigid fit; record dx, dy, yaw, residual max/rms and per-point
   residuals.
4. Verify: residual and yaw within the pre-registered tolerance; otherwise
   `failed`, not a seat.
5. Abort on a stale observation, a frame mismatch, or a missing point.

### 3.6 `precision.insert` and `verification.verify_insertion`

1. Record the slot/object geometry, the per-axis clearance and the side view.
2. Admit the plan only if every axis and the yaw corner sweep fit; an admitted
   plan is still `unknown` until the insertion is observed.
3. After the move, capture the side view; classify seated/rim/empty by the
   contour drop and the declared bands.
4. Verify: seated only with a labelled band; an uncalibrated middle band is
   `unknown`, not `rim_blocked`.
5. Abort on a stale frame, a camera move, or a band outside the calibration.

### 3.7 `verification.verify_grasp`

1. Record the expected object width and tolerance for this object, not a
   session gate.
2. Read `0x2A8` after close; record the travel and the feedback presence.
3. Verify: travel inside the object-specific band; a missing feedback is
   `unknown`, not a pass.
4. Do not reuse the 57.0–59.5 mm device band as a universal constant.

### 3.8 `verification.verify_retention`

1. Capture a real in-hand sequence with a tagged object and independent
   held/not-held/slipped labels.
2. Run the perception observer; record every state and the generation.
3. Verify: `HELD` only with a positive observation; a single miss is not a
   drop; occlusion is not absence.
4. Abort on an invalid frame or a camera move. No real labelled sequence exists
   today, so this protocol is **blocked**.

### 3.9 `recovery.retreat`

1. Record the current contact/pose and the retreat direction.
2. Command a bounded retreat with the deadman active.
3. Verify: operator confirms clearance and the bus read matches.
4. Abort on contact, a lease loss, or an unknown pose.

## 4. Global abort conditions

- The operator says stop, or leaves the cell.
- The lease is lost, the generation is stale, or the deadman expires.
- The bus read and the commanded/`/joint_states` state disagree beyond the
  declared tolerance.
- The safety state is not `ARMED_IDLE` at the start or becomes `STOP_LATCHED`,
  `FAULT` or `DISARMED`.
- A camera frame is stale, moved or missing; a TF chain is unknown.
- A close travel, side band or retention state is outside its calibrated band.
- The planner hits its 30 s cap or the motion exceeds the declared step,
  velocity or duration.
- Any result would need an inference the binding does not carry.

## 5. Evidence record

Per trial: date, commit, skill/version, binding id (must be admitted), provider
id/version, contract hash, cell/tool/calibration hashes, operator, authorization
reference, commands, bus reads, camera frames with hashes, observation stamps,
result status/execution/physical/postconditions, failure code, stop path,
operator note. A failed trial stays in the record; do not delete it.

## 6. What this protocol does not claim

- It does not claim the robot is safe or that a software stop is an e-stop.
- It does not make `binding.candidate.piper_x_cell` admissible.
- It does not convert a replay or a mock result into hardware evidence.
- It does not define a success threshold after seeing data; thresholds must be
  pre-registered.

## Related

- [PiPER X binding candidate](PIPER_X_BINDING_CANDIDATE.md)
- [PiPER X profile candidate](PIPER_X_PROFILE_CANDIDATE.md)
- [Skill validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [Replay corpus expansion](REPLAY_CORPUS_EXPANSION.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [Generation-1 audit](GENERATION_1_INDEPENDENT_AUDIT.md)
