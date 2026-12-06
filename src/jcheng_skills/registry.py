"""Registry loading and relationship validation.

JSON Schema enforces shape. This module enforces what JSON Schema cannot:
unique IDs, path containment, registry/profile agreement, provider coverage,
capability matching and evidence consistency.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .bindings import ROOT_FILES, resolve_inside
from .capability import match
from .errors import SkillError
from .evidence import validate_evidence
from .loader import load_yaml
from .model import (
    BindingSummary,
    CompatibilityReport,
    ProviderSummary,
    SkillSummary,
    ValidationReport,
)
from .provider_modules import module_for
from .schema import validate_document


@dataclass
class Catalog:
    """Loaded documents plus the validation report."""

    root: Path
    report: ValidationReport
    #: The active (highest) version of each skill ID, kept for the existing
    #: "one skill ID -> one active definition" callers.
    skills: dict[str, tuple[dict, str]] = field(default_factory=dict)
    #: Every loaded version, keyed by (skill_id, version). This is the exact
    #: resolution surface for bindings, replay and the consumer.
    skill_versions: dict[tuple[str, str], tuple[dict, str]] = field(default_factory=dict)
    providers: dict[str, dict] = field(default_factory=dict)
    bindings: dict[str, tuple[dict, str]] = field(default_factory=dict)
    profiles: dict[str, tuple[dict, str]] = field(default_factory=dict)
    skill_entries: dict[tuple[str, str], dict] = field(default_factory=dict)
    binding_entries: dict[str, dict] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.report.ok

    def skill(self, skill_id: str, version: str | None = None) -> dict:
        """Return the active version, or the exact requested version."""

        if version is None:
            try:
                return self.skills[skill_id][0]
            except KeyError as error:
                raise SkillError(self.root, f"unknown skill id {skill_id!r}") from error
        try:
            return self.skill_versions[(skill_id, version)][0]
        except KeyError as error:
            raise SkillError(self.root, f"unknown skill {skill_id!r}@{version}") from error

    def binding(self, binding_id: str) -> dict:
        try:
            return self.bindings[binding_id][0]
        except KeyError as error:
            raise SkillError(self.root, f"unknown binding id {binding_id!r}") from error

    def provider_for(self, skill: dict) -> dict:
        for provider_id in skill["providers"]["implemented"]:
            provider = self.providers.get(provider_id)
            if provider is not None and skill["id"] in provider["supported_skills"]:
                return provider
        raise SkillError(self.root, f"no loaded provider implements {skill['id']!r}")

    def provider(self, provider_id: str) -> dict:
        try:
            return self.providers[provider_id]
        except KeyError as error:
            raise SkillError(self.root, f"unknown provider id {provider_id!r}") from error


def _relative(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _check_finite(value: Any, path: str, report: ValidationReport, trail: str = "$") -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, float) and not math.isfinite(value):
        report.add("value.non_finite", path, f"{trail} is not a finite number")
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, path, report, f"{trail}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _check_finite(item, path, report, f"{trail}[{index}]")


def _load(
    root: Path,
    relative: str,
    kind: str,
    report: ValidationReport,
    label: str,
) -> dict | None:
    path = resolve_inside(root, relative)
    if path is None:
        report.add("path.outside_root", relative, f"{label} escapes the repository root")
        return None
    if not path.is_file():
        report.add("document.missing", relative, f"missing {label}")
        return None
    try:
        document = load_yaml(path)
    except SkillError as error:
        report.add("document.parse", relative, error.message)
        return None
    if not isinstance(document, dict):
        report.add("document.type", relative, f"{label} must be a mapping")
        return None
    issues = validate_document(kind, document, relative)
    report.issues.extend(issues)
    _check_finite(document, relative, report)
    if issues:
        return None
    return document


def _unique(items: list, key: str, section: str, path: str, report: ValidationReport) -> None:
    seen: set[Any] = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict) or key not in item:
            continue
        value = item[key]
        if value in seen:
            report.add("ids.duplicate", path, f"{section}[{index}] repeats {key} {value!r}")
        seen.add(value)


def _duplicates(document: dict, path: str, report: ValidationReport) -> None:
    for section, key in (
        ("inputs", "name"),
        ("outputs", "name"),
        ("frames", "name"),
        ("preconditions", "id"),
        ("postconditions", "id"),
        ("failure_taxonomy", "code"),
        ("evidence", "id"),
        ("required_capabilities", "id"),
        ("required_measures", "key"),
    ):
        _unique(document.get(section, []), key, section, path, report)
    if "provenance" in document:
        _unique(document["provenance"].get("sources", []), "reference", "provenance.sources", path, report)
    if "roles" in document:
        roles = document["roles"]
        if roles and isinstance(roles[0], str):
            _unique([{"key": name} for name in roles], "key", "roles", path, report)
        else:
            _unique(roles, "name", "roles", path, report)
            for role in roles:
                _unique(
                    [{"key": key} for key in role.get("capabilities", [])],
                    "key",
                    f"roles.{role.get('name')}.capabilities",
                    path,
                    report,
                )
                _unique(role.get("measures", []), "key", f"roles.{role.get('name')}.measures", path, report)
    if "frames" in document:
        _unique(
            [{"key": item.get("skill_frame")} for item in document.get("frames", [])],
            "key",
            "binding.frames",
            path,
            report,
        )


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _skill_documents(
    root: Path, registry: dict, report: ValidationReport
) -> tuple[dict[str, tuple[dict, str]], dict[tuple[str, str], tuple[dict, str]], dict[tuple[str, str], dict]]:
    """Load every registered skill version.

    A skill ID may appear more than once with different versions. The
    ``(id, version)`` key is the exact identity; the highest version is the
    active definition used by the existing one-version callers.
    """

    versions: dict[tuple[str, str], tuple[dict, str]] = {}
    active: dict[str, tuple[dict, str]] = {}
    entries: dict[tuple[str, str], dict] = {}
    seen: set[tuple[str, str]] = set()
    for entry in registry["skills"]:
        skill_id = entry["id"]
        version = entry["version"]
        key = (skill_id, version)
        if key in seen:
            report.add(
                "registry.duplicate_id",
                ROOT_FILES["skill_registry"],
                f"duplicate skill {skill_id!r}@{version}",
            )
            continue
        seen.add(key)
        entries[key] = entry
        name = skill_id.split(".", 1)[1]
        expected_active = f"skills/{entry['category']}/{name}.yaml"
        expected_archive = f"skills/archive/{version}/{entry['category']}/{name}.yaml"
        if entry["path"] not in {expected_active, expected_archive}:
            report.add(
                "registry.path",
                ROOT_FILES["skill_registry"],
                f"{skill_id}@{version}: path {entry['path']!r} should be {expected_active!r} or {expected_archive!r}",
            )
        path = resolve_inside(root, entry["path"])
        if path is None:
            report.add("path.outside_root", entry["path"], f"{skill_id}@{version}: path escapes the repository root")
            continue
        if not path.is_file():
            report.add("path.missing", entry["path"], f"{skill_id}@{version}: skill definition is missing")
            continue
        try:
            document = load_yaml(path)
        except SkillError as error:
            report.add("document.parse", entry["path"], error.message)
            continue
        if not isinstance(document, dict):
            report.add("document.type", entry["path"], f"{skill_id}@{version}: definition must be a mapping")
            continue
        issues = validate_document("skill_definition", document, entry["path"])
        report.issues.extend(issues)
        _check_finite(document, entry["path"], report)
        if issues:
            continue
        if document["id"] != skill_id:
            report.add(
                "profile.id_mismatch",
                entry["path"],
                f"definition id {document['id']!r} != {skill_id!r}@{version}",
            )
            continue
        if not skill_id.startswith(f"{entry['category']}."):
            report.add(
                "profile.category_mismatch",
                entry["path"],
                f"id {skill_id!r} does not start with category {entry['category']!r}",
            )
        for field in ("version", "category", "lifecycle", "verification"):
            if document[field] != entry[field]:
                report.add(
                    "profile.registry_mismatch",
                    entry["path"],
                    f"{field}: registry {entry[field]!r} != definition {document[field]!r}",
                )
        _duplicates(document, entry["path"], report)
        validate_evidence(document, root, report, entry["path"])
        versions[key] = (document, entry["path"])
        current = active.get(skill_id)
        if current is None or _version_key(document["version"]) > _version_key(current[0]["version"]):
            active[skill_id] = (document, entry["path"])
    return active, versions, entries


#: Provider kinds admitted by Generation-1. A learned or hybrid provider needs
#: a model-provenance contract and a reviewed runner; it is still a declaration
#: in a skill definition, not a registry entry.
ADMITTED_KINDS = frozenset({"mock", "traditional", "replay"})


def _provider_handlers(provider: dict) -> dict | None:
    """Return the registered provider module's handler map, or None."""

    implementation = provider["implementation"]
    if implementation["entrypoint"] != "run":
        return None
    try:
        module = module_for(provider)
    except KeyError:
        return None
    handlers = getattr(module, "HANDLERS", None)
    return handlers if isinstance(handlers, dict) else None


