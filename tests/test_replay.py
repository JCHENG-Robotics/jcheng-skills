"""Replay records, integrity checks, the replayed result and regression reports."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml

from jcheng_skills import replay
from jcheng_skills.cli import main
from jcheng_skills.hashing import file_sha256
from jcheng_skills.provider_modules import module_for
from jcheng_skills.results import validate_result
from jcheng_skills.schema import validate_document

from conftest import ROOT

RECORDS = ROOT / "replay" / "records"
DATASET_SHA = file_sha256(ROOT / "replay" / "manifest.yaml")


def _record(name: str) -> dict:
    return replay.load_record(RECORDS / name)


def _bundle(catalog, record: dict):
    skill = catalog.skill(record["skill"]["id"])
    binding = catalog.binding(record["binding"])
    profile = catalog.profiles[binding["embodiment_profile"]][0]
    entry = catalog.binding_entries[record["binding"]]
    provider = catalog.provider("replay.recorded")
    return skill, binding, profile, entry, provider


def _replay_block(record: dict, record_sha256: str | None = None) -> dict:
    return {
        "record": record,
        "record_sha256": record_sha256 or replay.record_hash(record),
        "dataset_id": record["dataset_id"],
        "dataset_sha256": DATASET_SHA,
    }


def test_the_manifest_is_current() -> None:
    manifest = yaml.safe_load((ROOT / "replay" / "manifest.yaml").read_text(encoding="utf-8"))
    assert validate_document("replay_manifest", manifest, "replay/manifest.yaml") == []
    assert manifest["dataset_id"] == "gen1.replay.20261206"
    assert len(manifest["records"]) == 12
    assert {entry["record_id"] for entry in manifest["records"]} == {
        path.stem for path in RECORDS.glob("*.yaml")
    }


def test_every_record_validates_and_matches_the_manifest_hash() -> None:
    manifest = replay.load_manifest(ROOT)
    entries = {entry["record_id"]: entry for entry in manifest["records"]}
    for path in RECORDS.glob("*.yaml"):
        record = replay.load_record(path)
        assert record["record_id"] in entries
        entry = entries[record["record_id"]]
        assert replay.verify_file_entry(ROOT, entry)[1] is None
        assert record["provenance"]["source_commit"]
        assert record["provenance"]["source_path"]


def test_replay_result_is_replayed_and_never_succeeded(catalog) -> None:
    record = _record("rec.grasp.close581-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    invocation = replay.reconstruct_invocation(record, "test.replay")
    invocation["replay"] = _replay_block(record)
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert validate_document("skill_result", result, "<result>") == []
    assert validate_result(result, skill) == []
    assert result["status"] == "replayed"
    assert result["status"] != "succeeded"
    assert result["execution"] == "not_attempted"
    assert result["physical"] == "not_assessed"
    assert result["replay"]["recorded_physical"] == "verified"
    assert result["evidence"]["class"] == "replay"
    assert result["evidence"]["simulated"] is False
    assert result["auto_retry"] is False
    assert result["replay"]["record_id"] == "rec.grasp.close581-20261201"
    assert result["replay"]["record_sha256"] == replay.record_hash(record)
    assert result["replay"]["dataset_sha256"] == DATASET_SHA
    assert result["replay"]["source_repo"] == "jcheng-system"
    assert result["replay"]["recorded_status"] == "succeeded"


def test_replay_result_of_a_failure_carries_the_recorded_failure(catalog) -> None:
    record = _record("rec.place.tray-failed-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    invocation = replay.reconstruct_invocation(record, "test.replay-failure")
    invocation["replay"] = _replay_block(record)
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert result["status"] == "replayed"
    assert result["physical"] == "not_assessed"
    assert result["replay"]["recorded_physical"] == "not_verified"
    assert result["failure"] is None
    assert result["replay"]["recorded_status"] == "failed"
    assert result["replay"]["recorded_failure"]["code"] == "placement_not_verified"


def test_missing_replay_block_is_rejected(catalog) -> None:
    record = _record("rec.grasp.close581-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    invocation = replay.reconstruct_invocation(record, "test.no-replay")
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "replay_record_missing"


def test_wrong_record_hash_is_rejected(catalog) -> None:
    record = _record("rec.grasp.close581-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    invocation = replay.reconstruct_invocation(record, "test.bad-hash")
    invocation["replay"] = _replay_block(record, "sha256:" + "0" * 64)
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "replay_integrity"


def test_record_for_another_skill_is_rejected(catalog) -> None:
    record = _record("rec.grasp.close581-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    document = dict(record)
    document["skill"] = {"id": "verification.verify_insertion", "version": "0.2.0"}
    invocation = replay.reconstruct_invocation(document, "test.wrong-skill")
    invocation["replay"] = _replay_block(document)
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "replay_target_mismatch"


def test_tampered_record_file_fails_the_manifest_check(tmp_path: Path, capsys) -> None:
    record = yaml.safe_load((RECORDS / "rec.grasp.close581-20261201.yaml").read_text(encoding="utf-8"))
    record["recorded"]["outputs"]["verdict"] = "failed"
    path = tmp_path / "tampered.yaml"
    path.write_text(yaml.safe_dump(record, sort_keys=False), encoding="utf-8")
    code = main(
        [
            "test-provider",
            "--root",
            str(ROOT),
            "--skill",
            "verification.verify_grasp",
            "--binding",
            "binding.mock.piper6",
            "--provider",
            "replay.recorded",
            "--record",
            str(path),
        ]
    )
    assert code == 1
    assert "does not match the manifest" in capsys.readouterr().err


def test_replay_verify_with_traditional_matches_the_history(capsys) -> None:
    code = main(
        [
            "replay",
            "--root",
            str(ROOT),
            "verify",
            "--provider",
            "traditional.geometric",
            "--json",
        ]
    )
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert validate_document("replay_report", report, "<report>") == []
    assert report["result"] == "pass"
    assert report["counts"]["match"] == 8
    assert report["counts"]["regression"] == 0
    assert report["counts"]["integrity_failure"] == 0
    assert report["counts"]["incomparable"] == 4


def test_replay_verify_with_mock_is_inconclusive_for_hardware_records(capsys) -> None:
    code = main(
        [
            "replay",
            "--root",
            str(ROOT),
            "verify",
            "--provider",
            "mock.geometric",
            "--json",
        ]
    )
    assert code == 2
    report = json.loads(capsys.readouterr().out)
    assert report["result"] == "inconclusive"
    assert report["counts"]["match"] == 0
    assert all(row["status"] == "incomparable" for row in report["records"])


def test_replay_show_and_list(capsys) -> None:
    assert main(["replay", "--root", str(ROOT), "list"]) == 0
    assert "gen1.replay.20261206" in capsys.readouterr().out
    assert main(
        [
            "replay",
            "--root",
            str(ROOT),
            "show",
            "--record",
            str(RECORDS / "rec.grasp.close581-20261201.yaml"),
            "--json",
        ]
    ) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["record_sha256"].startswith("sha256:")
    assert payload["record"]["record_id"] == "rec.grasp.close581-20261201"


def test_a_record_of_a_replay_is_rejected(catalog) -> None:
    record = _record("rec.grasp.close581-20261201.yaml")
    skill, binding, profile, entry, provider = _bundle(catalog, record)
    chained = copy.deepcopy(record)
    chained["recorded"]["evidence_class"] = "replay"
    invocation = replay.reconstruct_invocation(chained, "test.replay-chain")
    invocation["replay"] = _replay_block(chained)
    result = module_for(provider).run(skill, binding, profile, entry, invocation, provider)
    assert result["status"] == "rejected"
    assert result["failure"]["code"] == "replay_record_invalid"
    assert "not an independent observation" in result["failure"]["message"]


def test_v1_schema_additions_are_backward_compatible() -> None:
    """The new replay hashes are optional in v1, so an old document still validates."""

    record = _record("rec.grasp.close581-20261201.yaml")
    invocation = replay.reconstruct_invocation(record, "test.compat")
    invocation["replay"] = _replay_block(record)
    del invocation["replay"]["dataset_sha256"]
    assert validate_document("skill_invocation", invocation, "<compat>") == []

    result = {
        "schema_version": "jcheng.skill.result.v1",
        "invocation_id": "test.compat",
        "skill": {"id": "verification.verify_grasp", "version": "0.1.0"},
        "binding": {
            "id": "binding.mock.piper6",
            "embodiment_ref": "JCR-MMR-003",
            "simulated": True,
        },
        "status": "replayed",
        "execution": "not_attempted",
        "physical": "not_assessed",
        "outputs": {},
        "failure": None,
        "evidence": {"class": "replay", "simulated": False, "note": "compat"},
        "auto_retry": False,
        "manual_recovery_required": False,
        "reason": "compat",
        "replay": {
            "record_id": record["record_id"],
            "recorded_at": record["recorded_at"],
            "dataset_id": record["dataset_id"],
            "dataset_sha256": DATASET_SHA,
            "source_repo": "jcheng-system",
            "source_commit": "3a23816",
            "source_path": "x",
            "origin_evidence_class": "hardware",
            "recorded_status": "succeeded",
            "recorded_execution": "completed",
            "recorded_physical": "verified",
            "note": "compat",
        },
    }
    assert validate_document("skill_result", result, "<compat>") == []
