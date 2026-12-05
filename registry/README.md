# Registry

The registry is explicit. There is no filesystem discovery, no glob and no
implicit default. A file that is not listed here is not part of the catalog.

| File | Contents | Schema |
|---|---|---|
| `registry/skills.yaml` | Skill IDs, versions, paths, categories, lifecycle and verification | `schemas/skill-registry.v1.schema.json` |
| `registry/providers.yaml` | Provider manifests, supported skills, authority and implementation | `schemas/provider-registry.v1.schema.json` |
| `registry/bindings.yaml` | Binding IDs, paths and the skills each binding may serve | `schemas/binding-registry.v1.schema.json` |

## Invariants

- Every ID is unique within its registry.
- A skill path is exactly `skills/<category>/<name>.yaml`.
- A binding path is exactly `profiles/bindings/<binding-id>.yaml`.
- Registry and document agree on ID, version, category, lifecycle and
  verification.
- Every skill has a provider and at least one binding.
- A binding may declare only skills that exist at the declared version.
- A provider may support only skills that have a handler.

The validator fails closed on any violation. To add an entity, edit the
document, add it to the registry and run `jcheng-skills validate --root .`.

## Related

- [README](../README.md)
- [Roadmap](../ROADMAP.md)
- [Acceptance](../ACCEPTANCE.md)
