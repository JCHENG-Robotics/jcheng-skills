"""Evidence references: local hash integrity, external pins and claim levels."""

from __future__ import annotations

from pathlib import Path

from jcheng_skills.evidence import validate_evidence
from jcheng_skills.hashing import file_sha256
from jcheng_skills.model import ValidationReport


def _skill(evidence: list[dict], verification: str = "Unverified", lifecycle: str = "experimental") -> dict:
    return {"verification": verification, "lifecycle": lifecycle, "evidence": evidence}


def _codes(report: ValidationReport) -> set[str]:
    return {issue.code for issue in report.issues}


def test_valid_local_evidence(tmp_path: Path) -> None:
    artifact = tmp_path / "evidence" / "pytest.txt"
    artifact.parent.mkdir()
    artifact.write_text("12 passed\n", encoding="utf-8")
    entry = {
        "id": "local.pytest",
        "scope": "local",
        "level": "L1",
        "claim": "The offline suite exercises the skill",
        "path": "evidence/pytest.txt",
        "sha256": file_sha256(artifact),
        "date": "2026-12-05",
        "supports_claim": True,
    }
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([entry]), tmp_path, report, "skills/test.yaml")
    assert report.ok


def test_local_hash_mismatch_fails(tmp_path: Path) -> None:
    artifact = tmp_path / "evidence.txt"
    artifact.write_text("original\n", encoding="utf-8")
    entry = {
        "id": "local.pytest",
        "scope": "local",
        "level": "L1",
        "claim": "The offline suite exercises the skill",
        "path": "evidence.txt",
        "sha256": file_sha256(artifact),
        "date": "2026-12-05",
        "supports_claim": True,
    }
    artifact.write_text("tampered\n", encoding="utf-8")
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([entry]), tmp_path, report, "skills/test.yaml")
    assert "evidence.hash_mismatch" in _codes(report)


def test_missing_local_evidence_fails(tmp_path: Path) -> None:
    entry = {
        "id": "local.missing",
        "scope": "local",
        "level": "L1",
        "claim": "The offline suite exercises the skill",
        "path": "missing.txt",
        "sha256": "sha256:" + "0" * 64,
        "date": "2026-12-05",
        "supports_claim": True,
    }
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([entry]), tmp_path, report, "skills/test.yaml")
    assert "evidence.missing" in _codes(report)


def test_evidence_path_cannot_escape_the_repository(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("outside\n", encoding="utf-8")
    entry = {
        "id": "local.escape",
        "scope": "local",
        "level": "L1",
        "claim": "The offline suite exercises the skill",
        "path": "../outside.txt",
        "sha256": file_sha256(outside),
        "date": "2026-12-05",
        "supports_claim": True,
    }
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([entry]), tmp_path, report, "skills/test.yaml")
    assert "evidence.path_outside_root" in _codes(report)


def test_verified_requires_local_supporting_evidence(tmp_path: Path) -> None:
    external = {
        "id": "ext.lab",
        "scope": "external_reference",
        "level": "L5",
        "repo": "jcheng-system",
        "ref": "1001fb6d09a05159f0223b17093f376dee8707f0",
        "path": "deploy/piper-cell/evidence/20261201_pick_place/README.md",
        "date": "2026-12-01",
        "claim": "One supervised trial; external to this repository",
        "supports_claim": True,
    }
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([external], "Verified", "verified"), tmp_path, report, "skills/test.yaml")
    assert "evidence.verification" in _codes(report)


def test_partially_verified_requires_support(tmp_path: Path) -> None:
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([], "Partially verified"), tmp_path, report, "skills/test.yaml")
    assert "evidence.verification" in _codes(report)


def test_duplicate_evidence_id_fails(tmp_path: Path) -> None:
    entry = {
        "id": "ext.one",
        "scope": "external_reference",
        "level": "L5",
        "repo": "jcheng-system",
        "ref": "1001fb6d09a05159f0223b17093f376dee8707f0",
        "path": "deploy/piper-cell/evidence/20261201_pick_place/README.md",
        "date": "2026-12-01",
        "claim": "One supervised trial; external to this repository",
        "supports_claim": False,
    }
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([entry, dict(entry)]), tmp_path, report, "skills/test.yaml")
    assert "evidence.duplicate_id" in _codes(report)


def test_lifecycle_and_verification_must_agree(tmp_path: Path) -> None:
    report = ValidationReport(root=str(tmp_path))
    validate_evidence(_skill([], "Verified", "experimental"), tmp_path, report, "skills/test.yaml")
    assert "lifecycle.verification" in _codes(report)


def test_shipped_external_refs_are_commit_pins(catalog) -> None:
    for skill, _ in catalog.skills.values():
        for entry in skill["evidence"]:
            if entry["scope"] != "external_reference":
                continue
            assert len(entry["ref"]) == 40
            assert entry["repo"].startswith("jcheng-")
            assert entry["supports_claim"] is False
