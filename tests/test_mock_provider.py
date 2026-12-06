"""Mock provider behaviour and invocation rejection paths."""

from __future__ import annotations

import copy

from jcheng_skills.providers import run
from jcheng_skills.results import validate_result
from jcheng_skills.schema import validate_document

from conftest import boolean, enum, invocation, load_invocation, pose, pose_list, scalar

ALL_SKILLS = [
    "manipulation.pick",
    "manipulation.transport",
    "manipulation.move_to_pose",
    "manipulation.place",
    "precision.align",
    "precision.insert",
    "verification.verify_insertion",
    "verification.verify_grasp",
    "verification.verify_retention",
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


def _inv(catalog, skill_id: str, binding_id: str, inputs: dict, **kwargs) -> dict:
    return invocation(skill_id, binding_id, inputs, version=catalog.skill(skill_id)["version"], **kwargs)


def _fit_points(offset: float = 0.0) -> dict:
    tray = [
        (0.150, -0.043, 0.100),
        (0.250, -0.043, 0.100),
        (0.250, 0.043, 0.100),
        (0.150, 0.043, 0.100),
        (0.200, 0.000, 0.100),
    ]
    slot = [(x + offset, y, z) for x, y, z in tray]
    return {"tray_points": pose_list(tray), "slot_points": pose_list(slot)}


def test_every_shipped_fixture_passes(catalog) -> None:
    pairs = [
        ("manipulation.pick", "binding.mock.armpi5", "pick_armpi5_small_object.yaml"),
        ("manipulation.pick", "binding.mock.piper6", "pick_piper6_wide_object.yaml"),
        ("manipulation.transport", "binding.mock.piper6", "transport_piper6_segment.yaml"),
        ("manipulation.move_to_pose", "binding.mock.piper6", "move_to_pose_piper6.yaml"),
        ("manipulation.place", "binding.mock.piper6", "place_piper6_target.yaml"),
        ("precision.align", "binding.mock.armpi5", "align_armpi5_inside_tolerance.yaml"),
        ("precision.insert", "binding.mock.piper6", "insert_piper6_clearance_ok.yaml"),
        ("verification.verify_insertion", "binding.mock.piper6", "verify_piper6_seated.yaml"),
        ("verification.verify_grasp", "binding.mock.piper6", "verify_grasp_piper6_close58.yaml"),
        ("verification.verify_retention", "binding.mock.piper6", "verify_retention_piper6_retained.yaml"),
        ("recovery.retreat", "binding.mock.armpi5", "retreat_armpi5_clear_contact.yaml"),
    ]
    for skill_id, binding_id, fixture in pairs:
        result = _run(catalog, skill_id, binding_id, load_invocation(fixture))
        assert result["status"] == "simulated_success", (skill_id, result)
        assert result["execution"] == "completed"
        assert result["physical"] == "simulated"
        assert result["evidence"]["simulated"] is True
        assert result["auto_retry"] is False


def test_every_skill_runs_on_both_full_arm_profiles(catalog) -> None:
    align = _fit_points()
    payloads = {
        "manipulation.pick": {"target": pose(0.15, 0.0, 0.10), "grasp_width_m": scalar(0.03)},
        "manipulation.transport": {
            "start": pose(0.10, 0.05, 0.12),
            "goal": pose(0.20, 0.05, 0.12),
            "retention_source": enum("operator"),
        },
        "manipulation.move_to_pose": {
            "current": pose(0.10, 0.0, 0.10),
            "target": pose(0.20, 0.05, 0.15),
            "position_tolerance_m": scalar(0.002),
            "orientation_tolerance_rad": scalar(0.02, "rad"),
            "motion_kind": enum("joint_trajectory"),
        },
        "manipulation.place": {
            "target": pose(0.18, 0.02, 0.06),
            "object_height_m": scalar(0.017),
            "release_mode": enum("open"),
        },
        "precision.align": {
            **align,
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("operator_annotation"),
        },
        "precision.insert": {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.130),
            "slot_width_m": scalar(0.088),
            "object_length_m": scalar(0.128),
            "object_width_m": scalar(0.086),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
        },
        "verification.verify_insertion": {
            "verification_mode": enum("depth"),
            "measurement_source": enum("depth_probe"),
            "measured_depth_m": scalar(0.0100),
            "expected_depth_m": scalar(0.0100),
            "tolerance_m": scalar(0.001),
        },
        "verification.verify_grasp": {
            "closed_width_m": scalar(0.030),
            "expected_closed_width_m": scalar(0.030),
            "tolerance_m": scalar(0.001),
            "measurement_source": enum("gripper_feedback"),
        },
        "verification.verify_retention": {
            "object_present_after_lift": enum("yes"),
            "slip_detected": boolean(False),
            "observation_source": enum("inhand_vision"),
        },
        "recovery.retreat": {
            "current": pose(0.15, 0.0, 0.10),
            "distance_m": scalar(0.05),
            "direction": enum("-x"),
        },
    }
    for binding_id in ("binding.mock.armpi5", "binding.mock.piper6"):
        for skill_id, inputs in payloads.items():
            result = _run(catalog, skill_id, binding_id, _inv(catalog, skill_id, binding_id, inputs))
            assert result["status"] == "simulated_success", (binding_id, skill_id, result)


def test_wide_object_is_rejected_on_the_small_aperture(catalog) -> None:
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(0.90, 0.0, 0.10), "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "target_out_of_workspace"


def test_stale_observation_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
        valid=False,
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "observation_invalid"


