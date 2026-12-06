"""Skill result classification.

Two independent facts are recorded: what the execution layer reported and what
is known about the physical world. A completed command never becomes success on
its own, and a mock success has its own status so it cannot be read as a real
one.
"""

from __future__ import annotations

from typing import Any

#: Codes the offline engine itself can raise. A skill adds physical/execution
#: codes of its own; every provider-emitted code must be in one of the two sets.
CORE_FAILURE_CODES: dict[str, tuple[str, str]] = {
    "input_missing": ("validation", "a required input is missing"),
    "input_unknown": ("validation", "an input is not declared by the skill"),
    "input_type": ("validation", "an input has the wrong value type"),
    "input_unit": ("validation", "an input has the wrong physical unit"),
    "input_frame": ("validation", "an input has the wrong or an unmapped coordinate frame"),
    "input_value": ("validation", "an input value is outside its declared domain"),
    "observation_invalid": ("precondition", "the observation is not valid"),
    "observation_stale": ("precondition", "the observation exceeds the skill freshness bound"),
    "binding_unsupported": ("capability", "the binding does not declare this skill"),
    "provider_unsupported": ("capability", "the provider does not implement this skill"),
    "skill_not_implemented": ("capability", "the offline provider has no implementation for this skill"),
    "execution_failed": ("execution", "the execution layer reported a failure"),
    "execution_unknown": ("execution", "the execution layer reported an unknown outcome"),
    "timeout": ("timeout", "the invocation exceeded its timeout"),
    "cancelled_by_operator": ("cancel", "the invocation was cancelled"),
    "measurement_missing": ("precondition", "a required measurement is missing"),
    "provenance_unknown": ("precondition", "the measurement provenance is unknown"),
    "unsupported_verification_mode": ("validation", "the verification mode is not implemented"),
    "physical_outcome_not_observed": (
        "verification",
        "the offline assessment completed but no physical outcome was observed",
    ),
    "replay_record_invalid": ("validation", "the replay record is malformed"),
    "replay_integrity": ("validation", "the replay record or its dataset failed the hash check"),
    "replay_record_missing": ("validation", "the replay record is missing"),
    "replay_target_mismatch": ("validation", "the replay record targets another skill or binding"),
}

STATUS_VALUES = (
    "succeeded",
    "failed",
    "unknown",
    "rejected",
    "cancelled",
    "simulated_success",
    "replayed",
)
EXECUTION_VALUES = ("not_attempted", "completed", "failed", "unknown")
PHYSICAL_VALUES = ("not_assessed", "verified", "not_verified", "unknown", "simulated")


def taxonomy_codes(skill: dict) -> set[str]:
    return {entry["code"] for entry in skill["failure_taxonomy"]}


def known_codes(skill: dict) -> set[str]:
    return taxonomy_codes(skill) | set(CORE_FAILURE_CODES)


def status_for(execution: str, physical: str, simulated: bool) -> str:
    """Classify a result from execution and physical facts only."""

    if execution == "not_attempted":
        return "rejected"
    if execution == "unknown" or physical == "unknown":
        return "unknown"
    if execution == "failed":
        return "failed"
    if physical == "verified":
        if simulated:
            # A simulated provider may never claim a verified physical outcome.
            return "unknown"
        return "succeeded"
    if physical == "simulated":
        return "simulated_success" if simulated else "unknown"
    if physical == "not_verified":
        return "failed"
    return "unknown"


def build_result(
    skill: dict,
    binding: dict,
    invocation_id: str,
    execution: str,
    physical: str,
    failure: dict[str, str] | None,
    outputs: dict[str, Any],
    reason: str,
    simulated: bool = True,
    evidence_class: str | None = None,
    replay: dict[str, Any] | None = None,
) -> dict:
    """Build a result document and fail closed on an inconsistent combination."""

    if execution not in EXECUTION_VALUES or physical not in PHYSICAL_VALUES:
        raise ValueError(f"invalid execution/physical pair {execution!r}/{physical!r}")
    replayed = replay is not None
    if replayed:
        status = "replayed"
        if simulated or evidence_class != "replay":
            raise ValueError("a replayed result requires evidence class replay and no simulation")
        if execution != "not_attempted":
            raise ValueError("a replayed result never claims a new execution")
        if failure is not None:
            raise ValueError("a replayed result carries the recorded failure in the replay block")
    else:
        status = "cancelled" if failure and failure.get("stage") == "cancel" else status_for(
            execution, physical, simulated
        )
    if status in {"failed", "rejected", "unknown", "cancelled"} and failure is None:
        raise ValueError(f"status {status!r} requires a failure record")
    if status in {"succeeded", "simulated_success", "replayed"} and failure is not None:
        raise ValueError(f"status {status!r} must not carry a failure")
    if status == "succeeded":
        if simulated or execution != "completed" or physical != "verified":
            raise ValueError("succeeded requires completed execution and a non-simulated verified outcome")
    if status == "simulated_success":
        if not simulated or execution != "completed" or physical != "simulated":
            raise ValueError("simulated_success requires a simulated, completed, simulated-physical outcome")
    if status == "rejected" and execution != "not_attempted":
        raise ValueError("rejected requires execution not_attempted")
    if failure is not None and failure["code"] not in known_codes(skill):
        raise ValueError(f"failure code {failure['code']!r} is not declared by the skill or the engine")

    if evidence_class is None:
        evidence_class = "mock" if simulated else "offline"
    if evidence_class not in {"mock", "offline", "replay", "hardware"}:
        raise ValueError(f"unknown evidence class {evidence_class!r}")
    if simulated and evidence_class != "mock":
        raise ValueError("a simulated result requires the mock evidence class")

    document = {
        "schema_version": "jcheng.skill.result.v1",
        "invocation_id": invocation_id,
        "skill": {"id": skill["id"], "version": skill["version"]},
        "binding": {
            "id": binding["id"],
            "embodiment_ref": binding["embodiment_ref"],
            "simulated": bool(binding["simulated"]),
        },
        "status": status,
        "execution": execution,
        "physical": physical,
        "failure": failure,
        "outputs": outputs,
        "evidence": {
            "class": evidence_class,
            "simulated": simulated,
            "note": "Offline mock provider; no device, motion, gateway or hardware was used."
            if simulated
            else "Offline provider; no hardware was used.",
        },
        "auto_retry": False,
        "manual_recovery_required": status in {"failed", "unknown"},
        "reason": reason,
    }
    if replayed:
        document["replay"] = replay
    return document


