"""Multi-version catalog: exact resolution, archived definitions and migration.

The archived 0.1.0 definitions are real historical documents, not copies of
the 0.2.0 contract. These tests prove that both versions coexist and that a
caller must select the version it means.
"""

from __future__ import annotations

from jcheng_skills.providers import run
from jcheng_skills.results import validate_result
from jcheng_skills.schema import validate_document

from conftest import enum, invocation, pose, scalar


def _run(catalog, skill_id: str, version: str, binding_id: str, document: dict) -> dict:
    skill = catalog.skill(skill_id, version)
    binding = catalog.binding(binding_id)
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries[binding_id]
    provider = catalog.provider_for(skill)
    result = run(skill, binding, profile, entry, document, provider)
    assert validate_document("skill_result", result, "<result>") == []
    assert validate_result(result, skill) == []
    return result


def _inv(skill_id: str, version: str, binding_id: str, inputs: dict) -> dict:
    return invocation(skill_id, binding_id, inputs, version=version)


def test_active_version_is_the_highest(catalog) -> None:
    assert catalog.skill("precision.align")["version"] == "0.2.0"
    assert catalog.skill("precision.align", "0.1.0")["version"] == "0.1.0"


def test_all_versions_are_loaded(catalog) -> None:
    assert len(catalog.skill_versions) == 15
    assert len(catalog.report.versions) == 15
    assert len(catalog.report.skills) == 10
    assert ("manipulation.pick", "0.1.0") in catalog.skill_versions
    assert ("manipulation.pick", "0.2.0") in catalog.skill_versions


def test_unknown_version_is_not_resolved(catalog) -> None:
    try:
        catalog.skill("precision.align", "9.9.9")
    except Exception as error:
        assert "9.9.9" in str(error)
    else:
        raise AssertionError("an unknown version must not resolve")


def test_archived_align_runs_the_pose_pair_contract(catalog) -> None:
    result = _run(
        catalog,
        "precision.align",
        "0.1.0",
        "binding.mock.armpi5",
        _inv(
            "precision.align",
            "0.1.0",
            "binding.mock.armpi5",
            {
                "current": pose(0.15, 0.0, 0.10),
                "target": pose(0.15, 0.0, 0.10),
                "position_tolerance_m": scalar(0.002),
                "yaw_tolerance_rad": scalar(0.01, "rad"),
            },
        ),
    )
    assert result["status"] == "simulated_success"
    assert set(result["outputs"]) == {"residual_m", "yaw_error_rad", "aligned"}
    assert result["outputs"]["aligned"] is True


def test_archived_align_failure_keeps_the_old_code(catalog) -> None:
    result = _run(
        catalog,
        "precision.align",
        "0.1.0",
        "binding.mock.armpi5",
        _inv(
            "precision.align",
            "0.1.0",
            "binding.mock.armpi5",
            {
                "current": pose(0.20, 0.0, 0.10),
                "target": pose(0.15, 0.0, 0.10),
                "position_tolerance_m": scalar(0.002),
                "yaw_tolerance_rad": scalar(0.01, "rad"),
            },
        ),
    )
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "alignment_residual_exceeded"


def test_archived_insert_runs_the_caller_supplied_clearance(catalog) -> None:
    result = _run(
        catalog,
        "precision.insert",
        "0.1.0",
        "binding.mock.piper6",
        _inv(
            "precision.insert",
            "0.1.0",
            "binding.mock.piper6",
            {
                "pre_insert": pose(0.15, 0.0, 0.10),
                "slot": pose(0.15, 0.0, 0.096),
                "insertion_depth_m": scalar(0.010),
                "max_depth_m": scalar(0.020),
                "clearance_m": scalar(0.001),
                "residual_m": scalar(0.0004),
            },
        ),
    )
    assert result["status"] == "simulated_success"
    assert set(result["outputs"]) == {"residual_margin_m", "depth_m", "predicted_contact"}


def test_archived_insert_jam_is_preserved(catalog) -> None:
    result = _run(
        catalog,
        "precision.insert",
        "0.1.0",
        "binding.mock.piper6",
        _inv(
            "precision.insert",
            "0.1.0",
            "binding.mock.piper6",
            {
                "pre_insert": pose(0.15, 0.0, 0.10),
                "slot": pose(0.15, 0.0, 0.096),
                "insertion_depth_m": scalar(0.010),
                "max_depth_m": scalar(0.020),
                "clearance_m": scalar(0.001),
                "residual_m": scalar(0.0012),
            },
        ),
    )
    assert result["status"] == "failed"
    assert result["failure"]["code"] == "insertion_clearance"


def test_archived_verify_insertion_is_depth_only(catalog) -> None:
    result = _run(
        catalog,
        "verification.verify_insertion",
        "0.1.0",
        "binding.mock.piper6",
        _inv(
            "verification.verify_insertion",
            "0.1.0",
            "binding.mock.piper6",
            {
                "measured_depth_m": scalar(0.0100),
                "expected_depth_m": scalar(0.0100),
                "tolerance_m": scalar(0.001),
                "measurement_source": enum("probe"),
            },
        ),
    )
    assert result["status"] == "simulated_success"
    assert result["outputs"]["verdict"] == "seated"
    assert result["outputs"]["error_m"] == 0.0


def test_archived_transport_has_no_retention_output(catalog) -> None:
    result = _run(
        catalog,
        "manipulation.transport",
        "0.1.0",
        "binding.mock.piper6",
        _inv(
            "manipulation.transport",
            "0.1.0",
            "binding.mock.piper6",
            {
                "start": pose(0.10, 0.05, 0.12),
                "goal": pose(0.20, 0.05, 0.12),
            },
        ),
    )
    assert result["status"] == "simulated_success"
    assert set(result["outputs"]) == {"midpoint", "path_length_m"}


def test_the_02_contract_rejects_the_01_inputs(catalog) -> None:
    result = _run(
        catalog,
        "precision.align",
        "0.2.0",
        "binding.mock.armpi5",
        _inv(
            "precision.align",
            "0.2.0",
            "binding.mock.armpi5",
            {
                "current": pose(0.15, 0.0, 0.10),
                "target": pose(0.15, 0.0, 0.10),
                "position_tolerance_m": scalar(0.002),
                "yaw_tolerance_rad": scalar(0.01, "rad"),
            },
        ),
    )
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_unknown"
