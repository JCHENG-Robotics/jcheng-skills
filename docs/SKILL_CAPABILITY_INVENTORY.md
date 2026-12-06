# Skill capability inventory — Generation-1

> Status: **audit complete** as of 2026-12-06. Read-only audit of the
> ecosystem at the commits listed below. No robot was started and no motion is
> authorized by this document. Code existence or a successful command is never
> recorded here as physical task success.

## 0. Audit basis

| Repository | Ref read | Date |
|---|---|---|
| `jcheng-system` | `c35fc1f5446040f80e2c4ca8eaccbff9c2fa2994` (origin/main) | 2026-12-06 |
| `jcheng-perception` | `9fb39102d4f090c25fc69b31d409a3b893adb8f7` (origin/main) | 2026-12-06 |
| `jcheng-applications` | `4d474f9d9ea8ff6367aebd0771fe57809b95e825` (origin/main) | 2026-12-06 |
| `jcheng-learning` | `963aa47` (origin/main) | 2026-12-06 |
| `jcheng-scenarios` | `aa2d2114a082b7ca4e1c9f665a1d7b65614485f5` (origin/main) | 2026-12-06 |
| `jcheng-benchmark` | `f71d9ac` (origin/main) | 2026-12-06 |
| `jcheng-devices` | `e9be887ccf1c1e73947ad90410eace590a0c66e5` (origin/main) | 2026-12-06 |
| `jcheng-research` | `3bb92e5578f48ddf9bcd6f5b57e1fb83d1761cb8` (origin/main) | 2026-12-06 |
| `jcheng-skills` | `adcf70d1c050cf138cb1c6f3f58d9a9d71edc794` (main before this branch) | 2026-12-06 |

Uncommitted work existed in several local checkouts (`jcheng-devices`,
`jcheng-ops`, and one file each in system/perception/scenarios/studio). It was
not read as authority and was not modified. Local historical data under
`servo_session/` is outside every repository; its hashes are recorded in the
replay records.

Status vocabulary used below is the directive's set: `Declarative`,
`Mock verified`, `Offline verified`, `Replay verified`,
`Hardware partially verified`, `Hardware verified`, `Blocked`.

## 1. Shipped skills

### 1.1 `precision.align`

| Field | Value |
|---|---|
| Capability ID | `precision.align` (definition `skills/precision/align.yaml`, 0.2.0) |
| Source | `jcheng-perception` `scripts/five_point_align.py` at `9fb3910`; historical labelme run at `servo_session/labelme_*_20261205` |
| Source commit | `9fb39102d4f090c25fc69b31d409a3b893adb8f7` |
| Implementation status | **Offline verified** and **Replay verified**; no hardware execution of this skill |
| Dependencies | A measured/annotated five-point tray shape and a slot shape in `cell`; `jcheng-perception` calibration; no motion |
| Inputs | `tray_points[5]`, `slot_points[5]` (pose, m, `cell`), `position_tolerance_m`, `yaw_tolerance_rad`, `point_source`, optional `correspondence` |
| Outputs | `dx_m`, `dy_m`, `yaw_error_rad`, `residual_max_m`, `residual_rms_m`, `residuals_m[5]`, `aligned`, `point_source` |
| Units/frame | SI metres and radians; semantic `cell` frame only |
| Evidence | L4: `docs/LABELME_TRAY_POSE.md` and replay record `rec.align.five-point-20261205`; the historical translation is 0.9/1.9 mm, the five-point residual max is 5.24 mm, and the 2 mm residual tolerance fails. The record is operator annotation, not automatic detection. |
| Known failures | residual/yaw outside tolerance; unknown provenance; fewer or more than five points; a reflected or mismatched shape; an annotation that is not an automatic detection |
| Encapsulation | **High.** The rigid fit is deterministic, has no device path and reproduces the reference implementation to floating-point tolerance. |
| Cross-robot limits | The fit is planar and shape-based; it needs a calibrated `cell` and a scale-correct annotation. A 5-DoF arm can run it (5 joints), a 6/7-DoF arm can too. It does not estimate depth or lateral error from images. |

