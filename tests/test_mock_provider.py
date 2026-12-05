"""Mock provider behaviour and invocation rejection paths."""

from __future__ import annotations

import copy

import pytest

from jcheng_skills.providers import run
from jcheng_skills.results import validate_result
from jcheng_skills.schema import validate_document

from conftest import enum, invocation, load_invocation, pose, scalar

ALL_SKILLS = [
    "manipulation.pick",
    "manipulation.transport",
    "precision.align",
    "precision.insert",
    "verification.verify_insertion",
    "recovery.retreat",
]


def _run(catalog, skill_id: str, binding_id: str, document: dict) -> dict:
    skill = catalog.skill(skill_id)
    binding = catalog.binding(binding_id)
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries[binding_id]
    provider = catalog.provider_for(skill)
    result = run(skill, binding, profile, entry, document, provider)
    assert validate_document("skill_result", result, "<result>") == []
    assert validate_result(result, skill) == []
    return result


def test_every_shipped_fixture_passes(catalog) -> None:
    pairs = [
        ("manipulation.pick", "binding.mock.armpi5", "pick_armpi5_small_object.yaml"),
        ("manipulation.pick", "binding.mock.piper6", "pick_piper6_wide_object.yaml"),
        ("manipulation.transport", "binding.mock.piper6", "transport_piper6_segment.yaml"),
        ("precision.align", "binding.mock.armpi5", "align_armpi5_inside_tolerance.yaml"),
        ("precision.insert", "binding.mock.piper6", "insert_piper6_clearance_ok.yaml"),
        ("verification.verify_insertion", "binding.mock.piper6", "verify_piper6_seated.yaml"),
        ("recovery.retreat", "binding.mock.armpi5", "retreat_armpi5_clear_contact.yaml"),
    ]
    for skill_id, binding_id, fixture in pairs:
        result = _run(catalog, skill_id, binding_id, load_invocation(fixture))
        assert result["status"] == "simulated_success", (skill_id, result)
        assert result["execution"] == "completed"
        assert result["physical"] == "simulated"
        assert result["evidence"]["simulated"] is True
        assert result["auto_retry"] is False


def test_every_skill_runs_on_both_arm_profiles(catalog) -> None:
    payloads = {
        "manipulation.pick": {"target": pose(0.15, 0.0, 0.10), "grasp_width_m": scalar(0.03)},
        "manipulation.transport": {"start": pose(0.10, 0.05, 0.12), "goal": pose(0.20, 0.05, 0.12)},
        "precision.align": {
            "current": pose(0.15, 0.0, 0.10),
            "target": pose(0.15, 0.0, 0.10),
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
        },
        "precision.insert": {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
            "clearance_m": scalar(0.001),
            "residual_m": scalar(0.0004),
        },
        "verification.verify_insertion": {
            "measured_depth_m": scalar(0.0100),
            "expected_depth_m": scalar(0.0100),
            "tolerance_m": scalar(0.001),
            "measurement_source": enum("side_view"),
        },
        "recovery.retreat": {
            "current": pose(0.15, 0.0, 0.10),
            "distance_m": scalar(0.05),
            "direction": enum("-x"),
        },
    }
    for binding_id in ("binding.mock.armpi5", "binding.mock.piper6"):
        for skill_id, inputs in payloads.items():
            result = _run(catalog, skill_id, binding_id, invocation(skill_id, binding_id, inputs))
            assert result["status"] == "simulated_success", (binding_id, skill_id, result)


def test_wide_object_is_rejected_on_the_small_aperture(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(0.15, 0.0, 0.10), "grasp_width_m": scalar(0.086)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["execution"] == "not_attempted"
    assert result["physical"] == "not_assessed"
    assert result["failure"]["code"] == "grasp_width_out_of_range"


def test_target_outside_workspace_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(0.90, 0.0, 0.10), "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "target_out_of_workspace"


def test_stale_observation_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
        age_ms=900,
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "observation_stale"
    assert result["failure"]["stage"] == "precondition"


def test_invalid_observation_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
        valid=False,
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "observation_invalid"


def test_wrong_unit_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(30.0, "mm")},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_unit"


def test_wrong_frame_is_rejected(catalog) -> None:
    target = pose()
    target["frame"] = "robot_base"
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": target, "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_frame"


def test_unknown_input_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03), "speed": scalar(0.5)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_unknown"


def test_missing_input_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose()},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_missing"


def test_invalid_quaternion_is_rejected(catalog) -> None:
    target = pose()
    target["value"]["qw"] = 2.0
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": target, "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_value"


def test_align_outside_tolerance_fails(catalog) -> None:
    document = invocation(
        "precision.align",
        "binding.mock.armpi5",
        {
            "current": pose(0.20, 0.0, 0.10),
            "target": pose(0.15, 0.0, 0.10),
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
        },
    )
    result = _run(catalog, "precision.align", "binding.mock.armpi5", document)
    assert result["status"] == "failed"
    assert result["physical"] == "not_verified"
    assert result["failure"]["code"] == "alignment_residual_exceeded"
    assert result["outputs"]["aligned"] is False


def test_insert_jam_is_predicted(catalog) -> None:
    document = invocation(
        "precision.insert",
        "binding.mock.piper6",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
            "clearance_m": scalar(0.001),
            "residual_m": scalar(0.0012),
        },
    )
    result = _run(catalog, "precision.insert", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_clearance"


def test_insert_depth_bound_is_enforced(catalog) -> None:
    document = invocation(
        "precision.insert",
        "binding.mock.piper6",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "insertion_depth_m": scalar(0.030),
            "max_depth_m": scalar(0.020),
            "clearance_m": scalar(0.001),
            "residual_m": scalar(0.0004),
        },
    )
    result = _run(catalog, "precision.insert", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_depth_exceeded"


def test_verify_insertion_not_seated(catalog) -> None:
    document = invocation(
        "verification.verify_insertion",
        "binding.mock.piper6",
        {
            "measured_depth_m": scalar(0.006),
            "expected_depth_m": scalar(0.010),
            "tolerance_m": scalar(0.001),
            "measurement_source": enum("side_view"),
        },
    )
    result = _run(catalog, "verification.verify_insertion", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_not_verified"
    assert result["outputs"]["verdict"] == "not_seated"


def test_retreat_outside_workspace_is_rejected(catalog) -> None:
    document = invocation(
        "recovery.retreat",
        "binding.mock.armpi5",
        {
            "current": pose(0.15, 0.0, 0.10),
            "distance_m": scalar(0.50),
            "direction": enum("-x"),
        },
    )
    result = _run(catalog, "recovery.retreat", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "retreat_out_of_workspace"


def test_binding_mismatch_is_rejected(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.piper6",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_value"


def test_provider_without_the_skill_is_rejected(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = copy.deepcopy(catalog.provider_for(skill))
    provider["supported_skills"] = [item for item in provider["supported_skills"] if item != skill["id"]]
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
    )
    result = run(skill, binding, profile, entry, document, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "provider_unsupported"


def test_optional_input_may_be_omitted(catalog) -> None:
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "simulated_success"


def test_mock_result_is_deterministic(catalog) -> None:
    document = load_invocation("pick_armpi5_small_object.yaml")
    first = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    second = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert first == second


def test_no_mock_result_is_ever_a_real_success(catalog) -> None:
    document = load_invocation("pick_armpi5_small_object.yaml")
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] != "succeeded"
    assert result["evidence"]["class"] == "mock"
    assert result["physical"] != "verified"
