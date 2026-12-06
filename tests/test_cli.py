"""CLI behaviour and deterministic reporting."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from jcheng_skills.cli import main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "invocations"


def test_validate_text_and_json(capsys) -> None:
    assert main(["validate", "--root", str(ROOT)]) == 0
    assert "10 active skill(s) (15 version(s))" in capsys.readouterr().out
    assert main(["validate", "--root", str(ROOT), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["result"] == "pass"
    assert report["counts"] == {"skills": 10, "versions": 15, "providers": 3, "bindings": 3, "errors": 0}


def test_validate_json_is_deterministic(capsys) -> None:
    assert main(["validate", "--root", str(ROOT), "--json"]) == 0
    first = capsys.readouterr().out
    assert main(["validate", "--root", str(ROOT), "--json"]) == 0
    assert capsys.readouterr().out == first


def test_list(capsys) -> None:
    assert main(["list", "--root", str(ROOT)]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 15
    assert lines[0].startswith("manipulation.pick\t0.2.0\tmanipulation\texperimental\tUnverified")


def test_show_and_explain(capsys) -> None:
    assert main(["show", "precision.insert", "--root", str(ROOT)]) == 0
    text = capsys.readouterr().out
    assert "id: precision.insert" in text
    assert "fingerprint: sha256:" in text
    assert main(["explain", "precision.insert", "--root", str(ROOT), "--json"]) == 0
    document = json.loads(capsys.readouterr().out)
    assert document["definition"]["authority"]["motion_authority"] == "none"
    assert document["fingerprint"].startswith("sha256:")
    assert len(document["bindings"]) == 2


def test_compatibility(capsys) -> None:
    assert main(["compatibility", "--root", str(ROOT)]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    passes = [line for line in lines if line.startswith("PASS\t")]
    assert len(passes) == 38
    assert main(["compatibility", "--root", str(ROOT), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["result"] == "pass"
    assert len(report["pairs"]) == 38


def test_unknown_ids_fail(capsys) -> None:
    assert main(["show", "perception.detect_object", "--root", str(ROOT)]) == 1
    assert (
        main(
            [
                "compatibility",
                "--root",
                str(ROOT),
                "--skill",
                "manipulation.pick",
                "--binding",
                "binding.unknown",
            ]
        )
        == 1
    )


def test_test_mock_success(capsys) -> None:
    code = main(
        [
            "test-mock",
            "--root",
            str(ROOT),
            "--skill",
            "manipulation.pick",
            "--binding",
            "binding.mock.armpi5",
            "--invocation",
            str(FIXTURES / "pick_armpi5_small_object.yaml"),
            "--json",
        ]
    )
    assert code == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "simulated_success"
    assert result["evidence"]["simulated"] is True
    assert result["auto_retry"] is False


def test_test_mock_rejection_exits_nonzero(tmp_path: Path, capsys) -> None:
    document = yaml.safe_load((FIXTURES / "pick_armpi5_small_object.yaml").read_text(encoding="utf-8"))
    document["observation"]["age_ms"] = 900
    path = tmp_path / "stale.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    code = main(
        [
            "test-mock",
            "--root",
            str(ROOT),
            "--skill",
            "manipulation.pick",
            "--binding",
            "binding.mock.armpi5",
            "--invocation",
            str(path),
        ]
    )
    assert code == 1
    assert "observation_stale" in capsys.readouterr().out


def test_version_flag(capsys) -> None:
    try:
        main(["--version"])
    except SystemExit as exit:
        assert exit.code == 0
    assert "0.2.0" in capsys.readouterr().out
