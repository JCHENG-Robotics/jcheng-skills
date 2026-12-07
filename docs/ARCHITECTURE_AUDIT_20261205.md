# Architecture audit — 2026-12-05

> Status: **pre-implementation audit**, 2026-12-05. Read-only. No repository
> outside `jcheng-skills` was modified to produce this document. Every fact
> below was read from the checkout named in the text; where a local checkout
> disagreed with `origin/main`, `origin/main` is used and the disagreement is
> recorded.

## 1. Question

The task is to admit a robot skill library without changing the ecosystem's
layering, motion authority or contract ownership. The audit answers four
questions before any code is written:

1. Which layer and repository class can own skill semantics?
2. Which facts already have an owner, and which would a skill library duplicate?
3. What is the real merged state of the laboratory reference work?
4. What must an admission change touch outside the new repository?

## 2. Sources read

| Source | Revision read | What it governs |
|---|---|---|
| `.github/docs/repo-taxonomy.md` | workspace checkout | Layers L0–L4, dependency direction, new-repository admission checklist |
| `.github/docs/repo-boundaries.md` | workspace checkout | Ownership, source-of-truth, runtime-authority and schema-ownership matrices; repo-local schema rule; admission state machine |
| `.github/docs/documentation-standard.md` | workspace checkout | Four-document set, status vocabulary, evidence classes L0–L5 |
| `.github/docs/release-train.md`, `branch-protection.md` | workspace checkout | Release channels, tag rules, review requirements |
| `.github/GOVERNANCE.md`, `docs/license-review.md` | workspace checkout | Decision authority, license policy |
| `jcheng-interfaces` | `origin/main` `5209d7b`, tag `v0.8.0` (`a88d261`) | Contract version `0.8.0`, contract hash `sha256:bbaf1edc…` |
| `jcheng-system` | `origin/main` `1001fb6` | Sole motion authority, `ExecuteMotion`, lease/deadman/limits/stop latch |
| `jcheng-system` PR #156 | head `2dc5faf`, open | Contact-tolerant probe moves; **not merged** |
| `jcheng-perception` | `origin/main` `786b0a7` | Advisory observations; merged LabelMe/tray/five-point/placement-gate work |
| `jcheng-devices` | `origin/main` `3916c92` (v0.2.0) | Device facts and JCR naming standard `JCR-NAMING-001` |
| `jcheng-scenarios` | `origin/main` `370b5a5` | Scenario/task declarations, including `reagent_transfer` |
| `jcheng-applications` | `origin/main` `b3f1bca` | Recipe validation, planning and the fail-closed runner |
| `jcheng-benchmark` | workspace checkout | Suite declarations, thresholds and provenance-labelled reports |
| `jcheng-ops` | workspace checkout | Engineering repository registry and technical-debt process |
| `.github/docs/templates/` | workspace checkout | README/ROADMAP/CHANGELOG/ACCEPTANCE shape |

The interfaces checkout in the workspace is on a documentation branch and its
`VERSION` file reads `0.5.0`. That is **not** the ecosystem pin: `origin/main`
reads `0.8.0`, and `jcheng-system/locks/ecosystem.lock.yaml` (release
`2026.12.3`) pins interfaces `0.8.0` at commit `a88d261` with contract hash
`sha256:bbaf1edc9142c928443609fb8845ef21c79d2d131cac4761ab5f24be7eb817e3`.
This audit and the new repository use the lock pin, not the stale checkout.

## 3. What the governance already fixes

### 3.1 Layer model

The taxonomy has L0–L4 plus the `OPS`, `BENCH`, `SCEN`, `SIM`, `DEV` and
`RESEARCH` classes. `jcheng-devices` and `jcheng-scenarios` are already
offline L3/SCEN repositories with no runtime node, no DDS domain and no device
I/O. There is **no L5** and no class for a skill library. Adding one would be a
layering change, which the task forbids without review.

### 3.2 Ownership that a skill library must not duplicate

