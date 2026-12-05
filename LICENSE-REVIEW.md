# License review — pending

This repository does **not** ship a `LICENSE` file. Copyright is reserved; the
JCHENG-Robotics license review is in progress, consistent with `.github`,
`jcheng-interfaces`, `jcheng-system`, `jcheng-perception`, `jcheng-ops`,
`jcheng-studio`, `jcheng-applications`, `jcheng-learning`, `jcheng-teleop`,
`jcheng-devices`, `jcheng-scenarios`, `jcheng-simulation` and
`jcheng-benchmark`.

## What is in this repository

- Original YAML skill declarations, JSON Schemas, Python validation and mock
  code, shell and Markdown written for this repository.
- No recorded dataset, model weight, vendor source or copied third-party code.
- No robot asset, URDF, mesh, calibration file or world file.
- No device profile, scene-state schema or task specification copied from
  another repository.
- External laboratory evidence is referenced by repository, commit and path; it
  is not copied into this tree.

## Third-party runtime dependencies

| Dependency | Use | License note |
|---|---|---|
| Python standard library (`argparse`, `json`, `math`, `pathlib`, `dataclasses`, `hashlib`) | CLI, hashing, validation | PSF-2.0 |
| PyYAML 6.0.2 | YAML parsing | MIT |
| jsonschema 4.26.0 | JSON Schema validation | MIT |
| pytest 8.3.4 | tests only | MIT |

None of these are vendored. A future `THIRD_PARTY_NOTICES.md` is required if any
code or notice is incorporated.

## Data policy

Datasets, recordings, model weights and robot assets stay outside the
repository. A skill evidence entry may point at another repository's evidence
by commit and path, but it never embeds the evidence. Mock embodiment values are
fixtures, not measurements, and carry no customer or production data.

## Secrets and weights

The repository contains no credentials. `scripts/check_repo_gate.sh` fails if a
token-like value, a `*.env` file or a model weight / recorded bag appears in the
tree.
