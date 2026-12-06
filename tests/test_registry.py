"""Registry completeness, uniqueness and fail-closed relationships."""

from __future__ import annotations

from pathlib import Path

import yaml

from jcheng_skills.loader import load_yaml
from jcheng_skills.registry import load_catalog

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_SKILLS = [
    "manipulation.pick",
    "manipulation.transport",
    "manipulation.move_to_pose",
    "manipulation.place",
    "precision.align",
    "precision.insert",
    "verification.verify_insertion",
    "verification.verify_grasp",
    "verification.verify_retention",
    "recovery.retreat",
]


def _write(path: Path, document: dict) -> None:
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")


def _codes(report) -> set[str]:
    return {issue.code for issue in report.issues}


def test_shipped_registry_is_complete(catalog) -> None:
    assert catalog.ok
    assert [summary.id for summary in catalog.report.skills] == EXPECTED_SKILLS
    assert [summary.id for summary in catalog.report.providers] == [
        "mock.geometric",
        "traditional.geometric",
        "replay.recorded",
    ]
    assert [summary.id for summary in catalog.report.bindings] == [
        "binding.mock.armpi5",
        "binding.mock.piper6",
        "binding.mock.armpi_arm_only",
    ]
    assert {summary.version for summary in catalog.report.skills} == {"0.1.0", "0.2.0"}
    assert {summary.verification for summary in catalog.report.skills} == {"Unverified"}


def test_every_registered_skill_has_a_definition_and_a_binding(catalog) -> None:
    for skill_id, (skill, path) in catalog.skills.items():
        assert (ROOT / path).is_file(), skill_id
        assert skill["providers"]["implemented"]
        assert any(
            reference["id"] == skill_id
            for entry in catalog.binding_entries.values()
            for reference in entry["skills"]
        )


def test_duplicate_skill_id_fails(repo: Path) -> None:
    registry = load_yaml(repo / "registry" / "skills.yaml")
    registry["skills"].append(dict(registry["skills"][0]))
    _write(repo / "registry" / "skills.yaml", registry)
    report = load_catalog(repo).report
    assert "registry.duplicate_id" in _codes(report)


def test_wrong_skill_path_fails(repo: Path) -> None:
    registry = load_yaml(repo / "registry" / "skills.yaml")
    registry["skills"][0]["path"] = "skills/manipulation/wrong.yaml"
    _write(repo / "registry" / "skills.yaml", registry)
    report = load_catalog(repo).report
    assert "registry.path" in _codes(report)
    assert "path.missing" in _codes(report)


def test_missing_definition_fails(repo: Path) -> None:
    (repo / "skills" / "manipulation" / "pick.yaml").unlink()
    report = load_catalog(repo).report
    assert "path.missing" in _codes(report)


def test_registry_definition_version_mismatch_fails(repo: Path) -> None:
    path = repo / "skills" / "manipulation" / "pick.yaml"
    document = load_yaml(path)
    document["version"] = "0.3.0"
    _write(path, document)
    report = load_catalog(repo).report
    assert "profile.registry_mismatch" in _codes(report)


def test_unknown_provider_fails(repo: Path) -> None:
    path = repo / "skills" / "manipulation" / "pick.yaml"
    document = load_yaml(path)
    document["providers"]["implemented"] = ["mock.unknown"]
    _write(path, document)
    report = load_catalog(repo).report
    assert "skill.provider_unknown" in _codes(report)


def test_provider_skill_mismatch_fails(repo: Path) -> None:
    path = repo / "registry" / "providers.yaml"
    document = load_yaml(path)
    document["providers"][0]["supported_skills"].remove("manipulation.pick")
    _write(path, document)
    report = load_catalog(repo).report
    assert "skill.provider_mismatch" in _codes(report)


def test_unknown_binding_skill_fails(repo: Path) -> None:
    path = repo / "registry" / "bindings.yaml"
    document = load_yaml(path)
    document["bindings"][0]["skills"].append({"id": "perception.detect_object", "version": "0.1.0"})
    _write(path, document)
    report = load_catalog(repo).report
    assert "binding.skill_unknown" in _codes(report)


def test_missing_embodiment_profile_fails(repo: Path) -> None:
    path = repo / "profiles" / "bindings" / "binding.mock.armpi5.yaml"
    document = load_yaml(path)
    document["embodiment_profile"] = "mock.embodiment.unknown"
    _write(path, document)
    report = load_catalog(repo).report
    assert "binding.profile_missing" in _codes(report)


def test_verified_simulated_binding_fails(repo: Path) -> None:
    path = repo / "profiles" / "bindings" / "binding.mock.armpi5.yaml"
    document = load_yaml(path)
    document["verification"] = "Verified"
    _write(path, document)
    report = load_catalog(repo).report
    assert "binding.simulated_verification" in _codes(report)


def test_duplicate_input_name_fails(repo: Path) -> None:
    path = repo / "skills" / "manipulation" / "pick.yaml"
    document = load_yaml(path)
    duplicate = dict(document["inputs"][0])
    duplicate["type"] = "scalar"
    duplicate["unit"] = "ratio"
    duplicate["required"] = False
    duplicate.pop("frame", None)
    document["inputs"].append(duplicate)
    _write(path, document)
    report = load_catalog(repo).report
    assert "ids.duplicate" in _codes(report)


def test_mock_skill_cannot_claim_verification(repo: Path) -> None:
    path = repo / "skills" / "manipulation" / "pick.yaml"
    document = load_yaml(path)
    document["verification"] = "Partially verified"
    _write(path, document)
    registry_path = repo / "registry" / "skills.yaml"
    registry = load_yaml(registry_path)
    registry["skills"][0]["verification"] = "Partially verified"
    _write(registry_path, registry)
    report = load_catalog(repo).report
    assert "skill.mock_verification" in _codes(report)


def test_learned_provider_is_not_admitted(repo: Path) -> None:
    path = repo / "registry" / "providers.yaml"
    document = load_yaml(path)
    document["providers"].append(
        {
            "id": "learned.act",
            "kind": "learned",
            "version": "0.1.0",
            "description": "A learned provider declaration used to check the admission guard.",
            "simulated": False,
            "requires_hardware": False,
            "supported_skills": ["manipulation.pick"],
            "authority": {"motion_authority": "none", "holds_lease": False},
            "implementation": {"module": "jcheng_skills.providers", "entrypoint": "run"},
            "evidence_level": "L3",
        }
    )
    _write(path, document)
    report = load_catalog(repo).report
    assert "provider.not_admitted" in _codes(report)


def test_traditional_provider_without_a_handler_fails(repo: Path) -> None:
    path = repo / "registry" / "providers.yaml"
    document = load_yaml(path)
    document["providers"].append(
        {
            "id": "traditional.missing",
            "kind": "traditional",
            "version": "0.1.0",
            "description": "A runner that declares a skill it does not implement.",
            "simulated": False,
            "requires_hardware": False,
            "supported_skills": ["manipulation.pick"],
            "authority": {"motion_authority": "none", "holds_lease": False},
            "implementation": {"module": "jcheng_skills.traditional", "entrypoint": "run"},
            "evidence_level": "L2",
        }
    )
    _write(path, document)
    report = load_catalog(repo).report
    assert "provider.skill_unimplemented" in _codes(report)
