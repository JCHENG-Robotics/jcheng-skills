"""Binding and embodiment-profile loading.

Bindings are repository-local adaptations. They select roles from a mock
embodiment profile and map the skill's semantic frames to fixture frames. They
never define a device fact.
"""

from __future__ import annotations

from pathlib import Path

from .errors import SkillError
from .loader import load_yaml
from .schema import validate_document

ROOT_FILES = {
    "skill_registry": "registry/skills.yaml",
    "provider_registry": "registry/providers.yaml",
    "binding_registry": "registry/bindings.yaml",
}


def _relative(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def resolve_inside(base: Path, reference: str) -> Path | None:
    """Resolve a relative reference, rejecting absolute paths and escapes."""

    candidate = (base / reference).expanduser()
    try:
        resolved = candidate.resolve()
        resolved.relative_to(base.resolve())
    except (OSError, ValueError):
        return None
    return resolved


def load_document(root: Path, relative: str, kind: str) -> tuple[dict, str]:
    """Load one YAML document and validate it against ``kind``.

    Returns the document and its repository-relative path. Raises
    :class:`SkillError` on a missing, unreadable or invalid document.
    """

    resolved_root = root.resolve()
    path = resolve_inside(resolved_root, relative)
    if path is None:
        raise SkillError(resolved_root, f"{relative!r} escapes the repository root")
    if not path.is_file():
        raise SkillError(resolved_root, f"missing {relative!r}")
    document = load_yaml(path)
    if not isinstance(document, dict):
        raise SkillError(path, "document must be a mapping")
    issues = validate_document(kind, document, _relative(resolved_root, path))
    if issues:
        detail = "; ".join(f"{issue.path}: {issue.message}" for issue in issues)
        raise SkillError(path, detail)
    return document, _relative(resolved_root, path)


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def load_skill(root: Path, skill_id: str, version: str | None = None) -> tuple[dict, str]:
    registry, _ = load_document(root, ROOT_FILES["skill_registry"], "skill_registry")
    entries = [item for item in registry["skills"] if item["id"] == skill_id]
    if version is not None:
        entries = [item for item in entries if item["version"] == version]
    if not entries:
        detail = f"unknown skill id {skill_id!r}" if version is None else f"unknown skill {skill_id!r}@{version}"
        raise SkillError(root / ROOT_FILES["skill_registry"], detail)
    entry = max(entries, key=lambda item: _version_key(item["version"]))
    document, path = load_document(root, entry["path"], "skill_definition")
    if document["id"] != skill_id:
        raise SkillError(path, f"definition id {document['id']!r} does not match registry id {skill_id!r}")
    if document["version"] != entry["version"]:
        raise SkillError(path, f"definition version {document['version']!r} != registry {entry['version']!r}")
    return document, path


def load_binding(root: Path, binding_id: str) -> tuple[dict, str]:
    registry, _ = load_document(root, ROOT_FILES["binding_registry"], "binding_registry")
    entry = next((item for item in registry["bindings"] if item["id"] == binding_id), None)
    if entry is None:
        raise SkillError(root / ROOT_FILES["binding_registry"], f"unknown binding id {binding_id!r}")
    document, path = load_document(root, entry["path"], "embodiment_binding")
    if document["id"] != binding_id:
        raise SkillError(path, f"binding id {document['id']!r} does not match registry id {binding_id!r}")
    return document, path


def load_profile(root: Path, profile_id: str) -> tuple[dict, str]:
    relative = f"profiles/embodiments/{profile_id}.yaml"
    document, path = load_document(root, relative, "embodiment_profile")
    if document["id"] != profile_id:
        raise SkillError(path, f"profile id {document['id']!r} does not match {profile_id!r}")
    return document, path


def load_binding_bundle(
    root: Path, skill_id: str, binding_id: str, version: str | None = None
) -> tuple[dict, dict, dict, dict, str]:
    """Load a skill, its binding, the binding profile and the registry entry."""

    skill, skill_path = load_skill(root, skill_id, version)
    binding, binding_path = load_binding(root, binding_id)
    profile, _ = load_profile(root, binding["embodiment_profile"])
    registry, _ = load_document(root, ROOT_FILES["binding_registry"], "binding_registry")
    entry = next(item for item in registry["bindings"] if item["id"] == binding_id)
    return skill, binding, profile, entry, skill_path


def frame_map(binding: dict) -> dict[str, str]:
    return {item["skill_frame"]: item["embodiment_frame"] for item in binding["frames"]}


def binding_supports(entry: dict, skill_id: str, skill_version: str) -> bool:
    return any(
        item["id"] == skill_id and item["version"] == skill_version for item in entry["skills"]
    )
