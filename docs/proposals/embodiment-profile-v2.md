# Proposal — embodiment profile v2 (real unit)

> Status: **schema accepted**, 2026-12-07, by the owner. The v2 profile and
> binding schemas are the accepted schema for real units. No real binding is
> admitted: the 12 missing measurements in
> `docs/PIPER_X_MISSING_MEASUREMENTS.md` are still open, and the candidate
> remains outside `registry/bindings.yaml`.

## 1. Problem

`embodiment-profile.v1.schema.json` is a mock contract: `simulated` is
`const true`, `verification` is `const Unverified`, and provenance is
`mock_fixture`. It cannot describe a real unit without either falsifying
`simulated` or losing the distinction between a measured value, a vendor
number, a derived value and an unknown. The PiPER X candidate cannot be
admitted through v1, and forcing it through would be a fake.

## 2. Proposal

Add a repo-local **v2** profile and binding schema for real units:

- `simulated: boolean`; `verification` is the profile-level roll-up.
- Every measure, joint-limit block, tool and frame carries a `status`:
  - `measured` — a local measurement with a recorded method and residual;
  - `vendor_declared` — a vendor manual, product page or SDK claim;
  - `derived` — computed from a pinned source (URDF, firmware, profile);
  - `unknown` — no value exists; the field must not be guessed;
  - `unverified` — a value exists but its provenance/chain is not trusted.
- Every fact has `source`, `method`, `measured_on`, `scope` and an `evidence`
  list. A vendor number without a method/date is not `measured`.
- `unknown_facts` is a required list; it is the admission checklist.
- The candidate profile carries all five fields on every measure, tool and
  frame; `tests/test_embodiment_profile_v2.py` fails if one is empty.
- `frames` may carry a `translation_m` or a `calibration_id`; a hand-eye
  calibration is not forced into a fake translation.
- `admission` is `not_admitted` or `admitted`; a `not_admitted` profile may be
  committed as a candidate but cannot be loaded by the catalog.

The draft schemas are
[`embodiment-profile.v2.schema.json`](embodiment-profile.v2.schema.json) and
[`embodiment-binding.v2.schema.json`](embodiment-binding.v2.schema.json). The
candidates they validate are
`profiles/embodiments/candidate.piper_x_cell.yaml` and
`profiles/bindings/binding.candidate.piper_x_cell.yaml`.

## 3. Admission rule

A skill may use a v2 binding only when every fact that skill needs is
`measured` or is explicitly allowed by the skill's verification policy. In
particular:

| Fact | Required for | Admission |
|---|---|---|
| TCP flange→tip and jaw axis | pick, place, insert, move_to_pose | Unverified → not admitted |
| Cell→base and cell→top | every cell-frame skill | Partially verified; allowed for measurement-only trials after review |
| Workspace/table plane | move_to_pose, pick approach | Unknown → not admitted |
| Gripper command↔mm and effort | pick, place, insert | Unverified → not admitted |
| Stop latency and state truth | any motion | Unknown → not admitted |
| Joint extremes and velocity at speed | any motion envelope | Unverified → not admitted for production |

`measured` is not a synonym for "safe": a measured TCP still needs the jaw-axis
and compliance check.

## 4. Migration

1. v1 stays the mock contract; no v1 file changes.
2. v2 is draft-only until reviewed. It is not added to `schema.py`'s active
   schema map and the catalog does not load it.
3. On review, add v2 to the schema map, add a v2 binding schema, and add the
   candidate to `registry/bindings.yaml` only when the admission rule passes.
4. A real binding keeps `simulated: false` and `verification: Partially
   verified` until L5 evidence exists; it never inherits the mock `Unverified`
   constant.

## 5. Acceptance record

| Field | Value |
|---|---|
| Decision | **Accepted** (schema only) |
| Date | 2026-12-07 |
| Owner | JCHENG Robotics owner |
| Schemas | `embodiment-profile.v2.schema.json`, `embodiment-binding.v2.schema.json` |
| Scope | real-unit profile/binding documents with per-fact status and provenance |
| Not included | binding admission, device facts, motion authority, safety certification |

A real binding still requires the admission rule in §3 and the missing
measurements. Accepting the schema is not admitting a device.

## 6. Open questions

1. Should `unknown_facts` be a flat list or typed per role?
2. Is `unverified` distinct enough from `unknown`, or should it be
   `vendor_declared_unverified`?
3. Does the binding schema need a `fact_status_floor` per skill?
4. Who signs a v2 admission: the skills maintainer, the system safety owner, or
   both?

## Related

- [PiPER X binding candidate](../PIPER_X_BINDING_CANDIDATE.md)
- [PiPER X missing measurements](../PIPER_X_MISSING_MEASUREMENTS.md)
- [Hardware validation protocol](../HARDWARE_VALIDATION_PROTOCOL.md)
- [Safety boundaries](../SAFETY_BOUNDARIES.md)
