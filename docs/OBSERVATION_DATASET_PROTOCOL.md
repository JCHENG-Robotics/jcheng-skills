# Observation dataset protocol

> Status: **protocol only**, 2026-12-06. No dataset is committed and no real
> sample exists. Synthetic, fixture and real observations are separate classes
> and are never merged. Every capture is pre-registered before the first frame.

## 1. Units

| Unit | Meaning | Independence |
|---|---|---|
| session | one operator, one camera setup, one calibration set | one session is one context |
| trial | one object/pose/lighting condition within a session | the independent unit for accuracy |
| episode | one continuous capture inside a trial | not independent of the trial |
| frame | one image or sample | never an independent trial |

Continuous frames are correlated by construction. A dataset must report
`trials`, not frame count, as its sample size; a frame-level mean must not be
reported as a trial-level result.

## 2. Common record

Every session has a manifest:

```json
{
  "session_id": "align-20261207-a",
  "date": "2026-12-07",
  "operator": "name",
  "device": "JCR-ARM-002",
  "cell_calibration": "cell_piper_x_20261130",
  "camera": {"model": "Gemini 335L", "serial": "…", "calibration_id": "…"},
  "motion": "none",
  "lighting": "lab ceiling + window shade",
  "notes": "static object; no arm motion"
}
```

Every frame records `path`, `sha256`, `camera`, `source_stamp`,
`received_stamp`, `generation`, `valid` and its label. A frame without a hash
or a timestamp is invalid. The evidence manifest generator
(`jcheng_skills measure manifest`) hashes the files.

## 3. A — Alignment dataset

| Field | Requirement |
|---|---|
| Object | Tray/frame with a known 128 x 86 mm footprint, or a larger printed board |
| Poses | At least 5 positions and 3 yaw angles per position |
| Lighting | At least 2 lighting conditions; no direct glare on the printed edge |
| Occlusion | One deliberate partial occlusion and one full occlusion per session |
| Ground truth | Operator caliper/touch measurement, independent of the detector |
| Detector | Record the automatic detection as a separate observation, never as truth |
| Outputs | dx, dy, yaw, per-point residual, residual max/rms, point source |
| Exclusion | A frame with a moved camera or a changed calibration is excluded and recorded |
| Sample size | Trials, not frames; 15 trials minimum for a first descriptive result |

Success/failure is pre-registered per trial: a trial passes only if the
independent residual and yaw are inside the declared tolerance. A detector
error is reported separately and does not change the truth.

## 4. B — Insertion verification dataset

| Class | Definition |
|---|---|
| `seated` | The object is inside the slot with the side-contour drop in the seated band |
| `partial` | Partially inserted; the drop is between the seated and rim bands |
| `rim_blocked` | The object rests on the rim; the drop is in the rim band |
| `empty` | No object in the slot; the drop is at the empty baseline |
| `lateral` | A known lateral offset that prevents entry |
| `occluded` | The contour is not visible; the verdict must be `unknown` |
| `unknown` | The frame is valid but the class cannot be assigned |

Each trial records the slot geometry, the object size, the lateral/yaw offset,
the side-camera pose, the drop in pixels, the band calibration id and the
operator label. A band that is not calibrated returns `unknown`.

## 5. C — Retention dataset

| State | Meaning |
|---|---|
| `HELD` | The object is held; the tag/contour is visible and stable |
| `NOT_HELD` | The object is absent from the gripper |
| `SLIPPING` | The object moved relative to the gripper between frames |
| `OCCLUDED` | The object is hidden by the hand/tool; not absence |
| `UNKNOWN` | The observation is valid but the state cannot be assigned |
| `INVALID` | The frame is stale, corrupt or lacks a timestamp/hash |

Capture three views (top, side, wrist) where possible. Labels are independent
operator labels with timestamps, not the observer output. The dataset must
include deliberate occlusion, a single dropped frame, a static hold and a
deliberate slip. A single miss is not a drop.

Static object, hand-held and fixture-held captures are **not** robot-held
captures. They are useful for the observer's syntax and failure modes only;
they must be labelled `capture_kind: static|hand|fixture|robot` and never
reported as robot retention.

## 6. Pre-registration

Before capture, fix:

1. hypothesis and the metric;
2. trial count and inclusion/exclusion rules;
3. lighting/pose/occlusion grid;
4. ground-truth method and its uncertainty;
5. the success/failure/unknown thresholds;
6. the data split (session-held-out, not frame-held-out);
7. the evidence paths and the operator authorization.

Changing a threshold after seeing the data creates a new protocol version; the
old result stays in the record.

## 7. Evaluation

- Alignment: per-trial residuals and yaw; report max/rms and the ground-truth
  uncertainty; a detector error is a separate column.
- Insertion: confusion matrix over seated/partial/rim/empty/lateral/occluded/
  unknown; report per-class counts, not only accuracy.
- Retention: per-state precision/recall, transition latency, and the count of
  `INVALID`/`OCCLUDED` frames; report the trial-level state, not frame accuracy.
- Every report states the data class (`synthetic`, `static`, `fixture`,
  `hand`, `robot`) and the sample unit.

## 8. Minimum first dataset

| Dataset | Minimum |
|---|---|
| Alignment | 2 sessions × 5 positions × 3 yaw × 2 lighting = 60 trials, 1 operator truth per trial |
| Insertion | 4 classes × 10 trials + occlusion/lateral = at least 50 trials |
| Retention | 2 sessions × 2 object shapes × 4 phases (held, slip, occluded, release) = at least 16 trials with 3 views |

These are design targets, not collected data.

## Related

- [Physical evidence plan](PHYSICAL_EVIDENCE_PLAN.md)
- [First physical validation](FIRST_PHYSICAL_VALIDATION.md)
- [Experiment readiness](EXPERIMENT_READINESS.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [PiPER X missing measurements](PIPER_X_MISSING_MEASUREMENTS.md)
