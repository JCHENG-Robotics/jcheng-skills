"""Repository contract: files, versions, manifest, schemas and release posture."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

from jcheng_skills import __version__

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = (
    "README.md",
    "README.zh-CN.md",
    "ROADMAP.md",
    "CHANGELOG.md",
    "ACCEPTANCE.md",
    "VERSION",
    "LICENSE-REVIEW.md",
    "SCHEMA_OWNERSHIP.md",
    "capability.yaml",
    "pyproject.toml",
    ".github/CODEOWNERS",
    ".github/workflows/ci.yml",
    "docs/ARCHITECTURE.md",
    "docs/ARCHITECTURE_AUDIT_20261205.md",
    "docs/ADMISSION_PLAN.md",
    "docs/SKILL_MODEL.md",
    "docs/PROVIDER_CONTRACT.md",
    "docs/SOURCE_OF_TRUTH.md",
    "docs/DEPENDENCIES.md",
    "docs/SAFETY_BOUNDARIES.md",
    "docs/CROSS_EMBODIMENT.md",
    "docs/LAB_REFERENCE.md",
    "docs/BENCHMARK_INTEGRATION.md",
    "docs/adr/0001-skills-layer-and-authority.md",
    "docs/adr/0002-repo-local-skill-contract.md",
    "registry/README.md",
    "registry/skills.yaml",
    "registry/providers.yaml",
    "registry/bindings.yaml",
    "skills/README.md",
    "profiles/README.md",
    "evidence/README.md",
    "evidence/20261205_m0_m3_scaffold/README.md",
    "scripts/check_repo_gate.sh",
)


def test_required_files_exist() -> None:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    assert not missing, f"missing: {missing}"


def test_version_matches_package_project_and_manifest() -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = yaml.safe_load((ROOT / "capability.yaml").read_text(encoding="utf-8"))
    assert version == __version__ == project["project"]["version"] == manifest["version"] == "0.2.0"


def test_capability_manifest_is_canonical_offline() -> None:
    manifest = yaml.safe_load((ROOT / "capability.yaml").read_text(encoding="utf-8"))
    assert manifest == {
        "schema_version": 1,
        "name": "jcheng-skills",
        "version": "0.2.0",
        "contract": {
            "interfaces": ">=0.9,<0.10",
            "contract_hash": (
                "sha256:e2688e9370382127d5886f3d50bfae37caed244a1eb8ce24cf27e94be44cd74f"
            ),
            "system_api": ">=0.3,<0.4",
        },
        "safety": {
            "class": "offline",
            "scopes": [],
            "requires_lease": True,
            "max_rate_hz": 1,
            "deadman_ms": 500,
        },
        "hardware_access": "none",
        "runtime": {"ros_domains": [], "publishes": [], "subscribes": []},
    }


def test_every_schema_is_declared_in_schema_ownership() -> None:
    files = {f"schemas/{path.name}" for path in (ROOT / "schemas").glob("*.schema.json")}
    text = (ROOT / "SCHEMA_OWNERSHIP.md").read_text(encoding="utf-8")
    declared = set(re.findall(r"\| `(schemas/[^`]+\.schema\.json)` \|", text))
    assert declared == files, {
        "undeclared": sorted(files - declared),
        "missing": sorted(declared - files),
    }
    for line in text.splitlines():
        if "| `schemas/" not in line:
            continue
        assert "`repo-local`" in line, line
        assert "none;" in line, line


def test_license_is_present() -> None:
    lic = ROOT / "LICENSE"
    assert lic.exists() and "MIT License" in lic.read_text(encoding="utf-8")
    text = (ROOT / "LICENSE-REVIEW.md").read_text(encoding="utf-8")


def test_no_model_weights_or_recorded_bags() -> None:
    suffixes = {".pt", ".onnx", ".engine", ".bag", ".db3", ".mcap"}
    found = [
        path.relative_to(ROOT)
        for path in ROOT.rglob("*")
        if path.is_file() and path.suffix in suffixes
    ]
    assert not found, f"model weights or bags must stay out of the tree: {found}"


def test_ci_runs_the_repository_gate() -> None:
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "skills-gate" in text
    assert "bash scripts/check_repo_gate.sh" in text
    assert "merge_group" in text


def test_registry_lists_exactly_the_reference_skills() -> None:
    registry = yaml.safe_load((ROOT / "registry" / "skills.yaml").read_text(encoding="utf-8"))
    active = [
        (entry["id"], entry["version"])
        for entry in registry["skills"]
        if not entry["path"].startswith("skills/archive/")
    ]
    assert active == [
        ("manipulation.pick", "0.2.0"),
        ("manipulation.transport", "0.2.0"),
        ("manipulation.move_to_pose", "0.1.0"),
        ("manipulation.place", "0.1.0"),
        ("precision.align", "0.2.0"),
        ("precision.insert", "0.2.0"),
        ("verification.verify_insertion", "0.2.0"),
        ("verification.verify_grasp", "0.1.0"),
        ("verification.verify_retention", "0.2.0"),
        ("recovery.retreat", "0.1.0"),
    ]
    archived = [
        (entry["id"], entry["version"])
        for entry in registry["skills"]
        if entry["path"].startswith("skills/archive/")
    ]
    assert archived == [
        ("manipulation.pick", "0.1.0"),
        ("manipulation.transport", "0.1.0"),
        ("precision.align", "0.1.0"),
        ("precision.insert", "0.1.0"),
        ("verification.verify_insertion", "0.1.0"),
    ]
    assert len(registry["skills"]) == 15
    assert {entry["version"] for entry in registry["skills"]} == {"0.1.0", "0.2.0"}
    assert {entry["verification"] for entry in registry["skills"]} == {"Unverified"}


def test_no_placeholder_skill_categories() -> None:
    shipped = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir() and path.name != "archive"}
    assert shipped == {"manipulation", "precision", "recovery", "verification"}
    assert not (ROOT / "skills" / "perception").exists()
    assert not (ROOT / "skills" / "mobile").exists()


def test_changelog_is_unreleased_and_does_not_claim_a_release() -> None:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert text.startswith("# Changelog")
    assert "## [Unreleased]" in text
    assert "### Added" in text
    assert "## [0.1.0]" not in text
    assert "untagged" in text
