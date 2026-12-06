"""Applications-facing consumer port: resolution, fail-closed paths and timeout."""

from __future__ import annotations

import time

import pytest

from jcheng_skills.consumer import SkillConsumer, SkillResolutionError

from conftest import ROOT, boolean, enum, invocation, load_invocation, pose, scalar


def _align_invocation() -> dict:
    return load_invocation("align_armpi5_inside_tolerance.yaml")


def test_resolve_happy_path() -> None:
    consumer = SkillConsumer(ROOT)
    resolved = consumer.resolve("precision.align", "0.2.0", "binding.mock.armpi5")
    assert resolved.skill["id"] == "precision.align"
    assert resolved.binding["id"] == "binding.mock.armpi5"
    assert resolved.provider["id"] == "mock.geometric"


def test_resolve_exact_archived_version() -> None:
    consumer = SkillConsumer(ROOT)
    resolved = consumer.resolve("precision.align", "0.1.0", "binding.mock.armpi5")
    assert resolved.skill["version"] == "0.1.0"


def test_resolve_rejects_an_unknown_version() -> None:
    consumer = SkillConsumer(ROOT)
    with pytest.raises(SkillResolutionError):
        consumer.resolve("precision.align", "9.9.9", "binding.mock.armpi5")


def test_resolve_rejects_a_binding_that_does_not_declare_the_skill() -> None:
    consumer = SkillConsumer(ROOT)
    with pytest.raises(SkillResolutionError):
        consumer.resolve("manipulation.pick", "0.2.0", "binding.mock.armpi_arm_only")


def test_invoke_mock_alignment() -> None:
    consumer = SkillConsumer(ROOT)
    result = consumer.invoke_skill("precision.align", "0.2.0", "binding.mock.armpi5", _align_invocation())
    assert result["status"] == "simulated_success"
    assert result["evidence"]["class"] == "mock"


def test_invoke_traditional_alignment_is_succeeded() -> None:
    consumer = SkillConsumer(ROOT, provider_id="traditional.geometric")
    result = consumer.invoke_skill("precision.align", "0.2.0", "binding.mock.armpi5", _align_invocation())
    assert result["status"] == "succeeded"
    assert result["evidence"]["class"] == "offline"
    assert result["physical"] == "verified"


def test_missing_input_is_a_rejected_result() -> None:
    consumer = SkillConsumer(ROOT)
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose()},
        version="0.2.0",
    )
    result = consumer.invoke_skill("manipulation.pick", "0.2.0", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_missing"


def test_schema_invalid_invocation_is_rejected_before_a_provider_runs() -> None:
    consumer = SkillConsumer(ROOT)
    document = invocation("manipulation.pick", "binding.mock.armpi5", {}, version="0.2.0")
    result = consumer.invoke_skill("manipulation.pick", "0.2.0", "binding.mock.armpi5", document)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "input_value"


def test_expired_deadline_is_an_unknown_result() -> None:
    consumer = SkillConsumer(ROOT)
    resolved = consumer.resolve("precision.align", "0.2.0", "binding.mock.armpi5")
    result = consumer.invoke(resolved, _align_invocation(), deadline_s=time.monotonic() - 1.0)
    assert result["status"] == "unknown"
    assert result["failure"]["code"] == "timeout"
    assert result["auto_retry"] is False


def test_cancellation_before_the_call_is_a_cancelled_result() -> None:
    consumer = SkillConsumer(ROOT)
    resolved = consumer.resolve("precision.align", "0.2.0", "binding.mock.armpi5")
    result = consumer.invoke(resolved, _align_invocation(), cancelled=lambda: True)
    assert result["status"] == "cancelled"
    assert result["failure"]["code"] == "cancelled_by_operator"


def test_cancellation_after_the_call_is_a_cancelled_result() -> None:
    consumer = SkillConsumer(ROOT)
    resolved = consumer.resolve("precision.align", "0.2.0", "binding.mock.armpi5")
    calls = {"count": 0}

    def cancelled() -> bool:
        calls["count"] += 1
        return calls["count"] > 1

    result = consumer.invoke(resolved, _align_invocation(), cancelled=cancelled)
    assert result["status"] == "cancelled"


def test_unknown_provider_result_stays_unknown() -> None:
    consumer = SkillConsumer(ROOT)
    document = invocation(
        "verification.verify_retention",
        "binding.mock.piper6",
        {
            "retention_state": enum("UNKNOWN"),
            "slip_assessed": boolean(False),
            "observation_source": enum("inhand_vision"),
        },
        version="0.2.0",
    )
    result = consumer.invoke_skill(
        "verification.verify_retention", "0.2.0", "binding.mock.piper6", document
    )
    assert result["status"] == "unknown"
    assert result["manual_recovery_required"] is True
    assert result["auto_retry"] is False
