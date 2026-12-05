# Changelog

All notable changes to this repository are documented here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/). English only.

## [Unreleased]

### Added

- Initial `0.1.0` candidate (untagged). See `VERSION`.
- Repository admission set: `README.md`, `README.zh-CN.md`, `ROADMAP.md`,
  `ACCEPTANCE.md`, `LICENSE-REVIEW.md`, `SCHEMA_OWNERSHIP.md`,
  `capability.yaml`, `VERSION` and the repository gate.
- Eight repository-local Draft 2020-12 schemas for skill definitions, the three
  registries, embodiment profiles and bindings, invocations and results.
- Strict YAML/JSON loader, schema validation, registry relationship checks,
  canonical hashing and evidence-reference validation.
- Capability, measure and frame matcher with an explicit simulated-binding
  notice; incompatible roles, units and frames fail closed.
- Six reference skill definitions: `manipulation.pick`,
  `manipulation.transport`, `precision.align`, `precision.insert`,
  `verification.verify_insertion` and `recovery.retreat`.
- Deterministic `mock.geometric` provider for all six skills; every result is
  marked simulated and a mock success has its own `simulated_success` status.
- Two mock embodiment profiles (5-DoF and 6-DoF) and three bindings, including
  an arm-only fixture that capability matching rejects for grasp skills.
- CLI: `validate`, `list`, `show`, `explain`, `compatibility` and `test-mock`.
- Offline evidence: gate, pytest, validation, compatibility and mock-run logs.
- Architecture, skill-model, provider, source-of-truth, dependency, safety,
  cross-embodiment, laboratory-reference, benchmark-integration and ADR
  documents.
