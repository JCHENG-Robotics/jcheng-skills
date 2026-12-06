"""The v2 profile proposal validates the candidate without admitting it."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "proposals" / "embodiment-profile.v2.schema.json"
PROFILE = ROOT / "profiles" / "embodiments" / "candidate.piper_x_cell.yaml"
BINDING = ROOT / "profiles" / "bindings" / "binding.candidate.piper_x_cell.yaml"
BINDING_SCHEMA = ROOT / "docs" / "proposals" / "embodiment-binding.v2.schema.json"
REGISTRY = ROOT / "registry" / "bindings.yaml"


def _profile() -> dict:
    return yaml.safe_load(PROFILE.read_text(encoding="utf-8"))


def test_candidate_validates_against_the_v2_draft() -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(_profile())


def test_candidate_keeps_measured_vendor_derived_and_unknown_apart() -> None:
    profile = _profile()
    measures = {
        measure["key"]: measure
        for role in profile["roles"]
        for measure in role["measures"]
    }
    assert measures["arm.reach_m"]["status"] == "vendor_declared"
    assert measures["arm.dof"]["status"] == "derived"
    assert measures["gripper.open_gap_m"]["status"] == "measured"
    assert measures["gripper.command_max_m"]["status"] == "unverified"
    assert profile["tools"][0]["status"] == "measured"
    assert profile["frames"]["cell_to_base"]["status"] == "measured"
    assert profile["frames"]["cell_to_base"]["verification"] == "Partially verified"
    assert profile["frames"]["wrist_handeye"]["calibration_id"].startswith("calib_")


def test_binding_validates_and_stays_not_admitted() -> None:
    schema = json.loads(BINDING_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    binding = yaml.safe_load(BINDING.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema).validate(binding)
    assert binding["admission"] == "not_admitted"
    assert binding["simulated"] is False
    assert binding["embodiment_profile"] == "candidate.embodiment.piper_x_cell"
    assert binding["frames"] == [
        {"skill_frame": "cell", "embodiment_frame": "cell"}
    ]


def test_every_fact_has_method_date_scope_and_evidence() -> None:
    profile = _profile()
    for role in profile["roles"]:
        for measure in role["measures"]:
            for key in ("source", "method", "measured_on", "scope", "evidence"):
                assert str(measure[key]).strip(), (measure["key"], key)
    for tool in profile["tools"]:
        for key in ("source", "method", "measured_on", "scope", "evidence"):
            assert str(tool[key]).strip(), (tool["id"], key)
    for name, frame in profile["frames"].items():
        for key in ("method", "measured_on", "scope", "evidence"):
            assert str(frame[key]).strip(), (name, key)


def test_candidate_stays_not_admitted_and_unregistered() -> None:
    profile = _profile()
    assert profile["schema_version"] == "jcheng.skill.embodiment_profile.v2"
    assert profile["admission"] == "not_admitted"
    assert profile["simulated"] is False
    registry = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    assert profile["id"] not in {entry["id"] for entry in registry["bindings"]}


def test_unknown_facts_cover_the_blocking_measurements() -> None:
    unknown = set(_profile()["unknown_facts"])
    for fact in (
        "arm.workspace_plane",
        "arm.joint_extremes",
        "gripper.command_to_mm",
        "tool.jaw_axis_and_tilt",
        "place.seating_metrology",
        "stop.latency",
    ):
        assert fact in unknown
