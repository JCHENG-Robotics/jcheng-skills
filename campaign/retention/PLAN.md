# verification.verify_retention — static/hand/fixture observer plan

> No arm motion. Scope: the observer state on static, hand-held and
> fixture-held objects; **not** robot-held retention.

## Pre-registration

| Item | Value |
|---|---|
| Sample unit | trial |
| States | HELD, NOT_HELD, SLIPPING, OCCLUDED, UNKNOWN, INVALID |
| Grid | 2 sessions × 2 shapes × 4 phases = 16 trials, 3 views |
| Split | session-held-out |
| Ground truth | independent operator label per phase/transition |
| Metrics | per-state precision/recall, transition latency, invalid rate |
| Bounds | macro recall ≥ 0.8 over ≥ 16 trials; occlusion is not absence |
| Exclusions | stale frame, moved camera, missing timestamp |
| Data class | static/hand/fixture (separate labels) |

## Capture

1. Tag the object; fix top/side/wrist cameras.
2. Capture held, slip, occluded and release phases for at least 10 s each.
3. Label each phase and transition independently; record `capture_kind`.
4. Hash every frame and validate the manifest.

## Evaluation

```bash
python3 scripts/inhand_retention.py --frames frames/ --tag-id 7 --json
PYTHONPATH=src python3 -m jcheng_skills measure retention --input manifest.json
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill verification.verify_retention --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation retention.json --json
```

## Acceptance

Per-state precision/recall with the trial-level label; a single miss is not a
drop; occlusion is `unknown`, not `NOT_HELD`.

## Stop

Invalid frame, moved camera, missing timestamp, or a label disagreement that
cannot be resolved.

## Limits

Hand-held or fixture-held observation is not robot-held retention; the observer
is synthetic-only today.
