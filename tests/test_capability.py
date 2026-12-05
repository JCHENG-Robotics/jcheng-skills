"""Capability, measure and frame matching between skills and bindings."""

from __future__ import annotations

import copy

from jcheng_skills.capability import match
from jcheng_skills.registry import compatibility_report


def _codes(report) -> set[str]:
    return {finding.code for finding in report.findings}


def test_every_declared_pair_is_compatible(catalog) -> None:
    for binding_id, entry in catalog.binding_entries.items():
        for reference in entry["skills"]:
            report = compatibility_report(catalog, reference["id"], binding_id)
            assert report.ok, (binding_id, reference["id"], report.to_dict())
            assert report.simulated is True


def test_same_skill_declaration_binds_to_two_dof_classes(catalog) -> None:
    arm5 = compatibility_report(catalog, "manipulation.pick", "binding.mock.armpi5")
    arm6 = compatibility_report(catalog, "manipulation.pick", "binding.mock.piper6")
    assert arm5.ok and arm6.ok
    assert arm5.embodiment_ref == "JCR-MMR-001"
    assert arm6.embodiment_ref == "JCR-MMR-003"
    # The declaration is identical; only the binding and profile differ.
    assert arm5.skill_hash == arm6.skill_hash
    assert arm5.binding_hash != arm6.binding_hash


def test_arm_only_binding_rejects_grasp(catalog) -> None:
    report = compatibility_report(catalog, "manipulation.pick", "binding.mock.armpi_arm_only")
    assert not report.ok
    assert "role.missing" in _codes(report)


def test_arm_only_binding_rejects_insert(catalog) -> None:
    report = compatibility_report(catalog, "precision.insert", "binding.mock.armpi_arm_only")
    assert not report.ok
    assert "role.missing" in _codes(report)


def test_arm_only_binding_accepts_align(catalog) -> None:
    assert compatibility_report(catalog, "precision.align", "binding.mock.armpi_arm_only").ok


def test_measure_below_minimum_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = copy.deepcopy(catalog.profiles["mock.embodiment.armpi5"][0])
    gripper = next(item for item in profile["roles"] if item["name"] == "gripper")
    measure = next(item for item in gripper["measures"] if item["key"] == "gripper.aperture_max_m")
    measure["value"] = 0.01
    report = match(skill, binding, profile)
    assert not report.ok
    assert "measure.below_minimum" in _codes(report)


def test_measure_unit_mismatch_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = copy.deepcopy(catalog.profiles["mock.embodiment.armpi5"][0])
    arm = next(item for item in profile["roles"] if item["name"] == "arm")
    measure = next(item for item in arm["measures"] if item["key"] == "arm.reach_m")
    measure["unit"] = "mm"
    report = match(skill, binding, profile)
    assert not report.ok
    assert "measure.unit_mismatch" in _codes(report)


def test_missing_capability_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = copy.deepcopy(catalog.profiles["mock.embodiment.armpi5"][0])
    arm = next(item for item in profile["roles"] if item["name"] == "arm")
    arm["capabilities"] = ["arm.joint_feedback"]
    report = match(skill, binding, profile)
    assert not report.ok
    assert "capability.missing" in _codes(report)


def test_missing_frame_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = copy.deepcopy(catalog.binding("binding.mock.armpi5"))
    binding["frames"] = [{"skill_frame": "other", "embodiment_frame": "mock_cell"}]
    profile = catalog.profiles["mock.embodiment.armpi5"][0]
    report = match(skill, binding, profile)
    assert not report.ok
    assert "frame.missing" in _codes(report)


def test_workspace_frame_mismatch_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = copy.deepcopy(catalog.profiles["mock.embodiment.armpi5"][0])
    arm = next(item for item in profile["roles"] if item["name"] == "arm")
    arm["workspace"]["frame"] = "other_cell"
    report = match(skill, binding, profile)
    assert not report.ok
    assert "frame.workspace_mismatch" in _codes(report)


def test_embodiment_ref_mismatch_fails(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = copy.deepcopy(catalog.binding("binding.mock.armpi5"))
    binding["embodiment_ref"] = "JCR-MMR-003"
    profile = catalog.profiles["mock.embodiment.armpi5"][0]
    report = match(skill, binding, profile)
    assert not report.ok
    assert "profile.ref_mismatch" in _codes(report)


def test_match_is_deterministic(catalog) -> None:
    first = compatibility_report(catalog, "precision.insert", "binding.mock.piper6")
    second = compatibility_report(catalog, "precision.insert", "binding.mock.piper6")
    assert first.to_dict() == second.to_dict()
