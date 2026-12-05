"""Invocation schema and pre-execution validation."""

from __future__ import annotations

import pytest

from jcheng_skills.errors import InvocationError
from jcheng_skills.schema import validate_document
from jcheng_skills.validation import prepare_invocation

from conftest import FIXTURES, invocation, pose, scalar


def _fixtures() -> list[dict]:
    documents = []
    for path in sorted(FIXTURES.glob("*.yaml")):
        from jcheng_skills.loader import load_yaml

        documents.append(load_yaml(path))
    return documents


def test_every_shipped_invocation_validates() -> None:
    documents = _fixtures()
    assert len(documents) == 7
    for document in documents:
        assert validate_document("skill_invocation", document, "<fixture>") == []


def test_observation_boundary_is_inclusive(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    inputs = {"target": pose(), "grasp_width_m": scalar(0.03)}
    at_bound = invocation("manipulation.pick", "binding.mock.armpi5", inputs, age_ms=500)
    prepare_invocation(skill, binding, profile, entry, at_bound, provider)
    over = invocation("manipulation.pick", "binding.mock.armpi5", inputs, age_ms=501)
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, over, provider)
    assert error.value.code == "observation_stale"


def test_skill_version_mismatch_is_rejected(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": scalar(0.03)},
    )
    document["skill"]["version"] = "0.2.0"
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"


def test_type_mismatch_is_rejected(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": {"type": "enum", "unit": "enum", "value": "wide"}},
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_type"


def test_enum_domain_is_enforced(catalog) -> None:
    skill = catalog.skill("recovery.retreat")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    document = invocation(
        "recovery.retreat",
        "binding.mock.armpi5",
        {
            "current": pose(),
            "distance_m": scalar(0.05),
            "direction": {"type": "enum", "unit": "enum", "value": "+w"},
        },
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"
