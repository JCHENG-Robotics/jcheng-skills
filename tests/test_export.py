"""Read-only catalog export for the consumer candidate."""

from __future__ import annotations

import json
from pathlib import Path

from jcheng_skills.cli import main
from jcheng_skills.export import catalog_export
from jcheng_skills.registry import load_catalog

from conftest import ROOT


def _catalog():
    catalog = load_catalog(ROOT)
    assert catalog.ok
    return catalog


def test_export_has_every_registered_pair() -> None:
    document = catalog_export(_catalog())
    assert document["schema_version"] == "jcheng.skill.catalog_export.v1"
    assert len(document["skills"]) == 38
    pairs = {(entry["id"], entry["version"]) for entry in document["skills"]}
    assert ("manipulation.pick", "0.1.0") in pairs
    assert ("manipulation.pick", "0.2.0") in pairs
    assert ("precision.align", "0.1.0") in pairs
    assert ("precision.align", "0.2.0") in pairs


def test_export_carries_exact_binding_hash_and_no_record() -> None:
    document = catalog_export(_catalog())
    for entry in document["skills"]:
        assert entry["binding_hash"].startswith("sha256:")
        assert len(entry["binding_hash"]) == 71
        assert entry["binding_id"] in {
            "binding.mock.armpi5",
            "binding.mock.piper6",
            "binding.mock.armpi_arm_only",
        }
        assert "record" not in entry
        assert entry["provider"]["kind"] in {"mock", "traditional", "replay"}


def test_claim_scope_and_postconditions_match_the_definition() -> None:
    catalog = _catalog()
    document = catalog_export(catalog)
    by_key = {(entry["id"], entry["version"]): entry for entry in document["skills"]}
    pick = by_key[("manipulation.pick", "0.2.0")]
    assert pick["claim_scope"] == "action"
    assert pick["required_postconditions"] == ["grasp_closed", "grasp_established"]
    align = by_key[("precision.align", "0.2.0")]
    assert align["claim_scope"] == "measurement"
    assert align["required_postconditions"] == ["alignment_measured"]
    insert = by_key[("precision.insert", "0.2.0")]
    assert insert["claim_scope"] == "action"
    for key, entry in by_key.items():
        skill = catalog.skill(*key)
        assert entry["required_postconditions"] == [
            item["id"] for item in skill["postconditions"]
        ]


def test_cli_writes_the_same_document(tmp_path: Path) -> None:
    target = tmp_path / "catalog.json"
    assert main(["export-catalog", "--root", str(ROOT), "--output", str(target)]) == 0
    written = json.loads(target.read_text(encoding="utf-8"))
    assert written == catalog_export(_catalog())
