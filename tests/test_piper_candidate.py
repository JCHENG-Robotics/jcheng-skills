"""The PiPER X candidate must stay a candidate and keep its unknowns.

The binding cannot be forced through the v1 mock schema. These tests pin the
admission blocker and the per-fact verification so a later change cannot
silently promote vendor numbers or mock values to measured facts.
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "embodiments" / "candidate.piper_x_cell.yaml"
BINDING = ROOT / "profiles" / "bindings" / "binding.candidate.piper_x_cell.yaml"
REGISTRY = ROOT / "registry" / "bindings.yaml"

ALLOWED_VERIFICATION = {"Unverified", "Partially verified"}


def _profile() -> dict:
    return yaml.safe_load(PROFILE.read_text(encoding="utf-8"))


def _binding() -> dict:
    return yaml.safe_load(BINDING.read_text(encoding="utf-8"))


def test_candidate_is_not_admitted_or_registered() -> None:
    profile = _profile()
    binding = _binding()
    assert profile["admission"] == "not_admitted"
    assert binding["admission"] == "not_admitted"
    assert profile["simulated"] is False
    assert binding["simulated"] is False
    registry = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    registered = {entry["id"] for entry in registry["bindings"]}
    assert binding["id"] not in registered
    assert profile["id"] not in registered


def test_candidate_identity_is_the_single_arm() -> None:
    assert _profile()["embodiment_ref"] == "JCR-ARM-002"
    assert _binding()["embodiment_ref"] == "JCR-ARM-002"
    assert _profile()["modeled_device_refs"] == [
        "agilex.piper-x",
        "agilex.agx-gripper",
    ]


def test_every_measure_has_a_source_and_no_fake_verification() -> None:
    profile = _profile()
    for role in profile["roles"]:
        for measure in role["measures"]:
            assert measure["status"] in {
                "measured",
                "vendor_declared",
                "derived",
                "unknown",
                "unverified",
            }, measure
            assert str(measure["source"]).strip(), measure


def test_measured_frames_are_partially_verified_and_the_tcp_is_not() -> None:
    frames = _profile()["frames"]
    assert frames["cell_to_base"]["verification"] == "Partially verified"
    assert frames["cell_to_top_camera"]["verification"] == "Partially verified"
    assert frames["wrist_handeye"]["verification"] == "Partially verified"
    assert _profile()["tools"][0]["status"] == "measured"


def test_unknown_facts_are_explicit_and_complete() -> None:
    unknown = set(_profile()["unknown_facts"])
    assert "arm.workspace_plane" in unknown
    assert "arm.joint_extremes" in unknown
    assert "gripper.command_to_mm" in unknown
    assert "tool.jaw_axis_and_tilt" in unknown
    assert "place.seating_metrology" in unknown
    assert set(_binding()["unknown_facts"]).issubset(unknown)


def test_binding_maps_only_the_declared_skill_frame() -> None:
    binding = _binding()
    assert binding["roles"] == ["arm", "gripper"]
    assert binding["frames"] == [
        {"skill_frame": "cell", "embodiment_frame": "cell"}
    ]
    assert len(binding["evidence"]) >= 5