def _provider_documents(
    root: Path, registry: dict, report: ValidationReport
) -> dict[str, dict]:
    providers: dict[str, dict] = {}
    seen: set[str] = set()
    for provider in registry["providers"]:
        provider_id = provider["id"]
        path = ROOT_FILES["provider_registry"]
        if provider_id in seen:
            report.add("registry.duplicate_id", path, f"duplicate provider id {provider_id!r}")
            continue
        seen.add(provider_id)
        if len(set(provider["supported_skills"])) != len(provider["supported_skills"]):
            report.add("ids.duplicate", path, f"{provider_id}: supported_skills repeats an id")
        kind = provider["kind"]
        if kind not in ADMITTED_KINDS:
            report.add(
                "provider.not_admitted",
                path,
                f"{provider_id}: {kind!r} is not admitted in Generation-1; it needs a reviewed "
                "runner and, for learned/hybrid, a model-provenance contract",
            )
        if provider["requires_hardware"]:
            report.add(
                "provider.hardware",
                path,
                f"{provider_id}: the repository is offline; no provider may require hardware",
            )
        if kind == "mock":
            if not provider["simulated"]:
                report.add(
                    "provider.mock_contract",
                    path,
                    f"{provider_id}: a mock provider must be simulated",
                )
            if provider["evidence_level"] not in {"L0", "L1"}:
                report.add(
                    "provider.mock_evidence",
                    path,
                    f"{provider_id}: a mock provider may only claim L0 or L1 evidence",
                )
        elif kind == "traditional":
            if provider["simulated"]:
                report.add(
                    "provider.traditional_contract",
                    path,
                    f"{provider_id}: a traditional offline provider is not simulated",
                )
            if provider["evidence_level"] not in {"L0", "L1", "L2", "L3"}:
                report.add(
                    "provider.traditional_evidence",
                    path,
                    f"{provider_id}: an offline traditional provider may claim at most L3",
                )
        elif kind == "replay":
            if provider["simulated"]:
                report.add(
                    "provider.replay_contract",
                    path,
                    f"{provider_id}: a replay provider replays records; it is not simulated",
                )
            if provider["evidence_level"] != "L4":
                report.add(
                    "provider.replay_evidence",
                    path,
                    f"{provider_id}: a replay provider must claim L4 replay evidence",
                )
        handlers = _provider_handlers(provider)
        if handlers is None:
            report.add(
                "provider.implementation",
                path,
                f"{provider_id}: {provider['implementation']['module']}:"
                f"{provider['implementation']['entrypoint']} exposes no handler map",
            )
        else:
            for skill_id in provider["supported_skills"]:
                if skill_id not in handlers:
                    report.add(
                        "provider.skill_unimplemented",
                        path,
                        f"{provider_id}: no implementation for {skill_id!r}",
                    )
        providers[provider_id] = provider
    return providers


