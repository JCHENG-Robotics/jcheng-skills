# Dependencies

> Status: **v0.2.0** as of 2026-12-06. Offline and ROS-free.

## 1. Runtime dependencies

| Dependency | Pin | Use |
|---|---|---|
| Python | >=3.10 (CI 3.12) | Runtime |
| PyYAML | 6.0.2 | Strict YAML loading |
| jsonschema | 4.26.0 | Draft 2020-12 validation |
| Python standard library | — | CLI, JSON, math, hashing, dataclasses, paths |

No ROS distribution, DDS middleware, GPU library, OpenCV, NumPy, pandas,
network client, database or web framework is imported. `tests/test_dependencies.py`
parses every module and fails on an undeclared import, a cross-repository
import, a dynamic import or an import cycle.

## 2. Development dependencies

| Dependency | Pin | Use |
|---|---|---|
| pytest | 8.3.4 | Tests only |

`python3 -m pip install -e '.[test]'` is the only install step. The repository
gate works from a source checkout with `PYTHONPATH=src` and needs no build.

## 3. Upstream references (read-only)

| Repository | Revision read | Use | Runtime dependency? |
|---|---|---|---|
| `jcheng-interfaces` | tag `v0.8.0`, hash `sha256:bbaf1edc…`; `origin/main` read at `494a1eb` | Contract pin in `capability.yaml` | No |
| `jcheng-system` | `origin/main` `c35fc1f`; evidence at `3a23816`, `1a960f1` | Authority reference and laboratory evidence links | No |
| `jcheng-perception` | `origin/main` `9fb3910` | Five-point, side-view and tray/pose evidence links | No |
| `jcheng-devices` | `origin/main` `e9be887` | JCR naming standard and identity references | No |
| `jcheng-scenarios` | `origin/main` `aa2d211` | `reagent_transfer` reference task | No |
| `jcheng-applications` | `origin/main` `4d474f9` | Consumer contract reference; not imported | No |
| `jcheng-learning` | `origin/main` `963aa47` | HXM/HXE and `SkillIntent` reference; not imported | No |
| `jcheng-benchmark` | `origin/main` `f71d9ac` | Future measurement owner; not imported | No |
| `jcheng-research` | `origin/main` `3bb92e5` | HXM report reference | No |

The interfaces pin is a declaration, not a consumed message. This repository
does not import `jcheng_contracts`, `SkillIntent` or any generated binding. No
external evidence file, replay source or dataset is fetched at runtime or in
CI; the replay records are small committed documents with hashes.

## 4. Dependency direction

```text
applications (L4, future) ──HTTP/WS──▶ system (L2)
        │
        └──(future consumer)──▶ skills (L3, this repository)
                                      │
                                      └── references ──▶ interfaces (L1), devices (L3), scenarios (SCEN)
```

- This repository has no runtime edge to any repository.
- `jcheng-system` must never import this repository.
- A future applications consumer needs a reviewed contract before code.
- The repository is **not** in `jcheng-system/locks/ecosystem.lock.yaml` and is
  outside the runtime dependency graph.

## 5. Release and lock

There is no dependency lockfile beyond `pyproject.toml`. The pins are exact for
the two runtime libraries and pytest; CI installs those exact versions. A
future dependency change updates this document, `pyproject.toml` and the CI
install line in the same PR.

## 6. License posture

No `LICENSE` file exists while the organization review is pending. PyYAML,
jsonschema and pytest are MIT; the standard library is PSF-2.0. No third-party
code is vendored. See [LICENSE-REVIEW.md](../LICENSE-REVIEW.md).

## Related

- [Architecture](ARCHITECTURE.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
- [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces)
- [`jcheng-system` lock](https://github.com/JCHENG-Robotics/jcheng-system/blob/main/locks/ecosystem.lock.yaml)
