# Evidence

This directory holds offline evidence for this repository. It is read-only once
archived. It contains no robot recording, dataset, model weight or credential.

## Naming

- Directory: `evidence/<kind>_<YYYYMMDD>_<slug>/` for a dated set.
- File: a stable name such as `gate.txt`, `pytest.txt`, `validate.txt`,
  `compatibility.txt` or `test-mock.txt`.
- Every directory has a `README.md` with scope, date, commands and limitations.
- Dates are ISO 8601; a file is never overwritten with a later run.

## What belongs here

- L0/L1 outputs: gate, schema/catalog validation, tests, compatibility and mock
  runs.
- A pointer to an external hardware trial is recorded in a skill definition as
  an external reference, not copied here.

## What does not belong here

- Hardware evidence for a skill claim. A hardware trial is archived in the
  executing repository under its own evidence policy.
- Mock output presented as hardware output.
- Raw credentials, private data, datasets or model weights.

## Index

| Directory | Scope | Level |
|---|---|---|
| `20261205_m0_m3_scaffold/` | Repository gate, validation, compatibility and mock runs for the v0.1.0 candidate | L0/L1 |

See [ACCEPTANCE.md](../ACCEPTANCE.md) for the claims these files support.

## Related

- [README](../README.md)
- [Roadmap](../ROADMAP.md)
- [Acceptance](../ACCEPTANCE.md)