### 1.2 `verification.verify_insertion`

| Field | Value |
|---|---|
| Capability ID | `verification.verify_insertion` (0.2.0) |
| Source | `jcheng-perception` `scripts/side_slot_check.py`, `docs/LABELME_TRAY_POSE.md` at `9fb3910`; `scripts/slot_target.py`; system depth evidence |
| Source commit | `9fb39102d4f090c25fc69b31d409a3b893adb8f7` |
| Implementation status | **Offline verified** and **Replay verified** on four historical side frames; no lateral estimator |
| Dependencies | A side-view contour drop against an empty-slot reference, or a depth probe; session-calibrated thresholds |
| Inputs | `verification_mode` (`depth`/`side_contour`), `measurement_source`, depth pair + tolerance, or `contour_drop_px` + `seated_min_drop_px` + `empty_max_drop_px` |
| Outputs | `verdict` (`seated`, `partial_insertion`, `rim_blocked`, `empty`, `unknown`, `observation_invalid`), `depth_error_m`, `contour_drop_px`, `lateral_assessed: false` |
| Units/frame | m or count (px); `cell` context |
| Evidence | L4: `docs/LABELME_TRAY_POSE.md` (seated 68 px; rim 44/24 px; empty 0 px) and four replay records. The records reproduce seated/rim/empty exactly. |
| Known failures | rim blocked, empty slot, partial insertion, over-insertion, unknown measurement, camera moved (the script refuses a reference shift > 4 px), lateral error is never assessed |
| Encapsulation | **High** for the verdict classifier; **low** for acquisition. The skill consumes features; `jcheng-perception` owns the camera and the reference. |
| Cross-robot limits | The thresholds are session-specific. The side camera must be fixed and the empty reference re-shot if it moves. The classifier does not prove lateral centring, leak-free seating or task success. |

### 1.3 `manipulation.pick`

| Field | Value |
|---|---|
| Capability ID | `manipulation.pick` (0.2.0) |
| Source | `jcheng-system` `deploy/piper-cell/grasp_mve.py` at `c35fc1f`; evidence `20261201_pick_place`, `20261201_tray_retry_pick_place` |
| Source commit | `3a23816a49d8852740d7be1b80fbca63cd69709b` (success) and `1a960f113d9d032241a244e41c2d67ab76402610` (retry/failure) |
| Implementation status | **Hardware partially verified** at the system level (one good grasp after an operator jaw offset; repeatability open); the skill implementation is **Mock verified** only |
| Dependencies | `jcheng-system` gateway, lease, safety, `ExecuteMotion`, bus-servo read; `jcheng-perception` object pose; operator authorization |
| Inputs | `target` (pose, `cell`), `grasp_width_m`, optional `approach_height_m` |
| Outputs | `target`, `grasp_width_m`, `grasp_state` (`open`/`closed`/`unknown`) — a commanded state, not a held object |
| Units/frame | m; `cell` |
| Evidence | L5 system: 58.1 mm close, lift and seated place in one supervised trial; 54.1/47.1 mm closes jammed and sagged. L1 mock: geometry and aperture checks. |
| Known failures | target outside the envelope; width outside the aperture; a closed command with no object; slip after lift; close travel outside the calibrated band |
| Encapsulation | **Medium.** The skill semantics and mock are clean; a real provider must submit intent to the system layer and read the bus, and it cannot be validated offline. |
| Cross-robot limits | The close-travel band 57.0–59.5 mm belongs to the PiPER X + tray pair, not to all grippers or objects. ArmPi has a different gripper and a frozen platform. The jaw offset was operator-supplied. |

### 1.4 `manipulation.transport`

