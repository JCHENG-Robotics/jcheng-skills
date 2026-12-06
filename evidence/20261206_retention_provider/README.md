# Retention provider evidence — 2026-12-06

> **Delivery note:** stacked on PR #3 (audit) and PR #2 (Generation-1) and
> retargeted to `main` so the repository gate runs. Merge order is #2 → #3 → #4.

> **Status: offline, feature-level.** `verification.verify_retention` 0.2.0
> consumes the `jcheng-perception` retention-observer state. There is no real
> in-hand sequence and no real slip accuracy; no robot or camera was used.

## Baseline

| Field | Value |
|---|---|
| Skills branch | `feat/gen2-retention-provider-20261206` (stacked on PR #3) |
| Base | Gen-2 audit branch `46c97ca` (based on Gen-1 `b75ef8c`) |
| Perception dependency | PR #87 `feat/retention-observer-20261206` (observer states) |
| Skill | `verification.verify_retention` 0.2.0 |

## Files

| File | Result |
|---|---|
| `pytest.txt` | **219 passed** (207 Gen-1 + 8 audit/fixes + 6 retention mapping tests, plus earlier additions) |
| `retention.txt` | traditional `HELD` fixture → `succeeded`; replay regression 8/0/4 unchanged |
| `gate.txt` | `bash scripts/check_repo_gate.sh` **pass** |

## Mapping

| Observer state | Skill result | Failure |
|---|---|---|
| `HELD` | `succeeded`, `retention: retained` | — |
| `SLIPPING` | `failed`, `retention: not_retained` | `slip_detected` |
| `NOT_HELD` | `failed`, `retention: not_retained` | `retention_not_verified` |
| `OCCLUDED` / `UNKNOWN` | `unknown`, `retention: unknown` | `measurement_missing` |
| `INVALID` | `rejected` | `measurement_untrusted` |
| source `unknown` | `rejected` | `provenance_unknown` |

A `HELD` result with `slip_assessed: false` is retained but not slip-assessed;
the output and the reason state that explicitly. A gripper close command is
never a `HELD` positive. Occlusion is not absence.

## What this supports

- The skill consumes a real observer contract (feature-level) instead of a
  mock-only definition.
- The retention state vocabulary is mapped fail-closed.
- The registry/bindings and the traditional provider support the 0.2.0 skill.

## What it does not support

- A real in-hand observation, a slip detection rate or a hardware run.
- A claim that the feature observer works during transport.
- A claim that `HELD` is retention under force; it is a presence/stability
  observation.

## Reproduce

```bash
cd jcheng-skills
python3 -m pytest -q
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill verification.verify_retention --binding binding.mock.piper6 \
  --provider traditional.geometric \
  --invocation tests/fixtures/invocations/verify_retention_piper6_retained.yaml
bash scripts/check_repo_gate.sh
```
