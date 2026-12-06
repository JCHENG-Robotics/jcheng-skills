"""Skill content rules: authority, no hard-coding and no orchestration."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from jcheng_skills.schema import load_schema

ROOT = Path(__file__).resolve().parents[1]
SKILL_FILES = sorted((ROOT / "skills").glob("*/*.yaml"))

VENDOR_TOKENS = (
    "piper",
    "armpi",
    "hiwonder",
    "agilex",
    "rokae",
    "joint1",
    "joint2",
    "joint3",
    "joint4",
    "joint5",
    "joint6",
    "tcp_left",
    "can0",
    "0x",
)


def test_ten_skill_files_exist() -> None:
    assert len(SKILL_FILES) == 10
    assert {path.stem for path in SKILL_FILES} == {
        "pick",
        "transport",
        "move_to_pose",
        "place",
        "align",
        "insert",
        "verify_insertion",
        "verify_grasp",
        "verify_retention",
        "retreat",
    }


def test_authority_is_always_none(catalog) -> None:
    for skill, _ in catalog.skills.values():
        assert skill["authority"] == {
            "execution": "jcheng-system",
            "motion_authority": "none",
            "holds_lease": False,
            "lease": "required_for_motion",
            "stop": "jcheng-system",
        }
        assert skill["recovery_policy"]["auto_retry"] == "never"
        assert skill["recovery_policy"]["unknown"] == "manual_only"


def test_every_skill_is_experimental_and_unverified(catalog) -> None:
    for skill, _ in catalog.skills.values():
        assert skill["lifecycle"] == "experimental"
        assert skill["verification"] == "Unverified"


def test_every_skill_has_a_physical_postcondition(catalog) -> None:
    for skill, _ in catalog.skills.values():
        assert skill["postconditions"]
        assert all(item["physical"] is True for item in skill["postconditions"])
        assert skill["verification_policy"]["required_for_success"] is True


def test_every_skill_requires_a_fresh_observation(catalog) -> None:
    for skill, _ in catalog.skills.values():
        assert skill["observation"]["required"] is True
        assert 1 <= skill["observation"]["max_age_ms"] <= 60000
        assert skill["observation"]["sources"]


def test_skill_text_has_no_vendor_joint_or_device_hardcoding() -> None:
    problems = []
    for path in SKILL_FILES:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        # Evidence and provenance legitimately name the laboratory path; the
        # semantic contract must not contain a vendor, joint index or rate.
        document.pop("evidence", None)
        document.pop("provenance", None)
        text = yaml.safe_dump(document, sort_keys=True).lower()
        for token in VENDOR_TOKENS:
            if token in text:
                problems.append(f"{path.relative_to(ROOT)}: {token}")
        if re.search(r"\b\d+\s*hz\b", text):
            problems.append(f"{path.relative_to(ROOT)}: control rate")
        for token in ("velocity", "deadman", "control_rate", "max_acceleration"):
            if token in text:
                problems.append(f"{path.relative_to(ROOT)}: {token}")
    assert not problems, "\n".join(problems)


def test_definition_schema_has_no_orchestration_fields() -> None:
    schema = load_schema("skill_definition")
    properties = set(schema["properties"])

    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "properties":
                    yield from item
                yield from walk(item)
        elif isinstance(value, list):
            for item in value:
                yield from walk(item)

    names = properties | set(walk(schema))
    for forbidden in (
        "steps",
        "branch",
        "branches",
        "guards",
        "retry_count",
        "task_success",
        "recipe",
        "sequence",
        "on_failure_sequence",
    ):
        assert forbidden not in names, forbidden


def test_skill_evidence_is_external_and_does_not_support_the_claim(catalog) -> None:
    for skill, _ in catalog.skills.values():
        assert skill["evidence"], skill["id"]
        for entry in skill["evidence"]:
            assert entry["scope"] == "external_reference"
            assert len(entry["ref"]) == 40
            assert entry["supports_claim"] is False


def test_verify_skill_references_are_registered(catalog) -> None:
    for skill, _ in catalog.skills.values():
        policy = skill["verification_policy"]
        postconditions = skill["postconditions"]
        referenced = {item.get("verify_skill") for item in postconditions if item.get("verify_skill")}
        if "verify_skill" in policy:
            referenced.add(policy["verify_skill"])
        for skill_id in referenced:
            assert skill_id in catalog.skills, (skill["id"], skill_id)


def test_place_is_claimed_but_release_and_task_result_are_not(catalog) -> None:
    assert "manipulation.place" in catalog.skills
    assert "manipulation.release" not in catalog.skills
    assert "verification.verify_task_result" not in catalog.skills


def test_provider_kinds_are_the_admitted_three(catalog) -> None:
    mock = catalog.providers["mock.geometric"]
    assert mock["kind"] == "mock"
    assert mock["simulated"] is True
    assert mock["requires_hardware"] is False
    assert mock["evidence_level"] == "L1"
    traditional = catalog.providers["traditional.geometric"]
    assert traditional["kind"] == "traditional"
    assert traditional["simulated"] is False
    assert traditional["requires_hardware"] is False
    assert traditional["evidence_level"] == "L2"
    replay = catalog.providers["replay.recorded"]
    assert replay["kind"] == "replay"
    assert replay["simulated"] is False
    assert replay["requires_hardware"] is False
    assert replay["evidence_level"] == "L4"
    assert {provider["kind"] for provider in catalog.providers.values()} == {
        "mock",
        "traditional",
        "replay",
    }
    for skill, _ in catalog.skills.values():
        assert skill["providers"]["implemented"], skill["id"]
        for provider_id in skill["providers"]["implemented"]:
            assert skill["id"] in catalog.providers[provider_id]["supported_skills"]


def test_failure_taxonomy_is_unique_and_retry_is_never_automatic(catalog) -> None:
    for skill, _ in catalog.skills.values():
        codes = [entry["code"] for entry in skill["failure_taxonomy"]]
        assert len(codes) == len(set(codes))
        assert all(entry["retry"] in {"never", "manual_only"} for entry in skill["failure_taxonomy"])


def test_registry_entries_and_definitions_agree(catalog) -> None:
    for skill_id, (skill, path) in catalog.skills.items():
        entry = yaml.safe_load((ROOT / "registry" / "skills.yaml").read_text(encoding="utf-8"))
        registered = next(item for item in entry["skills"] if item["id"] == skill_id)
        assert registered["path"] == path
        assert registered["version"] == skill["version"]
        assert registered["category"] == skill["category"]
