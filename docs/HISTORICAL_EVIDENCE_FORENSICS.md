# Historical evidence forensics

> Status: **offline forensic record**, 2026-12-06. No source file was edited,
> no favourable value was selected, and no missing evidence was reconstructed.
> Classifications: Confirmed, Contradictory, Missing, Incomparable, Invalid.

## 1. Close-travel conflict — 57.8 mm vs 54.1 mm

**Classification: Contradictory.** Two system evidence files describe a
"tray retry 2" close differently. Neither was chosen.

| Item | Source A | Source B |
|---|---|---|
| File | `jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/README.md` | `jcheng-system/deploy/piper-cell/evidence/20261201_close_lift_gate/README.md` |
| Commit / date | `1a960f1`, 2026-12-01 11:08:25 UTC | `7422968`, 2026-12-01 12:28:48 UTC |
| SHA-256 | `c70ea714acd59afa422c10fc8112d140fe54a605b4411769ce1cbd76ccff7608` | `c62824ef0b3e7d1b1c13b8f4d9ed1f744f6d3333f5f00c5f3b5d04ed84bdd52b` |
| Close travel | **57.8 mm** (gap ~84.8 mm) | **54.1 mm** (gap ~80.4 mm, lip/rim) |
| Lift | `COMPLETED` | `UNKNOWN`, deviation 21.88°, arm sagged |
| Attempt narrative | attempt 1 = 47.1; retry 1 = 58.1; retry 2 = 57.8 | attempt 1 = 47.1; "retry 2" = 54.1 |
| Object | 128 x 86 x 17 mm tray | same tray |
| Device | Orin, follower `can_follower1`, gateway 8768 | same |
| Calibration | cell `cell_piper_x_20261130`, contract 0.5.0 | same |

The files are 80 minutes apart. A plausible reading is that "retry 2" means
different attempts (the tray-retry record has three closes; the gate record
lists two), but the logs do not contain an attempt id that proves it. A second
reading is a transcription error in one file. Both are hypotheses.

**Disposition:** the replay corpus keeps 47.1/54.1/58.1 and does **not** add
57.8. A new record requires one reconciled attempt identity (timestamp, target,
close, lift, operator label) signed by the system owner.

## 2. 56.3 mm close — missing evidence bundle

**Classification: Missing.**

| Item | Value |
|---|---|
| Claim | 2026-12-04 supervised session: recover 8 s, close **56.3 mm** (gate 56.0–59.5), lift `COMPLETED` |
| Sources | `jcheng-system/CHANGELOG.md:36`, `README.md:73/413`, `ROADMAP.md:37/93`, `ACCEPTANCE.md:104/478` |
| Commit / date | `c35fc1f`, 2026-12-05 16:51:17 UTC |
| SHA-256 (ACCEPTANCE.md) | `c97fb0fb70190986b689f35e6803c5f69a4268106a825959e4a5d5d326a1cd4b` |
| Evidence bundle | **none**; `ACCEPTANCE.md` itself says "no evidence bundle or repeat" |
| Command/observation | only the summary line; no raw bus read, frame, or attempt log |

**Disposition:** not a replay record, not L5 repeatability. Keep as a
documented single-session observation with no bundle.

## 3. Failure regression — 6/7 matched

**Classification: Confirmed (expected incomparability).**

`replay verify --provider traditional.geometric` on the 12-record manifest:

| Set | Count | Result |
|---|---|---|
| Failure records | 7 | 6 matched with the same failure code |
| Success records | 5 | 2 matched |
| Incomparable | 4 | `pick`, `transport`, `place.seated`, `place.tray-failed` |
| Integrity failures | 0 | — |

The seventh failure is `place.tray-failed`; the traditional provider does not
implement `manipulation.place`, so it is **Incomparable**, not a classifier
miss. The six matched failures preserve their failure codes
(`alignment_residual_exceeded`, `grasp_not_verified`, `insertion_not_verified`,
`insertion_slot_empty`). This is not a 6/7 accuracy claim; the denominator is
the comparable failure set, 6/6.

