"""Offline measurement toolkit tests; no device or network is touched."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from jcheng_skills.cli import main
from jcheng_skills.measurement import (
    camera_check,
    cell_frame_check,
    evidence_manifest,
    gripper_fit,
    pose_arrival,
    retention_dataset,
    seating_check,
    stop_latency,
    tcp_record,
    workspace_box,
)


def test_tcp_record_measures_flange_to_tip() -> None:
    report = tcp_record(
        {
            "flange_m": [0.0, 0.0, 0.0],
            "tip_m": [0.0, -0.007, 0.150],
            "jaw_axis": [0.0, 1.0, 0.0],
            "measured_on": "2026-12-06",
            "method": "caliper",
            "evidence": ["caliper log"],
        }
    )
    assert report["flange_to_tip_m"] == pytest.approx(math.sqrt(0.007**2 + 0.15**2))
    assert report["status"] == "measured"


def test_camera_check_is_fail_closed() -> None:
    good = camera_check(
        {"reprojection_rms_px": 0.4, "plane_rms_mm": 0.5, "samples": 15}
    )
    assert good["result"] == "pass"
    bad = camera_check(
        {"reprojection_rms_px": 1.4, "plane_rms_mm": 0.5, "samples": 15}
    )
    assert bad["result"] == "fail" and bad["problems"] == ["reprojection"]


def test_cell_frame_check_recovers_a_known_transform() -> None:
    pairs = [
        {"cell_mm": [0, 0], "base_mm": [10, 20]},
        {"cell_mm": [100, 0], "base_mm": [110, 20]},
        {"cell_mm": [0, 100], "base_mm": [10, 120]},
        {"cell_mm": [100, 100], "base_mm": [110, 120]},
    ]
    report = cell_frame_check(pairs)
    assert report["translation_mm"] == pytest.approx([10, 20])
    assert report["yaw_rad"] == pytest.approx(0.0)
    assert report["rms_mm"] == pytest.approx(0.0)
    assert report["result"] == "pass"


def test_workspace_box_returns_bounds() -> None:
    report = workspace_box(
        [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [0.5, 0.5, 0.5]]
    )
    assert report["x"] == [0.0, 1.0]
    assert report["z"] == [0.0, 1.0]
    assert report["samples"] == 5


def test_gripper_fit_recovers_the_scale() -> None:
    report = gripper_fit(
        [
            {"command": 0.0, "travel_mm": 25.0},
            {"command": 0.05, "travel_mm": 75.0},
            {"command": 0.1, "travel_mm": 125.0},
        ]
    )
    assert report["slope_mm_per_command"] == pytest.approx(1000.0)
    assert report["intercept_mm"] == pytest.approx(25.0)
    assert report["max_residual_mm"] == pytest.approx(0.0)


def test_stop_latency_summarizes_samples() -> None:
    report = stop_latency([10, 20, 30, 40])
    assert report["count"] == 4
    assert report["mean_ms"] == 25.0
    assert report["p95_ms"] == 40.0


def test_pose_arrival_compares_position_and_orientation() -> None:
    good = pose_arrival(
        {"position_m": [0, 0, 0], "orientation_rad": [0, 0, 0]},
        {"position_m": [0.001, 0, 0], "orientation_rad": [0.001, 0, 0]},
        position_tolerance_m=0.002,
        orientation_tolerance_rad=0.01,
    )
    assert good["result"] == "pass"
    bad = pose_arrival(
        {"position_m": [0, 0, 0], "orientation_rad": [0, 0, 0]},
        {"position_m": [0.01, 0, 0], "orientation_rad": [0, 0, 0]},
        position_tolerance_m=0.002,
        orientation_tolerance_rad=0.01,
    )
    assert bad["result"] == "fail"


def test_seating_check_uses_bands_and_uncalibrated_unknown() -> None:
    assert seating_check(
        {"drop_px": 68, "bands": {"seated_min_px": 54, "empty_max_px": 15}}
    )["verdict"] == "seated"
    assert seating_check(
        {"drop_px": 0, "bands": {"seated_min_px": 54, "empty_max_px": 15}}
    )["verdict"] == "empty"
    assert seating_check(
        {
            "drop_px": 40,
            "bands": {"seated_min_px": 54, "empty_max_px": 15, "calibrated": False},
        }
    )["verdict"] == "unknown"


def test_retention_dataset_counts_unique_frames_and_rejects_duplicates() -> None:
    manifest = {
        "sessions": [
            {
                "trials": [
                    {
                        "frames": [
                            {"label": "HELD", "sha256": "sha256:" + "1" * 64, "source_stamp": 1.0},
                            {"label": "HELD", "sha256": "sha256:" + "2" * 64, "source_stamp": 2.0},
                            {"label": "SLIPPING", "sha256": "sha256:" + "3" * 64, "source_stamp": 3.0},
                        ]
                    }
                ]
            }
        ]
    }
    report = retention_dataset(manifest)
    assert report["result"] == "valid"
    assert report["frames"] == 3 and report["unique_frames"] == 3
    assert report["counts"]["HELD"] == 2
    duplicated = json.loads(json.dumps(manifest))
    duplicated["sessions"][0]["trials"][0]["frames"][1]["sha256"] = "sha256:" + "1" * 64
    assert retention_dataset(duplicated)["result"] == "invalid"


def test_evidence_manifest_hashes_files(tmp_path: Path) -> None:
    one = tmp_path / "one.txt"
    one.write_text("one", encoding="utf-8")
    two = tmp_path / "two.txt"
    two.write_text("two", encoding="utf-8")
    report = evidence_manifest([one, two])
    assert len(report["files"]) == 2
    assert all(item["sha256"].startswith("sha256:") for item in report["files"])


def test_measure_cli_writes_a_report(tmp_path: Path) -> None:
    payload = tmp_path / "payload.json"
    payload.write_text(
        json.dumps(
            {
                "reprojection_rms_px": 0.4,
                "plane_rms_mm": 0.5,
                "samples": 15,
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "report.json"
    assert main(["measure", "camera", "--input", str(payload), "--output", str(output)]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["tool"] == "camera_check"
    assert report["result"] == "pass"


def test_audit_rejects_negative_rms_and_band_order() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        camera_check({"reprojection_rms_px": -0.1, "plane_rms_mm": 0.5, "samples": 5})
    with pytest.raises(ValueError, match="greater than"):
        seating_check(
            {"drop_px": 10, "bands": {"seated_min_px": 10, "empty_max_px": 10}}
        )
    with pytest.raises(ValueError, match="non-negative"):
        stop_latency([1.0, -2.0, 3.0])


def test_audit_rejects_degenerate_cell_points() -> None:
    with pytest.raises(ValueError, match="collinear"):
        cell_frame_check(
            [
                {"cell_mm": [0, 0], "base_mm": [0, 0]},
                {"cell_mm": [1, 1], "base_mm": [1, 1]},
                {"cell_mm": [2, 2], "base_mm": [2, 2]},
            ]
        )
    with pytest.raises(ValueError, match="duplicate"):
        cell_frame_check(
            [
                {"cell_mm": [0, 0], "base_mm": [0, 0]},
                {"cell_mm": [0, 0], "base_mm": [1, 0]},
                {"cell_mm": [1, 0], "base_mm": [0, 1]},
            ]
        )


def test_pose_arrival_wraps_angles_across_pi() -> None:
    report = pose_arrival(
        {"position_m": [0, 0, 0], "orientation_rad": [0, 0, 3.13]},
        {"position_m": [0, 0, 0], "orientation_rad": [0, 0, -3.13]},
        position_tolerance_m=0.001,
        orientation_tolerance_rad=0.05,
    )
    assert report["result"] == "pass"


def test_retention_rejects_missing_timestamp() -> None:
    manifest = {
        "sessions": [
            {
                "trials": [
                    {
                        "frames": [
                            {"label": "HELD", "sha256": "sha256:" + "1" * 64}
                        ]
                    }
                ]
            }
        ]
    }
    report = retention_dataset(manifest)
    assert report["result"] == "invalid"
    assert "source_stamp" in report["problems"][0]