def _binding_documents(
    root: Path,
    registry: dict,
    skill_versions: dict[tuple[str, str], tuple[dict, str]],
    report: ValidationReport,
) -> tuple[dict[str, tuple[dict, str]], dict[str, tuple[dict, str]], dict[str, dict]]:
    bindings: dict[str, tuple[dict, str]] = {}
    profiles: dict[str, tuple[dict, str]] = {}
    entries: dict[str, dict] = {}
    seen: set[str] = set()
    for entry in registry["bindings"]:
        binding_id = entry["id"]
        if binding_id in seen:
            report.add("registry.duplicate_id", ROOT_FILES["binding_registry"], f"duplicate binding id {binding_id!r}")
            continue
        seen.add(binding_id)
        entries[binding_id] = entry
        expected_path = f"profiles/bindings/{binding_id}.yaml"
        if entry["path"] != expected_path:
            report.add(
                "registry.path",
                ROOT_FILES["binding_registry"],
                f"{binding_id}: path {entry['path']!r} should be {expected_path!r}",
            )
        path = resolve_inside(root, entry["path"])
        if path is None:
            report.add("path.outside_root", entry["path"], f"{binding_id}: path escapes the repository root")
            continue
        if not path.is_file():
            report.add("path.missing", entry["path"], f"{binding_id}: binding is missing")
            continue
        try:
            document = load_yaml(path)
        except SkillError as error:
            report.add("document.parse", entry["path"], error.message)
            continue
        if not isinstance(document, dict):
            report.add("document.type", entry["path"], f"{binding_id}: binding must be a mapping")
            continue
        issues = validate_document("embodiment_binding", document, entry["path"])
        report.issues.extend(issues)
        _check_finite(document, entry["path"], report)
        if issues:
            continue
        if document["id"] != binding_id:
            report.add("profile.id_mismatch", entry["path"], f"binding id {document['id']!r} != {binding_id!r}")
            continue
        _duplicates(document, entry["path"], report)
        if document["verification"] != "Unverified":
            report.add(
                "binding.simulated_verification",
                entry["path"],
                "a simulated binding may not claim a verified state",
            )

        profile_relative = f"profiles/embodiments/{document['embodiment_profile']}.yaml"
        profile_path = resolve_inside(root, profile_relative)
        profile = None
        if profile_path is None or not profile_path.is_file():
            report.add(
                "binding.profile_missing",
                entry["path"],
                f"{binding_id}: unknown embodiment profile {document['embodiment_profile']!r}",
            )
        else:
            try:
                profile = load_yaml(profile_path)
            except SkillError as error:
                report.add("document.parse", profile_relative, error.message)
                profile = None
            if isinstance(profile, dict):
                profile_issues = validate_document("embodiment_profile", profile, profile_relative)
                report.issues.extend(profile_issues)
                _check_finite(profile, profile_relative, report)
                if profile_issues:
                    profile = None
            elif profile is not None:
                report.add("document.type", profile_relative, "embodiment profile must be a mapping")
                profile = None
            if profile is not None:
                if profile["id"] != document["embodiment_profile"]:
                    report.add(
                        "profile.id_mismatch",
                        profile_relative,
                        f"profile id {profile['id']!r} != {document['embodiment_profile']!r}",
                    )
                    profile = None
                elif profile["embodiment_ref"] != document["embodiment_ref"]:
                    report.add(
                        "profile.ref_mismatch",
                        entry["path"],
                        f"binding names {document['embodiment_ref']!r}, profile names {profile['embodiment_ref']!r}",
                    )
                    profile = None
                else:
                    _duplicates(profile, profile_relative, report)
                    role_names = {item["name"] for item in profile["roles"]}
                    for role_name in document["roles"]:
                        if role_name not in role_names:
                            report.add(
                                "binding.role_unknown",
                                entry["path"],
                                f"{binding_id}: profile defines no role {role_name!r}",
                            )
                    profiles[profile["id"]] = (profile, profile_relative)

        for reference in entry["skills"]:
            skill = skill_versions.get((reference["id"], reference["version"]))
            if skill is None:
                report.add(
                    "binding.skill_unknown",
                    entry["path"],
                    f"{binding_id}: unknown skill {reference['id']!r}@{reference['version']}",
                )
                continue
            if skill[0]["version"] != reference["version"]:
                report.add(
                    "binding.skill_version",
                    entry["path"],
                    f"{binding_id}: {reference['id']} version {reference['version']!r} "
                    f"!= definition {skill[0]['version']!r}",
                )
        if profile is not None:
            for reference in entry["skills"]:
                skill = skill_versions.get((reference["id"], reference["version"]))
                if skill is None or skill[0]["version"] != reference["version"]:
                    continue
                report_match = match(skill[0], document, profile)
                for finding in report_match.findings:
                    if finding.severity == "error":
                        report.add(
                            f"compatibility.{finding.code}",
                            entry["path"],
                            f"{binding_id}/{reference['id']}: {finding.message}",
                        )
        bindings[binding_id] = (document, entry["path"])
    return bindings, profiles, entries


