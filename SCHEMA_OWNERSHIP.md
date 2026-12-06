# Schema ownership and consumers

> Status: **repo-local v1.0** as of 2026-12-05. Every JSON Schema in this
> repository is a repository-local document. None is a `jcheng-interfaces`
> contract, and none may be parsed by another repository until an interfaces
> proposal is accepted.

## Ownership table

| Schema file | Schema ID (`$id` suffix) | Version | Status | Owner | Consumers | Promotion trigger |
|---|---|---|---|---|---|---|
| `schemas/skill-definition.v1.schema.json` | `skill/skill-definition.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications` | applications parses a skill definition |
| `schemas/skill-registry.v1.schema.json` | `skill/skill-registry.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications` | any tool outside this repository reads the registry |
| `schemas/provider-registry.v1.schema.json` | `skill/provider-registry.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-learning` | a learned provider is registered from another repository |
| `schemas/binding-registry.v1.schema.json` | `skill/binding-registry.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications` | applications selects a binding |
| `schemas/embodiment-binding.v1.schema.json` | `skill/embodiment-binding.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications` | a binding is exchanged with another repository |
| `schemas/embodiment-profile.v1.schema.json` | `skill/embodiment-profile.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-simulation` | simulation loads a mock embodiment profile |
| `schemas/skill-invocation.v1.schema.json` | `skill/skill-invocation.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications` | an invocation crosses a repository boundary |
| `schemas/skill-result.v1.schema.json` | `skill/skill-result.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-applications`, `jcheng-benchmark` | a result is consumed by a recipe or a suite |
| `schemas/replay-record.v1.schema.json` | `skill/replay-record.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-benchmark` | a recorded invocation/outcome pair is exchanged |
| `schemas/replay-manifest.v1.schema.json` | `skill/replay-manifest.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-benchmark` | a replay dataset is shared |
| `schemas/replay-report.v1.schema.json` | `skill/replay-report.v1` | 1.0.0 | `repo-local` | `jcheng-skills` | none; planned `jcheng-benchmark` | a regression report is consumed by a suite |

## Rules

1. `Status` is `repo-local` or `contract`. `contract` is reserved for a Schema
   published by `jcheng-interfaces`; this repository has none.
2. A row's `Consumers` lists only repositories that actually parse the file. A
   planned consumer is not a consumer and grants no stability promise.
3. The first external consumer triggers an interfaces proposal. Until that
   proposal is accepted, the external repository must not parse the file.
4. Any new Schema file must be added to this table; the repository gate fails
   when a file under `schemas/` is undeclared.
5. Version bumps that change required fields are breaking; add a new `vN`
   Schema instead of editing a released one.
6. The skill schemas are **not** `SkillIntent`. `SkillIntent` is a
   `jcheng-interfaces` message for a learned-policy action chunk and is neither
   extended nor redefined here.

## Related

- [Source of truth](docs/SOURCE_OF_TRUTH.md)
- [Skill model](docs/SKILL_MODEL.md)
- [Boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
