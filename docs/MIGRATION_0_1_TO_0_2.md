# Migration — skill contract 0.1.0 → 0.2.0

> Status: **migration record**, 2026-12-06. The 0.1.0 definitions are archived
> under `skills/archive/0.1.0/` and resolved by exact version. The 0.2.0
> definitions are the active versions. There is no silent fallback between
> them.

## 1. What changed

| Skill | 0.1.0 | 0.2.0 | Consumer action |
|---|---|---|---|
| `precision.align` | `current`/`target` pose pair; outputs `residual_m`, `yaw_error_rad`, `aligned` | `tray_points[5]`/`slot_points[5]`, `point_source`, optional `plane_tolerance_m`/`correspondence`; outputs `dx_m`, `dy_m`, `yaw_error_rad`, residual max/rms/list, `aligned` | Select 0.2.0 and build the five-point shapes; do not map `residual_m` to `residual_max_m` |
| `precision.insert` | caller-supplied `clearance_m`/`residual_m`; outputs margin/depth/contact | slot/object sizes; per-axis clearance/residual, yaw, corner sweep; admitted/unknown | Recompute clearance from the declared geometry; an admitted plan is still `unknown`, not a seat |
| `verification.verify_insertion` | depth-only; `measurement_source` `side_view`/`probe`/`operator`; verdict `seated`/`not_seated` | `verification_mode` depth/side; six-value verdict; `band_calibration`; depth/probe source names | Add the mode; map `not_seated` to a specific verdict |
| `manipulation.pick` | one physical postcondition verified by the provider | `grasp_closed` (verify_grasp) + `grasp_established` (operator); policy operator | Do not treat close travel as a retained grasp |
| `manipulation.transport` | provider policy; no retention source | operator policy; `retention_source`; retention postcondition | Supply the retention source and the operator evidence |
| `verification.verify_retention` | `object_present_after_lift`, `slip_detected` | `retention_state` (observer), `slip_assessed`; traditional provider | Consume the perception observer state; do not infer absence from a single miss |
| Result | one `physical` field | unchanged v1 plus replay block (the proposed consumer contract adds `claim_scope`/`postcondition_results` in PR #38) | A v1-only validator must accept `replayed` before consuming a replay |

## 2. Resolution

The registry holds:

- the active definition at `skills/<category>/<name>.yaml` (0.2.0 where it
  changed, 0.1.0 for `move_to_pose`, `place`, `verify_grasp`, `retreat`);
- archived definitions at `skills/archive/0.1.0/<category>/<name>.yaml` for
  `pick`, `transport`, `align`, `insert`, `verify_insertion`.

`Catalog.skill(skill_id, version)` resolves exactly; `Catalog.skill(skill_id)`
returns the highest version. The bindings declare both versions for these five
skills, so an old invocation can still be replayed and compared.

## 3. Compatibility tests

- `tests/test_multiversion.py`: exact resolution, archived align/insert/
  verify_insertion/transport contracts, the 0.2.0 contract rejecting 0.1.0
  inputs.
- `tests/test_algorithm_conformance.py`: the five-point reference vectors.
- `tests/test_replay.py`: the 0.2.0 replay corpus and the manifest.

## 4. What is not covered

- The 0.1.0 definitions are not re-certified; they are preserved for
  historical resolution and replay.
- The result schema is still v1 with an added replay status; the proposed
  consumer contract (PR #38) carries the per-postcondition and claim-scope
  fields and is not yet accepted.
- A 0.1.0 replay record does not exist; the archive is tested with direct mock
  invocations.

## Related

- [Generation-1 independent audit](GENERATION_1_INDEPENDENT_AUDIT.md)
- [Algorithm ownership](ALGORITHM_OWNERSHIP.md)
- [Skill model](SKILL_MODEL.md)
- [Replay provider](REPLAY_PROVIDER.md)