| Fact | Owner | Consequence for skills |
|---|---|---|
| Task goal, success and failure conditions | `jcheng-scenarios` | A skill declares its own postcondition, never task success |
| Recipe, step order, branching, retry and supervision | `jcheng-applications` | Skills do not orchestrate tasks |
| Motion authorization, execution, limits and stop | `jcheng-system` | A skill holds no lease and never executes motion |
| Device identity, kinematics, declared limits and capabilities | `jcheng-devices` | Skills reference JCR identities; they do not define devices |
| Scene observations and poses | `jcheng-perception` | Skills consume observations as inputs; they do not produce perception |
| Learned policy and model artifacts | `jcheng-learning` | A learned provider consumes a policy; it does not own training |
| Cross-repository formats | `jcheng-interfaces` | v0.1.0 skill schemas are repository-local |
| Ecosystem measurement | `jcheng-benchmark` | Skills make no benchmark or cross-device claim |
| Deployment, probes and self-healing | `jcheng-ops` | Skills have no service or watchdog |

### 3.3 Admission requirements

The taxonomy's new-repository checklist requires: no responsibility overlap;
registration in both ownership matrices; contracts only in interfaces;
`hardware_access: none` by default; `capability.yaml`, CI, failure semantics
and a contract handshake test; `SCHEMA_OWNERSHIP.md`; the four-document set;
supervised hardware evidence only if the repository commands motion; and, for
declarative repositories, unique IDs, versions, provenance and parameter
labels. The boundary document adds the state machine
`Proposed → Admitted (Experimental) → Deployed / Frozen`.

A repository with no motion path does not need L5 evidence, but must say
`Unverified` explicitly where a real-robot claim would otherwise be implied.

### 3.4 Contract and manifest facts

- `capability-manifest.v1` allows `safety.class: offline`, empty scopes, empty
  domains and empty topic lists. `requires_lease: true` is schema-required and
  vacuous for an offline repository.
- The ecosystem lock does not contain offline repositories. `jcheng-scenarios`
  and `jcheng-devices` have no module entry. A skill library with the same
  posture does not belong in the lock either.
- `SkillIntent` in `jcheng-interfaces` is a **learned-policy action proposal**:
  a bounded 50-step absolute-joint chunk from `jcheng-learning`, consumed by
  the system `SkillIntake`. It is not a semantic skill contract, carries no
  postcondition or physical result, and is not reused or redefined here.

## 4. Laboratory reference state (merged facts only)

The reference task is the PiPER X `reagent_transfer` cell. The table separates
what is implemented, what is merged, what was exercised offline and what was
seen on hardware.

| Capability | Code state | Verification state | Evidence |
|---|---|---|---|
| Tray detection / corner detection | `jcheng-perception` `origin/main` | Offline; 4-corner detector 17.9 mm, 3-keypoint model 17.8 mm off in y on a known-good frame | PR #83, PR #85; `docs/LABELME_TRAY_POSE.md` |
| LabelMe → YOLO pose dataset | Merged in `786b0a7` | Same-session validation only (39 frames; centre 1.8 px median, grasp 6.5 px, yaw 6.9°) | `jcheng-perception/scripts/labelme_to_yolo_pose.py` |
| Five-point alignment | Merged in `786b0a7` | Offline; 0.9 mm / 1.9 mm against a hand-seated annotation | `scripts/five_point_align.py` |
| Placement gate | Merged in `786b0a7` | Offline `--check` inside/outside/z window | `scripts/slot_zone.py` |
| Side-view seating check | Merged in `786b0a7` | Four real frames: seated 68 px, rim 44/24 px, empty 0 | `scripts/side_slot_check.py` |
| Pre-insert servo loop | Merged in `786b0a7` | **Not run on hardware** | `scripts/insert_servo.py` |
| Cartesian servo | `jcheng-system` main | 5 Hz fused run and 10 Hz hardware session, partially verified; 20 Hz bounds not met with co-located producer | `deploy/piper-cell/evidence/20261202_servo_fused`, `20261203_servo_10hz` |
| Soft seat | Merged (`#153`) | A supervised soft-seat run completed commands but the tray did not reach the slot; place remains open-loop | system `#153`, `20261201_tray_retry_pick_place` |
| Contact-tolerant insert | **Open PR #156**, not merged | Design only; `BLOCKED` classification is not on main | PR #156 head `2dc5faf` |
| Gripper verification | Main | Feedback presence verified; scale, effort and slip not calibrated | `docs/PIPER-GRIPPER.md` |
| Pick | Main | One supervised grasp succeeded after an operator offset; repeatability open | `20261201_pick_place`, `20261201_tray_retry_pick_place` |
| Place | Main | **Failed** in the repeat trial: commands completed, tray not seated | `20261201_tray_retry_pick_place` |
| Failure recovery | Main + operator practice | Sag recovery via `0x471` + `0x151` recorded; not a packaged skill | `docs/PIPER-MAINLINE-STATUS.md` |