| Field | Value |
|---|---|
| Capability ID | `manipulation.transport` (0.2.0) |
| Source | `jcheng-system` `deploy/piper-cell/grasp_mve.py` and `ros2_ws/src/jcheng_system_core/jcheng_system_core/transport.py` at `c35fc1f`; evidence `20261201_transport_repeat10`, `20261201_pick_place` |
| Source commit | `3a23816a49d8852740d7be1b80fbca63cd69709b` |
| Implementation status | **Hardware partially verified** for commanded hover/transport moves; the skill implementation is **Mock verified** only |
| Dependencies | system gateway/JOINT_TRAJECTORY or Cartesian transport, lease, safety; a confirmed held object; perception for the goal |
| Inputs | `start`, `goal` (pose), `retention_source` (`operator`/`verification_skill`/`unknown`) |
| Outputs | `midpoint`, `path_length_m`, `retention_source` |
| Units/frame | m; `cell` |
| Evidence | L5: ten hover repeats with no held object; one held transport inside the single pick/place trial. Neither is a retention measurement. |
| Known failures | workspace violation; path blocked; object lost; retention source unknown; a completed move with an unverified object |
| Encapsulation | **Medium.** The semantics are clean; the physical path and retention observation belong to system/perception. |
| Cross-robot limits | The retained-object precondition is not verifiable by the skill. 5-DoF vs 6/7-DoF changes the reachable path; the mock envelope is a fixture. |

### 1.5 `recovery.retreat`

| Field | Value |
|---|---|
| Capability ID | `recovery.retreat` (0.1.0) |
| Source | `jcheng-system` `grasp_mve.py --stage recover`, evidence `20261201_tray_retry_pick_place` at `1a960f11` |
| Source commit | `1a960f113d9d032241a244e41c2d67ab76402610` |
| Implementation status | **Hardware partially verified** as an operator-triggered recovery command; the skill implementation is **Mock verified** only; no automatic recovery |
| Dependencies | system gateway/safety; current pose; operator authorization; it never clears a latch or lease |
| Inputs | `current` (pose), `distance_m`, `direction` (±x/±y/±z) |
| Outputs | `retreat_pose`, `distance_m` |
| Units/frame | m; `cell` |
| Evidence | L5: retreat commands followed a failed place; they were not a packaged or accepted recovery skill. |
| Known failures | target outside the envelope; unknown state; an automatic retry that the skill must never make |
| Encapsulation | **High** for the pose proposal; **low** for deciding when to retreat. Decision authority stays in applications/system. |
| Cross-robot limits | Direction and distance are cell-specific; a 5-DoF arm may not reach a 6-DoF retreat pose; the skill never clears a stop latch. |

### 1.6 `manipulation.move_to_pose`

| Field | Value |
|---|---|
| Capability ID | `manipulation.move_to_pose` (0.1.0) |
| Source | `jcheng-system` gateway `JOINT_TRAJECTORY` and MoveIt plan-only, `docs/PIPER-MAINLINE-STATUS.md` at `c35fc1f`; evidence `20261201_pick_place` |
| Source commit | `3a23816a49d8852740d7be1b80fbca63cd69709b` |
| Implementation status | **Hardware partially verified** for commanded trajectories; the skill implementation is **Mock verified** only; arrival is not metrologically verified |
| Dependencies | system gateway/plan/execute, lease, safety; a measured current pose |
| Inputs | `current`, `target`, `position_tolerance_m`, `orientation_tolerance_rad`, `motion_kind` |
| Outputs | `target`, `planned_distance_m`, `motion_kind`, `arrival` (`commanded`/`rejected`) |
| Units/frame | m, rad; `cell` |
| Evidence | L5: every commanded move reported COMPLETED with a sub-mm planned-goal error; that is command tracking, not pose accuracy. |
| Known failures | target outside the envelope; unreachable pose; a completed command with no measured arrival; timeout; cancellation with an unknown pose |
| Encapsulation | **High** as a semantic wrapper; **low** as a motion implementation, which must stay in system. |
| Cross-robot limits | Joint count, reach and singularities differ; the skill carries no joint structure. The mock envelope is not a measured workspace. |

