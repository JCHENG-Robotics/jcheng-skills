# Experiment readiness package

> Status: **prepared, not executed**, 2026-12-06. Category A is executable
> offline now. B, C and D are tool/protocol preparation only; this round does
> not connect a camera, close the gripper or move the arm.

## A. Fully offline (execute now)

| Item | Detail |
|---|---|
| Goal | Validate the measurement math, schemas, evidence hashing and dataset validators on synthetic fixtures |
| Equipment | workstation only |
| Tools | `jcheng_skills measure {tcp,camera,cell,workspace,gripper,stop-latency,pose-arrival,seating,retention,manifest}` |
| Pre-checks | Python 3.12, PyYAML, `PYTHONPATH=src`; no device access |
| Steps | 1. write a JSON payload; 2. run the tool; 3. inspect the report; 4. hash the inputs with `manifest` |
| Data format | one JSON object per tool; dataset manifests per `OBSERVATION_DATASET_PROTOCOL.md` |
| Evaluation | `jcheng_skills measure ...`; `python3 -m pytest -q` |
| Evidence path | `evidence/<kind>_<YYYYMMDD>/` with the input JSON and the report |
| Safety | none; offline only |
| Limits | a synthetic fixture proves the analyzer, not the physical world |
| Missing | real observations |

## B. Real camera + static object (no arm motion)

| Item | Detail |
|---|---|
| Goal | alignment, insertion-side and retention observer datasets on static objects |
| Equipment | Gemini 335L top camera, side camera, wrist camera if available; printed board/tray; ArUco tags; fixed mounts |
| Tools | perception `cell_target.py`, `five_point_align.py`, `side_slot_check.py`, `inhand_retention.py`; skills `measure camera|cell|seating|retention` |
| Pre-checks | camera serial/permissions, intrinsics file, fixed mount, light check, one owner per camera |
| Steps | 1. session manifest; 2. capture empty reference; 3. capture each pose/lighting/occlusion; 4. label each trial; 5. hash frames; 6. run the evaluator |
| Data format | sessions/trials/frames JSON + images; labels with timestamps |
| Evaluation | per-trial residuals, confusion matrix, per-state precision/recall |
| Evidence path | `evidence/observations_<YYYYMMDD>_<kind>/` |
| Safety | camera only; no arm command; operator keeps the cell clear |
| Limits | no robot-held observation; static/hand/fixture classes only |
| Missing | a real robot-held sequence and an admitted real binding |

## C. Gripper close (separate authorization)

| Item | Detail |
|---|---|
| Goal | command↔mm fit, close travel for a known object |
| Equipment | PiPER X follower, fixed object, `0x2A8` feedback, gateway |
| Tools | `measure gripper`, `verify_grasp` provider |
| Pre-checks | cell clear, object fixed, no human in the envelope, gateway DISARMED, stop path checked |
| Steps | 1. authorization record; 2. arm parked; 3. close/open sweep; 4. read bus; 5. fit; 6. label |
| Data format | command/travel pairs, bus timestamp, object width |
| Evaluation | slope/intercept and residual; object-specific band |
| Evidence path | `evidence/gripper_<YYYYMMDD>/` |
| Safety | **needs explicit per-session authorization**; a gripper close is motion; no automatic run |
| Limits | a fixed object does not validate a grasp in transport |
| Missing | the full physical grasp postcondition |

## D. Arm motion (full safety admission)

| Item | Detail |
|---|---|
| Goal | arrival, pick/place/insert, contact-tolerant probe |
| Equipment | full cell, admitted binding, measured workspace, stop latency, operator |
| Tools | system gateway, `measure pose-arrival`, the skill providers |
| Pre-checks | all 12 blocking measurements cleared; admitted v2 binding; authorization; cell clear; stop path |
| Steps | per `HARDWARE_VALIDATION_PROTOCOL.md` |
| Data format | run records, bus reads, frames, operator labels |
| Evaluation | postcondition-specific, independent ground truth |
| Evidence path | `evidence/hardware_<YYYYMMDD>_<skill>/` |
| Safety | **not authorized in this round**; software stop is not an e-stop |
| Limits | no e-stop, brake, encoder or self-collision model |
| Missing | admitted binding, measured workspace/stop latency, authorization |

## Operator checklist (B)

1. Read `OBSERVATION_DATASET_PROTOCOL.md` and fix the trial grid before capture.
2. Record the camera serial, calibration id, mount and lighting.
3. Capture the empty reference first; do not move the camera afterwards.
4. Label every trial independently; do not copy the detector output.
5. Hash the files and run the evaluator.
6. Keep failed/occluded trials in the record.
7. Stop if the camera moves, a frame is stale or the lighting changes.

## Evaluation commands

```bash
# offline tool
PYTHONPATH=src python3 -m jcheng_skills measure camera --input camera.json

# dataset manifest
PYTHONPATH=src python3 -m jcheng_skills measure manifest --input files.json

# tests and gate
python3 -m pytest -q
bash scripts/check_repo_gate.sh
```

## What is not ready

- No real dataset, no real session, no admitted binding.
- No camera capture in this round.
- No gripper close or arm motion in this round.
- No L5 evidence and no safety certification.

## Related

- [Observation dataset protocol](OBSERVATION_DATASET_PROTOCOL.md)
- [First physical validation](FIRST_PHYSICAL_VALIDATION.md)
- [Physical evidence plan](PHYSICAL_EVIDENCE_PLAN.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [PiPER X missing measurements](PIPER_X_MISSING_MEASUREMENTS.md)