def test_wrong_unit_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": target, "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_frame"


def test_unknown_input_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03), "speed": scalar(0.5)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_unknown"


def test_missing_input_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": target, "grasp_width_m": scalar(0.03)},
    )
    result = _run(catalog, "manipulation.pick", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_value"


def test_align_outside_tolerance_fails(catalog) -> None:
    points = _fit_points(offset=0.02)
    document = _inv(
        catalog,
        "precision.align",
        "binding.mock.armpi5",
        {
            **points,
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("operator_annotation"),
        },
    )
    result = _run(catalog, "precision.align", "binding.mock.armpi5", document)
    assert result["status"] == "failed"
    assert result["physical"] == "not_verified"
    assert result["failure"]["code"] == "alignment_residual_exceeded"
    assert result["outputs"]["aligned"] is False


def test_align_unknown_provenance_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
        "precision.align",
        "binding.mock.armpi5",
        {
            **_fit_points(),
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("unknown"),
        },
    )
    result = _run(catalog, "precision.align", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "provenance_unknown"


def test_insert_jam_is_predicted(catalog) -> None:
    document = _inv(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        {
            "pre_insert": pose(0.1512, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.130),
            "slot_width_m": scalar(0.088),
            "object_length_m": scalar(0.128),
            "object_width_m": scalar(0.086),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
        },
    )
    result = _run(catalog, "precision.insert", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_clearance"


def test_insert_depth_bound_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.130),
            "slot_width_m": scalar(0.088),
            "object_length_m": scalar(0.128),
            "object_width_m": scalar(0.086),
            "insertion_depth_m": scalar(0.030),
            "max_depth_m": scalar(0.020),
        },
    )
    result = _run(catalog, "precision.insert", "binding.mock.piper6", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "insertion_depth_exceeded"


def test_insert_oversize_object_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        {
            "pre_insert": pose(0.15, 0.0, 0.10),
            "slot": pose(0.15, 0.0, 0.096),
            "slot_length_m": scalar(0.128),
            "slot_width_m": scalar(0.086),
            "object_length_m": scalar(0.130),
            "object_width_m": scalar(0.088),
            "insertion_depth_m": scalar(0.010),
            "max_depth_m": scalar(0.020),
        },
    )
    result = _run(catalog, "precision.insert", "binding.mock.piper6", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "insertion_geometry_invalid"


def test_verify_insertion_partial(catalog) -> None:
    document = _inv(
        catalog,
        "verification.verify_insertion",
        "binding.mock.piper6",
        {
            "verification_mode": enum("depth"),
            "measurement_source": enum("depth_probe"),
            "measured_depth_m": scalar(0.006),
            "expected_depth_m": scalar(0.010),
            "tolerance_m": scalar(0.001),
        },
    )
    result = _run(catalog, "verification.verify_insertion", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_not_verified"
    assert result["outputs"]["verdict"] == "partial_insertion"


def test_verify_insertion_side_contour_rim(catalog) -> None:
    document = _inv(
        catalog,
        "verification.verify_insertion",
        "binding.mock.piper6",
        {
            "verification_mode": enum("side_contour"),
            "measurement_source": enum("side_view"),
            "contour_drop_px": scalar(44.0, "count"),
            "seated_min_drop_px": scalar(54.0, "count"),
            "empty_max_drop_px": scalar(15.0, "count"),
        },
    )
    result = _run(catalog, "verification.verify_insertion", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_not_verified"
    assert result["outputs"]["verdict"] == "rim_blocked"
    assert result["outputs"]["lateral_assessed"] is False


def test_verify_insertion_side_contour_seated(catalog) -> None:
    document = _inv(
        catalog,
        "verification.verify_insertion",
        "binding.mock.piper6",
        {
            "verification_mode": enum("side_contour"),
            "measurement_source": enum("side_view"),
            "contour_drop_px": scalar(68.0, "count"),
            "seated_min_drop_px": scalar(54.0, "count"),
            "empty_max_drop_px": scalar(15.0, "count"),
        },
    )
    result = _run(catalog, "verification.verify_insertion", "binding.mock.piper6", document)
    assert result["status"] == "simulated_success"
    assert result["outputs"]["verdict"] == "seated"


def test_verify_grasp_out_of_band(catalog) -> None:
    document = _inv(
        catalog,
        "verification.verify_grasp",
        "binding.mock.piper6",
        {
            "closed_width_m": scalar(0.0471),
            "expected_closed_width_m": scalar(0.0581),
            "tolerance_m": scalar(0.00125),
            "measurement_source": enum("gripper_feedback"),
        },
    )
    result = _run(catalog, "verification.verify_grasp", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "grasp_not_verified"
    assert result["outputs"]["verdict"] == "failed"


def test_verify_retention_slip(catalog) -> None:
    document = _inv(
        catalog,
        "verification.verify_retention",
        "binding.mock.piper6",
        {
            "object_present_after_lift": enum("yes"),
            "slip_detected": boolean(True),
            "observation_source": enum("inhand_vision"),
        },
    )
    result = _run(catalog, "verification.verify_retention", "binding.mock.piper6", document)
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "slip_detected"


def test_retreat_outside_workspace_is_rejected(catalog) -> None:
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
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
    document = _inv(
        catalog,
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
    )
    result = run(skill, binding, profile, entry, document, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "provider_unsupported"


def test_optional_input_may_be_omitted(catalog) -> None:
    document = _inv(
        catalog,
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
