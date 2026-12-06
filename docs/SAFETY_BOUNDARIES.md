# Safety boundaries

> Status: **v0.2.0** as of 2026-12-06. This repository has no hardware access
> and cannot command motion. It is not a motion authority and does not retry an
> `UNKNOWN` result automatically. Nothing here is a safety certification.

## 1. Hard prohibitions

This repository does not:

- access CAN, EtherCAT, serial, Ethernet device I/O, GPIO, USB or a camera;
- call a vendor robot SDK;
- publish a low-level motion command or an intent;
- bypass or reimplement a lease, deadman, limit, stop latch or arbitration;
- become a motion authority or a second motion origin;
- copy a perception, learning, mobile or system production algorithm;
- define a second device capability fact or a second scene state;
- implement a task orchestrator, recipe, branch or retry engine;
- retry an `UNKNOWN` result automatically;
- treat a successful command send as physical task success;
- promote one hardware session to a cross-device capability claim;
- modify the frozen `jcheng-manipulation` v0.1.0 history, tags, experiments or
  evidence. (The frozen baseline is `jcheng-manipulation@v1.0.0`; it is not
  read or written by this repository.)

The static gate scans the source, scripts, skills, profiles, schemas and
registries for device, DDS, network and execution tokens. `tests/test_no_hardware.py`
also pins the offline manifest and the exact module list.

## 2. Authority

| Action | Authority | This repository |
|---|---|---|
| Motion execution | `jcheng-system` `ExecuteMotion` | Never calls it |
| Lease issue, renewal, release | `jcheng-system` | Holds no lease |
| Deadman, limits, stop latch | `jcheng-system` | Declares the dependency; does not enforce |
| Task sequencing and retry | `jcheng-applications` | Does not model steps |
| Task success | `jcheng-scenarios` | Declares only a skill postcondition |
| Measurement | `jcheng-benchmark` | Makes no ecosystem measurement |
| Device facts | `jcheng-devices` | References JCR IDs only |
| Perception | `jcheng-perception` | Consumes an observation; produces none |

A skill's `authority` block is a const declaration:
`execution: jcheng-system`, `motion_authority: none`, `holds_lease: false`,
`lease: required_for_motion`, `stop: jcheng-system`. The validator rejects any
other value.

## 3. Result safety

The result model exists to prevent false success:

- `execution` and `physical` are separate fields.
- `succeeded` requires a non-simulated, physically verified outcome.
- A mock success is `simulated_success`, never `succeeded`.
- A traditional `precision.insert` admission is `unknown` with
  `physical_outcome_not_observed`; geometry does not execute the insertion.
- A replay is `replayed`, never `succeeded`, and never a new execution.
- A completed command with an unverified physical outcome is `unknown` or
  `failed`, not success.
- `auto_retry` is false for every result.
- `unknown` requires manual recovery.
- Every failure keeps its code; a failed bound stays failed.

The 2026-12-01 tray-retry session is the reference case: the place commands
returned `COMPLETED` while the operator confirmed the tray was not seated. A
result model that equated the two would have reported a false success.

## 4. Mock is not safety evidence

The mock provider is a geometric fixture check. It does not model:

- dynamics, inertia, friction, backlash or compliance;
- contact, force, slip or jamming;
- latency, packet loss or a wedged DDS reader;
- a stop path, a brake, an e-stop or self-collision;
- a real workspace envelope or a calibrated frame.

A mock pass is not a safety case, a device-compatibility statement or a
hardware readiness signal. The mock embodiment values are not measured limits.

The traditional provider is an offline geometry calculator, not a controller.
A five-point fit, a clearance admission or a side-contour verdict does not
model contact, force, slip, jam recovery or a stop. The replay provider is a
historical reader; a replayed success is not a current hardware result and
must never be used as a safety or readiness signal.

## 5. Before any hardware milestone

M5 requires a separate safety admission. At minimum:

1. The organization accepts the repository and the skill definition at the
   declared level.
2. The robot has a physical stop capability, or the operator explicitly accepts
   in writing that the software stop is not an e-stop and the platform has no
   brake or self-collision model.
3. The system gateway is the only motion path; lease, deadman, limits and stop
   latch are active and tested on the deployed build.
4. The cell is measured and the binding is calibrated; no mock fixture is used
   as a real envelope.
5. Each session has separate, explicit operator authorization (per-session
   operator authorization); CI, a script or an unattended run never authorizes
   motion.
6. Evidence is recorded per trial, including failures and unknown outcomes.
7. A failed place or insert is not reported as a success because the commands
   completed.

## 6. Review triggers

This document and the boundary tests must be reviewed when:

- a runtime node, DDS domain, gateway client or device access is proposed;
- a new provider kind claims hardware or replay evidence;
- a replay record is treated as a current execution or a success;
- a skill gains a task-success condition, retry policy or evaluation threshold;
- a schema is proposed as a cross-repository contract;
- a JCR identity, device limit or workspace value is copied from a device
  profile instead of referenced.

## Related

- [Architecture](ARCHITECTURE.md)
- [Skill model](SKILL_MODEL.md)
- [Provider contract](PROVIDER_CONTRACT.md)
- [`jcheng-system` safety](https://github.com/JCHENG-Robotics/jcheng-system/blob/main/docs/SAFETY.md)
- [`.github` hardware workflow](https://github.com/JCHENG-Robotics/.github/blob/main/docs/hardware-workflow.md)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
