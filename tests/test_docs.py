"""Documentation standard, status vocabulary, links and bilingual consistency."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_readme_language_switch_and_status_block() -> None:
    lines = _text("README.md").splitlines()
    assert lines[0] == "# jcheng-skills"
    assert lines[2] == "**English** | [简体中文](README.zh-CN.md)"
    text = _text("README.md")
    assert "> Status: **Experimental**" in text
    assert "| Hardware access |" in text
    assert "## Validation status" in text
    assert "## Related repositories" in text


def test_chinese_readme_is_a_full_translation() -> None:
    lines = _text("README.zh-CN.md").splitlines()
    assert lines[0] == "# jcheng-skills"
    assert lines[2] == "**简体中文** | [English](README.md)"
    text = _text("README.zh-CN.md")
    assert "本文为英文主文档的中文对照" in text
    for section in ("## 范围与边界", "## 验证状态", "## 相关仓库", "## 许可证"):
        assert section in text


def test_english_and_chinese_readmes_agree_on_core_facts() -> None:
    english = _text("README.md")
    chinese = _text("README.zh-CN.md")
    for value in ("0.2.0", "Experimental", "L3", "simulated_success", "replayed"):
        assert value in english and value in chinese, value
    assert "hardware_access" in english or "Hardware access" in english
    assert "硬件访问" in chinese
    assert "none" in english and "none" in chinese
    assert "ten" in english.lower() and "十个" in chinese


def test_changelog_format() -> None:
    text = _text("CHANGELOG.md")
    assert text.startswith("# Changelog")
    assert "Keep a Changelog" in text
    assert "Semantic Versioning" in text
    assert "## [Unreleased]" in text
    assert "### Added" in text


def test_roadmap_covers_m0_to_m8() -> None:
    text = _text("ROADMAP.md")
    for index in range(9):
        assert f"M{index} —" in text, index
    assert "## Out of scope" in text
    assert "## Dependencies" in text


def test_acceptance_declares_levels_and_no_hardware() -> None:
    text = _text("ACCEPTANCE.md")
    for level in ("L0", "L1", "L2", "L3", "L4", "L5"):
        assert level in text
    assert "Not applicable" in text
    assert "No motion command" in text
    assert "Sign-off" in text
    assert "Reviewer | pending" in text


def test_audit_records_the_real_merge_state() -> None:
    text = _text("docs/ARCHITECTURE_AUDIT_20261205.md")
    assert "#156" in text and "open" in text.lower()
    assert "786b0a7" in text
    assert "0.8.0" in text
    assert "sha256:bbaf1edc" in text
    assert "not merged" in text.lower()


def test_lab_reference_keeps_the_failed_place() -> None:
    text = _text("docs/LAB_REFERENCE.md")
    assert "**Failed**" in text
    assert "not seated" in text
    assert "#156" in text
    assert "17.9 mm" in text
    assert "supports_claim: false" in text


def test_safety_document_lists_the_hard_prohibitions() -> None:
    text = " ".join(_text("docs/SAFETY_BOUNDARIES.md").replace(">", " ").split())
    for phrase in (
        "does not retry an `UNKNOWN` result automatically",
        "not a motion authority",
        "Mock is not safety evidence",
        "physical stop capability",
        "per-session operator authorization",
    ):
        assert phrase in text, phrase


def test_cross_embodiment_states_the_four_levels() -> None:
    text = _text("docs/CROSS_EMBODIMENT.md")
    for phrase in ("Software contract", "Capability declaration", "Mock validation", "Hardware validation"):
        assert phrase in text
    assert "Unverified — none exists" in text
    assert "JCR-MMR-001" in text and "JCR-MMR-003" in text


def test_every_document_ends_with_related_links() -> None:
    for path in (
        ROOT / "README.md",
        ROOT / "ACCEPTANCE.md",
        *sorted((ROOT / "docs").rglob("*.md")),
        *sorted((ROOT / "skills").rglob("README.md")),
        *sorted((ROOT / "profiles").rglob("README.md")),
        *sorted((ROOT / "registry").rglob("README.md")),
    ):
        assert "## Related" in path.read_text(encoding="utf-8"), path


def _documents() -> list[Path]:
    return [
        ROOT / "README.md",
        ROOT / "README.zh-CN.md",
        ROOT / "ROADMAP.md",
        ROOT / "CHANGELOG.md",
        ROOT / "ACCEPTANCE.md",
        ROOT / "LICENSE-REVIEW.md",
        ROOT / "SCHEMA_OWNERSHIP.md",
        *sorted((ROOT / "docs").rglob("*.md")),
        ROOT / "skills" / "README.md",
        ROOT / "profiles" / "README.md",
        ROOT / "registry" / "README.md",
        ROOT / "evidence" / "README.md",
        ROOT / "evidence" / "20261205_m0_m3_scaffold" / "README.md",
    ]


def test_relative_links_resolve() -> None:
    problems: list[str] = []
    for document in _documents():
        text = document.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#", 1)[0].split("?", 1)[0]
            if not path:
                continue
            if not (document.parent / path).resolve().exists():
                problems.append(f"{document.relative_to(ROOT)}: {target}")
    assert not problems, "broken relative links:\n" + "\n".join(problems)
