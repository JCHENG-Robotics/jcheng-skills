# Generation-1 independent audit evidence — 2026-12-06

> **Status: pass at L0/L1/L2/L4.** No robot was started, no device was opened
> and no motion command was sent. The audit is of the Generation-1 branch
> `b75ef8c`, not of merged `main`.

## Baseline

| Field | Value |
|---|---|
| Skills PR audited | #2, head `b75ef8c`, base `adcf70d` |
| Audit branch | `feat/gen2-audit-physical-grounding-20261206` (based on `b75ef8c`) |
| Benchmark PR | #13, converged from `de24709`/`a3a1631`; 75 tests after the OCU merge |
| Research PR | #40, head `57cb423` (includes a merge of `main`) |
| Python | 3.12; PyYAML 6.0.2, jsonschema 4.26.0, pytest 7.4.4 (host) |

## Files

| File | Result |
|---|---|
| `pytest.txt` | **215 passed** (207 Generation-1 + 8 audit/fix tests) |
| `replay.txt` | manifest current (12 records); **8 match / 0 regression / 4 incomparable** |
| `gate.txt` | repository gate **pass** |

## Fixes covered by this evidence

- `precision.align` rejects degenerate and tilted shapes (`degenerate_point_set`,
  `point_plane_mismatch`).
- `precision.insert` checks per-axis clearance and the yaw corner sweep.
- `manipulation.pick` separates close travel from physical retention;
  `manipulation.transport` no longer lets the provider policy bypass retention.
- A replay whose origin is a replay is rejected.
- The arm-only binding evidence path and the side-threshold provenance are
  corrected.
- NaN/Inf scalar and pose-list inputs are rejected by tests.

## Not covered

- The contract-level findings C-03/C-04/C-05, H-04/H-06/H-08/H-10 remain open
  for the interfaces consumer contract.
- The retention observer, executable benchmark, applications adapter, real
  embodiment binding and hardware validation are later Generation-2 PRs.
- A physical skill execution remains unverified.

## Reproduce

```bash
cd jcheng-skills
python3 -m pytest -q
python3 scripts/build_replay_manifest.py --check
PYTHONPATH=src python3 -m jcheng_skills replay --root . verify --provider traditional.geometric
bash scripts/check_repo_gate.sh
```
