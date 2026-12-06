# Skill validation protocol — Generation-1

> Status: **active** as of 2026-12-06. This protocol is fixed before the
> results are read. Changing a threshold after seeing a result is not allowed;
> a new protocol version is required.

## 1. Evidence levels

| Level | What it is | What it can support |
|---|---|---|
| L0 | Static structure, schemas, links, import and boundary checks | A claim that the repository is well-formed |
| L1 | Unit and mock tests, deterministic fixtures | A claim about the contract and the mock |
| L2 | Offline algorithm run on supplied measurements | A claim about the algorithm, not the robot |
| L3 | Offline integration over several modules | A claim about the integration, not the robot |
| L4 | Replay of a hash-pinned historical record | A claim that the current algorithm reproduces the record |
| L5 | Supervised hardware with per-session authorization | A claim about that robot in that session |

A higher level does not automatically validate a lower-level claim, and a lower
level never upgrades to a higher one. A mock pass is not L5. A replay is not a
new L5 run. A single supervised trial is not repeatability.

## 2. Required test matrix

Every new or changed module must be exercised at the levels that apply. The
Generation-1 suite covers:

| Case | Test |
|---|---|
| Valid normal path | `test_mock_provider.py`, `test_traditional.py`, reference flow |
| Invalid input type/value | `test_invocation.py`, `test_mock_provider.py` |
| Missing input | `test_mock_provider.py`, `test_consumer.py` |
| Missing observation | `test_mock_provider.py` (`observation_invalid`) |
| Stale observation | `test_mock_provider.py`, reference flow (`observation_stale`) |
| Frame mismatch | `test_mock_provider.py` (`input_frame`) |
| Unit mismatch | `test_mock_provider.py` (`input_unit`) |
| Unsupported embodiment | `test_cross_embodiment.py`; resolution error |
| Unsupported verification mode | `test_invocation.py` enum; provider mode guard |
| Unknown outcome | `test_consumer.py`, reference flow |
| Cancellation | `test_consumer.py`, reference flow |
| Timeout | `test_consumer.py`, reference flow |
| Evidence hash mismatch | `test_replay.py` tampered record |
| Provider mismatch | `test_registry.py`, `test_consumer.py` |
| Fake physical success | `test_mock_provider.py`, `test_traditional.py`, `test_replay.py` |
| Deterministic output | repeated provider runs compare equal |
| Dependency boundary | `test_dependencies.py`, `test_no_hardware.py` |

A test suite that only covers the normal path is incomplete.

## 3. Pre-registration

Before a measurement run:

1. State the hypothesis and the metric.
2. Fix the sample size, the inclusion rule and the thresholds.
3. Fix the success, failure, rejected and unknown definitions.
4. Record the cell, tool, calibration and contract hashes.
5. Record the provider IDs and versions.

After the run, report the result as it is. A failed bound stays failed. If the
sample is too small or the records are incomparable, report **Inconclusive**.

## 4. Metric definitions for a skill suite

| Metric | Definition |
|---|---|
| Skill success rate | `succeeded / attempted` on a declared sample; a simulated success is not counted |
| Physical verification rate | `physical == verified / attempted` |
| False success rate | `succeeded` where an independent observation says the postcondition is false |
| Execution latency | Wall time from invocation to provider return, on a declared host |
| Position error | Independent measurement of the achieved pose minus the target, with its frame |
| Orientation error | Independent measurement of the achieved orientation, in radians |
| Failure detection rate | Injected failures correctly classified as failed/rejected |
| Unknown outcome rate | `unknown / attempted` |
| Replay regression rate | `regression / comparable replay records` |
| Cross-embodiment adaptation cost | Changed definition, binding, provider and calibration lines per robot |
| Definition reuse rate | Unchanged definitions that bind to both robots / all definitions |

`False success` is the metric that matters most: a plausible result must never
be counted as a physical success.

## 5. Commands

```bash
# Repository gate (L0/L1)
bash scripts/check_repo_gate.sh

# Offline catalog
PYTHONPATH=src python3 -m jcheng_skills validate --root .
PYTHONPATH=src python3 -m jcheng_skills compatibility --root .
PYTHONPATH=src python3 -m jcheng_skills test-mock --root . --skill manipulation.pick \
  --binding binding.mock.armpi5 --invocation tests/fixtures/invocations/pick_armpi5_small_object.yaml

# Traditional provider
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill verification.verify_grasp --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation tests/fixtures/invocations/verify_grasp_piper6_close58.yaml

# Replay and regression
python3 scripts/build_replay_manifest.py --check
PYTHONPATH=src python3 -m jcheng_skills replay --root . verify \
  --provider traditional.geometric --json

# Full suite
python3 -m pytest -q
```

## 6. Evidence record

An evidence run records: date, commit, command, exit code, host, Python and
dependency versions, the catalog counts, the replay report and every failure
that occurred. The evidence file lives under `evidence/<kind>_<YYYYMMDD>/`.
A green run is not a safety certification and does not authorize motion.

## 7. Stop conditions

Stop the run and report a defect when:

- a provider produces a result the result validator rejects;
- a replay record or manifest hash does not match;
- a physical claim appears without an independent observation;
- a stop latch, lease or safety state is treated as a retryable condition;
- a test is deleted or a threshold is relaxed to obtain green CI.

## Related

- [Generation-1](GENERATION_1.md)
- [Replay provider](REPLAY_PROVIDER.md)
- [Acceptance](../ACCEPTANCE.md) (repository root)
- [`.github` documentation standard](https://github.com/JCHENG-Robotics/.github/blob/main/docs/documentation-standard.md)