### 1.7 `verification.verify_grasp`

| Field | Value |
|---|---|
| Capability ID | `verification.verify_grasp` (0.1.0) |
| Source | `jcheng-system` `grasp_mve.py` close-travel gate, `CHANGELOG.md`, `tests/test_grasp_mve.py` at `c35fc1f`; evidence `20261201_pick_place` |
| Source commit | `c35fc1f5446040f80e2c4ca8eaccbff9c2fa2994` |
| Implementation status | **Offline verified** and **Replay verified** on three close-travel records; the source gate is hardware partially verified |
| Dependencies | A measured close width from `0x2A8` feedback, vision or an operator; a declared expected width and tolerance |
| Inputs | `closed_width_m`, `expected_closed_width_m`, `tolerance_m`, `measurement_source` |
| Outputs | `closed_width_m`, `expected_closed_width_m`, `width_error_m`, `verdict` (`verified`/`failed`/`unknown`), `measurement_source` |
| Units/frame | m; `cell` context |
| Evidence | L5 source: 58.1 mm reference good grasp; 54.1/47.1 mm bad. L2/L4 skill: 3 records, all reproduced. |
| Known failures | out-of-band close; missing feedback; unknown provenance; a within-band close that still does not retain the object |
| Encapsulation | **High.** It is a measurement consumer; no motion. |
| Cross-robot limits | The expected width and tolerance are device/object calibration, never a universal constant. ArmPi's gripper has a different geometry. |

### 1.8 `verification.verify_retention`

| Field | Value |
|---|---|
| Capability ID | `verification.verify_retention` (0.1.0) |
| Source | `jcheng-system` `docs/PIPER-MAINLINE-STATUS.md` at `c35fc1f`; evidence `20261201_tray_retry_pick_place` |
| Source commit | `c35fc1f5446040f80e2c4ca8eaccbff9c2fa2994` |
| Implementation status | **Offline verified** for the feature-level observer (synthetic tests); **Blocked** for a real in-hand observation. The skills traditional provider consumes the observer state; there is no labelled PiPER in-hand sequence. |
| Dependencies | A future in-hand observation or vision retention observer; `jcheng-perception` ownership |
| Inputs | `object_present_after_lift` (`yes`/`no`/`unknown`), `slip_detected`, `observation_source` |
| Outputs | `retention` (`retained`/`not_retained`/`unknown`), `slip_detected`, `observation_source` |
| Units/frame | boolean/enum; `cell` context |
| Evidence | L0 system review: a lift-slip check or post-lift visual re-measure is still required. No retention observer exists. No replay record is claimed. |
| Known failures | slip, a lost object, an unknown observation; a within-band close that is not retention |
| Encapsulation | **Low** until an observation source exists. The definition and mock are ready; a traditional provider was deliberately not written. |
| Cross-robot limits | A gripper-feedback or in-hand observation is device-specific; a 5-DoF arm and a 6/7-DoF arm need their own sensor and thresholds. |

### 1.9 `precision.insert`

| Field | Value |
|---|---|
| Capability ID | `precision.insert` (0.2.0) |
| Source | `jcheng-perception` `scripts/slot_zone.py`, `scripts/insert_servo.py`, `docs/LABELME_TRAY_POSE.md` at `9fb3910`; system open-loop place at `1a960f11` |
| Source commit | `9fb39102d4f090c25fc69b31d409a3b893adb8f7` |
| Implementation status | **Offline verified** for geometric admission and **Replay verified** for a failure record; real contact/insertion is **Blocked** |
| Dependencies | Slot pose and footprint, object size, pre-insert pose, depth bound; a held object; system execution for any real attempt |
| Inputs | `pre_insert`, `slot`, `slot_length_m`, `slot_width_m`, `object_length_m`, `object_width_m`, `insertion_depth_m`, `max_depth_m` |
| Outputs | `admitted`, `clearance_m`, `residual_m`, `residual_margin_m`, `predicted_contact` (`none`/`side`/`unknown`), `depth_m` |
| Units/frame | m; `cell` |
| Evidence | L4: the slot footprint is measured from a seated tray; the pocket is ~1 mm larger per side. The 2026-12-01 place was not seated. The offline provider refuses to claim a physical insertion. |
| Known failures | clearance consumed; depth exceeded; object too large; contact, jam or rim block; a conforming admission that still fails physically |
| Encapsulation | **Medium.** The admission is clean; contact control, spiral descent and retry are not implemented and need a system safety review. |
| Cross-robot limits | The 1 mm clearance needs contact or self-centring; a 5-DoF arm may lack the wrist motion; the slot is cell-specific. No hardware transfer. |

