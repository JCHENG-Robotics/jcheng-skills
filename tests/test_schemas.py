"""Every shipped JSON Schema is a valid, self-contained Draft 2020-12 schema."""

from __future__ import annotations

from pathlib import Path

import pytest

from jcheng_skills.schema import SCHEMA_DIR, SCHEMA_FILES, check_all_schemas, load_schema

ROOT = Path(__file__).resolve().parents[1]


def test_all_schemas_are_valid() -> None:
    assert check_all_schemas() == []


def test_every_schema_has_an_id_and_draft() -> None:
    for kind in SCHEMA_FILES:
        schema = load_schema(kind)
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert schema["$id"].endswith(f"schemas/{SCHEMA_FILES[kind]}")
        assert schema["title"]


def test_schema_files_are_exactly_the_declared_set() -> None:
    files = {path.name for path in SCHEMA_DIR.glob("*.schema.json")}
    assert files == set(SCHEMA_FILES.values())


def _refs(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "$ref":
                yield item
            else:
                yield from _refs(item)
    elif isinstance(value, list):
        for item in value:
            yield from _refs(item)


def test_all_refs_are_local() -> None:
    for kind in SCHEMA_FILES:
        schema = load_schema(kind)
        refs = list(_refs(schema))
        assert all(ref.startswith("#/$defs/") for ref in refs), kind


def test_skill_definition_requires_the_contract_fields() -> None:
    schema = load_schema("skill_definition")
    required = set(schema["required"])
    for field in (
        "id",
        "version",
        "description",
        "lifecycle",
        "required_capabilities",
        "inputs",
        "outputs",
        "frames",
        "observation",
        "preconditions",
        "postconditions",
        "authority",
        "timeouts",
        "cancellation",
        "failure_taxonomy",
        "recovery_policy",
        "verification_policy",
        "providers",
        "evidence",
    ):
        assert field in required
    assert schema["properties"]["recovery_policy"]["properties"]["auto_retry"]["const"] == "never"


def test_result_schema_separates_execution_and_physical() -> None:
    schema = load_schema("skill_result")
    assert set(schema["required"]) >= {"status", "execution", "physical", "failure", "auto_retry"}
    assert schema["properties"]["auto_retry"]["const"] is False
    statuses = set(schema["properties"]["status"]["enum"])
    assert "simulated_success" in statuses
    assert "succeeded" in statuses
