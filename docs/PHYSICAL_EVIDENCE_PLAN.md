# Physical evidence plan — no-motion first

> Status: **planning only**, 2026-12-06. No robot was started, no motion was
> commanded, no stop latch was cleared and no real parameter was changed. This
> plan lists what evidence must exist before a skill can claim a physical
> postcondition.

## 1. System #156 boundary

PR #156 (`af7952a`, merged) adds contact-tolerant probe moves
(`contact_tolerant=True`, `allow_blocked=True`), a classified `UNKNOWN` path,
the jobs endpoint and tests. That is **code and unit-test evidence**, not a
contact/insertion validation:

| Claim | Evidence | Status |
|---|---|---|
| The executor can issue a contact-tolerant probe and classify `BLOCKED` as `UNKNOWN` | `tests/test_piper_executor.py`, `tests/test_jobs.py` | Code merged |
| A real contact occurred and was classified | No evidence bundle in the PR; the 2026-12-04 soft-seat run missed the slot by 10 cm+ | **Unverified** |
| The contact retreat path was exercised | Memory/notes say it was never exercised | **Not tested** |
| A seated insertion was measured | Place is open-loop; ~5 mm residual / tray shift | **Unverified** |

The merge must not be reported as a contact validation. The next physical
evidence must be a supervised run with a seating observation, not a
`COMPLETED` gateway response.

## 2. No-motion evidence first

These tasks need a camera and an operator but no arm motion:

1. **Camera intrinsics/extrinsics at the working height** — top and wrist,
   with a static board, 15+ frames, reprojection and plane residual.
2. **Cell→base and cell→top re-check** — touch points are motion; a static
   board and a camera-only plane check are not.
3. **Gripper command sweep with the arm stationary** — command↔mm and deadband,
   cell clear, no object, `0x2A8` read; this is a bench test, not a grasp.
4. **Tagged-object in-hand capture** — object held by hand or fixture, top +
   side + wrist frames, no arm motion.
5. **Offline retention replay** — run `jcheng-perception`
   `scripts/inhand_retention.py` on the captured sequence; record every state
   and the generation.

A motion task is allowed only after the static evidence is recorded and the
safety admission matrix is satisfied.

## 3. Retention observer data protocol

| Item | Requirement |
|---|---|
| Object | A rigid object with a visible ArUco tag; tag size and ID recorded |
| Cameras | Top, side and wrist; fixed poses; one owner per camera |
| Sync | Source stamp, received stamp and generation for every frame; no fabricated TF |
| Sequence | At least 10 s per phase: held, transport, slip, release |
| Labels | Operator labels each phase and each transition: `HELD`, `NOT_HELD`, `SLIPPING`, `OCCLUDED` |
| Negative cases | Occlusion (hand/tool), a single dropped frame, a deliberate slip |
| Files | Frames with hashes, a JSONL label file, camera calibration id, a README |
| Metric | Per-state precision/recall and transition latency; a single miss is not a drop |

The observer is synthetic-only today; a real labelled sequence is the blocking
input. Do not quote the 21+7 synthetic tests as real slip accuracy.

## 4. Gripper feedback verification

- Read `0x2A8` before, during and after a close; record presence, travel and
  the bus timestamp.
- Sweep at least five commands with the arm stationary and the cell clear.
- Fit command→mm and report residuals; do not reuse the open-gap model as a
  calibration.
- A close outside the object-specific band is `failed`; missing feedback is
  `unknown`, never a pass.
- The 57.0–59.5 mm device band is session-specific; a record must carry its own
  expected width and tolerance.

## 5. Physical grasp, arrival and insertion

| Postcondition | Independent evidence | Not sufficient |
|---|---|---|
| Grasp established | Close travel in the object band **and** retention observer or operator confirmation | Close travel alone, gateway `COMPLETED` |
| Object retained in transport | Observer `HELD` through the segment; no `SLIPPING`/`UNKNOWN` | `/joint_states` or a single frame |
| Pose reached | Independent pose measurement (camera/touch) within tolerance | Bus-FK vs the commanded goal |
| Insertion seated | Side-contour band or a seating sensor; contact events recorded | Gateway `COMPLETED`, an admitted plan |
| Place released | Release observed and seating measured | Open-loop target |

## 6. Safety admission

The per-skill matrix is in
[`HARDWARE_VALIDATION_PROTOCOL.md`](HARDWARE_VALIDATION_PROTOCOL.md). All ten
skills are `No` today. The hard prerequisites remain: an admitted real
binding, a per-session operator authorization, a measured workspace/stop
latency, and a cell that is clear.

## 7. Evidence record

Every physical trial records: date, commit, skill/version, binding id, provider
id/version, contract hash, cell/tool/calibration hashes, operator,
authorization reference, commands, bus reads, camera frames with hashes,
observation stamps, postconditions, failure code, stop path and operator note.
A failed trial stays in the record.

## Related

- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [PiPER X missing measurements](PIPER_X_MISSING_MEASUREMENTS.md)
- [Replay corpus expansion](REPLAY_CORPUS_EXPANSION.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- `jcheng-perception` `docs/RETENTION_OBSERVABILITY.md`