### 1.10 `manipulation.place`

| Field | Value |
|---|---|
| Capability ID | `manipulation.place` (0.1.0) |
| Source | `jcheng-system` `grasp_mve.py --stage place`, evidence `20261201_pick_place` (success) and `20261201_tray_retry_pick_place` (failure) |
| Source commit | `3a23816a49d8852740d7be1b80fbca63cd69709b` and `1a960f113d9d032241a244e41c2d67ab76402610` |
| Implementation status | **Hardware partially verified** at the system level (one seated box, one failed tray); the skill implementation is **Mock verified** only |
| Dependencies | system gateway/gripper, lease, safety; a held object; a placement target; an independent seating observation |
| Inputs | `target`, `object_height_m`, `release_mode` (`open`/`open_and_retreat`) |
| Outputs | `target`, `release_state` (`open`/`closed`/`unknown`), `placement_state` (`not_assessed`/`observed_released`/`observed_not_released`/`unknown`) |
| Units/frame | m; `cell` |
| Evidence | L5: one seated box in a single supervised trial; a later tray place returned COMPLETED but missed the slot. The failure stays failed. |
| Known failures | target outside the envelope; release failed; placement not verified; slip before release; a completed place that is not seated |
| Encapsulation | **Medium.** The release semantics are clean; seating verification belongs to perception/verification and task success to scenarios. |
| Cross-robot limits | The gripper, object and slot differ; the open-loop place error is ~5–7 mm on the PiPER cell and is not a general bound. No hardware transfer on ArmPi/AR5. |

## 2. Candidate skills not admitted

| Candidate | Source | Status | Reason |
|---|---|---|---|
| `precision.soft_seat` / `precision.contact_aware_insert` | system PR #156 (open), `deploy/piper-cell/grasp_mve.py` spiral branch | **Blocked** | Not merged; contact control needs a safety review and a per-session motion authorization. No offline provider is claimed. |
| `manipulation.release` | system gripper command | Declarative only | `manipulation.place` owns the release semantics; a separate release skill would duplicate it. |
| `manipulation.lift` / `manipulation.regrasp` | system | Declarative only | No verified skill-level evidence; lift is a motion phase, regrasp changes the grasp. |
| `verification.verify_placement` | perception side view | Declarative only | `verification.verify_insertion` covers the seating verdict; a task-level placement claim belongs to scenarios. |
| `perception.detect_object` / `estimate_pose` / `track_target` / `active_observation` | `jcheng-perception` | Outside the skill contract | Perception owns acquisition and pose; the skill library consumes measurements. |
| `mobile.*` | `jcheng-mobile` | Not assessed | No mobile binding, no cell and no measured base in this repository. |
| `recovery.reobserve` / `replan` / `recover_grasp` | system/perception | Declarative only | `recovery.retreat` is the only packaged recovery; the others need an observation and a policy. |
| `precision.insert` contact branch | system PR #156 | **Blocked** | Same as soft seat; the offline admission is not a contact controller. |
| Learned / hybrid skills | `jcheng-learning` `SkillIntent`, HXM/HXE | **Blocked** for this repository | `SkillIntent` is a policy action chunk, not a skill contract; a learned provider needs model provenance and a reviewed runner. |

## 3. Ecosystem assets that are not skills

