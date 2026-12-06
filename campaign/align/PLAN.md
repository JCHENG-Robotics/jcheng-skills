# precision.align — static observation plan

> No arm motion. Scope: the five-point planar fit and operator labelling, not
> automatic detection.

## Pre-registration

| Item | Value |
|---|---|
| Sample unit | trial |
| Grid | 2 sessions × 5 positions × 3 yaw × 2 lighting = 60 trials (minimum 15) |
| Split | session-held-out; no frame-level split |
| Ground truth | operator caliper/touch on the 5 points, repeated 5× per session |
| Metrics | residual max/rms (mm), yaw error (deg), per-point residual |
| Bounds | residual max ≤ 2.0 mm, yaw ≤ 0.57° (pre-register; change = new version) |
| Exclusions | camera moved, calibration changed, missing point, full occlusion |
| Data class | static |

## Capture

1. Fix the top camera; record serial and calibration id.
2. Capture the empty reference; do not move the camera.
3. For each trial, capture 5 frames and label the 5 points independently.
4. Record the operator truth for each point; do not copy the detector.
5. Hash frames and write `trials.jsonl`/`labels.jsonl`.

## Evaluation

```bash
PYTHONPATH=src python3 -m jcheng_skills measure manifest --input files.json
python3 scripts/five_point_align.py --tray-seed ... --slot-seed ... --json
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill precision.align --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation align.json --json
```

## Acceptance

- residual max and yaw inside the pre-registered bounds for every accepted trial;
- the detector error is reported separately, not used as truth;
- a missed bound stays failed; an occluded/missing point is rejected, not zero.

## Stop

Camera moved, calibration changed, lighting changed mid-session, or a point
cannot be labelled.

## Limits

A static tray validates the fit, not a moving robot or a real grasp.
