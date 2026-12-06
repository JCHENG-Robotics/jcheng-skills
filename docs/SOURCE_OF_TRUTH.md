# Source of truth

> Status: **repo-local v1.1** as of 2026-12-06.

## 1. Identifiers

| Entity | Identifier | Declared in | Stable across |
|---|---|---|---|
| Skill | `<category>.<name>@<version>` | `registry/skills.yaml` and the definition | Provider, binding and evidence changes |
| Provider | `<namespace>.<method>@<version>` | `registry/providers.yaml` | Skill additions |
| Binding | `binding.<scope>.<shape>` | `registry/bindings.yaml` and the binding document | Frame mapping changes within a version |
| Mock embodiment | `mock.embodiment.<shape>` | `profiles/embodiments/` | Test fixtures |
| Device | `JCR-<CATEGORY>-<NNN>` | `jcheng-devices/registry/identity.yaml` | Firmware, driver and profile revisions |
| Evidence | `<scope>.<subject>[_<date>]` | `evidence[]` in a definition | The referenced artifact |

Skill IDs are lower-case dotted identifiers. They are not runtime names, ROS
names, task IDs or device IDs. A skill ID never appears in a topic, a frame or a
device profile.

## 2. Ownership

| Fact | Owner | This repository's use |
|---|---|---|
| Skill semantics, inputs, outputs, postconditions and failure taxonomy | `jcheng-skills` | Declares and validates them |
| Provider strategy and implementation | `jcheng-skills` (this release: mock, traditional and replay) | Declares and runs the three admitted providers |
| Binding role selection and frame mapping | `jcheng-skills` | Declares repository-local fixtures |
| Device identity, kinematics, limits and capabilities | `jcheng-devices` | References JCR IDs; never copies a device profile |
| Task goal and success conditions | `jcheng-scenarios` | References `reagent_transfer` as the lab task; never redefines it |
| Recipe, step order, branching and retry | `jcheng-applications` | Not modelled |
| Motion authorization and execution | `jcheng-system` | Declares `motion_authority: none` |
| Cross-repository format | `jcheng-interfaces` | None of these schemas is a contract |
| Ecosystem measurement | `jcheng-benchmark` | No result is an ecosystem result |

## 3. Content hashes

The fingerprint covers a definition document with mappings sorted by key, list
order preserved and generation timestamps removed. Compatibility reports include
a skill hash and a binding/profile hash. The algorithm is in
`src/jcheng_skills/hashing.py`.

Properties:

- the same content in a different key order has the same hash;
- a `generated_at` or `timestamp` field does not change the hash;
- reordering a list does change the hash because list order is semantic for
  inputs, outputs, frame order and failure codes;
- moving content to a different document path does change the hash;
- the hash is an identity aid, not a signature and not an approval.

## 4. Evidence references

A local reference has `scope: local`, a repository-relative `path`, a
`sha256:<hex>` over the file bytes, a date, a claim and `supports_claim`. The
validator resolves the path inside the repository, requires the file and
compares the hash. A tampered file fails the gate.

An external reference has `scope: external_reference`, a `repo`, a `ref` that is
a full 40-character commit SHA or a SemVer tag, a `path`, a date and a claim. It
is never fetched. It records where a claim came from; it does not verify this
implementation. An external L5 trial does not make a mock-only skill
`Partially verified`.

A skill's declared verification level must be supported:

- `Verified` requires at least one local supporting file at L2 or above;
- `Partially verified` requires at least one supporting entry;
- a mock-only skill stays `Unverified`.

## 5. Copies and fixtures

- A mock embodiment profile is a **fixture**, not a copy of a device profile. It
  has `simulated: true`, `verification: Unverified` and `provenance.kind:
  mock_fixture`. Its workspace and aperture values are chosen for test coverage
  and are not measurements.
- A binding references a JCR ID from `jcheng-devices`; it does not assert a
  device limit or a deployment.
- External evidence is referenced, not copied.
- No device profile, scenario, recipe, dataset or model weight is duplicated.

## 6. Consumer rules

1. Another repository must not parse these files until an interfaces proposal
   is accepted. The first consumer triggers the proposal.
2. The JSON report is deterministic and may be archived as evidence. It is not
   an `acceptance-report.v1` document.
3. The `validate` exit code is the only machine gate; `explain` and `show` are
   read-only views.
4. A consumer must treat `simulated_success` as non-physical, `replayed` as
   historical, and must never map either to a new task success.
5. A replay record must match the manifest's raw file hash and the invocation's
   canonical hash; a mismatch is an integrity failure, not a warning.

## 7. Inventory at v0.2.0

| Kind | Count |
|---|---|
| Skills | 10 |
| Providers | 3 (`mock.geometric`, `traditional.geometric`, `replay.recorded`) |
| Bindings | 3 (`binding.mock.armpi5`, `binding.mock.piper6`, `binding.mock.armpi_arm_only`) |
| Mock embodiments | 2 (`mock.embodiment.armpi5`, `mock.embodiment.piper6`) |
| Schemas | 11 |
| Replay records | 12 under `replay/records/`, indexed by `replay/manifest.yaml` |
| Local evidence files | 0 in a skill definition; replay records are the local historical set |
| External evidence references | 21 across the ten skills |

## Related

- [Skill model](SKILL_MODEL.md)
- [Schema ownership](../SCHEMA_OWNERSHIP.md)
- [Architecture](ARCHITECTURE.md)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