| Asset | Location | What it contributes | Why it is not a skill provider |
|---|---|---|---|
| Applications task engine | `jcheng-applications` `src/jcheng_applications/runner.py`, `model.py`, `gateway.py` at `4d474f9` | Linear and tree recipes, RunSupervisor, RunReport, GatewayPort, branch/fact handling | It orchestrates; the M4 consumer port is designed in `docs/APPLICATIONS_INTEGRATION.md` but not merged as a production adapter. |
| Reagent transfer task | `jcheng-scenarios` `scenarios/reagent_transfer/*` at `aa2d211` | Task goal, preconditions and success conditions | Scenarios owns task success; a skill only states its own physical postcondition. |
| Learning datasets and policies | `jcheng-learning` `runs/historical-experience-mining/...`, `src/jcheng_learning/inference/skill_intent.py` at `963aa47`; `jcheng-research` HXM report at `3bb92e5` | Historical experience, HXM/HXE findings, policy interface | A learned provider is not admitted; `SkillIntent` is not the skill model. |
| Benchmark suites | `jcheng-benchmark` `benchmarks/suites/*.yaml` at `f71d9ac` | Pre-registered measurement and thresholds | Independent measurement; a skill library must not grade itself. |
| Device registry | `jcheng-devices` `registry/identity.yaml`, `registry/devices/*.yaml` at `e9be887` | JCR identity, DOF, capabilities and status | Device facts stay in Devices; a binding is an adaptation, not a fact. |
| Studio / teleop / ops | `jcheng-studio`, `jcheng-teleop`, `jcheng-ops` | Gateway UI, teleop intent, health | They are consumers/operators; they are not skill providers. |

## 4. Historical experience usable for replay

| Source | Content | Use in Generation-1 | Limit |
|---|---|---|---|
| `servo_session/labelme_*_20261205` | Operator labelme tray/slot annotations and images | `precision.align` replay record (operator annotation) | Same-session annotation only; not an automatic detection |
| `servo_session/runs_20261205/side_*.png` + `side_ref.json` | Four side frames with a calibrated empty reference | `verification.verify_insertion` replay records | No lateral estimator; camera must not move |
| `jcheng-system` `20261201_pick_place` | One supervised pick/transport/place | `pick`, `transport`, `place` replay records | One trial; no repeatability |
| `jcheng-system` `20261201_tray_retry_pick_place` | Close 58.1/57.8; place failed | `place` failure replay record; `insert` failure context | The failure stays failed |
| `jcheng-system` CHANGELOG / close gate tests | 54.1/47.1 mm bad closes | `verification.verify_grasp` replay records | The 47.1 record is a documented earlier attempt, not a run file |
| `jcheng-learning` HXM/HXE runs | 978 episodes / 565k frames, historical utilization experiments | Future learned/candidate evaluation | Not admitted as a skill provider; CV beat neural action models in HXM |

## 5. Audit conclusions

1. The ecosystem already implements the four P0/P1 algorithms that matter:
   five-point rigid alignment, the side-contour seating check, the close-travel
   gate and the geometric slot admission. Generation-1 reuses them rather than
   rewriting them.
2. The physical gaps are explicit: retention has no observer, contact insert has
   no controller, place is open-loop, and arrival is not metrologically
   verified. The skill library reports `unknown` or `not_verified` for these,
   not success.
3. The 2026-12-01 system evidence is **system-level**, not a validation of this
   library. The matrix keeps `S` separate from `O` and `R`.
4. The applications consumer contract and the scenarios task definition are the
   two integration points. Neither is a reason to put orchestration or task
   success into this repository.
5. No hardware session is authorized by this inventory. A real provider needs a
   per-session operator authorization and the system layer as the only motion
   origin.

## Related

- [Generation-1](GENERATION_1.md)
- [Cross-embodiment matrix](CROSS_EMBODIMENT_MATRIX.md)
- [Replay provider](REPLAY_PROVIDER.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
