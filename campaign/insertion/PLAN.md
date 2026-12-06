# verification.verify_insertion — static side-view plan

> No arm motion. Scope: side-contour class on a static tray; not a seated
> insertion action.

## Pre-registration

| Item | Value |
|---|---|
| Sample unit | trial |
| Classes | seated, partial, rim_blocked, empty, lateral, occluded, unknown |
| Grid | 4 classes × 10 trials + 10 occlusion/lateral = 50 trials |
| Split | session-held-out |
| Ground truth | operator label on each frame |
| Metrics | per-class precision/recall, confusion matrix, unknown rate |
| Bounds | every class recall ≥ 0.8 on ≥ 10 trials; uncalibrated band = unknown |
| Exclusions | camera moved, calibration changed, contour invisible |
| Data class | static |

## Capture

1. Fix the side camera; capture the empty reference.
2. Place the tray in seated, partial, rim, empty and lateral states.
3. Add a deliberate occlusion; label it `occluded`, not `empty`.
4. Record the drop in pixels and the band calibration id.

## Evaluation

```bash
python3 scripts/side_slot_check.py --frame side.png --reference empty.png \
  --px-per-mm 2.6484 --json
PYTHONPATH=src python3 -m jcheng_skills measure seating --input seating.json
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill verification.verify_insertion --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation insertion.json --json
```

## Acceptance

Confusion matrix over at least 50 trials; seated/rim/empty recall ≥ 0.8;
unknown is a valid output, not a pass.

## Stop

Uncalibrated band, moved camera, or an occluded contour that cannot be labelled.

## Limits

Four labelled frames are not a universal band; a static tray is not an
insertion action.
