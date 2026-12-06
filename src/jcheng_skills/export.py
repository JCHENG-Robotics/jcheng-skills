"""Read-only catalog export for a consumer.

The export is a resolution view, not a second registry: it is generated from
the loaded catalog, carries the exact skill version, binding content hash,
provider identity and required postconditions, and contains no mutable state.
It never includes a replay record; a replay consumer supplies the record from
the hash-pinned replay manifest.
"""

from __future__ import annotations

from typing import Any

from .hashing import document_hash
from .registry import Catalog

EXPORT_SCHEMA = "jcheng.skill.catalog_export.v1"
PROVIDER_PREFERENCE = ("replay.recorded", "traditional.geometric", "mock.geometric")


def claim_scope(skill: dict) -> str:
    """Classify a skill for the consumer candidate.

    ``precision.align`` and the verification skills are measurement
    predicates; every manipulation, insert and recovery skill claims an
    action. This is a consumer-side classification, not a new skill field.
    """

    if skill["id"] == "precision.align" or skill["id"].startswith("verification."):
        return "measurement"
    return "action"


def _provider_evidence_class(provider: dict) -> str:
    kind = provider["kind"]
    if kind == "mock":
        return "mock"
    if kind == "replay":
        return "replay"
    return "offline"


def _provider_for(skill: dict, catalog: Catalog) -> dict:
    for provider_id in PROVIDER_PREFERENCE:
        provider = catalog.providers.get(provider_id)
        if provider is None:
            continue
        if skill["id"] in provider["supported_skills"]:
            return provider
    raise ValueError(f"no exportable provider implements {skill['id']!r}")


def catalog_export(catalog: Catalog) -> dict[str, Any]:
    """Return the exact resolution catalog for every (skill, binding) pair."""

    entries: list[dict[str, Any]] = []
    for binding_id, binding_entry in sorted(catalog.binding_entries.items()):
        binding, binding_path = catalog.bindings[binding_id]
        profile = catalog.profiles[binding["embodiment_profile"]][0]
        binding_hash = document_hash([(binding_path, binding)])
        for reference in binding_entry["skills"]:
            skill = catalog.skill(reference["id"], reference["version"])
            provider = _provider_for(skill, catalog)
            entries.append(
                {
                    "id": skill["id"],
                    "version": skill["version"],
                    "binding_id": binding_id,
                    "binding_hash": binding_hash,
                    "profile_id": profile["id"],
                    "profile_version": profile.get("profile_version", "unversioned"),
                    "provider": {
                        "id": provider["id"],
                        "version": provider["version"],
                        "kind": provider["kind"],
                        "evidence_class": _provider_evidence_class(provider),
                    },
                    "claim_scope": claim_scope(skill),
                    "required_postconditions": [
                        item["id"] for item in skill["postconditions"]
                    ],
                }
            )
    entries.sort(key=lambda item: (item["id"], item["version"], item["binding_id"]))
    return {
        "schema_version": EXPORT_SCHEMA,
        "contract_version": "1.0.0",
        "skills": entries,
    }
