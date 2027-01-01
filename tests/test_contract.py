"""Repository contract: files, versions, manifest, schemas and release posture."""

from __future__ import annotations

import tomllib
from pathlib import Path

import yaml

from jcheng_skills import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_version_matches_package_project_and_manifest() -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = yaml.safe_load((ROOT / "capability.yaml").read_text(encoding="utf-8"))
    assert version == __version__ == project["project"]["version"] == manifest["version"]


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
