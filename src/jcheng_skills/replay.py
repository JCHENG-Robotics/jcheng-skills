"""Hash-pinned replay provider and historical-regression comparison.

A replay record is one historical invocation and its recorded outcome. The
provider reconstructs the invocation, checks the record's canonical hash and
returns a ``replayed`` result. It never runs a robot, never turns a historical
outcome into a new hardware experiment and never reports ``succeeded``.

The comparison side is separate: ``verify_record`` runs a *current* offline
provider on the reconstructed invocation and classifies the difference as
match, regression, improvement, incomparable or integrity failure. A mock
provider is never used to regress a physical record.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .errors import InvocationError, SkillError
from .hashing import document_hash, file_sha256
from .loader import load_yaml
from .results import build_result, status_for
from .schema import validate_document

MANIFEST_PATH = "replay/manifest.yaml"

STATUS_VALUES = frozenset(
    {"succeeded", "failed", "unknown", "rejected", "cancelled", "simulated_success"}
)

ALL_SKILLS = (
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
)


def record_hash(record: dict) -> str:
    """Return the canonical hash used by the invocation and the result."""

    return document_hash([("replay-record", record)])


def _failure(code: str, stage: str, message: str) -> dict[str, str]:
    return {"code": code, "stage": stage, "message": message}


def _rejected(skill: dict, binding: dict, invocation: dict, code: str, message: str, stage: str = "validation") -> dict:
    return build_result(
        skill,
        binding,
        invocation["invocation_id"],
        "not_attempted",
        "not_assessed",
        _failure(code, stage, message),
        {},
        f"Replay rejected: {message}",
        simulated=False,
        evidence_class="replay",
    )


def _recorded_status(recorded: dict) -> str:
    return status_for(
        recorded["execution"],
        recorded["physical"],
        recorded["evidence_class"] == "mock",
    )


def _replay(skill: dict, binding: dict, profile: dict, values: dict) -> tuple[str, str, None, dict, str]:
    raise AssertionError("the replay provider does not use the geometry handler path")


def run(
    skill: dict,
    binding: dict,
    profile: dict,
    entry: dict,
    invocation: dict,
    provider: dict,
) -> dict:
    """Replay one recorded invocation and return a ``replayed`` result."""

    replay = invocation.get("replay")
    if not isinstance(replay, dict):
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_record_missing",
            "the invocation carries no replay record",
        )
    record = replay.get("record")
    if not isinstance(record, dict):
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_record_invalid",
            "the replay record must be a mapping",
        )
    issues = validate_document("replay_record", record, "<replay-record>")
    if issues:
        first = issues[0]
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_record_invalid",
            f"{first.path}: {first.message}",
        )
    actual = record_hash(record)
    if actual != replay.get("record_sha256"):
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_integrity",
            f"record hash {actual} does not match the supplied {replay.get('record_sha256')}",
        )
    if record["skill"] != {"id": skill["id"], "version": skill["version"]}:
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_target_mismatch",
            f"record targets {record['skill']}, loaded {skill['id']}@{skill['version']}",
        )
    if record["binding"] != binding["id"]:
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_target_mismatch",
            f"record targets binding {record['binding']!r}, loaded {binding['id']!r}",
        )
    recorded = record["recorded"]
    expected = _recorded_status(recorded)
    if recorded["status"] not in STATUS_VALUES or recorded["status"] != expected:
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_record_invalid",
            f"recorded status {recorded['status']!r} does not match its execution/physical classification {expected!r}",
        )
    if recorded["evidence_class"] == "replay":
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_record_invalid",
            "a record whose origin is itself a replay is not an independent observation",
        )
    provenance = record["provenance"]
    dataset_sha256 = replay.get("dataset_sha256")
    if not isinstance(dataset_sha256, str) or not dataset_sha256.startswith("sha256:"):
        return _rejected(
            skill,
            binding,
            invocation,
            "replay_integrity",
            "the replay invocation carries no dataset_sha256",
        )
    replay_block = {
        "record_id": record["record_id"],
        "record_sha256": actual,
        "recorded_at": record["recorded_at"],
        "dataset_id": replay.get("dataset_id") or record["dataset_id"],
        "dataset_sha256": dataset_sha256,
        "source_repo": provenance["source_repo"],
        "source_commit": provenance["source_commit"],
        "source_path": provenance["source_path"],
        "origin_evidence_class": recorded["evidence_class"],
        "recorded_status": recorded["status"],
        "recorded_execution": recorded["execution"],
        "recorded_physical": recorded["physical"],
        "recorded_failure": recorded["failure"],
        "note": (
            f"Replayed {record['record_id']} recorded {record['recorded_at']} from "
            f"{provenance['source_repo']}@{provenance['source_commit']}. "
            "No execution occurred in this run."
        ),
    }
    return build_result(
        skill,
        binding,
        invocation["invocation_id"],
        "not_attempted",
        "not_assessed",
        None,
        recorded["outputs"],
        replay_block["note"],
        simulated=False,
        evidence_class="replay",
        replay=replay_block,
    )


#: The registry requires a handler map. Replay is a record reader, not a
#: geometric handler, so every supported skill maps to the same rejection
#: function; ``run`` above is the real entrypoint.
HANDLERS = {skill_id: _replay for skill_id in ALL_SKILLS}


def reconstruct_invocation(record: dict, invocation_id: str) -> dict:
    """Turn a record into a normal invocation for a current provider."""

    return {
        "schema_version": "jcheng.skill.invocation.v1",
        "invocation_id": invocation_id,
        "skill": dict(record["skill"]),
        "binding": record["binding"],
        "observation": dict(record["observation"]),
        "inputs": dict(record["inputs"]),
    }


def load_record(path: Path) -> dict:
    """Load one replay record and validate its schema."""

    document = load_yaml(path)
    if not isinstance(document, dict):
        raise SkillError(path, "replay record must be a mapping")
    issues = validate_document("replay_record", document, str(path))
    if issues:
        detail = "; ".join(f"{issue.path}: {issue.message}" for issue in issues)
        raise SkillError(path, detail)
    return document


def load_manifest(root: Path) -> dict:
    """Load the replay manifest and validate its shape."""

    path = root / MANIFEST_PATH
    if not path.is_file():
        raise SkillError(path, "replay manifest is missing")
    document = load_yaml(path)
    if not isinstance(document, dict):
        raise SkillError(path, "replay manifest must be a mapping")
    if document.get("schema_version") != "jcheng.skill.replay_manifest.v1":
        raise SkillError(path, "unexpected replay manifest schema_version")
    if not isinstance(document.get("records"), list) or not document["records"]:
        raise SkillError(path, "replay manifest needs a non-empty records list")
    return document


def _label(recorded: dict, current: dict) -> str:
    recorded_status = recorded["status"]
    current_status = current["status"]
    if current_status == "unknown" and recorded_status != "unknown":
        return "incomparable"
    if recorded_status == current_status:
        recorded_code = (recorded.get("failure") or {}).get("code")
        current_code = (current.get("failure") or {}).get("code")
        return "match" if recorded_code == current_code else "regression"
    if recorded["physical"] == "verified" and current["physical"] != "verified":
        return "regression"
    if recorded["physical"] in {"not_verified", "unknown"} and current["physical"] == "verified":
        return "improved"
    return "incomparable"


def verify_record(
    record: dict,
    record_path: str,
    current_result: dict,
    provider_kind: str,
) -> dict:
    """Classify one record against a current provider result."""

    recorded = record["recorded"]
    if provider_kind == "mock" and recorded["evidence_class"] != "mock":
        status = "incomparable"
        note = "a mock provider cannot regress a non-mock record"
    elif current_result.get("skill") != record["skill"]:
        status = "incomparable"
        note = "the current result targets another skill version"
    else:
        status = _label(recorded, current_result)
        note = {
            "match": "the current offline provider reproduces the recorded classification",
            "regression": "the current offline provider disagrees with a recorded verified or failure outcome",
            "improved": "the current offline provider verifies an outcome the record did not verify",
            "incomparable": "the recorded and current outcomes cannot be ordered by this comparison",
        }[status]
    return {
        "record_id": record["record_id"],
        "path": record_path,
        "record_sha256": record_hash(record),
        "status": status,
        "recorded_status": recorded["status"],
        "current_status": current_result["status"],
        "recorded_failure_code": (recorded.get("failure") or {}).get("code"),
        "current_failure_code": (current_result.get("failure") or {}).get("code"),
        "note": note,
    }


def build_report(dataset_id: str, provider_id: str, rows: list[dict]) -> dict:
    """Assemble a deterministic replay report."""

    counts = {
        "records": len(rows),
        "match": sum(1 for row in rows if row["status"] == "match"),
        "regression": sum(1 for row in rows if row["status"] == "regression"),
        "improved": sum(1 for row in rows if row["status"] == "improved"),
        "incomparable": sum(1 for row in rows if row["status"] == "incomparable"),
        "integrity_failure": sum(1 for row in rows if row["status"] == "integrity_failure"),
    }
    if counts["regression"] or counts["integrity_failure"]:
        result = "fail"
    elif counts["match"]:
        result = "pass"
    else:
        result = "inconclusive"
    return {
        "schema_version": "jcheng.skill.replay_report.v1",
        "dataset_id": dataset_id,
        "provider": provider_id,
        "result": result,
        "counts": counts,
        "records": rows,
    }


def integrity_row(record_id: str, path: str, expected: str | None, actual: str | None, note: str) -> dict:
    """Build an integrity-failure row without running a provider."""

    return {
        "record_id": record_id,
        "path": path,
        "record_sha256": actual or "sha256:" + "0" * 64,
        "status": "integrity_failure",
        "recorded_status": "unknown",
        "current_status": "unknown",
        "recorded_failure_code": None,
        "current_failure_code": None,
        "note": note if expected is None or actual == expected else f"hash {actual} != manifest {expected}",
    }


def manifest_entry(root: Path, record_id: str) -> dict | None:
    """Return the manifest entry for a record id, if the manifest exists."""

    try:
        manifest = load_manifest(root)
    except SkillError:
        return None
    return next((entry for entry in manifest["records"] if entry.get("record_id") == record_id), None)


def check_record_file(root: Path, record_path: Path, record: dict) -> str | None:
    """Check a record file against its manifest entry.

    Returns an error message, or None when the file is absent from the manifest
    (an ad-hoc record) or matches it.
    """

    entry = manifest_entry(root, record["record_id"])
    if entry is None:
        return None
    actual = file_sha256(record_path)
    expected = entry.get("sha256")
    if expected is not None and actual != expected:
        return f"record file hash {actual} does not match the manifest {expected}"
    return None


def verify_file_entry(root: Path, entry: dict) -> tuple[dict | None, str | None]:
    """Resolve a manifest entry, check its file hash and load the record."""

    relative = entry.get("path")
    if not isinstance(relative, str):
        return None, "manifest entry has no path"
    path = (root / relative).expanduser()
    try:
        path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None, f"{relative!r} escapes the repository root"
    if not path.is_file():
        return None, f"{relative!r} is missing"
    expected = entry.get("sha256")
    actual = file_sha256(path)
    if expected is not None and actual != expected:
        return None, f"file hash {actual} does not match the manifest {expected}"
    try:
        record = load_record(path)
    except SkillError as error:
        return None, error.message
    if record["record_id"] != entry.get("record_id"):
        return None, f"record id {record['record_id']!r} does not match the manifest"
    return record, None


def compare_entry(
    record: dict,
    relative: str,
    current_result: dict,
    provider_kind: str,
) -> dict:
    return verify_record(record, relative, current_result, provider_kind)


__all__ = [
    "ALL_SKILLS",
    "MANIFEST_PATH",
    "HANDLERS",
    "build_report",
    "check_record_file",
    "compare_entry",
    "integrity_row",
    "load_manifest",
    "load_record",
    "manifest_entry",
    "reconstruct_invocation",
    "record_hash",
    "run",
    "verify_file_entry",
    "verify_record",
]