Two consequences are decisive for the skill library:

1. **Execution completion is not physical success.** The tray-retry session
   returned `COMPLETED` for hover, pre-insert, seat, open and retreat while the
   tray was not in the frame. Any skill result model that equates a completed
   command with success would repeat a known false positive.
2. **Alignment and insertion are not solved by vision at 1 mm clearance.**
   The merged perception work states that a 1 mm insertion needs contact or
   self-centring; the spiral exists in the pick path, not the place path. A
   `precision.insert` skill must therefore declare an unverified contact
   branch, not a verified capability.

## 5. Device identity facts

`jcheng-devices` main is v0.2.0 and defines `JCR-NAMING-001`. The identities
relevant to a first cross-embodiment mock are:

| JCR ID | Kind | Device reference |
|---|---|---|
| `JCR-MMR-001` | platform | ArmPi Ultra: 5-DoF arm + gripper + chassis |
| `JCR-MMR-002` | platform | JCR-MMR-002: `rokae.ar5l` + `rokae.ar5r` |
| `JCR-MMR-003` | platform | Two `agilex.piper-x` arms + two `agilex.agx-gripper` units |
| `JCR-ARM-001` / `JCR-ARM-002` | device | `hiwonder.armpi-ultra` / `agilex.piper-x` |
| `JCR-EE-001` / `JCR-EE-002` | device | ArmPi gripper / AGX gripper |

The profiles deliberately do **not** claim measured workspaces: the ArmPi
workspace is explicitly unmeasured, and the PiPER X profile records two
official joint-range families that disagree. A mock embodiment profile must
therefore be labelled a fixture; copying either profile's numbers as a device
fact would be fabrication.

## 6. Findings and decisions

| ID | Finding | Decision |
|---|---|---|
| A-01 | No layer owns skill semantics; task success and orchestration are already owned | Admit as **L3, offline capability repository**, role `SKILL`, outside the runtime dependency graph in v0.1.0. No new layer and no L5. |
| A-02 | Every skill clause must have exactly one owner | A skill owns *single-skill semantics and postcondition*; tasks stay in scenarios, composition in applications, execution in system. |
| A-03 | `SkillIntent` is a policy action chunk, not a skill contract | Do not import, extend or redefine it. No contract change in v0.1.0. |
| A-04 | Lab place/insert evidence is incomplete and one trial failed | The six reference skills are `Experimental` and `Unverified`; external lab evidence is recorded with its true scope. |
| A-05 | Device profiles are unverified and sometimes contradictory | Mock embodiments are fixtures, marked `simulated: true`, and make no device claim. |
| A-06 | The ecosystem contract is 0.8.0, not the stale local 0.5.0 | Pin interfaces `>=0.8,<0.9` and hash `sha256:bbaf1edc…`. |
| A-07 | Repo-local schemas may not be consumed elsewhere | All eight schemas are `repo-local`; the first external consumer triggers an interfaces proposal. |
| A-08 | A completed command can be a false success | Result status requires a separate physical outcome; mock success is a distinct status. |
| A-09 | The taxonomy has no skill class | Register the new repository in the existing L3 row and matrices; do not invent a layer. |

## 7. Open gaps carried into the implementation

- No skill contract exists to reuse; the new schemas are repository-local v1.
- No cross-embodiment hardware evidence exists for any skill.
- The PiPER place/insert chain is open-loop and its contact branch is unmerged.
- The ArmPi platform is frozen; it is a mock shape only, not a target for new
  hardware work.
- `jcheng-applications` has no skill consumer; M4 needs its own proposal.

## Related

- [Admission plan](ADMISSION_PLAN.md)
- [Architecture](ARCHITECTURE.md)
- [Safety boundaries](SAFETY_BOUNDARIES.md)
- [`.github` repository taxonomy](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-taxonomy.md)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
