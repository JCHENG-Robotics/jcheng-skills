"""Cross-embodiment compatibility: contract reuse and explicit rejection."""

from __future__ import annotations

import pytest

from jcheng_skills.consumer import SkillConsumer, SkillResolutionError
from jcheng_skills.registry import compatibility_report

from conftest import ROOT

GRIPPER_SKILLS = {
    "manipulation.pick",
    "manipulation.transport",
    "manipulation.place",
    "precision.insert",
}
ARM_ONLY_SKILLS = {
    "manipulation.move_to_pose",
    "precision.align",
    "verification.verify_insertion",
    "verification.verify_grasp",
    "verification.verify_retention",
    "recovery.retreat",
}
ALL_SKILLS = GRIPPER_SKILLS | ARM_ONLY_SKILLS


def test_every_skill_binds_unchanged_to_both_full_profiles(catalog) -> None:
    for skill_id in ALL_SKILLS:
        for binding_id in ("binding.mock.armpi5", "binding.mock.piper6"):
            report = compatibility_report(catalog, skill_id, binding_id)
            assert report.ok, (skill_id, binding_id, report.to_dict())
            assert report.simulated is True


def test_arm_only_binding_declares_exactly_the_arm_skills(catalog) -> None:
    entry = catalog.binding_entries["binding.mock.armpi_arm_only"]
    declared = {item["id"] for item in entry["skills"]}
    assert declared == ARM_ONLY_SKILLS
    assert declared.isdisjoint(GRIPPER_SKILLS)


def test_arm_only_binding_compatibility_passes_for_arm_skills(catalog) -> None:
    for skill_id in ARM_ONLY_SKILLS:
        report = compatibility_report(catalog, skill_id, "binding.mock.armpi_arm_only")
        assert report.ok, (skill_id, report.to_dict())


def test_consumer_rejects_gripper_skills_on_the_arm_only_binding() -> None:
    consumer = SkillConsumer(ROOT)
    for skill_id in GRIPPER_SKILLS:
        version = consumer.resolve(
            skill_id,
            consumer.catalog().skills[skill_id][0]["version"],
            "binding.mock.piper6",
        ).skill["version"]
        with pytest.raises(SkillResolutionError):
            consumer.resolve(skill_id, version, "binding.mock.armpi_arm_only")


def test_provider_support_differs_by_kind(catalog) -> None:
    mock = catalog.providers["mock.geometric"]
    traditional = catalog.providers["traditional.geometric"]
    replay = catalog.providers["replay.recorded"]
    assert set(mock["supported_skills"]) == ALL_SKILLS
    assert set(traditional["supported_skills"]) == {
        "precision.align",
        "precision.insert",
        "verification.verify_insertion",
        "verification.verify_grasp",
        "verification.verify_retention",
    }
    assert set(replay["supported_skills"]) == ALL_SKILLS
    for skill, _ in catalog.skills.values():
        assert skill["providers"]["implemented"]
        for provider_id in skill["providers"]["implemented"]:
            assert skill["id"] in catalog.providers[provider_id]["supported_skills"]


def test_mock_profiles_are_fixtures_not_device_facts(catalog) -> None:
    for profile_id in ("mock.embodiment.armpi5", "mock.embodiment.piper6"):
        profile = catalog.profiles[profile_id][0]
        assert profile["simulated"] is True
        assert profile["verification"] == "Unverified"
        assert profile["provenance"]["kind"] == "mock_fixture"
        assert "not device facts" in profile["provenance"]["note"]


def test_mock_profiles_use_registered_jcr_names(catalog) -> None:
    assert catalog.profiles["mock.embodiment.armpi5"][0]["embodiment_ref"] == "JCR-MMR-001"
    assert catalog.profiles["mock.embodiment.piper6"][0]["embodiment_ref"] == "JCR-MMR-003"


def test_arm_only_binding_is_not_a_second_device(catalog) -> None:
    binding = catalog.binding("binding.mock.armpi_arm_only")
    assert binding["embodiment_profile"] == "mock.embodiment.armpi5"
    assert binding["simulated"] is True
    assert "not a second device" in binding["notes"]
