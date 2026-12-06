# SGC closure evidence — skills

> Status: **pass at L0/L1/L2/L4**, 2026-12-06. Offline only; no robot, camera,
> DDS or motion path. The baseline is `main` `f97f1b7` plus the SGC branch.

## Result

| Item | Value |
|---|---|
| Tests | **249 passed** |
| Gate | **pass** |
| Replay verify | 8 match / 0 regression / 0 improved / 4 incomparable / 0 integrity failure |
| Catalog export | 38 exact `(skill, version, binding)` entries |
| Producer replay | `physical: not_assessed`, canonical `record_sha256`, manifest `dataset_sha256` |
| E2E | 4/4 classification match; 4/4 consumer accepted (research PR #42) |

## Files

| File | Result |
|---|---|
| `pytest.txt` | 249 passed |
| `gate.txt` | repository gate pass |
| `replay-verify.json` | 12 records, 8/0/4, result pass |
| `failure-regression.json` | 7 failure records, 6 matched; 1 incomparable; failure codes preserved |
| `catalog-export.json` | 38 entries; SHA-256 `5a8c1625…` |

## What this supports

- The archived 0.1.0 contracts and active 0.2.0 definitions resolve exactly.
- The traditional provider reproduces the eight comparable records; the four
  non-geometry records stay incomparable, not failures.
- Seven historical failure records: six are reproducible with the same failure
  code; the one incomparable failure is `place.tray-failed`, which the
  traditional provider does not implement.
- The replay producer no longer claims a physical outcome for a replay and
  exposes both record and dataset hashes.
- The consumer candidate can resolve the export and validate a replay result
  without a hand-built catalog.

## What this does not support

- A contract acceptance; interfaces #38/#40 are still a proposal.
- A hardware result; every replay is L4 and every E2E step is historical.
- A real binding admission; the PiPER X candidate is not admitted.
- A scenario success; the E2E scenario conditions are not assessed.

## Reproduce

```bash
cd jcheng-skills
python3 -m pytest -q
bash scripts/check_repo_gate.sh
PYTHONPATH=src python3 -m jcheng_skills replay --root . verify \
  --provider traditional.geometric --json
PYTHONPATH=src python3 -m jcheng_skills export-catalog --root . \
  --output /tmp/catalog-export.json
```
