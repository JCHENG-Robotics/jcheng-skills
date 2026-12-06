"""Invocation schema and pre-execution validation."""

from __future__ import annotations

import pytest

from jcheng_skills.errors import InvocationError
from jcheng_skills.schema import validate_document
from jcheng_skills.validation import prepare_invocation

from conftest import FIXTURES, enum, invocation, pose, scalar


def _fixtures() -> list[dict]:
    documents = []
    for path in sorted(FIXTURES.glob("*.yaml")):
        from jcheng_skills.loader import load_yaml

        documents.append(load_yaml(path))
    return documents


def test_every_shipped_invocation_validates() -> None:
    documents = _fixtures()
    assert len(documents) == 11
    for document in documents:
        assert validate_document("skill_invocation", document, "<fixture>") == []


def test_observation_boundary_is_inclusive(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    inputs = {"target": pose(), "grasp_width_m": scalar(0.03)}
    at_bound = invocation(
        "manipulation.pick", "binding.mock.armpi5", inputs, version=skill["version"], age_ms=500
    )
    prepare_invocation(skill, binding, profile, entry, at_bound, provider)
    over = invocation(
        "manipulation.pick", "binding.mock.armpi5", inputs, version=skill["version"], age_ms=501
    )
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
        version="9.9.9",
    )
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
        version=skill["version"],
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
        version=skill["version"],
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"


def test_pose_list_length_is_enforced(catalog) -> None:
    skill = catalog.skill("precision.align")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    short = [[0.15, -0.04, 0.1], [0.25, -0.04, 0.1], [0.25, 0.04, 0.1], [0.20, 0.0, 0.1]]
    document = invocation(
        "precision.align",
        "binding.mock.armpi5",
        {
            "tray_points": {
                "type": "pose_list",
                "unit": "m",
                "frame": "cell",
                "value": [
                    {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}
                    for x, y, z in short
                ],
            },
            "slot_points": {
                "type": "pose_list",
                "unit": "m",
                "frame": "cell",
                "value": [
                    {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}
                    for x, y, z in short
                ],
            },
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("operator_annotation"),
        },
        version=skill["version"],
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"


def test_pose_list_element_type_is_enforced(catalog) -> None:
    skill = catalog.skill("precision.align")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    document = invocation(
        "precision.align",
        "binding.mock.armpi5",
        {
            "tray_points": {"type": "pose_list", "unit": "m", "frame": "cell", "value": [1, 2, 3, 4, 5]},
            "slot_points": {"type": "pose_list", "unit": "m", "frame": "cell", "value": [1, 2, 3, 4, 5]},
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("operator_annotation"),
        },
        version=skill["version"],
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"


def test_non_finite_scalar_is_rejected(catalog) -> None:
    skill = catalog.skill("manipulation.pick")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    document = invocation(
        "manipulation.pick",
        "binding.mock.armpi5",
        {"target": pose(), "grasp_width_m": {"type": "scalar", "unit": "m", "value": float("nan")}},
        version=skill["version"],
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"


def test_non_finite_pose_list_component_is_rejected(catalog) -> None:
    skill = catalog.skill("precision.align")
    binding = catalog.binding("binding.mock.armpi5")
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries["binding.mock.armpi5"]
    provider = catalog.provider_for(skill)
    points = [
        {"x": 0.15, "y": -0.04, "z": 0.1, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
        {"x": 0.25, "y": -0.04, "z": 0.1, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
        {"x": 0.25, "y": 0.04, "z": 0.1, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
        {"x": float("inf"), "y": 0.04, "z": 0.1, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
        {"x": 0.2, "y": 0.0, "z": 0.1, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
    ]
    document = invocation(
        "precision.align",
        "binding.mock.armpi5",
        {
            "tray_points": {"type": "pose_list", "unit": "m", "frame": "cell", "value": points},
            "slot_points": {"type": "pose_list", "unit": "m", "frame": "cell", "value": points},
            "position_tolerance_m": scalar(0.002),
            "yaw_tolerance_rad": scalar(0.01, "rad"),
            "point_source": enum("operator_annotation"),
        },
        version=skill["version"],
    )
    with pytest.raises(InvocationError) as error:
        prepare_invocation(skill, binding, profile, entry, document, provider)
    assert error.value.code == "input_value"

