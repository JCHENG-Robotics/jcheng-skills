# Evidence review cards

> Status: **review cards**, 2026-12-06. Each card states what is known, what is
> contradictory or missing, and what new physical data would resolve it. No
> card is resolved by inference alone.

## Card 1 — 57.8 mm vs 54.1 mm close travel

| Field | Value |
|---|---|
| Question | Which close belongs to "tray retry 2" on 2026-12-01? |
| Current evidence | Source A (`1a960f1`, SHA `c70ea714…`): attempt 1 = 47.1, retry 1 = 58.1, retry 2 = **57.8**, lift COMPLETED, place 2 not seated. Source B (`7422968`, SHA `c62824ef…`): attempt 1 = 47.1, retry 2 = **54.1**, lift UNKNOWN, sag 21.88° |
| Classification | **Contradictory** |
| What would resolve it from history | Gateway/MVE logs with command timestamps and attempt ids; the `0x2A8` raw frames; the bus read after lift; the operator notebook |
| If history is insufficient | One new supervised close/lift at the same target with the gate band and the attempt id recorded; not a repeat of the whole place |
| Data to collect | timestamp, target, close mm, lift outcome, bus read, frame, operator label |
| Owner | system owner (history) + operator (new run) |
| Acceptance | one attempt identity links target, close, lift and frame |
| Stop | any ambiguity remains → keep Contradictory; do not add a replay record |

## Card 2 — 56.3 mm missing bundle

| Field | Value |
|---|---|
| Question | Can the 2026-12-04 56.3 mm close/lift be evidenced? |
| Current evidence | CHANGELOG/README/ROADMAP/ACCEPTANCE; ACCEPTANCE says "no evidence bundle or repeat" |
| Classification | **Missing** |
| What would resolve it from history | A session directory, gateway log, bus capture or image from 2026-12-04 |
| If history is insufficient | One new supervised close/lift with a complete bundle at the declared gate |
| Data to collect | session manifest, authorization, command, `0x2A8`, bus read, frame, operator note |
| Owner | system owner |
| Acceptance | a hash-pinned bundle with the close and lift; a single trial is not repeatability |
| Stop | no bundle → keep Missing; no replay record |

## Card 3 — Failure regression 6/7

| Field | Value |
|---|---|
| Question | Is 6/7 a classifier miss? |
| Current evidence | 7 failure records; 6 matched with the same failure code; `place.tray-failed` is incomparable because the traditional provider has no place handler |
| Classification | **Confirmed / Incomparable** |
| What would resolve it from history | Nothing; the denominator is the comparable failure set, which is 6/6 |
| New data | none for this card; a place-capable provider would change comparability, not the historical record |
| Owner | benchmark owner |
| Acceptance | report 6/6 comparable, 1 incomparable, no accuracy claim over 7 |
| Stop | do not report 6/7 as accuracy |

## Card 4 — Depth scale and working-plane calibration

| Field | Value |
|---|---|
| Question | Is `depth_scale=0.8446` a unit correction, and is a constant plane bias valid? |
| Current evidence | Table stays flat at zero with 0.8446 but object sizes are 12–16% short; the +27 mm bias was withdrawn; the x error changes sign across the plane; 1.14 mm x per mm height |
| Classification | **Contradictory** (scale) / **Invalid** (constant bias) |
| What would resolve it from history | Raw depth frames and the original calibration at two distances |
| If history is insufficient | A static camera session with a large opaque matte target (A3 board, printed 200 mm square) at two distances, plus plane fits and object-size checks |
| Data to collect | depth frames, colour frames, distance, plane fit, known size, temperature/lighting |
| Owner | perception |
| Acceptance | a scale/convention model that predicts the table and the known size at both distances |
| Stop | no large target or no second distance → keep `0.8446` as a shim, not a calibration |

## Card 5 — Side-view insertion band

| Field | Value |
|---|---|
| Question | Are 68/44/24/0 px a universal seating band? |
| Current evidence | Four labelled frames, one camera pose, `px_per_mm=2.6484`; the middle band is uncalibrated |
| Classification | **Incomparable / Missing** for a universal band |
| What would resolve it from history | More labelled frames from the same session; none exist |
| If history is insufficient | Static side-view capture: seated, partial, rim, empty, lateral, occluded × ≥10 trials, fixed camera, independent labels |
| Data to collect | frame, drop px, label, camera pose, band id, tray/object geometry |
| Owner | perception + operator |
| Acceptance | per-class recall ≥ 0.8 over ≥ 50 trials; the middle band is calibrated or returns `unknown` |
| Stop | camera moved or band not calibrated → no verdict |

## Related

- [Historical evidence forensics](HISTORICAL_EVIDENCE_FORENSICS.md)
- [Observation dataset protocol](OBSERVATION_DATASET_PROTOCOL.md)
- [First physical validation](FIRST_PHYSICAL_VALIDATION.md)
- [Experiment readiness](EXPERIMENT_READINESS.md)