def load_catalog(root: Path) -> Catalog:
    """Load every registered document and validate the repository."""

    resolved = root.resolve()
    report = ValidationReport(root=str(resolved))
    catalog = Catalog(root=resolved, report=report)
    if not resolved.is_dir():
        report.add("root.missing", str(resolved), "repository root is not a directory")
        return catalog

    skill_registry = _load(resolved, ROOT_FILES["skill_registry"], "skill_registry", report, "skill registry")
    provider_registry = _load(
        resolved, ROOT_FILES["provider_registry"], "provider_registry", report, "provider registry"
    )
    binding_registry = _load(
        resolved, ROOT_FILES["binding_registry"], "binding_registry", report, "binding registry"
    )
    if skill_registry is None or provider_registry is None or binding_registry is None:
        return catalog

    active, skill_versions, skill_entries = _skill_documents(resolved, skill_registry, report)
    providers = _provider_documents(resolved, provider_registry, report)
    bindings, profiles, binding_entries = _binding_documents(
        resolved, binding_registry, skill_versions, report
    )

    catalog.skills = active
    catalog.skill_versions = skill_versions
    catalog.skill_entries = skill_entries
    catalog.providers = providers
    catalog.bindings = bindings
    catalog.profiles = profiles
    catalog.binding_entries = binding_entries

    bound_skills = {
        (reference["id"], reference["version"])
        for entry in binding_entries.values()
        for reference in entry["skills"]
    }
    for (skill_id, version), (skill, path) in skill_versions.items():
        implemented = skill["providers"]["implemented"]
        if not implemented:
            report.add("skill.no_provider", path, f"{skill_id}@{version}: no implemented provider")
        for provider_id in implemented:
            provider = providers.get(provider_id)
            if provider is None:
                report.add(
                    "skill.provider_unknown",
                    path,
                    f"{skill_id}@{version}: unknown provider {provider_id!r}",
                )
            elif skill_id not in provider["supported_skills"]:
                report.add(
                    "skill.provider_mismatch",
                    path,
                    f"{skill_id}@{version}: provider {provider_id!r} does not declare it",
                )
        if all(providers.get(item, {}).get("kind") == "mock" for item in implemented):
            if skill["verification"] != "Unverified":
                report.add(
                    "skill.mock_verification",
                    path,
                    f"{skill_id}@{version}: a mock-only skill must stay Unverified; external evidence does not verify this implementation",
                )
        if (skill_id, version) not in bound_skills:
            report.add("skill.no_binding", path, f"{skill_id}@{version}: no binding declares it")

    summaries = [
        SkillSummary(
            id=skill["id"],
            version=skill["version"],
            category=skill["category"],
            lifecycle=skill["lifecycle"],
            verification=skill["verification"],
            path=path,
            providers=tuple(skill["providers"]["implemented"]),
            inputs=len(skill["inputs"]),
            outputs=len(skill["outputs"]),
        )
        for skill, path in skill_versions.values()
    ]
    report.versions = summaries
    report.skills = [
        SkillSummary(
            id=skill["id"],
            version=skill["version"],
            category=skill["category"],
            lifecycle=skill["lifecycle"],
            verification=skill["verification"],
            path=path,
            providers=tuple(skill["providers"]["implemented"]),
            inputs=len(skill["inputs"]),
            outputs=len(skill["outputs"]),
        )
        for skill, path in active.values()
    ]
    report.providers = [
        ProviderSummary(
            id=provider["id"],
            kind=provider["kind"],
            simulated=provider["simulated"],
            supported_skills=tuple(provider["supported_skills"]),
        )
        for provider in providers.values()
    ]
    report.bindings = [
        BindingSummary(
            id=binding[0]["id"],
            embodiment_ref=binding[0]["embodiment_ref"],
            embodiment_profile=binding[0]["embodiment_profile"],
            skills=tuple(item["id"] for item in binding_entries[binding[0]["id"]]["skills"]),
        )
        for binding in bindings.values()
    ]
    return catalog


def validate_root(root: Path) -> ValidationReport:
    """Validate a repository root and return only the report."""

    return load_catalog(root).report


def compatibility_report(
    catalog: Catalog,
    skill_id: str,
    binding_id: str,
    version: str | None = None,
) -> CompatibilityReport:
    skill = catalog.skill(skill_id, version)
    binding = catalog.binding(binding_id)
    profile, _ = catalog.profiles[binding["embodiment_profile"]]
    return match(skill, binding, profile)
