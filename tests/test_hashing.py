"""Canonical hashing is deterministic and timestamp-independent."""

from __future__ import annotations

from pathlib import Path

from jcheng_skills.hashing import canonical_document, document_hash, file_sha256


def test_key_order_does_not_change_the_hash() -> None:
    first = {"a": 1, "b": {"c": 2, "d": 3}}
    second = {"b": {"d": 3, "c": 2}, "a": 1}
    assert document_hash([("doc", first)]) == document_hash([("doc", second)])


def test_generation_timestamps_are_ignored() -> None:
    without = {"id": "precision.align", "inputs": []}
    with_time = {"id": "precision.align", "inputs": [], "generated_at": "2026-12-05T00:00:00Z"}
    assert document_hash([("doc", without)]) == document_hash([("doc", with_time)])


def test_list_order_is_semantic() -> None:
    first = {"inputs": [{"name": "a"}, {"name": "b"}]}
    second = {"inputs": [{"name": "b"}, {"name": "a"}]}
    assert document_hash([("doc", first)]) != document_hash([("doc", second)])


def test_content_change_changes_the_hash() -> None:
    first = {"version": "0.1.0"}
    second = {"version": "0.2.0"}
    assert document_hash([("doc", first)]) != document_hash([("doc", second)])


def test_path_is_part_of_the_hash() -> None:
    document = {"version": "0.1.0"}
    assert document_hash([("a", document)]) != document_hash([("b", document)])


def test_canonical_document_rejects_non_mappings() -> None:
    try:
        canonical_document([])  # type: ignore[arg-type]
    except Exception as error:
        assert "mapping" in str(error)
    else:  # pragma: no cover
        raise AssertionError("a list must not canonicalise as a document")


def test_file_hash_is_sha256_prefixed(tmp_path: Path) -> None:
    path = tmp_path / "artifact.txt"
    path.write_text("evidence\n", encoding="utf-8")
    digest = file_sha256(path)
    assert digest.startswith("sha256:")
    assert len(digest) == len("sha256:") + 64
