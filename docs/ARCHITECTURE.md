# Architecture

> Status: **v0.2.0** as of 2026-12-06. Offline, file-based and fail-closed.

## 1. Purpose and trust boundary

The library answers three questions:

1. *Is this skill declaration structurally valid, internally consistent and
   compatible with this binding?*
2. *What does a deterministic mock, a traditional offline algorithm or a
   hash-pinned historical record report for this invocation?*
3. *Can an applications consumer resolve, invoke and classify one skill with a
   fail-closed unknown, timeout or cancellation?*

It does **not** answer whether a skill is safe, physically feasible, accurate or
effective on a robot. Those questions belong to `jcheng-system`,
`jcheng-perception`, `jcheng-learning`, `jcheng-benchmark` and the operator.

```text
registry/*.yaml
skills/**/*.yaml
profiles/embodiments/*.yaml
profiles/bindings/*.yaml
replay/records/*.yaml + replay/manifest.yaml
schemas/*.schema.json
        │
        ▼
strict loader ── duplicate keys rejected, YAML dates normalised
        │
        ▼
JSON Schema validation ── Draft 2020-12, local $refs only
        │
        ▼
relationship validation ── unique IDs, path containment, registry agreement,
                           provider coverage, evidence hashes, mock-only claims
        │
        ├──▶ capability matcher ── roles, capabilities, measures, units, frames
        │
        └──▶ invocation validation ── type, unit, frame, observation age
                    │
                    ├──▶ mock provider (geometric, deterministic)
                    ├──▶ traditional provider (offline geometry)
                    └──▶ replay provider (hash-pinned historical record)
                    │
                    ▼
             result classification ── execution != physical, no auto-retry
                    │
                    ├──▶ applications consumer port ── resolve, invoke, fail closed
                    └──▶ replay regression report ── match / regression / inconclusive
                    │
                    ▼
             text / JSON report + exit code
```

No arrow leaves the process. There is no network client, ROS client library,
DDS initialisation, device path, gateway call or executor.

## 2. Components

| Component | Module | Responsibility |
|---|---|---|
| Strict loader | `src/jcheng_skills/loader.py` | Read YAML/JSON, reject duplicate mapping keys, normalise implicit dates |
| Schema layer | `src/jcheng_skills/schema.py` | Load the eleven v1 schemas, check them, validate one document with path-qualified errors |
| Report model | `src/jcheng_skills/model.py` | Immutable issue, summary and compatibility types |
| Registry | `src/jcheng_skills/registry.py` | Load every registered document, enforce relationships and provider coverage, collect summaries |
| Capability matcher | `src/jcheng_skills/capability.py` | Match roles, capabilities, numeric measures, units and frames; add a simulated notice |
| Binding helpers | `src/jcheng_skills/bindings.py` | Load skills, bindings and mock profiles; resolve frames |
| Invocation validation | `src/jcheng_skills/validation.py` | Enforce input presence, type, unit, frame, value range and observation freshness |
| Results | `src/jcheng_skills/results.py` | Classify execution/physical pairs, validate result consistency, never auto-retry |
| Mock provider | `src/jcheng_skills/providers.py` | Deterministic geometry for the ten reference skills |
| Traditional provider | `src/jcheng_skills/traditional.py` | Five-point rigid fit, clearance admission, depth/side verdicts, close-travel band; standard library only |
| Replay provider | `src/jcheng_skills/replay.py` | Record format, canonical hash, `replayed` result, regression comparison and report |
| Provider map | `src/jcheng_skills/provider_modules.py` | Static allow-list of provider modules; no dynamic import |
| Consumer port | `src/jcheng_skills/consumer.py` | Resolve, invoke, validate and fail closed for applications; no orchestration |
| Evidence | `src/jcheng_skills/evidence.py` | Hash-check local evidence, shape-check external commit pins, enforce claim levels |
| Hashing | `src/jcheng_skills/hashing.py` | Canonical, timestamp-independent document hashes |
| CLI | `src/jcheng_skills/cli.py` | `validate`, `list`, `show`, `explain`, `compatibility`, `test-mock`, `test-provider`, `replay` |

