"""Canonical content hashing for skill declarations.

Mappings are key-sorted, list order is preserved and generation timestamps are
dropped. The digest is an offline identity aid, not a signature, not a safety
approval and not a deployment authorization.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from .errors import SkillError

HASH_PREFIX = "sha256"

NON_SEMANTIC_KEYS = frozenset(
    {
        "exported_at",
        "generated",
        "generated_at",
        "generated_on",
        "generated_time",
        "generated_timestamp",
        "snapshot_at",
        "timestamp",
    }
)


def _canonicalise(value: Any, path: str) -> Any:
    if isinstance(value, dict):
        canonical: dict[str, Any] = {}
        for key in sorted(value, key=str):
            if not isinstance(key, str):
                raise SkillError(path, f"non-string mapping key {key!r}")
            if key in NON_SEMANTIC_KEYS:
                continue
            canonical[key] = _canonicalise(value[key], path)
        return canonical
    if isinstance(value, list):
        return [_canonicalise(item, path) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise SkillError(path, f"unsupported value type {type(value).__name__}")


def canonical_document(document: Mapping[str, Any], path: str = "<document>") -> dict[str, Any]:
    """Canonicalise one declaration document for hashing or comparison."""

    if not isinstance(document, Mapping):
        raise SkillError(path, "declaration document must be a mapping")
    canonical = _canonicalise(dict(document), path)
    if not isinstance(canonical, dict):  # pragma: no cover - defensive
        raise SkillError(path, "declaration document must be a mapping")
    return canonical


def canonical_bytes(documents: list[tuple[str, Mapping[str, Any]]]) -> bytes:
    """Frame and serialise documents by path, then join deterministically."""

    parts: list[bytes] = []
    for relative, document in sorted(documents, key=lambda item: item[0]):
        canonical = canonical_document(document, relative)
        serialised = json.dumps(
            canonical,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        parts.append(relative.encode("utf-8") + b"\0" + serialised.encode("utf-8"))
    return b"\n".join(parts) + b"\n"


def document_hash(documents: list[tuple[str, Mapping[str, Any]]]) -> str:
    """Return ``sha256:<hex>`` over a framed document set."""

    digest = hashlib.sha256(canonical_bytes(documents)).hexdigest()
    return f"{HASH_PREFIX}:{digest}"


def file_sha256(path) -> str:
    """Return ``sha256:<hex>`` for a file's raw bytes."""

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"{HASH_PREFIX}:{digest.hexdigest()}"
