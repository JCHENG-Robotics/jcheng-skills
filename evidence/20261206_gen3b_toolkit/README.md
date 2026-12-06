# Generation-3B measurement toolkit audit

> Status: **toolkit verified** at L0/L1, 2026-12-06. Ten tools were run through
> the CLI with explicit JSON payloads. No device, camera, DDS or network path
> was used.

## Result

| Tool | Audit payload | Report |
|---|---|---|
| `tcp` | flange (0,0,0) → tip (0,−0.007,0.150), jaw axis +y | `measured`, distance 0.15016 m |
| `camera` | 0.42 px reprojection, 0.55 mm plane, 15 samples | `pass` |
| `cell` | known +10/+20 mm translation, 4 points | `pass`, translation (10,20), rms 0 |
| `workspace` | 5 points, x/y/z bounds | `measured` |
| `gripper` | 3 command/travel pairs, 1000 mm/command | fit slope 1000, intercept 25, residual 0 |
| `stop-latency` | 6 samples 12–44 ms | count 6, p95 44 |
| `pose-arrival` | ±3.13 rad wrap, 1 mm offset | `pass` |
| `seating` | 68 px drop, seated ≥54, empty ≤15 | `seated` |
| `retention` | 2 labelled frames with hashes/timestamps | `valid`, 2 unique |
| `manifest` | two evidence files | two SHA-256 entries |

Raw report statuses are in `audit.txt`; the commands are in the README below.

## Defects found and fixed

| # | Defect | Impact | Fix | Regression |
|---|---|---|---|---|
| 1 | `camera_check` accepted negative RMS | A negative residual could pass a bound | reject negative RMS | audit test |
| 2 | `cell_frame_check` accepted duplicate/collinear points | A degenerate fit could report a plausible transform | reject duplicate and collinear correspondences | audit test |
| 3 | `pose_arrival` compared angles without wrapping | ±π-equivalent angles looked like a large error | wrap each delta to [−π, π] | wrap test |
| 4 | `seating_check` accepted `seated_min <= empty_max` | Overlapping bands made the class ambiguous | reject the band order | audit test |
| 5 | `stop_latency` accepted negative samples | A clock error could pass as latency | reject negative samples | audit test |
| 6 | `retention_dataset` did not require a frame timestamp | A frame without time could enter the dataset | require `source_stamp` | audit test |

No stable behavior was refactored; only the six defects changed.

## What the tools do not do

- `cell_frame_check` is a 2-D fit; it is not a 3-D hand-eye solve.
- `pose_arrival` uses roll/pitch/yaw differences, not a quaternion geodesic.
- `retention_dataset` validates the manifest, not the images; it does not
  re-run the observer.
- `camera_check` checks a supplied report; it does not acquire images.
- `evidence_manifest` hashes files; it does not sign or upload them.
- No tool opens a camera, serial port, CAN bus, DDS domain or network path.

## Reproduce

```bash
cd jcheng-skills
python3 -m pytest -q tests/test_measurement.py
PYTHONPATH=src python3 -m jcheng_skills measure camera --input camera.json
```

## Evidence

- `pytest.txt` — 266 passed (repository suite).
- `gate.txt` — repository gate OK.
- `audit.txt` — ten-tool status summary.