## 3. Validation order

1. The root must be a directory and the three registry files must exist.
2. Each registry must satisfy its schema; otherwise the list cannot be trusted
   and dependent phases stop.
3. For each skill registry entry, in file order:
   1. the ID must be unique;
   2. the path must be exactly `skills/<category>/<name>.yaml` and resolve
      inside the repository;
   3. the definition must satisfy the skill schema;
   4. registry and definition must agree on ID, version, category, lifecycle and
      verification;
   5. duplicate input, output, frame, precondition, postcondition, failure and
      evidence IDs are errors;
   6. local evidence must exist, stay inside the repository and match its hash;
   7. the declared verification level must be supported by evidence;
   8. a mock-only skill must stay `Unverified`.
4. For each provider entry: unique ID, admitted kind (mock/traditional/replay),
   the kind's contract, no hardware, a registered implementation module and a
   real handler for every supported skill.
5. For each binding: unique ID, exact path, profile existence, JCR reference
   agreement, role availability, frame coverage and capability matching for
   every declared skill.
6. Every skill must have a provider and at least one binding.
7. The report is emitted; the exit code is 0 only when no issue exists.

Schema errors are reported for every document that can be read. Relationship
checks run only on documents that passed their schema, so an error never
cascades into misleading secondary messages.

## 4. Fail-closed rules

- A malformed document is an error, never a warning.
- A duplicate YAML key is an error; the last value never wins silently.
- An unknown field is an error (`additionalProperties: false`).
- A path that escapes the repository root is an error.
- A non-finite number is an error.
- A required role, capability, measure or frame that is absent is an error.
- A unit mismatch is an error; no implicit conversion is performed.
- A stale or invalid observation is a rejection before execution.
- A mock provider may not claim a real success.
- A traditional provider may not claim a physical action it did not observe.
- A replay result is `replayed`, never `succeeded`, and never a new execution.
- A tampered replay record or manifest hash is an error.
- The validator never rewrites, formats or "repairs" an input document.

## 5. Determinism

Validation output depends only on file content and the fixed schema set. Issues
are sorted by document order and JSON pointer; the JSON report has stable keys
and no timestamp. The compatibility report hashes the skill and the
binding/profile pair with canonical JSON. Two runs over the same tree produce
the same report, which is why the gate can archive it as evidence.

## 6. Schema versioning

- Schema files are named `<kind>.v1.schema.json` and carry a const
  `schema_version` where the document has one.
- A v1 schema is frozen once a document validates against it in a release.
  Additive fields require a new schema file and a new document version; they do
  not mutate v1 in place.
- Breaking changes require a new major schema version and a migration note in
  `CHANGELOG.md`.
- The schemas are repository-local. If another repository consumes them, the
  format must be proposed to `jcheng-interfaces` and accepted before it is
  treated as stable.

## 7. Capability manifest

`capability.yaml` uses the canonical `capability-manifest.v1` shape so the
organization admission check can compare every repository with one schema.
Because this repository is offline, every runtime field is vacuous:

- `safety.class: offline`, empty `scopes`;
- `runtime.ros_domains: []`, empty `publishes` and `subscribes`;
- `hardware_access: none`;
- `requires_lease: true` is required by the schema and is **not** a lease
  request. The library never acquires, holds or forwards a lease.

`tests/test_contract.py` pins the exact key set, the interfaces range and the
contract hash. A future runtime surface needs a reviewed manifest change and a
new admission decision, not an ad-hoc profile.

## 8. Non-goals

- Executing a skill, planning a task or generating a trajectory.
- Holding a lease, checking a deadman, enforcing limits or clearing a stop.
- Perception, pose estimation, tracking, fusion or a scene state.
- Dataset creation, training, policy hosting or model weights.
- Device drivers, CAN/serial/Ethernet access or a vendor SDK.
- A database, service, API server, message broker or DDS graph.
- A plugin framework or a second ROS 2 runtime.

## Related

- [Skill model](SKILL_MODEL.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces)
- [`jcheng-system`](https://github.com/JCHENG-Robotics/jcheng-system)
- [`.github` repository taxonomy](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-taxonomy.md)