## 4. Four incomparable replay records

**Classification: Incomparable.**

| Record | Skill | Why incomparable |
|---|---|---|
| `rec.pick.good-grasp-20261201` | `manipulation.pick` | Traditional provider has no pick handler; the physical grasp is operator/retention evidence |
| `rec.transport.good-20261201` | `manipulation.transport` | No transport handler; retention is not observed |
| `rec.place.seated-20261201` | `manipulation.place` | No place handler; seating is open-loop |
| `rec.place.tray-failed-20261201` | `manipulation.place` | Same; a real failure that must stay failed |

These are not failures of the replay harness. They are records outside the
traditional provider's implemented skill set. The replay report keeps them
visible and does not count them in the match denominator.

## 5. Depth and calibration conflicts

**Classification: Contradictory / Invalid (specific models).**

| Claim | Source | SHA-256 / commit | Status |
|---|---|---|---|
| `depth_scale = 0.8446` is a unit correction | `jcheng-perception/evidence/depth_scale_20261205/README.md` | `b074a3fa…`, `3b7f321` | **Contradictory**: table stays flat at zero, but object sizes are 12–16% short; the constant scale is not the cause; `0.8446` stays as a shim, not a calibration |
| A constant +27 mm top-camera x bias | `jcheng-perception/evidence/calibration_20261204_working_plane/README.md` | `a89ea20e…`, `14a8dac` | **Invalid**: withdrawn 2026-12-05; the x error changes sign across the plane |
| 1.14 mm x per mm plane height | `jcheng-perception/evidence/calibration_20261204_multipoint/README.md` | `a5088e68…`, `269f802` | **Confirmed as a working-range ambiguity**, not a correction; each shape must be projected at its own height |
| Slot x error +7.7 / −11.4 mm | same multipoint record | `a5088e68…` | **Contradictory** with a constant-bias model; the sign change is why the bias was withdrawn |

Consequence: the system must not adopt a constant working-plane bias, and the
depth channel is not a length reference. A dedicated large-target depth
metrology session is still required.

## 6. Command completed but physical task failed

**Classification: Confirmed.**

| Item | Value |
|---|---|
| Case | 2026-12-01 tray retry: hover/pre-insert/seat/open/retreat all `COMPLETED`; operator confirms the tray did not seat |
| Record | `rec.place.tray-failed-20261201` (canonical hash in the skills manifest) |
| Source | tray-retry README (`1a960f1`, SHA `c70ea714…`) |
| 2026-12-04 soft-seat | `COMPLETED` but the tray missed the slot by 10 cm+; contact retreat never exercised |
| Lesson | gateway `COMPLETED` is execution, not a physical postcondition; the place skill stays `failed` |

This is the anchor case for the C-05/H-10 work: a result must separate
execution, physical outcome and claim scope. The replay of this record must
remain `failed`; the E2E checks exactly that.

## 7. What remains unresolvable without new work

| Item | Classification | Owner / action |
|---|---|---|
| 57.8 vs 54.1 | Contradictory | system owner reconciles the attempt log |
| 56.3 mm bundle | Missing | system owner publishes the session bundle |
| Depth scale vs object shortfall | Contradictory | perception large-target depth session |
| Working-plane constant bias | Invalid | do not adopt; per-shape projection |
| Real retention labels | Missing | perception + operator capture |
| Contact-tolerant insert physical evidence | Missing | supervised run after admission |

## Related

- [Generation-1 audit](GENERATION_1_INDEPENDENT_AUDIT.md)
- [Replay corpus expansion](REPLAY_CORPUS_EXPANSION.md)
- [Physical evidence plan](PHYSICAL_EVIDENCE_PLAN.md)
- [PiPER X missing measurements](PIPER_X_MISSING_MEASUREMENTS.md)
- [SGC findings register](SGC_FINDINGS_REGISTER.md)
