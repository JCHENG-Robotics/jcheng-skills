# Laboratory reference: PiPER X reagent transfer

> Status: **read-only mapping**, 2026-12-05. No robot was started and no motion
> is authorized by this document. The software stop is not an e-stop; the
> platform has no brake, encoder or self-collision model.

## 1. Reference task

The reference case is the `reagent_transfer` task declared in
`jcheng-scenarios` (`origin/main` `370b5a5`, task version 0.1.0). That
repository owns the task goal, preconditions, success and failure conditions.
This repository does not edit or re-declare them.

The laboratory work is the PiPER X pick/place chain on the AGX Orin cell. The
merged state below was read from `origin/main` on 2026-12-05, not from a
feature branch and not from memory.

## 2. Capability map

| Laboratory capability | Merged state | Verification state | Skill mapping |
|---|---|---|---|
| Tray detection / corner detection | `jcheng-perception` `786b0a7` (PR #83, #85) | Offline; 4-corner detector 17.9 mm and 3-keypoint model 17.8 mm off in y on a known-good frame | Not shipped as a perception skill; observations are inputs |
| LabelMe / YOLO pose dataset | `786b0a7` | Same-session validation only (39 frames, centre 1.8 px median, grasp 6.5 px, yaw 6.9°) | Not a skill; feeds the observation |
| Five-point alignment | `786b0a7` | Offline; 0.9 mm / 1.9 mm against a hand-seated annotation | `precision.align` (consumer of measured poses, not images) |
| Placement gate | `786b0a7` | Offline `--check` inside/outside/z window | `precision.insert` (geometric clearance only) |
| Cartesian servo | `jcheng-system` main `1001fb6` | 5 Hz fused and 10 Hz hardware sessions, partially verified | Not shipped; a future provider path |
| Soft seat | `jcheng-system` `#153`, merged | Commands completed but the tray did not reach the slot in the repeat trial | Not shipped as a separate skill |
| Contact-tolerant insert | `jcheng-system` PR #156, **open** | Design only; the `BLOCKED` classification is not on main | `precision.insert` declares the unverified contact branch |
| Side-view seating verification | `jcheng-perception` `786b0a7` | Four real frames: seated 68 px, rim 44/24 px, empty 0 | `verification.verify_insertion` (depth verdict only) |
| Gripper verification | `jcheng-system` main, `docs/PIPER-GRIPPER.md` | Feedback presence verified; scale, effort and slip not calibrated | `manipulation.pick` postcondition remains unverified |
| Pick | `jcheng-system` main | One supervised grasp after an operator jaw offset; repeatability open | `manipulation.pick` (Experimental, Unverified) |
| Transport | `jcheng-system` main | Ten hover repeats (no object held) and one transport in a single trial | `manipulation.transport` (Experimental, Unverified) |
| Place | `jcheng-system` main | **Failed**: commands completed, tray not seated (2026-12-01 retry) | `precision.insert` / future `manipulation.place`; no success claim |
| Failure recovery | `jcheng-system` main plus operator practice | Sag recovery via `0x471` + `0x151` recorded; no packaged skill | `recovery.retreat` (Experimental, Unverified) |

## 3. What the six skills claim

| Skill | Definition claim | External reference recorded | What is not claimed |
|---|---|---|---|
| `manipulation.pick` | Acquire one object at an observed pose and close the end effector | One supervised trial; two grasps closed at 58.1 and 57.8 mm | Repeatability, grip force, slip, transfer |
| `manipulation.transport` | Move a held object inside the envelope | Ten hover repeats without a held object; one transport inside a single trial | Object retention, accuracy, repeatability |
| `precision.align` | Compute planar and yaw residual against tolerances | Five-point alignment verified offline on recorded frames | That this implementation is that algorithm; image-based alignment |
| `precision.insert` | Predict whether residual and depth leave clearance | `insert_servo` not run on hardware; contact branch is an open PR | Contact physics, seating, jam recovery |
| `verification.verify_insertion` | Turn a supplied depth into a seated verdict | Side-view check separates seated/rim on four frames | Lateral alignment, leak, sterility, task success |
| `recovery.retreat` | Compute a bounded linear retreat pose | Retreat commands ran after a failed place | That the arm is safe or clear |

All six are `Experimental` and `Unverified`. Their external evidence entries
have `supports_claim: false` because the external work does not verify this
mock implementation. The skill library's own evidence is the L0/L1 gate and
test set in `evidence/20261205_m0_m3_scaffold/`.

## 4. Bounds that stay failed

- The 2026-12-01 tray-retry place **failed**. The tray was not seated; the
  session is recorded as failed in `jcheng-system`.
- The 2026-12-05 perception report states that the 4-corner detector is 17.9 mm
  and the 3-keypoint model 17.8 mm off in y on a known-good frame, while hand
  annotations reach about 2 mm. Those are the measured bounds; they are not
  replaced by a more favourable number.
- The side-view check separates down from not-down; no lateral estimator was
  usable. A seated verdict is not a lateral-alignment verdict.
- A 1 mm insertion needs contact or self-centring. The spiral exists in the pick
  path, not the place path, in the merged tree.

## 5. What would change a claim

| Claim | Required evidence |
|---|---|
| A skill is `Partially verified` | A local supporting evidence file and a reviewed scope |
| A skill is `Verified` offline | Local L2+ evidence and a reviewer |
| A skill is hardware-verified | M5: independent safety admission, per-session operator authorization, measured completion, per-trial evidence |
| A skill transfers to a second robot | M6: the same definition on a second measured cell with its own evidence |
| A place or insert succeeds | A post-place measurement, not a `COMPLETED` command |

## Related

- [Cross-embodiment](CROSS_EMBODIMENT.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [Skill model](SKILL_MODEL.md)
- [`jcheng-perception` LabelMe/tray pose](https://github.com/JCHENG-Robotics/jcheng-perception/blob/main/docs/LABELME_TRAY_POSE.md)
- [`jcheng-system` PiPER mainline status](https://github.com/JCHENG-Robotics/jcheng-system/blob/main/docs/PIPER-MAINLINE-STATUS.md)
- [`jcheng-system` 2026-12-01 tray retry evidence](https://github.com/JCHENG-Robotics/jcheng-system/tree/main/deploy/piper-cell/evidence/20261201_tray_retry_pick_place)
