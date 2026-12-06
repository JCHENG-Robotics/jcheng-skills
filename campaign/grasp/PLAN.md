# verification.verify_grasp — stationary close-travel plan

> No arm motion for the first phase. The gripper close is Category C and needs
> separate authorization.

## Pre-registration

| Item | Value |
|---|---|
| Sample unit | trial |
| Grid | 5 commands × 3 objects × 2 repeats = 30 trials |
| Split | object-held-out |
| Ground truth | independent object width (caliper) + `0x2A8` travel |
| Metrics | command→mm slope/intercept, residual, band pass/fail |
| Bounds | residual ≤ 1.0 mm after fit; each object has its own band |
| Exclusions | missing feedback, command scale outside the calibrated range |
| Data class | static / C-authorized |

## Capture

1. Fix the object; cell clear; record its caliper width.
2. Arm parked; close/open sweep; read `0x2A8` and the bus timestamp.
3. Repeat each command; do not use one close as a calibration.
4. A close outside the object band is failed; missing feedback is unknown.

## Evaluation

```bash
PYTHONPATH=src python3 -m jcheng_skills measure gripper --input pairs.json
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill verification.verify_grasp --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation grasp.json --json
```

## Acceptance

The fit residual is inside the pre-registered bound and the object-specific
band separates good/bad closes; a single close is not repeatability.

## Stop

Any human in the envelope, a missing feedback, a stop latch, or an
unauthorized gripper command.

## Limits

A stationary close does not validate a grasp in transport or retention.
