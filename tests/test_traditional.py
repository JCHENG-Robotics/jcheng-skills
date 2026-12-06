"""Traditional offline geometry: reference values, verdicts and boundaries."""

from __future__ import annotations

import math
from pathlib import Path

from jcheng_skills import replay
from jcheng_skills.provider_modules import module_for
from jcheng_skills.results import validate_result
from jcheng_skills.schema import validate_document

from conftest import ROOT, enum, invocation, load_invocation, pose, scalar


def _run(catalog, skill_id: str, binding_id: str, document: dict) -> dict:
    skill = catalog.skill(skill_id)
    binding = catalog.binding(binding_id)
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries[binding_id]
    provider = catalog.provider("traditional.geometric")
    result = module_for(provider).run(skill, binding, profile, entry, document, provider)
    assert validate_document("skill_result", result, "<result>") == []
    assert validate_result(result, skill) == []
    return result


def _inv(catalog, skill_id: str, binding_id: str, inputs: dict, **kwargs) -> dict:
    return invocation(skill_id, binding_id, inputs, version=catalog.skill(skill_id)["version"], **kwargs)


def _align_inputs(offset: float = 0.0, point_source: str = "operator_annotation") -> dict:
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
        "point_source": enum(point_source),
    }


def _insert_inputs(offset: float = 0.0, depth: float = 0.010) -> dict:
    return {
        "pre_insert": pose(0.15 + offset, 0.0, 0.10),
        "slot": pose(0.15, 0.0, 0.096),
        "slot_length_m": scalar(0.130),
        "slot_width_m": scalar(0.088),
        "object_length_m": scalar(0.128),
        "object_width_m": scalar(0.086),
        "insertion_depth_m": scalar(depth),
        "max_depth_m": scalar(0.020),
    }


def test_five_point_fit_matches_the_reference_values(catalog) -> None:
    record = replay.load_record(ROOT / "replay" / "records" / "rec.align.five-point-20261205.yaml")
    document = replay.reconstruct_invocation(record, "test.five-point")
    result = _run(catalog, "precision.align", "binding.mock.piper6", document)
    assert result["evidence"]["class"] == "offline"
    assert result["evidence"]["simulated"] is False
    assert result["status"] == "failed"
    assert result["physical"] == "not_verified"
    assert result["failure"]["code"] == "alignment_residual_exceeded"
    outputs = result["outputs"]
    assert math.isclose(outputs["dx_m"], -0.0009354621539824082, abs_tol=1e-12)
    assert math.isclose(outputs["dy_m"], -0.0019277101969924866, abs_tol=1e-12)
    assert math.isclose(outputs["yaw_error_rad"], math.radians(0.1854271345203813), abs_tol=1e-12)
    assert math.isclose(outputs["residual_max_m"], 0.005237462606556182, abs_tol=1e-12)
    assert outputs["aligned"] is False


def test_align_inside_tolerance_succeeds_without_hardware(catalog) -> None:
    result = _run(
        catalog,
        "precision.align",
        "binding.mock.armpi5",
        load_invocation("align_armpi5_inside_tolerance.yaml"),
    )
    assert result["status"] == "succeeded"
    assert result["physical"] == "verified"
    assert result["outputs"]["aligned"] is True
    assert result["outputs"]["point_source"] == "operator_annotation"
    assert "not a robot motion" in result["reason"]


def test_align_unknown_provenance_is_rejected(catalog) -> None:
    result = _run(
        catalog,
        "precision.align",
        "binding.mock.armpi5",
        _inv(catalog, "precision.align", "binding.mock.armpi5", _align_inputs(point_source="unknown")),
    )
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "provenance_unknown"


def test_insert_admission_never_claims_a_physical_success(catalog) -> None:
    result = _run(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        _inv(catalog, "precision.insert", "binding.mock.piper6", _insert_inputs()),
    )
    assert result["status"] == "unknown"
    assert result["execution"] == "completed"
    assert result["physical"] == "not_assessed"
    assert result["failure"]["code"] == "physical_outcome_not_observed"
    assert result["outputs"]["admitted"] is True
    assert math.isclose(result["outputs"]["clearance_m"], 0.001, abs_tol=1e-12)


def test_insert_contact_prediction_is_a_failure(catalog) -> None:
    result = _run(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        _inv(catalog, "precision.insert", "binding.mock.piper6", _insert_inputs(offset=0.0012)),
    )
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_clearance"
    assert result["outputs"]["admitted"] is False
    assert result["outputs"]["predicted_contact"] == "side"


def test_insert_depth_bound_is_a_validation_rejection(catalog) -> None:
    result = _run(
        catalog,
        "precision.insert",
        "binding.mock.piper6",
        _inv(catalog, "precision.insert", "binding.mock.piper6", _insert_inputs(depth=0.030)),
    )
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "insertion_depth_exceeded"


def test_verify_insertion_side_bands(catalog) -> None:
    cases = {68.0: ("seated", "succeeded"), 44.0: ("rim_blocked", "failed"), 24.0: ("rim_blocked", "failed"), 0.0: ("empty", "failed")}
    for drop, (verdict, status) in cases.items():
        result = _run(
            catalog,
            "verification.verify_insertion",
            "binding.mock.piper6",
            _inv(
                catalog,
                "verification.verify_insertion",
                "binding.mock.piper6",
                {
                    "verification_mode": enum("side_contour"),
                    "measurement_source": enum("side_view"),
                    "contour_drop_px": scalar(drop, "count"),
                    "seated_min_drop_px": scalar(54.0, "count"),
                    "empty_max_drop_px": scalar(15.0, "count"),
                },
            ),
        )
        assert result["status"] == status, (drop, result)
        assert result["outputs"]["verdict"] == verdict
        assert result["outputs"]["lateral_assessed"] is False


def test_verify_insertion_depth_partial(catalog) -> None:
    result = _run(
        catalog,
        "verification.verify_insertion",
        "binding.mock.piper6",
        _inv(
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
        ),
    )
    assert result["status"] == "failed"
    assert result["outputs"]["verdict"] == "partial_insertion"
    assert result["failure"]["code"] == "insertion_not_verified"


def test_verify_grasp_band(catalog) -> None:
    cases = {0.0581: "succeeded", 0.0541: "failed", 0.0471: "failed"}
    for width, status in cases.items():
        result = _run(
            catalog,
            "verification.verify_grasp",
            "binding.mock.piper6",
            _inv(
                catalog,
                "verification.verify_grasp",
                "binding.mock.piper6",
                {
                    "closed_width_m": scalar(width),
                    "expected_closed_width_m": scalar(0.05825),
                    "tolerance_m": scalar(0.00125),
                    "measurement_source": enum("gripper_feedback"),
                },
            ),
        )
        assert result["status"] == status, (width, result)
        assert result["evidence"]["class"] == "offline"


def test_traditional_provider_is_deterministic(catalog) -> None:
    document = load_invocation("verify_grasp_piper6_close58.yaml")
    first = _run(catalog, "verification.verify_grasp", "binding.mock.piper6", document)
    second = _run(catalog, "verification.verify_grasp", "binding.mock.piper6", document)
    assert first == second


def test_traditional_result_is_never_mock(catalog) -> None:
    result = _run(
        catalog,
        "verification.verify_grasp",
        "binding.mock.piper6",
        load_invocation("verify_grasp_piper6_close58.yaml"),
    )
    assert result["evidence"]["class"] == "offline"
    assert result["evidence"]["simulated"] is False
    assert result["status"] != "simulated_success"
