# Replay corpus expansion — audit and blockers

> Status: **attempted, no record added**, 2026-12-06. The goal was to expand
> the 12-record Generation-1 corpus from real failures, pose-arrival and
> retention observations. Six candidate sources were audited. None can become a
> hash-pinned record without inventing an outcome label or choosing between
> conflicting sources, so the corpus stays at 12. This is an Inconclusive
> expansion, not a pass.

## 1. Current coverage

| Record | Skill | Outcome | Source class |
|---|---|---|---|
| `rec.align.five-point-20261205` | `precision.align` 0.2.0 | failed (residual 5.237 mm) | offline operator labelme |
| `rec.grasp.close581-20261201` | `verify_grasp` | succeeded (58.1 mm) | hardware |
| `rec.grasp.close541-20261201` | `verify_grasp` | failed (54.1 mm) | hardware |
| `rec.grasp.close471-20261201` | `verify_grasp` | failed (47.1 mm) | hardware |
| `rec.insertion.side-seated-20261205` | `verify_insertion` | seated (68 px) | hardware side frame |
| `rec.insertion.side-rim44-20261205` | `verify_insertion` | rim (44 px) | hardware side frame |
| `rec.insertion.side-rim24-20261205` | `verify_insertion` | rim (24 px) | hardware side frame |
| `rec.insertion.side-empty-20261205` | `verify_insertion` | empty (0 px) | hardware side frame |
| `rec.pick.good-grasp-20261201` | `pick` | succeeded | hardware |
| `rec.transport.good-20261201` | `transport` | succeeded | hardware |
| `rec.place.seated-20261201` | `place` | succeeded | hardware |
| `rec.place.tray-failed-20261201` | `place` | failed (tray missed) | hardware |

The corpus already carries real failures: alignment residual, three close-travel
failures, three side-view non-seated outcomes and a tray miss. It does not carry
a real retention observation or a pose-arrival record.

## 2. Candidate sources and why each is blocked

| Candidate | Source | Why it is not a record | Owner / unblock |
|---|---|---|---|
| 57.8 mm close, tray retry 2 | `jcheng-system` `20261201_tray_retry_pick_place` (`1a960f1`) | The same session's `20261201_close_lift_gate` says retry 2 was 54.1 mm. The two evidence bundles conflict; picking one would fabricate an attempt identity. | System owner resolves which value belongs to retry 2; then add with the resolved attempt id. |
| 56.3 mm close, 2026-12-04 | `jcheng-system` CHANGELOG / ROADMAP only | Real but no evidence bundle, no repeat, no frame or bus record. A CHANGELOG line is not a replay source. | System owner publishes the session bundle. |
| 55.9 mm close, close-vs-z trial 3 | `servo_session/runs_20261205/close_vs_z.csv` | Real CSV/log, but the session gate was pinned 100–100 (not a grasp gate); the file is outside a git repository and has no operator outcome label. Mapping it to the 58.25 mm expectation would invent a failure. | Pin a local SHA-256, record the operator label and the object-specific expectation; then add. |
| 54.8 mm rejected, 55.5 mm accepted | `servo_session/runs_20261205/live2_pick*.json` | The session gates are 55.0 and 54.5 mm; the skill's expected-width semantics are object-specific. 55.5 mm accepted by the session would be `failed` under the 58.25 mm record expectation. | Define the object-specific expectation and keep the session gate in the note; then add both. |
| Pose arrival from transport_repeat10 | `jcheng-system` `20261201_transport_repeat10` (`3a23816`) | The run has a cell-to-base transform bug: every goal was displaced by ~112 mm / 21 mm. ε 0.399 mm is valid command tracking, not pose-arrival metrology; there is no independent arrival observation. | Re-run a supervised arrival with an operator measurement; do not relabel this batch. |
| Real retention sequence | perception `RETENTION_OBSERVABILITY.md` | No real labelled in-hand sequence, no ArUco tag images, no slip labels. The observer is synthetic-only. | A new supervised capture with a tagged object, top/side/wrist frames and independent held/not-held/slipped labels. |

## 3. What would expand the corpus legally

1. A resolved 57.8 vs 54.1 attempt identity.
2. An operator outcome label for the 55.9/54.8/55.5 close trials and an
   object-specific expected width.
3. A published 56.3 mm session bundle.
4. A pose-arrival run with an independent operator measurement, not bus-FK
   against the commanded goal.
5. A real retention capture with labels.

Each addition must carry `source_repo`, `source_commit` or
`local_source_sha256`, `source_path`, `recorded_at`, the dataset id and a
canonical record hash. A replay of a replay is rejected; a mock record may only
exercise the harness.

## 4. Decision

No record is added. The existing 12 remain hash-pinned and the 8 comparable
records remain the benchmark dataset. The blockers are owned and the unblock
actions are written down; the expansion is **Inconclusive**, not a success.

## Related

- [Replay provider](REPLAY_PROVIDER.md)
- [Hardware validation protocol](HARDWARE_VALIDATION_PROTOCOL.md)
- [Generation-1 audit](GENERATION_1_INDEPENDENT_AUDIT.md)
- `jcheng-benchmark` PR #15 (group-aware 3-group report)
