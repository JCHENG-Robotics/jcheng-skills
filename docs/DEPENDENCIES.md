# Dependencies

> Status: **v0.1.0** as of 2026-12-05. Offline and ROS-free.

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
| `jcheng-interfaces` | `origin/main` `5209d7b`, tag `v0.8.0`, hash `sha256:bbaf1edc…` | Contract pin in `capability.yaml` | No |
| `jcheng-system` | `origin/main` `1001fb6` | Authority reference and laboratory evidence links | No |
| `jcheng-perception` | `origin/main` `786b0a7` | Merged tray/pose/five-point/side-view evidence links | No |
| `jcheng-devices` | `origin/main` `3916c92` (v0.2.0) | JCR naming standard and identity references | No |
| `jcheng-scenarios` | `origin/main` `370b5a5` | `reagent_transfer` reference task | No |
| `jcheng-applications` | `origin/main` `b3f1bca` | Future consumer; not imported | No |
| `jcheng-benchmark` | workspace checkout | Future measurement owner; not imported | No |

The interfaces pin is a declaration, not a consumed message. This repository
does not import `jcheng_contracts`, `SkillIntent` or any generated binding. No
external evidence file is fetched at runtime or in CI.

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
