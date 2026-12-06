# SGC multi-version and convergence evidence — 2026-12-06

> **Status: pass at L0/L1/L2/L4.** Offline only; no robot, camera, DDS or
> motion path. The baseline is merged `main` `f97f1b7` (skills #2/#3/#4).

## Result

| Item | Value |
|---|---|
| Active skills | 10 |
| Loaded versions | 15 (10 active + 5 archived 0.1.0) |
| Bindings | 3 (full profiles 15 pairs each, arm-only 8) |
| Tests | **234 passed** |
| Gate | **pass** |
| Five-point conformance | 3 reference vectors, `1e-12` |
| Archived contracts | align, insert, verify_insertion, transport (pick/retreat via active 0.1.0) |

## Files

| File | Result |
|---|---|
| `pytest.txt` | 234 passed |
| `catalog.txt` | validate 10 active/15 versions; list; 10 multi-version + 3 conformance tests |
| `gate.txt` | repository gate pass |

## What this supports

- `(skill_id, version)` exact resolution; `Catalog.skill(id)` returns the
  highest version and never silently falls back.
- The archived 0.1.0 definitions run their own historical contracts (pose-pair
  align, caller-supplied insert clearance, depth-only verify_insertion,
  transport without retention_source).
- A 0.2.0 invocation cannot consume the 0.1.0 inputs.
- The skills rigid fit reproduces the perception reference vectors.
- An uncalibrated side-contour middle band returns `unknown`, not `rim_blocked`.

## What this does not support

- A certification of the archived 0.1.0 definitions; they are preserved for
  resolution and replay.
- A hardware or real observation.
- An accepted cross-repository consumer contract; interfaces #38 is still a
  proposal.

## Reproduce

```bash
cd jcheng-skills
python3 -m pytest -q
PYTHONPATH=src python3 -m jcheng_skills validate --root .
PYTHONPATH=src python3 -m jcheng_skills list --root .
python3 -m pytest -q tests/test_multiversion.py tests/test_algorithm_conformance.py
bash scripts/check_repo_gate.sh
```
