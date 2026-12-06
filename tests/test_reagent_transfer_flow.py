"""Reference sequencing of the reagent_transfer skill chain.

This is a test harness, not a production orchestrator. It exercises the
consumer contract in the order a recipe would use: pick, verify grasp,
transport, verify retention, align, insert, verify insertion. The real
sequencing, branching and task-level recovery belong to ``jcheng-applications``
and the success conditions belong to ``jcheng-scenarios``.
"""

from __future__ import annotations

import time

from jcheng_skills.consumer import SkillConsumer

from conftest import ROOT, boolean, enum, invocation, pose, scalar

BINDING = "binding.mock.piper6"
SUCCESS = "simulated_success"


def _needle_points(offset: float = 0.0) -> dict:
    tray = [
        (0.150, -0.043, 0.100),
        (0.250, -0.043, 0.100),
        (0.250, 0.043, 0.100),
        (0.150, 0.043, 0.100),
        (0.200, 0.000, 0.100),
    ]
    slot = [(x + offset, y, z) for x, y, z in tray]
    return {
        "tray_points": {
            "type": "pose_list",
            "unit": "m",
            "frame": "cell",
            "value": [
                {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}
                for x, y, z in tray
            ],
        },
        "slot_points": {
            "type": "pose_list",
            "unit": "m",
            "frame": "cell",
            "value": [
                {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}
                for x, y, z in slot
            ],
        },
        "position_tolerance_m": scalar(0.002),
        "yaw_tolerance_rad": scalar(0.01, "rad"),
        "point_source": enum("operator_annotation"),
    }


def _call(consumer, skill, version, inputs, *, age_ms=40, valid=True, deadline=None, cancelled=None):
    document = invocation(skill, BINDING, inputs, version=version, age_ms=age_ms, valid=valid)
    return consumer.invoke_skill(
        skill, version, BINDING, document, deadline_s=deadline, cancelled=cancelled
    )


def run_flow(consumer: SkillConsumer, scenario: str = "normal") -> dict:
    """Run the reference sequence and return the final state and step traces."""

    steps: list[tuple[str, str]] = []

    pick = _call(
        consumer,
        "manipulation.pick",
        "0.2.0",
        {
            "target": pose(0.15 if scenario != "pick_fail" else 0.90, 0.0, 0.10),
            "grasp_width_m": scalar(0.086),
        },
        age_ms=900 if scenario == "stale" else 40,
        deadline=(time.monotonic() - 1.0) if scenario == "timeout" else None,
    )
    steps.append(("pick", pick["status"]))
    if pick["status"] != SUCCESS:
        final = "fail_closed" if pick["status"] == "unknown" else "operator_intervention"
        return {"final": final, "steps": steps, "last": pick}

    grasp = _call(
        consumer,
        "verification.verify_grasp",
        "0.1.0",
        {
            "closed_width_m": scalar(0.0471 if scenario == "grasp_fail" else 0.0581),
            "expected_closed_width_m": scalar(0.05825),
            "tolerance_m": scalar(0.00125),
            "measurement_source": enum("gripper_feedback"),
        },
    )
    steps.append(("verify_grasp", grasp["status"]))
    if grasp["status"] != SUCCESS:
        return {"final": "operator_intervention", "steps": steps, "last": grasp}

    transport = _call(
        consumer,
        "manipulation.transport",
        "0.2.0",
        {
            "start": pose(0.2094, 0.1288, 0.100),
            "goal": pose(0.2060, 0.0145, 0.100),
            "retention_source": enum(
                "unknown" if scenario == "transport_unknown" else "operator"
            ),
        },
        cancelled=(lambda: scenario == "cancel") if scenario == "cancel" else None,
    )
    steps.append(("transport", transport["status"]))
    if transport["status"] != SUCCESS:
        return {"final": "operator_intervention" if transport["status"] != "unknown" else "fail_closed", "steps": steps, "last": transport}

    retention = _call(
        consumer,
        "verification.verify_retention",
        "0.1.0",
        {
            "object_present_after_lift": enum(
                "unknown" if scenario == "retention_unknown" else "yes"
            ),
            "slip_detected": boolean(False),
            "observation_source": enum("inhand_vision"),
        },
    )
    steps.append(("verify_retention", retention["status"]))
    if retention["status"] != SUCCESS:
        return {"final": "fail_closed" if retention["status"] == "unknown" else "operator_intervention", "steps": steps, "last": retention}

    align = _call(
        consumer,
        "precision.align",
        "0.2.0",
        {
            **_needle_points(0.02 if scenario == "align_fail" else 0.0),
        },
    )
    steps.append(("align", align["status"]))
    if align["status"] != SUCCESS:
        return {"final": "operator_intervention", "steps": steps, "last": align}

    insert = _call(
        consumer,
        "precision.insert",
        "0.2.0",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.130 if scenario != "insert_reject" else 0.128),
            "slot_width_m": scalar(0.088 if scenario != "insert_reject" else 0.086),
            "object_length_m": scalar(0.128 if scenario != "insert_reject" else 0.130),
            "object_width_m": scalar(0.086 if scenario != "insert_reject" else 0.088),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
        },
    )
    steps.append(("insert", insert["status"]))
    if insert["status"] != SUCCESS:
        if insert["status"] == "rejected":
            retreat = _call(
                consumer,
                "recovery.retreat",
                "0.1.0",
                {
                    "current": pose(0.15, 0.0, 0.10),
                    "distance_m": scalar(0.05),
                    "direction": enum("-z"),
                },
            )
            steps.append(("retreat", retreat["status"]))
            return {"final": "authorized_retreat", "steps": steps, "last": retreat}
        return {"final": "fail_closed" if insert["status"] == "unknown" else "operator_intervention", "steps": steps, "last": insert}

    verification = _call(
        consumer,
        "verification.verify_insertion",
        "0.2.0",
        {
            "verification_mode": enum("side_contour"),
            "measurement_source": enum("side_view"),
            "contour_drop_px": scalar(44.0 if scenario == "insertion_fail" else 68.0, "count"),
            "seated_min_drop_px": scalar(54.0, "count"),
            "empty_max_drop_px": scalar(15.0, "count"),
        },
    )
    steps.append(("verify_insertion", verification["status"]))
    if verification["status"] != SUCCESS:
        return {"final": "operator_intervention", "steps": steps, "last": verification}
    return {"final": "complete", "steps": steps, "last": verification}


