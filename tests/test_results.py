"""Result classification: execution success is not physical success."""

from __future__ import annotations

import copy

import pytest

from jcheng_skills.results import (
    CORE_FAILURE_CODES,
    build_result,
    known_codes,
    status_for,
    taxonomy_codes,
    validate_result,
)


@pytest.mark.parametrize(
    ("execution", "physical", "simulated", "expected"),
    [
        ("not_attempted", "not_assessed", True, "rejected"),
        ("completed", "verified", False, "succeeded"),
        ("completed", "verified", True, "unknown"),
        ("completed", "simulated", True, "simulated_success"),
        ("completed", "simulated", False, "unknown"),
        ("completed", "not_verified", True, "failed"),
        ("completed", "not_assessed", True, "unknown"),
        ("failed", "not_verified", True, "failed"),
        ("unknown", "unknown", True, "unknown"),
    ],
)
def test_classification_matrix(execution, physical, simulated, expected) -> None:
    assert status_for(execution, physical, simulated) == expected


def test_mock_provider_cannot_build_a_real_success(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    with pytest.raises(ValueError):
        build_result(
            skill,
            binding,
            "test.invocation",
            "completed",
            "verified",
            None,
            {},
            "not allowed",
            simulated=True,
        )


def test_unknown_result_never_retries(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    result = build_result(
        skill,
        binding,
        "test.invocation",
        "unknown",
        "unknown",
        {"code": "execution_unknown", "stage": "execution", "message": "no measured state"},
        {},
        "unknown",
        simulated=True,
    )
    assert result["status"] == "unknown"
    assert result["auto_retry"] is False
    assert result["manual_recovery_required"] is True
    assert validate_result(result, skill) == []


def test_unknown_with_auto_retry_is_rejected(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    result = build_result(
        skill,
        binding,
        "test.invocation",
        "unknown",
        "unknown",
        {"code": "execution_unknown", "stage": "execution", "message": "unknown"},
        {},
        "unknown",
        simulated=True,
    )
    result["auto_retry"] = True
    assert any("auto_retry" in problem for problem in validate_result(result))


def test_success_requires_physical_verification(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    result = build_result(
        skill,
        binding,
        "test.invocation",
        "completed",
        "simulated",
        None,
        {"target": {}, "grasp_width_m": 0.03, "grasp_state": "closed"},
        "mock",
        simulated=True,
    )
    result["status"] = "succeeded"
    problems = validate_result(result, skill)
    assert any("succeeded" in problem for problem in problems)


def test_rejected_result_must_not_have_executed(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    result = build_result(
        skill,
        binding,
        "test.invocation",
        "not_attempted",
        "not_assessed",
        {"code": "observation_stale", "stage": "precondition", "message": "stale"},
        {},
        "rejected",
        simulated=True,
    )
    assert result["status"] == "rejected"
    result["execution"] = "completed"
    assert validate_result(result, skill)


def test_undeclared_failure_code_is_refused(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    with pytest.raises(ValueError):
        build_result(
            skill,
            binding,
            "test.invocation",
            "completed",
            "not_verified",
            {"code": "not_in_taxonomy", "stage": "verification", "message": "bad"},
            {},
            "bad",
            simulated=True,
        )


def test_failure_taxonomy_codes_are_flat_and_complete(catalog) -> None:
    for skill in catalog.skills.values():
        document = skill[0]
        codes = taxonomy_codes(document)
        assert codes
        assert all("." not in code for code in codes)
        assert CORE_FAILURE_CODES.keys() <= known_codes(document)


def test_evidence_class_is_never_mock_for_a_real_success(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    result = build_result(
        skill,
        binding,
        "test.invocation",
        "completed",
        "verified",
        None,
        {"target": {}, "grasp_width_m": 0.03, "grasp_state": "closed"},
        "offline verification",
        simulated=False,
    )
    assert result["status"] == "succeeded"
    assert result["evidence"]["class"] == "offline"
    assert validate_result(result, skill) == []
    tampered = copy.deepcopy(result)
    tampered["evidence"]["class"] = "mock"
    assert validate_result(tampered, skill)
