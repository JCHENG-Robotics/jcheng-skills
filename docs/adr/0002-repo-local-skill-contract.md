# ADR-0002: Skill schemas are repository-local and do not reuse `SkillIntent`

- Status: Accepted (repository-local), 2026-12-05
- Deciders: JCHENG Robotics architecture review (pending external reviewer)
- Related: `SCHEMA_OWNERSHIP.md`, `.github/docs/repo-boundaries.md` §6

## Context

`jcheng-interfaces` already defines `SkillIntent`, a bounded 50-step
absolute-joint proposal from a learned policy, consumed by the system
`SkillIntake`. The name suggests a skill contract, but the message carries no
skill ID, no postcondition, no failure taxonomy and no physical result. It is an
action chunk for one policy path.

The new library needs a different object: a stable, provider-independent
definition of a single skill, plus an invocation and a result. Reusing
`SkillIntent` would either overload a motion-plane message with task semantics
or force the system intake to understand skill definitions it does not own.

## Decision

1. The eight skill schemas are **repository-local v1** documents. None is a
   `jcheng-interfaces` contract.
2. `SkillIntent` is neither imported, extended nor redefined. The skill
   definition and result stay in this repository.
3. An external consumer must not parse these files until an interfaces proposal
   is accepted. The first consumer triggers the proposal.
4. A future learned provider may produce `SkillIntent` for the system intake,
   but that is a provider-to-system path, not a skill-definition contract.
5. No interface tag, hash or consumer is changed by v0.1.0. The repository pins
   interfaces `>=0.8,<0.9` and hash `sha256:bbaf1edc…` without consuming a
   message.

## Consequences

- The skill model can evolve in v0.1.x without a contract release, but it cannot
  be consumed by applications until a proposal is accepted.
- The system layer does not need to know about skill definitions to keep its
  current `SkillIntake` behaviour.
- A future cross-repository skill format is a deliberate, reviewed step, not an
  accident of a consumer starting to parse a YAML file.
- The repository must keep `SCHEMA_OWNERSHIP.md` current; the gate fails on an
  undeclared schema.

## Related

- [README](../../README.md)
- [Roadmap](../../ROADMAP.md)
- [Acceptance](../../ACCEPTANCE.md)
