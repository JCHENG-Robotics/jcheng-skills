"""Shared fixtures for the offline skill-library tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from jcheng_skills.loader import load_yaml
from jcheng_skills.registry import load_catalog

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "invocations"


@pytest.fixture(scope="session")
def catalog():
    return load_catalog(ROOT)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A writable copy of the repository for negative registry tests."""

    destination = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        destination,
        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "*.egg-info"),
    )
    return destination


def load_invocation(name: str) -> dict:
    return load_yaml(FIXTURES / name)


def pose(x: float = 0.15, y: float = 0.0, z: float = 0.10) -> dict:
    return {
        "type": "pose",
        "unit": "m",
        "frame": "cell",
        "value": {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0},
    }


def scalar(value: float, unit: str = "m") -> dict:
    return {"type": "scalar", "unit": unit, "value": value}


def enum(value: str) -> dict:
    return {"type": "enum", "unit": "enum", "value": value}


def boolean(value: bool) -> dict:
    return {"type": "boolean", "unit": "boolean", "value": value}


def pose_list(points: list[tuple[float, float, float]]) -> dict:
    return {
        "type": "pose_list",
        "unit": "m",
        "frame": "cell",
        "value": [
            {"x": x, "y": y, "z": z, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}
            for x, y, z in points
        ],
    }


def invocation(
    skill: str,
    binding: str,
    inputs: dict,
    *,
    version: str = "0.1.0",
    age_ms: int = 40,
    valid: bool = True,
    invocation_id: str = "test.invocation",
) -> dict:
    return {
        "schema_version": "jcheng.skill.invocation.v1",
        "invocation_id": invocation_id,
        "skill": {"id": skill, "version": version},
        "binding": binding,
        "observation": {
            "source": "test fixture",
            "stamp_s": 1764892800.0,
            "age_ms": age_ms,
            "valid": valid,
        },
        "inputs": inputs,
    }
