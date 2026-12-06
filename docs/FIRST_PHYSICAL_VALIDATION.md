# First physical skill validation candidates

> Status: **protocol only**, 2026-12-06. No robot motion, no camera capture and
> no real sample. Each candidate validates a **sub-capability** until the full
> skill postcondition has independent ground truth; the skill's maturity is not
> upgraded by a sub-capability result.

## 1. Common rules

- The skill definition, version and provider are fixed before the session.
- Ground truth is independent of the skill's own observation.
- A trial is one sample; frames are not trials.
- A failed trial stays in the record.
- The operator authorizes the session; no CI, script or unattended run may
  trigger motion.
- A measurement result is not a task success and not a safety certification.

## 2. Candidate matrix

| Skill | First scope | Ground truth | Success | Failure / unknown | Motion |
|---|---|---|---|---|---|
| `precision.align` 0.2.0 | five-point planar fit on a static tray | operator caliper/touch on 5 points | residual max ≤ declared bound and yaw ≤ bound | residual/yaw over bound = failed; missing point/occlusion = rejected | none |
| `verification.verify_insertion` 0.2.0 | side-contour classification of a static seated/rim/empty tray | operator label on the frame | verdict matches the label and the band is calibrated | mismatch = failed; uncalibrated band = unknown | none |
| `verification.verify_grasp` 0.1.0 | close-travel consistency for a stationary gripper and a known object | bus `0x2A8` travel + independent object width | travel inside the object-specific band | out of band = failed; missing feedback = unknown | none (gripper close only if separately authorized) |
| `verification.verify_retention` 0.2.0 | observer state on a static/hand-held/fixture-held object | independent held/not-held/slipped labels | state matches the label at the trial level | mismatch = failed; occlusion = unknown, not absence | none |

The first three can start with static observations. The gripper close is a
device action and needs the Category C authorization in
[`EXPERIMENT_READINESS.md`](EXPERIMENT_READINESS.md).

## 3. Per-skill details

### 3.1 `precision.align`

- **Postcondition measured:** `alignment_measured` with per-point residuals.
- **Sub-capability:** the rigid fit and the operator point labelling, not
  automatic detection.
- **Tool:** `jcheng_skills measure cell` for a known transform; the perception
  five-point reference for the fixture vectors; the skills provider for the
  result.
- **Uncertainty:** operator touch repeatability (measure the same point 5
  times), camera reprojection, and the calibration residual.
- **Evidence:** session manifest, 5 points per trial, operator truth, top
  frames, result document, computed residuals.
- **Stop:** a moved camera, a changed calibration, a missing point or an
  occlusion that prevents all five points.

### 3.2 `verification.verify_insertion`

- **Postcondition measured:** the side-view verdict, not the insertion action.
- **Sub-capability:** classification of a static tray in seated/rim/empty
  states, plus a deliberate lateral offset.
- **Tool:** `jcheng_skills measure seating` with a calibrated band; the
  perception `side_slot_check.py` for acquisition.
- **Uncertainty:** pixel/mm scale, camera pose repeatability, contour edge
  noise; the four labelled frames are not a universal band.
- **Evidence:** side frames, band calibration id, operator labels, drop px,
  per-class confusion matrix.
- **Stop:** an uncalibrated band, a moved camera, or an occluded contour that
  cannot be labelled.

### 3.3 `verification.verify_grasp`

- **Postcondition measured:** close-travel consistency with the object width.
- **Sub-capability:** the band check on stationary close data (or a separately
  authorized gripper close on a fixed object).
- **Tool:** `jcheng_skills measure gripper` for the command/travel fit; the
  provider for the band result.
- **Uncertainty:** `0x2A8` resolution, command scale, jaw compliance; the
  device band 57.0–59.5 mm is session-specific.
- **Evidence:** object width measurement, command, travel, band, result.
- **Stop:** a missing feedback, a command scale outside the calibrated range,
  or an object that can move.

### 3.4 `verification.verify_retention`

- **Postcondition measured:** the observer state, not a physical grasp.
- **Sub-capability:** state classification on static, hand-held and
  fixture-held objects; **not** robot-held.
- **Tool:** the perception `scripts/inhand_retention.py`; the skills
  `measure retention` validator for the manifest.
- **Uncertainty:** label disagreement between operators, tag visibility,
  frame sync and the occlusion rate.
- **Evidence:** three-view frames, labels, state sequence, per-state
  precision/recall, capture kind.
- **Stop:** an invalid frame, a moved camera, or a label disagreement that
  cannot be resolved.

## 4. What would upgrade a skill

A skill upgrades only when:

1. the full postcondition, not a sub-capability, has independent ground truth;
2. the trial count and the uncertainty are pre-registered and met;
3. the failure and unknown paths are exercised;
4. the evidence bundle is hash-pinned and an operator signs the session;
5. a second session or an independent operator reproduces the result.

A single session, a synthetic run or a tool's unit test is not a maturity
upgrade.

## Related

- [Observation dataset protocol](OBSERVATION_DATASET_PROTOCOL.md)
- [Experiment readiness](EXPERIMENT_READINESS.md)
- [Physical evidence plan](PHYSICAL_EVIDENCE_PLAN.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [Historical evidence forensics](HISTORICAL_EVIDENCE_FORENSICS.md)
