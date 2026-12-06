# Replay provider and historical regression

> Status: **v0.2.0** as of 2026-12-06. Twelve records are committed as small
> YAML documents; no raw dataset, image, bag or model weight is copied into the
> repository.

## 1. What a replay is

A replay is the **same invocation** re-read from a recorded historical outcome.
It reconstructs the observation and inputs, checks the record and manifest
hashes, and returns a result whose status is `replayed`. It is not a new
execution, not a new hardware experiment and never `succeeded`. The recorded
execution and physical facts are carried in the `replay` block.

A replay answers: *what did the historical record say, and does the current
offline algorithm agree with it?* It does not answer: *can the robot do it now?*

## 2. Record format

`schemas/replay-record.v1.schema.json` (repo-local) requires:

| Field | Meaning |
|---|---|
| `record_id` | Stable ID, `rec.<skill>.<case>-<YYYYMMDD>` |
| `recorded_at` | ISO 8601 timestamp of the historical session |
| `dataset_id` | `gen1.replay.20261206` |
| `skill` / `binding` | The exact skill version and binding the record targets |
| `observation` | Source, stamp, age and validity |
| `inputs` | The invocation inputs, with declared type, unit and frame |
| `recorded` | Execution, physical, status, failure, outputs and evidence class |
| `provenance` | Source repo, commit, path, optional local path/hash, capture command and note |

The record is deliberately small: it stores the measurement and the outcome,
not the raw images or a dataset copy. The local source hash and the source
repository commit are the trace.

## 3. Manifest and hash chain

`replay/manifest.yaml` stores the **raw file SHA-256** of every record. The
builder is deterministic:

```
python3 scripts/build_replay_manifest.py          # rewrite
python3 scripts/build_replay_manifest.py --check  # fail when stale
```

Three checks apply:

1. The manifest's file hash must match the record file on disk.
2. The invocation's `replay.record_sha256` must match the canonical hash of the
   record document (timestamp-independent canonical JSON).
3. The record's skill/version/binding must match the loaded skill and binding.

A tampered record fails the first check; a record substituted into another
invocation fails the second; a record for another skill fails the third.

## 4. Result semantics

A replayed result:

- `status: replayed`; `execution: not_attempted`; `physical: not_assessed` —
  the current run made no physical observation, and the historical outcome
  stays in the replay block;
- `evidence.class: replay`; `simulated: false`;
- `auto_retry: false`; `manual_recovery_required: false` (the outcome is
  historical, not an active recovery request);
- carries `replay.record_id`, `record_sha256` (canonical record hash),
  `recorded_at`, `dataset_id`, `dataset_sha256` (the manifest file hash, not the
  record hash), `source_repo`, `source_commit`, `source_path`,
  `origin_evidence_class`, `recorded_status`, `recorded_execution`,
  `recorded_physical` and `recorded_failure`.

The top-level `failure` is null; the historical failure is in the replay block.
This prevents a replay of a failure from being read as a current rejection, and
prevents a replay of a success from being read as a current physical success.

## 5. Regression comparison

`jcheng-skills replay verify --provider traditional.geometric` runs the current
offline provider on each reconstructed invocation and classifies the result:

| Status | Meaning |
|---|---|
| `match` | Same status and failure code as the record |
| `regression` | A recorded success is no longer verified, or the failure code changed |
| `improved` | A recorded non-success is now verified (still not a hardware claim) |
| `incomparable` | The provider does not implement the skill, the record is mock-only against a non-mock provider, or the current result is unknown |
| `integrity_failure` | The record or manifest hash failed, or the provider produced an inconsistent result |

The report is `schemas/replay-report.v1.schema.json`. The result is `pass` only
with at least one match and no regression/integrity failure; no matches means
`inconclusive`, not pass. A mock provider is never used to regress a hardware
record.

## 6. The Generation-1 corpus

| Record | Skill | Source | Expected current result |
|---|---|---|---|
| `rec.align.five-point-20261205` | `precision.align` | operator labelme, 2026-12-05 | `failed` (5.24 mm residual at 2 mm tolerance); translation 0.9/1.9 mm |
| `rec.insertion.side-seated-20261205` | `verification.verify_insertion` | side frame, 2026-12-05 | `succeeded` (68 px) |
| `rec.insertion.side-rim44-20261205` | `verification.verify_insertion` | side frame, 2026-12-05 | `failed` (44 px rim band) |
| `rec.insertion.side-rim24-20261205` | `verification.verify_insertion` | side frame, 2026-12-05 | `failed` (24 px rim band) |
| `rec.insertion.side-empty-20261205` | `verification.verify_insertion` | side frame, 2026-12-05 | `failed` (0 px empty) |
| `rec.grasp.close581-20261201` | `verification.verify_grasp` | system 3a23816, 2026-12-01 | `succeeded` (58.1 mm) |
| `rec.grasp.close541-20261201` | `verification.verify_grasp` | system CHANGELOG, 2026-12-01 | `failed` (54.1 mm) |
| `rec.grasp.close471-20261201` | `verification.verify_grasp` | system CHANGELOG, earlier attempt | `failed` (47.1 mm) |
| `rec.pick.good-grasp-20261201` | `manipulation.pick` | system 3a23816 | replay only; traditional does not implement pick |
| `rec.transport.good-20261201` | `manipulation.transport` | system 3a23816 | replay only |
| `rec.place.seated-20261201` | `manipulation.place` | system 3a23816 | replay only |
| `rec.place.tray-failed-20261201` | `manipulation.place` | system 1a960f11 | replay only; the failure stays failed |

The current report is 8 match, 0 regression, 4 incomparable. The four
incomparable records are honest: the traditional provider does not implement
those skills, and a replay is not a substitute for a physical validation.

## 7. What the corpus does not do

- It does not copy images, bags, datasets or model weights into git.
- It does not turn an operator annotation into an automatic detection.
- It does not turn one supervised trial into repeatability.
- It does not validate a skill on hardware.
- It does not replace a benchmark; it is a regression input to one.

## Related

- [Generation-1](GENERATION_1.md)
- [Validation protocol](SKILL_VALIDATION_PROTOCOL.md)
- [Capability inventory](SKILL_CAPABILITY_INVENTORY.md)
- [Skill model](SKILL_MODEL.md)
