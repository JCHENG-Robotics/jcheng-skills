# Generation-1 offline evidence — 2026-12-06

> **Status: pass at L0/L1/L2/L4.** No robot was started, no device was opened
> and no motion command was sent. The software stop is not an e-stop; this
> evidence does not authorize a hardware session.

## Environment

| Field | Value |
|---|---|
| Host | operator workstation, Linux |
| Python | 3.12 |
| Dependencies | PyYAML 6.0.2, jsonschema 4.26.0, pytest 7.4.4 (host) |
| Repository | `jcheng-skills`, branch `feat/gen1-offline-skill-library-20261206` |
| Catalog | 10 skills, 3 providers, 3 bindings |
| Replay | 12 records, dataset `gen1.replay.20261206` |

## Files

| File | Command | Result |
|---|---|---|
| `validate.txt` | `jcheng-skills validate --root .` and `list` | pass — 10 skills, 3 providers, 3 bindings, 0 errors |
| `compatibility.txt` | `jcheng-skills compatibility --root .` | pass — 26 declared pairs |
| `test-mock.txt` | `jcheng-skills test-mock` for all 11 fixtures | pass — 11 simulated successes, 0 hardware |
| `traditional.txt` | `jcheng-skills test-provider --provider traditional.geometric` | pass — 3 verdicts; `precision.insert` is `unknown` by design (exit 1) |
| `replay.txt` | `build_replay_manifest.py --check` and `replay verify` | pass — 12 records current; 8 match, 0 regression, 4 incomparable |
| `pytest.txt` | `python3 -m pytest -q` | pass — full suite |
| `gate.txt` | `bash scripts/check_repo_gate.sh` | pass |

## What this evidence supports

- The catalog, schemas, registries, capability matcher and CLI are valid.
- The mock provider runs every reference skill as a simulated outcome.
- The traditional provider reproduces the historical five-point, side-contour
  and close-travel classifications.
- The replay manifest is current; a tampered record is rejected.
- The consumer and the reference flow fail closed on unknown, timeout,
  cancellation and stale observation.
- The repository has no hardware, DDS, device, network or execution path.

## What it does not support

- Any physical skill execution.
- Retention, contact insertion, lateral alignment or arrival accuracy.
- Cross-robot transfer or a learned provider.
- A production applications adapter or a scenario run.

## Reproduce

```bash
cd jcheng-skills
PYTHONPATH=src python3 -m jcheng_skills validate --root .
PYTHONPATH=src python3 -m jcheng_skills compatibility --root .
python3 -m pytest -q
python3 scripts/build_replay_manifest.py --check
PYTHONPATH=src python3 -m jcheng_skills replay --root . verify --provider traditional.geometric
bash scripts/check_repo_gate.sh
```