def test_normal_reference_flow_completes() -> None:
    outcome = run_flow(SkillConsumer(ROOT))
    assert outcome["final"] == "complete"
    assert outcome["steps"] == [
        ("pick", SUCCESS),
        ("verify_grasp", SUCCESS),
        ("transport", SUCCESS),
        ("verify_retention", SUCCESS),
        ("align", SUCCESS),
        ("insert", SUCCESS),
        ("verify_insertion", SUCCESS),
    ]


def test_pick_rejection_stops_the_chain() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "pick_fail")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"] == [("pick", "rejected")]


def test_grasp_failure_stops_before_transport() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "grasp_fail")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"] == [("pick", SUCCESS), ("verify_grasp", "failed")]


def test_transport_without_a_retention_source_is_stopped() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "transport_unknown")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"][-1] == ("transport", "rejected")


def test_retention_unknown_fails_closed() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "retention_unknown")
    assert outcome["final"] == "fail_closed"
    assert outcome["steps"][-1] == ("verify_retention", "unknown")


def test_align_failure_stops_before_insert() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "align_fail")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"][-1] == ("align", "failed")


def test_insert_rejection_takes_the_authorized_retreat() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "insert_reject")
    assert outcome["final"] == "authorized_retreat"
    assert outcome["steps"][-1] == ("retreat", SUCCESS)


def test_insertion_verification_failure_stops_the_chain() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "insertion_fail")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"][-1] == ("verify_insertion", "failed")


def test_stale_observation_stops_at_the_first_skill() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "stale")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"] == [("pick", "rejected")]
    assert outcome["last"]["failure"]["code"] == "observation_stale"


def test_timeout_is_fail_closed() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "timeout")
    assert outcome["final"] == "fail_closed"
    assert outcome["last"]["failure"]["code"] == "timeout"


def test_cancellation_propagates() -> None:
    outcome = run_flow(SkillConsumer(ROOT), "cancel")
    assert outcome["final"] == "operator_intervention"
    assert outcome["steps"][-1] == ("transport", "cancelled")


def test_traditional_chain_stops_at_insert_because_no_physical_outcome_is_observed() -> None:
    consumer = SkillConsumer(ROOT, provider_id="traditional.geometric")
    align = _call(consumer, "precision.align", "0.2.0", _needle_points())
    assert align["status"] == "succeeded"
    insert = _call(
        consumer,
        "precision.insert",
        "0.2.0",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.130),
            "slot_width_m": scalar(0.088),
            "object_length_m": scalar(0.128),
            "object_width_m": scalar(0.086),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
        },
    )
    assert insert["status"] == "unknown"
    assert insert["failure"]["code"] == "physical_outcome_not_observed"
    assert insert["outputs"]["admitted"] is True
