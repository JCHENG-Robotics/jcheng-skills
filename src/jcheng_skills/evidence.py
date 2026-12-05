"""Evidence-reference validation.

A local reference must resolve inside the repository and its recorded hash must
match. An external reference is a pointer to a merged commit or a tag in another
JCHENG repository; it is never fetched and it never makes this repository's
implementation verified.
"""

from __future__ import annotations

from pathlib import Path

from .hashing import file_sha256
from .model import Issue, ValidationReport

LOCAL_LEVELS = {"L0", "L1", "L2", "L3", "L4", "L5"}


def _relative(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _resolve_inside(root: Path, reference: str) -> Path | None:
    candidate = (root / reference).expanduser()
    try:
        resolved = candidate.resolve()
        resolved.relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return resolved


def validate_evidence(
    skill: dict,
    root: Path,
    report: ValidationReport,
    skill_path: str,
) -> None:
    """Validate every evidence entry and the declared verification level."""

    seen: set[str] = set()
    local_supporting = 0
    any_supporting = 0
    for index, entry in enumerate(skill.get("evidence", [])):
        identifier = entry["id"]
        if identifier in seen:
            report.add("evidence.duplicate_id", skill_path, f"evidence[{index}] repeats id {identifier!r}")
        seen.add(identifier)
        if entry["level"] not in LOCAL_LEVELS:
            report.add("evidence.level", skill_path, f"{identifier}: unknown level {entry['level']!r}")

        if entry["scope"] == "local":
            path = _resolve_inside(root, entry["path"])
            if path is None:
                report.add(
                    "evidence.path_outside_root",
                    skill_path,
                    f"{identifier}: path {entry['path']!r} escapes the repository root",
                )
                continue
            if not path.is_file():
                report.add("evidence.missing", skill_path, f"{identifier}: missing {entry['path']!r}")
                continue
            actual = file_sha256(path)
            if actual != entry["sha256"]:
                report.add(
                    "evidence.hash_mismatch",
                    skill_path,
                    f"{identifier}: recorded {entry['sha256']} != actual {actual}",
                )
            elif entry["supports_claim"]:
                local_supporting += 1
                any_supporting += 1
        else:
            if entry["supports_claim"]:
                any_supporting += 1
            if not entry["path"]:
                report.add("evidence.external_path", skill_path, f"{identifier}: external path is empty")

    verification = skill["verification"]
    if verification == "Verified":
        if local_supporting == 0:
            report.add(
                "evidence.verification",
                skill_path,
                "Verified requires at least one local evidence file with supports_claim: true",
            )
    if verification == "Partially verified" and any_supporting == 0:
        report.add(
            "evidence.verification",
            skill_path,
            "Partially verified requires at least one supporting evidence entry",
        )

    lifecycle = skill["lifecycle"]
    if lifecycle == "verified" and verification != "Verified":
        report.add("lifecycle.verification", skill_path, "lifecycle verified requires verification Verified")
    if verification == "Verified" and lifecycle != "verified":
        report.add("lifecycle.verification", skill_path, "verification Verified requires lifecycle verified")
