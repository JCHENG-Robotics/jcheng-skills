#!/usr/bin/env python3
"""Build or check the replay manifest from the committed record files.

The manifest is the integrity anchor: it stores the raw SHA-256 of every replay
record. The builder is offline, deterministic and never fetches anything.

    python3 scripts/build_replay_manifest.py            # rewrite the manifest
    python3 scripts/build_replay_manifest.py --check    # fail when it is stale
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from jcheng_skills.hashing import file_sha256  # noqa: E402
from jcheng_skills.loader import load_yaml  # noqa: E402
from jcheng_skills.schema import validate_document  # noqa: E402

RECORDS = ROOT / "replay" / "records"
MANIFEST = ROOT / "replay" / "manifest.yaml"
DATASET_ID = "gen1.replay.20261206"
CREATED = "2026-12-06"


def _entries() -> list[dict]:
    entries = []
    dataset_id = None
    for path in sorted(RECORDS.glob("*.yaml")):
        relative = path.relative_to(ROOT).as_posix()
        issues = validate_document("replay_record", load_yaml(path), relative)
        if issues:
            detail = "; ".join(f"{issue.path}: {issue.message}" for issue in issues)
            raise SystemExit(f"{relative}: {detail}")
        record = load_yaml(path)
        dataset_id = dataset_id or record["dataset_id"]
        if record["dataset_id"] != dataset_id:
            raise SystemExit(f"{relative}: mixed dataset ids {dataset_id!r} and {record['dataset_id']!r}")
        entries.append(
            {
                "record_id": record["record_id"],
                "path": relative,
                "sha256": file_sha256(path),
                "skill": record["skill"],
                "binding": record["binding"],
                "recorded_at": record["recorded_at"],
                "origin_evidence_class": record["recorded"]["evidence_class"],
                "source_repo": record["provenance"]["source_repo"],
                "source_commit": record["provenance"]["source_commit"],
                "source_path": record["provenance"]["source_path"],
            }
        )
    if not entries:
        raise SystemExit(f"no replay records under {RECORDS}")
    return entries


def build() -> dict:
    entries = _entries()
    dataset_id = load_yaml(sorted(RECORDS.glob("*.yaml"))[0])["dataset_id"]
    document = {
        "schema_version": "jcheng.skill.replay_manifest.v1",
        "dataset_id": dataset_id,
        "created": CREATED,
        "records": entries,
    }
    issues = validate_document("replay_manifest", document, str(MANIFEST))
    if issues:
        raise SystemExit("\n".join(f"{issue.path}: {issue.message}" for issue in issues))
    return document


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="compare with the committed manifest")
    args = parser.parse_args(argv)
    document = build()
    text = yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=120)
    if args.check:
        if not MANIFEST.is_file():
            print(f"missing {MANIFEST.relative_to(ROOT)}", file=sys.stderr)
            return 1
        if MANIFEST.read_text(encoding="utf-8") != text:
            print(f"{MANIFEST.relative_to(ROOT)} is stale; run scripts/build_replay_manifest.py", file=sys.stderr)
            return 1
        print(f"replay manifest is current ({len(document['records'])} records)")
        return 0
    MANIFEST.write_text(text, encoding="utf-8")
    print(f"wrote {MANIFEST.relative_to(ROOT)} ({len(document['records'])} records)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
