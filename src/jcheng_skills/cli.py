"""Command-line entry point for the offline skill library."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .bindings import frame_map
from .errors import SkillError
from .hashing import document_hash
from .loader import load_json, load_yaml
from .registry import Catalog, compatibility_report, load_catalog
from .results import validate_result
from .schema import validate_document
from .providers import run as run_mock


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jcheng-skills",
        description="Offline skill library: validate declarations, match capabilities and run mock skills.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate the registries and every document")
    validate.add_argument("--root", default=".", help="repository root")
    validate.add_argument("--json", action="store_true", help="print the machine-readable report")

    listing = subparsers.add_parser("list", help="list registered skills")
    listing.add_argument("--root", default=".", help="repository root")
    listing.add_argument("--json", action="store_true", help="print JSON")

    show = subparsers.add_parser("show", help="show one skill definition")
    show.add_argument("skill_id")
    show.add_argument("--root", default=".", help="repository root")
    show.add_argument("--json", action="store_true", help="print JSON")

    explain = subparsers.add_parser("explain", help="explain a skill, its providers and bindings")
    explain.add_argument("skill_id")
    explain.add_argument("--root", default=".", help="repository root")
    explain.add_argument("--json", action="store_true", help="print JSON")

    compatibility = subparsers.add_parser("compatibility", help="match skills against bindings")
    compatibility.add_argument("--root", default=".", help="repository root")
    compatibility.add_argument("--skill", help="restrict to one skill id")
    compatibility.add_argument("--binding", help="restrict to one binding id")
    compatibility.add_argument("--json", action="store_true", help="print JSON")

    mock = subparsers.add_parser("test-mock", help="run one offline mock invocation")
    mock.add_argument("--root", default=".", help="repository root")
    mock.add_argument("--skill", required=True, help="skill id")
    mock.add_argument("--binding", required=True, help="binding id")
    mock.add_argument("--invocation", required=True, metavar="PATH", help="invocation YAML or JSON")
    mock.add_argument("--json", action="store_true", help="print the result document")

    return parser


def _print_issues(issues: Sequence) -> None:
    for issue in issues:
        print(f"[{issue.code}] {issue.path}: {issue.message}", file=sys.stderr)


def _catalog_or_error(root: Path) -> Catalog | None:
    catalog = load_catalog(root)
    if not catalog.ok:
        print(f"validation failed: {len(catalog.report.issues)} error(s)", file=sys.stderr)
        _print_issues(catalog.report.issues)
        return None
    return catalog


def _validate(root: Path, as_json: bool) -> int:
    catalog = load_catalog(root)
    report = catalog.report
    if as_json:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    elif report.ok:
        print(
            f"validated {len(report.skills)} skill(s), {len(report.providers)} provider(s), "
            f"{len(report.bindings)} binding(s), 0 errors"
        )
    else:
        print(f"validation failed: {len(report.issues)} error(s)", file=sys.stderr)
        _print_issues(report.issues)
    return 0 if report.ok else 1


def _list(root: Path, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    if as_json:
        print(json.dumps(catalog.report.to_dict(), indent=2, sort_keys=True))
        return 0
    for summary in catalog.report.skills:
        print(
            "\t".join(
                [
                    summary.id,
                    summary.version,
                    summary.category,
                    summary.lifecycle,
                    summary.verification,
                    summary.path,
                ]
            )
        )
    return 0


def _show(root: Path, skill_id: str, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        skill, path = catalog.skills[skill_id]
    except KeyError:
        print(f"error: unknown skill id {skill_id!r}", file=sys.stderr)
        return 1
    fingerprint = document_hash([(path, skill)])
    if as_json:
        print(
            json.dumps(
                {"fingerprint": fingerprint, "path": path, "definition": skill},
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    print(f"id: {skill['id']}")
    print(f"version: {skill['version']}")
    print(f"title: {skill['title']}")
    print(f"category: {skill['category']}")
    print(f"lifecycle: {skill['lifecycle']}")
    print(f"verification: {skill['verification']}")
    print(f"fingerprint: {fingerprint}")
    print(f"description: {skill['description']}")
    print("inputs:")
    for item in skill["inputs"]:
        frame = f" frame={item['frame']}" if "frame" in item else ""
        print(f"  {item['name']}: {item['type']} [{item['unit']}]{frame} required={item['required']}")
    print("outputs:")
    for item in skill["outputs"]:
        print(f"  {item['name']}: {item['type']} [{item['unit']}]")
    print("providers:")
    for provider in skill["providers"]["implemented"]:
        print(f"  {provider}")
    return 0


def _explain(root: Path, skill_id: str, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        skill, path = catalog.skills[skill_id]
    except KeyError:
        print(f"error: unknown skill id {skill_id!r}", file=sys.stderr)
        return 1
    reports = [
        compatibility_report(catalog, skill_id, binding_id)
        for binding_id, (_, _) in catalog.bindings.items()
        if any(item["id"] == skill_id for item in catalog.binding_entries[binding_id]["skills"])
    ]
    fingerprint = document_hash([(path, skill)])
    if as_json:
        print(
            json.dumps(
                {
                    "fingerprint": fingerprint,
                    "definition": skill,
                    "providers": [catalog.providers[item] for item in skill["providers"]["implemented"]],
                    "bindings": [report.to_dict() for report in reports],
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    print(f"skill: {skill['id']}@{skill['version']}")
    print(f"title: {skill['title']}")
    print(f"category: {skill['category']}  lifecycle: {skill['lifecycle']}  verification: {skill['verification']}")
    print(f"fingerprint: {fingerprint}")
    print(f"intent: {skill['intent']['statement']}")
    print("excludes:")
    for item in skill["intent"]["excludes"]:
        print(f"  - {item}")
    authority = skill["authority"]
    print(
        "authority: "
        f"execution={authority['execution']} motion_authority={authority['motion_authority']} "
        f"holds_lease={str(authority['holds_lease']).lower()}"
    )
    print(
        f"observation: required max_age_ms={skill['observation']['max_age_ms']} "
        f"sources={', '.join(skill['observation']['sources'])}"
    )
    print("requirements:")
    for item in skill["required_capabilities"]:
        print(f"  capability {item['id']} ({item['role']})")
    for item in skill["required_measures"]:
        print(f"  measure {item['key']} >= {item['minimum']} {item['unit']} ({item['role']})")
    print("frames:")
    for item in skill["frames"]:
        print(f"  {item['name']}: {item['description']}")
    print("inputs:")
    for item in skill["inputs"]:
        frame = f" frame={item['frame']}" if "frame" in item else ""
        print(f"  {item['name']}: {item['type']} [{item['unit']}]{frame} required={item['required']}")
    print("outputs:")
    for item in skill["outputs"]:
        print(f"  {item['name']}: {item['type']} [{item['unit']}]")
    print("preconditions:")
    for item in skill["preconditions"]:
        print(f"  {item['id']}: checked_by={item['checked_by']} required={item['required']}")
    print("postconditions:")
    for item in skill["postconditions"]:
        print(f"  {item['id']}: verification={item['verification']} physical=true")
    print("failure taxonomy:")
    for item in skill["failure_taxonomy"]:
        print(f"  {item['code']}: {item['category']} retry={item['retry']}")
    print("providers:")
    for provider_id in skill["providers"]["implemented"]:
        provider = catalog.providers[provider_id]
        print(f"  {provider_id}: kind={provider['kind']} simulated={str(provider['simulated']).lower()}")
    print("bindings:")
    for report in reports:
        state = "compatible" if report.ok else "INCOMPATIBLE"
        print(
            f"  {report.binding_id}: {state} embodiment={report.embodiment_ref} "
            f"simulated={str(report.simulated).lower()}"
        )
        for finding in report.findings:
            print(f"    [{finding.severity}] {finding.code}: {finding.message}")
    print("evidence:")
    for item in skill["evidence"]:
        scope = item["scope"]
        target = item["path"] if scope == "local" else f"{item['repo']}@{item['ref']}:{item['path']}"
        print(f"  [{item['level']}] {scope} {target} supports_claim={str(item['supports_claim']).lower()}")
        print(f"    {item['claim']}")
    return 0


def _selected_pairs(catalog: Catalog, skill_id: str | None, binding_id: str | None) -> list[tuple[str, str]]:
    if skill_id is not None and skill_id not in catalog.skills:
        raise SkillError(catalog.root, f"unknown skill id {skill_id!r}")
    if binding_id is not None and binding_id not in catalog.bindings:
        raise SkillError(catalog.root, f"unknown binding id {binding_id!r}")
    pairs: list[tuple[str, str]] = []
    for current_binding, entry in catalog.binding_entries.items():
        for reference in entry["skills"]:
            if skill_id is not None and reference["id"] != skill_id:
                continue
            if binding_id is not None and current_binding != binding_id:
                continue
            pairs.append((reference["id"], current_binding))
    if skill_id is not None and binding_id is not None and not pairs:
        raise SkillError(
            catalog.root,
            f"binding {binding_id!r} does not declare skill {skill_id!r}",
        )
    return sorted(pairs)


def _compatibility(root: Path, skill_id: str | None, binding_id: str | None, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        pairs = _selected_pairs(catalog, skill_id, binding_id)
    except SkillError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    reports = [compatibility_report(catalog, skill, binding) for skill, binding in pairs]
    if as_json:
        print(
            json.dumps(
                {
                    "result": "pass" if all(report.ok for report in reports) else "fail",
                    "pairs": [report.to_dict() for report in reports],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        for report in reports:
            print(
                f"{'PASS' if report.ok else 'FAIL'}\t{report.skill_id}@{report.skill_version}\t"
                f"{report.binding_id}\t{report.embodiment_ref}\tsimulated={str(report.simulated).lower()}"
            )
            for finding in report.findings:
                print(f"  [{finding.severity}] {finding.code}: {finding.message}")
    return 0 if all(report.ok for report in reports) else 1


def _load_invocation(path: Path) -> object:
    if path.suffix.lower() in {".yaml", ".yml"}:
        return load_yaml(path)
    return load_json(path)


def _test_mock(root: Path, skill_id: str, binding_id: str, invocation_path: Path, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        skill = catalog.skill(skill_id)
        binding = catalog.binding(binding_id)
        profile = catalog.profiles[binding["embodiment_profile"]][0]
        entry = catalog.binding_entries[binding_id]
        provider = catalog.provider_for(skill)
    except (SkillError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    try:
        invocation = _load_invocation(invocation_path)
    except SkillError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not isinstance(invocation, dict):
        print("error: invocation must be a mapping", file=sys.stderr)
        return 1
    issues = validate_document("skill_invocation", invocation, str(invocation_path))
    if issues:
        _print_issues(issues)
        return 1
    result = run_mock(skill, binding, profile, entry, invocation, provider)
    problems = validate_result(result, skill)
    result_issues = validate_document("skill_result", result, "<result>")
    problems.extend(f"{issue.path}: {issue.message}" for issue in result_issues)
    if problems:
        print("error: produced an inconsistent result", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"status: {result['status']}")
        print(f"simulated: {str(result['evidence']['simulated']).lower()}")
        print(f"execution: {result['execution']}  physical: {result['physical']}")
        print(f"auto_retry: {str(result['auto_retry']).lower()}")
        print(f"reason: {result['reason']}")
        if result["failure"] is not None:
            failure = result["failure"]
            print(f"failure: {failure['code']} ({failure['stage']}): {failure['message']}")
        print(f"binding: {result['binding']['id']} embodiment={result['binding']['embodiment_ref']}")
    return 0 if result["status"] == "simulated_success" else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    arguments = parser.parse_args(argv)
    root = Path(arguments.root)
    if arguments.command == "validate":
        return _validate(root, arguments.json)
    if arguments.command == "list":
        return _list(root, arguments.json)
    if arguments.command == "show":
        return _show(root, arguments.skill_id, arguments.json)
    if arguments.command == "explain":
        return _explain(root, arguments.skill_id, arguments.json)
    if arguments.command == "compatibility":
        return _compatibility(root, arguments.skill, arguments.binding, arguments.json)
    if arguments.command == "test-mock":
        return _test_mock(
            root,
            arguments.skill,
            arguments.binding,
            Path(arguments.invocation),
            arguments.json,
        )
    parser.error(f"unknown command: {arguments.command}")
    return 2