def validate_result(document: dict, skill: dict | None = None) -> list[str]:
    """Return consistency problems for a result document."""

    problems: list[str] = []
    status = document.get("status")
    execution = document.get("execution")
    physical = document.get("physical")
    failure = document.get("failure")
    simulated = bool(document.get("evidence", {}).get("simulated"))
    binding_simulated = bool(document.get("binding", {}).get("simulated"))

    if status not in STATUS_VALUES:
        problems.append(f"unknown status {status!r}")
        return problems
    if execution not in EXECUTION_VALUES:
        problems.append(f"unknown execution {execution!r}")
    if physical not in PHYSICAL_VALUES:
        problems.append(f"unknown physical outcome {physical!r}")

    replay = document.get("replay")
    if status == "replayed":
        evidence_class = document.get("evidence", {}).get("class")
        if replay is None:
            problems.append("replayed requires a replay provenance block")
        if evidence_class != "replay":
            problems.append("replayed requires evidence class 'replay'")
        if simulated:
            problems.append("replayed is never simulated")
        if execution != "not_attempted":
            problems.append("replayed never claims a new execution")
        if failure is not None:
            problems.append("replayed carries the recorded failure in the replay block")
        if document.get("manual_recovery_required") is not False:
            problems.append("replayed does not require manual recovery for the historical outcome")
        if isinstance(replay, dict):
            origin = replay.get("origin_evidence_class")
            recorded_simulated = origin == "mock"
            recorded_status = replay.get("recorded_status")
            expected_recorded = status_for(
                replay.get("recorded_execution"), replay.get("recorded_physical"), recorded_simulated
            )
            if recorded_status != expected_recorded:
                problems.append(
                    f"recorded status {recorded_status!r} does not match its execution/physical "
                    f"classification {expected_recorded!r}"
                )
            if replay.get("recorded_status") in {"failed", "rejected", "unknown", "cancelled"}:
                if replay.get("recorded_failure") is None:
                    problems.append("a recorded non-success requires recorded_failure")
            elif replay.get("recorded_failure") is not None:
                problems.append("a recorded success must not carry recorded_failure")
    else:
        if replay is not None:
            problems.append("a replay block is only valid with status 'replayed'")
        expected = status_for(execution, physical, simulated)
        if status == "cancelled":
            if not failure or failure.get("stage") != "cancel":
                problems.append("cancelled requires failure.stage 'cancel'")
        elif expected != status:
            problems.append(f"status {status!r} does not match execution/physical classification {expected!r}")

    if status in {"failed", "rejected", "unknown", "cancelled"} and failure is None:
        problems.append(f"status {status!r} requires a failure record")
    if status in {"succeeded", "simulated_success"} and failure is not None:
        problems.append(f"status {status!r} must not carry a failure")

    if status == "succeeded":
        if simulated or execution != "completed" or physical != "verified":
            problems.append("succeeded requires a real, completed, verified outcome")
        if document.get("evidence", {}).get("class") == "mock":
            problems.append("a mock evidence class cannot support succeeded")
    if status == "simulated_success":
        if not simulated or not binding_simulated:
            problems.append("simulated_success requires simulated evidence and a simulated binding")
        if physical != "simulated" or execution != "completed":
            problems.append("simulated_success requires completed execution and physical 'simulated'")
    if status == "rejected" and execution != "not_attempted":
        problems.append("rejected requires execution not_attempted")

    if document.get("auto_retry") is not False:
        problems.append("auto_retry must be false; UNKNOWN is never retried automatically")
    if status == "unknown" and document.get("manual_recovery_required") is not True:
        problems.append("unknown requires manual_recovery_required: true")

    if failure is not None and skill is not None:
        if failure.get("code") not in known_codes(skill):
            problems.append(f"failure code {failure.get('code')!r} is not declared")

    if skill is not None:
        declared_outputs = {entry["name"] for entry in skill["outputs"]}
        outputs = document.get("outputs", {})
        unknown = set(outputs) - declared_outputs
        if unknown:
            problems.append(f"undeclared outputs: {sorted(unknown)}")
        if status in {"succeeded", "simulated_success"}:
            missing = declared_outputs - set(outputs)
            if missing:
                problems.append(f"successful result misses declared outputs: {sorted(missing)}")
    return problems
