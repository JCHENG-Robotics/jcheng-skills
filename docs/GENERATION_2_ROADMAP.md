# Generation-2 roadmap

> Status: **proposal** as of 2026-12-06. Generation-1 is offline-only; none of
> the items below is a commitment or an authorization.

## 1. P0 — close the physical observation gaps

| Item | Why | Acceptance gate |
|---|---|---|
| Retention observer | `verification.verify_retention` is definition-only; the ecosystem has no in-hand observation | A perception-owned observation with a measured detection rate and a replay corpus; the skill gets a traditional or replay provider |
| Contact-tolerant insert | `precision.insert` is geometric admission only; a 1 mm clearance needs contact or self-centring | A reviewed system branch, a physical stop path, a per-session authorization and a failure taxonomy for jam/rim/partial |
| Real PiPER binding | The current bindings are mock fixtures | A measured cell, tool, workspace and frame mapping; `simulated: false`; evidence per session |
| Arrival verification | `move_to_pose` and `place` do not measure arrival | An independent pose/placement observation and a replay corpus |

## 2. P1 — integration after review

| Item | Depends on | Not before |
|---|---|---|
| `jcheng-applications` M4 adapter | Accepted interfaces proposal for the invocation/result contract | A reviewed `jcheng-interfaces` tag and a matching lock |
| `jcheng-scenarios` reagent_transfer run | A measured cell, a real binding and operator authorization | A supervised session; the task success conditions stay in scenarios |
| Skill benchmark suite | A pre-registered protocol and enough records | `jcheng-benchmark` accepts the suite; sample size fixed before the run |
| Learned provider contract | Model provenance, evaluation and a policy adapter | `jcheng-learning` and `jcheng-interfaces` review; no model weights in this repository |
| Studio surface | A gateway contract and a device binding | A read-only surface first; no new motion authority |

## 3. P2 — cross-embodiment and learned skills

| Item | Why it is later |
|---|---|
| AR5 / JCR-MMR-002 transfer | No local unit, controller session, calibration or permission; the device profiles are vendor data |
| ArmPi Ultra transfer | The platform is frozen; a new session needs a new decision |
| Hybrid provider | Needs both a learned and a traditional contract |
| VLA / policy action chunks | `SkillIntent` is a policy chunk, not a skill contract; the mapping needs an interfaces decision |

## 4. Generation-2 acceptance gates

1. Every physical postcondition has an independent observation, not the command
   that produced it.
2. A skill result has a replay record for every failure class it claims.
3. A benchmark suite was pre-registered, run and reported with a sample size.
4. A production consumer has a reviewed interfaces contract and a lock update.
5. A real-robot session has a separate per-session operator authorization and a
   stop-path check.
6. No skill claims `Verified` without local L5 evidence; a failed bound stays
   failed.
7. The cross-embodiment matrix reports `O`, `R` and `S` separately and never
   collapses them.

## Related

- [Generation-1](GENERATION_1.md)
- [Capability inventory](SKILL_CAPABILITY_INVENTORY.md)
- [Cross-embodiment matrix](CROSS_EMBODIMENT_MATRIX.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
