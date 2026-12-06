"""Command-line entry point for the offline skill library."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from . import replay as replay_module
from .bindings import frame_map
from .errors import SkillError
from .export import catalog_export
from .hashing import document_hash, file_sha256
from .measurement import TOOLS, run_tool
from .loader import load_json, load_yaml
from .provider_modules import module_for
from .registry import Catalog, compatibility_report, load_catalog
from .results import validate_result
from .schema import validate_document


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
    show.add_argument("--version", help="exact skill version; default is the active version")
    show.add_argument("--root", default=".", help="repository root")
    show.add_argument("--json", action="store_true", help="print JSON")

    explain = subparsers.add_parser("explain", help="explain a skill, its providers and bindings")
    explain.add_argument("skill_id")
    explain.add_argument("--version", help="exact skill version; default is the active version")
    explain.add_argument("--root", default=".", help="repository root")
    explain.add_argument("--json", action="store_true", help="print JSON")

    compatibility = subparsers.add_parser("compatibility", help="match skills against bindings")
    compatibility.add_argument("--root", default=".", help="repository root")
    compatibility.add_argument("--skill", help="restrict to one skill id")
    compatibility.add_argument("--binding", help="restrict to one binding id")
    compatibility.add_argument("--json", action="store_true", help="print JSON")

    measure = subparsers.add_parser(
        "measure", help="run one offline measurement analyzer on a JSON payload"
    )
    measure.add_argument("--root", default=".", help="repository root (unused)")
    measure.add_argument("tool", choices=sorted(TOOLS))
    measure.add_argument("--input", required=True, metavar="PATH", help="JSON payload")
    measure.add_argument("--output", metavar="PATH", help="write JSON here instead of stdout")

    export = subparsers.add_parser(
        "export-catalog", help="write the read-only consumer resolution catalog"
    )
    export.add_argument("--root", default=".", help="repository root")
    export.add_argument("--output", metavar="PATH", help="write JSON here instead of stdout")

    mock = subparsers.add_parser("test-mock", help="run one offline mock invocation")
    mock.add_argument("--root", default=".", help="repository root")
    mock.add_argument("--skill", required=True, help="skill id")
    mock.add_argument("--binding", required=True, help="binding id")
    mock.add_argument("--invocation", required=True, metavar="PATH", help="invocation YAML or JSON")
    mock.add_argument("--json", action="store_true", help="print the result document")

    provider = subparsers.add_parser("test-provider", help="run one invocation through a named provider")
    provider.add_argument("--root", default=".", help="repository root")
    provider.add_argument("--skill", required=True, help="skill id")
    provider.add_argument("--binding", required=True, help="binding id")
    provider.add_argument("--provider", required=True, help="provider id")
    provider.add_argument("--invocation", metavar="PATH", help="invocation YAML or JSON")
    provider.add_argument("--record", metavar="PATH", help="replay record; builds the invocation")
    provider.add_argument("--json", action="store_true", help="print the result document")

    replay = subparsers.add_parser("replay", help="replay records and compare historical outcomes")
    replay.add_argument("--root", default=".", help="repository root")
    replay.add_argument(
        "action",
        choices=["verify", "show", "list"],
        help="verify compares a current provider with the records",
    )
    replay.add_argument("--provider", default="traditional.geometric", help="current provider id")
    replay.add_argument("--record", metavar="PATH", help="one record instead of the manifest")
    replay.add_argument("--json", action="store_true", help="print the machine-readable report")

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
            f"validated {len(report.skills)} active skill(s) ({len(report.versions)} version(s)), "
            f"{len(report.providers)} provider(s), {len(report.bindings)} binding(s), 0 errors"
        )
    else:
        print(f"validation failed: {len(report.issues)} error(s)", file=sys.stderr)
        _print_issues(report.issues)
    return 0 if report.ok else 1


def _measure(tool: str, input_path: Path, output: str | None) -> int:
    try:
        payload = json.loads(input_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            print("error: measurement payload must be a JSON object", file=sys.stderr)
            return 1
        report = run_tool(tool, payload)
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if output:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target}")
    else:
        print(text, end="")
    return 0


def _export_catalog(root: Path, output: str | None) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    document = catalog_export(catalog)
    text = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if output:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target} ({len(document['skills'])} entries)")
    else:
        print(text, end="")
    return 0


def _list(root: Path, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    if as_json:
        print(json.dumps(catalog.report.to_dict(), indent=2, sort_keys=True))
        return 0
    for summary in catalog.report.versions:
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


def _show(root: Path, skill_id: str, version: str | None, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        if version is None:
            skill, path = catalog.skills[skill_id]
        else:
            skill, path = catalog.skill_versions[(skill_id, version)]
    except KeyError:
        detail = f"unknown skill id {skill_id!r}" if version is None else f"unknown skill {skill_id!r}@{version}"
        print(f"error: {detail}", file=sys.stderr)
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


def _explain(root: Path, skill_id: str, version: str | None, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        if version is None:
            skill, path = catalog.skills[skill_id]
        else:
            skill, path = catalog.skill_versions[(skill_id, version)]
    except KeyError:
        detail = f"unknown skill id {skill_id!r}" if version is None else f"unknown skill {skill_id!r}@{version}"
        print(f"error: {detail}", file=sys.stderr)
        return 1
    reports = [
        compatibility_report(catalog, skill_id, binding_id, skill["version"])
        for binding_id, (_, _) in catalog.bindings.items()
        if any(
            item["id"] == skill_id and item["version"] == skill["version"]
            for item in catalog.binding_entries[binding_id]["skills"]
        )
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
    if skill_id is not None and not any(item[0] == skill_id for item in catalog.skill_versions):
        raise SkillError(catalog.root, f"unknown skill id {skill_id!r}")
    if binding_id is not None and binding_id not in catalog.bindings:
        raise SkillError(catalog.root, f"unknown binding id {binding_id!r}")
    pairs: list[tuple[str, str, str]] = []
    for current_binding, entry in catalog.binding_entries.items():
        for reference in entry["skills"]:
            if skill_id is not None and reference["id"] != skill_id:
                continue
            if binding_id is not None and current_binding != binding_id:
                continue
            pairs.append((reference["id"], reference["version"], current_binding))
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
    reports = [
        compatibility_report(catalog, skill, binding, version)
        for skill, version, binding in pairs
    ]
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


def _provider_module(provider: dict):
    return module_for(provider)


def _run_provider(
    skill: dict,
    binding: dict,
    profile: dict,
    entry: dict,
    invocation: dict,
    provider: dict,
) -> dict:
    return _provider_module(provider).run(skill, binding, profile, entry, invocation, provider)


def _result_problems(result: dict, skill: dict) -> list[str]:
    problems = validate_result(result, skill)
    problems.extend(
        f"{issue.path}: {issue.message}"
        for issue in validate_document("skill_result", result, "<result>")
    )
    return problems


def _print_result(result: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    print(f"status: {result['status']}")
    print(f"simulated: {str(result['evidence']['simulated']).lower()}")
    print(f"evidence: {result['evidence']['class']}")
    print(f"execution: {result['execution']}  physical: {result['physical']}")
    print(f"auto_retry: {str(result['auto_retry']).lower()}")
    print(f"reason: {result['reason']}")
    if result["failure"] is not None:
        failure = result["failure"]
        print(f"failure: {failure['code']} ({failure['stage']}): {failure['message']}")
    if result.get("replay") is not None:
        replay = result["replay"]
        print(f"replay: {replay['record_id']} recorded={replay['recorded_at']} status={replay['recorded_status']}")
    print(f"binding: {result['binding']['id']} embodiment={result['binding']['embodiment_ref']}")


def _build_replay_invocation(
    record: dict, record_sha256: str, dataset_id: str, dataset_sha256: str
) -> dict:
    invocation = replay_module.reconstruct_invocation(record, f"replay.{record['record_id']}")
    invocation["replay"] = {
        "record": record,
        "record_sha256": record_sha256,
        "dataset_id": dataset_id,
        "dataset_sha256": dataset_sha256,
    }
    return invocation


def _test_provider(
    root: Path,
    skill_id: str,
    binding_id: str,
    provider_id: str | None,
    invocation_path: Path | None,
    record_path: Path | None,
    as_json: bool,
) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    record = None
    version = None
    if record_path is not None:
        try:
            record = replay_module.load_record(record_path)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        version = record["skill"]["version"]
        if record["skill"]["id"] != skill_id:
            print("error: the record targets another skill", file=sys.stderr)
            return 1
        if record["binding"] != binding_id:
            print("error: the record targets another binding", file=sys.stderr)
            return 1
        integrity = replay_module.check_record_file(root, record_path, record)
        if integrity:
            print(f"error: {integrity}", file=sys.stderr)
            return 1
    elif invocation_path is not None:
        try:
            invocation = _load_invocation(invocation_path)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        if not isinstance(invocation, dict):
            print("error: invocation must be a mapping", file=sys.stderr)
            return 1
        reference = invocation.get("skill", {})
        if reference.get("id") != skill_id or not isinstance(reference.get("version"), str):
            print("error: the invocation targets another skill", file=sys.stderr)
            return 1
        version = reference["version"]
        source = invocation_path
    else:
        print("error: give --invocation or --record", file=sys.stderr)
        return 1
    try:
        skill = catalog.skill(skill_id, version)
        binding = catalog.binding(binding_id)
        profile = catalog.profiles[binding["embodiment_profile"]][0]
        entry = catalog.binding_entries[binding_id]
        provider = catalog.provider(provider_id) if provider_id else catalog.provider_for(skill)
    except (SkillError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if record is not None:
        actual = replay_module.record_hash(record)
        invocation = replay_module.reconstruct_invocation(record, f"replay.{record['record_id']}")
        if provider["kind"] == "replay":
            invocation = _build_replay_invocation(
                record,
                actual,
                record["dataset_id"],
                file_sha256(root / replay_module.MANIFEST_PATH),
            )
        source = record_path
    if not isinstance(invocation, dict):
        print("error: invocation must be a mapping", file=sys.stderr)
        return 1
    issues = validate_document("skill_invocation", invocation, str(source))
    if issues:
        _print_issues(issues)
        return 1
    result = _run_provider(skill, binding, profile, entry, invocation, provider)
    problems = _result_problems(result, skill)
    if problems:
        print("error: produced an inconsistent result", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 2
    _print_result(result, as_json)
    return 0 if result["status"] in {"simulated_success", "succeeded", "replayed"} else 1


def _incomparable_row(record: dict, path: str, note: str) -> dict:
    return {
        "record_id": record.get("record_id", "unknown"),
        "path": path,
        "record_sha256": replay_module.record_hash(record) if record else "sha256:" + "0" * 64,
        "status": "incomparable",
        "recorded_status": record.get("recorded", {}).get("status", "unknown"),
        "current_status": "not_run",
        "recorded_failure_code": (record.get("recorded", {}).get("failure") or {}).get("code"),
        "current_failure_code": None,
        "note": note,
    }


def _replay_verify(root: Path, provider_id: str, record_path: Path | None, as_json: bool) -> int:
    catalog = _catalog_or_error(root)
    if catalog is None:
        return 1
    try:
        provider = catalog.provider(provider_id)
    except SkillError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if record_path is not None:
        try:
            record = replay_module.load_record(record_path)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        integrity = replay_module.check_record_file(root, record_path, record)
        if integrity:
            print(f"error: {integrity}", file=sys.stderr)
            return 1
        manifest_entries = [
            {
                "record_id": record["record_id"],
                "path": str(record_path),
                "sha256": None,
                "record": record,
            }
        ]
        dataset_id = record["dataset_id"]
    else:
        try:
            manifest = replay_module.load_manifest(root)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        manifest_entries = manifest["records"]
        dataset_id = manifest["dataset_id"]
    rows: list[dict] = []
    for entry in manifest_entries:
        path = entry["path"]
        record = entry.get("record")
        if record is None:
            record, error = replay_module.verify_file_entry(root, entry)
            if error:
                rows.append(
                    replay_module.integrity_row(
                        entry.get("record_id", "unknown"),
                        path,
                        entry.get("sha256"),
                        None,
                        error,
                    )
                )
                continue
        skill_id = record["skill"]["id"]
        version = record["skill"]["version"]
        loaded = catalog.skill_versions.get((skill_id, version))
        if loaded is None:
            rows.append(_incomparable_row(record, path, "the record targets a skill version that is not loaded"))
            continue
        if skill_id not in provider["supported_skills"]:
            rows.append(_incomparable_row(record, path, f"{provider_id} does not implement {skill_id}"))
            continue
        binding_id = record["binding"]
        binding_entry = catalog.bindings.get(binding_id)
        if binding_entry is None:
            rows.append(_incomparable_row(record, path, f"unknown binding {binding_id!r}"))
            continue
        binding = binding_entry[0]
        profile = catalog.profiles.get(binding["embodiment_profile"])
        if profile is None:
            rows.append(_incomparable_row(record, path, "the binding profile is not loaded"))
            continue
        invocation = replay_module.reconstruct_invocation(record, f"replay.{record['record_id']}")
        issues = validate_document("skill_invocation", invocation, path)
        if issues:
            rows.append(_incomparable_row(record, path, f"reconstructed invocation invalid: {issues[0].message}"))
            continue
        result = _run_provider(
            loaded[0],
            binding,
            profile[0],
            catalog.binding_entries[binding_id],
            invocation,
            provider,
        )
        problems = _result_problems(result, loaded[0])
        if problems:
            rows.append(
                replay_module.integrity_row(
                    record["record_id"],
                    path,
                    entry.get("sha256"),
                    replay_module.record_hash(record),
                    f"current provider produced an inconsistent result: {problems[0]}",
                )
            )
            continue
        rows.append(replay_module.verify_record(record, path, result, provider["kind"]))
    report = replay_module.build_report(dataset_id, provider_id, rows)
    report_issues = validate_document("replay_report", report, "<replay-report>")
    if report_issues:
        print("error: produced an inconsistent replay report", file=sys.stderr)
        _print_issues(report_issues)
        return 2
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(
            f"dataset {report['dataset_id']} provider {provider_id}: {report['result']} "
            f"({report['counts']['match']} match, {report['counts']['regression']} regression, "
            f"{report['counts']['improved']} improved, {report['counts']['incomparable']} incomparable, "
            f"{report['counts']['integrity_failure']} integrity)"
        )
        for row in report["records"]:
            print(
                f"{row['status'].upper():18} {row['record_id']}: recorded={row['recorded_status']} "
                f"current={row['current_status']} — {row['note']}"
            )
    return {"pass": 0, "fail": 1, "inconclusive": 2}[report["result"]]


def _replay(root: Path, action: str, provider_id: str, record_path: Path | None, as_json: bool) -> int:
    if action == "verify":
        return _replay_verify(root, provider_id, record_path, as_json)
    if action == "show":
        if record_path is None:
            print("error: replay show needs --record", file=sys.stderr)
            return 1
        try:
            record = replay_module.load_record(record_path)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        payload = {"record_sha256": replay_module.record_hash(record), "record": record}
        if as_json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(f"record: {record['record_id']} ({record['recorded_at']})")
            print(f"hash: {payload['record_sha256']}")
            print(f"skill: {record['skill']['id']}@{record['skill']['version']} binding={record['binding']}")
            print(f"source: {record['provenance']['source_repo']}@{record['provenance']['source_commit']}")
            print(f"recorded: {record['recorded']['status']} ({record['recorded']['evidence_class']})")
        return 0
    if action == "list":
        try:
            manifest = replay_module.load_manifest(root)
        except SkillError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        if as_json:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        else:
            print(f"dataset {manifest['dataset_id']}")
            for entry in manifest["records"]:
                print(f"{entry['record_id']}\t{entry['path']}\t{entry.get('sha256', '')}")
        return 0
    print(f"error: unknown replay action {action!r}", file=sys.stderr)
    return 1


def _test_mock(root: Path, skill_id: str, binding_id: str, invocation_path: Path, as_json: bool) -> int:
    return _test_provider(
        root,
        skill_id,
        binding_id,
        "mock.geometric",
        invocation_path,
        None,
        as_json,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    arguments = parser.parse_args(argv)
    root = Path(arguments.root)
    if arguments.command == "validate":
        return _validate(root, arguments.json)
    if arguments.command == "list":
        return _list(root, arguments.json)
    if arguments.command == "show":
        return _show(root, arguments.skill_id, arguments.version, arguments.json)
    if arguments.command == "explain":
        return _explain(root, arguments.skill_id, arguments.version, arguments.json)
    if arguments.command == "compatibility":
        return _compatibility(root, arguments.skill, arguments.binding, arguments.json)
    if arguments.command == "measure":
        return _measure(arguments.tool, Path(arguments.input), arguments.output)
    if arguments.command == "export-catalog":
        return _export_catalog(root, arguments.output)
    if arguments.command == "test-mock":
        return _test_mock(
            root,
            arguments.skill,
            arguments.binding,
            Path(arguments.invocation),
            arguments.json,
        )
    if arguments.command == "test-provider":
        if arguments.invocation is None and arguments.record is None:
            parser.error("test-provider needs --invocation or --record")
        return _test_provider(
            root,
            arguments.skill,
            arguments.binding,
            arguments.provider,
            Path(arguments.invocation) if arguments.invocation else None,
            Path(arguments.record) if arguments.record else None,
            arguments.json,
        )
    if arguments.command == "replay":
        return _replay(
            root,
            arguments.action,
            arguments.provider,
            Path(arguments.record) if arguments.record else None,
            arguments.json,
        )
    parser.error(f"unknown command: {arguments.command}")
    return 2
