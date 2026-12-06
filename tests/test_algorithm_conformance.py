"""Conformance against the perception five-point reference implementation.

The vectors were produced by ``jcheng-perception/scripts/five_point_align.py``
at commit ``9fb3910``. The skills repository keeps its own pure implementation
and never imports the reference; this test is the contract between them.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from jcheng_skills import geometry

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "conformance" / "five_point_reference.json"


def _payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_reference_vectors_reproduce() -> None:
    payload = _payload()
    assert payload["reference_commit"] == "9fb39102d4f090c25fc69b31d409a3b893adb8f7"
    assert len(payload["cases"]) >= 3
    for case in payload["cases"]:
        tray = [tuple(point) for point in case["tray_points_m"]]
        slot = [tuple(point) for point in case["slot_points_m"]]
        tray_ordered, slot_ordered = geometry.correspond(
            geometry.order(tray), geometry.order(slot), "nearest_cyclic"
        )
        dx, dy, yaw, residuals = geometry.rigid_fit(tray_ordered, slot_ordered)
        assert math.isclose(dx, case["dx_m"], abs_tol=1e-12), case["name"]
        assert math.isclose(dy, case["dy_m"], abs_tol=1e-12), case["name"]
        assert math.isclose(yaw, case["yaw_error_rad"], abs_tol=1e-12), case["name"]
        for got, wanted in zip(residuals, case["residuals_m"]):
            assert math.isclose(got, wanted, abs_tol=1e-12), case["name"]


def test_identity_transform_is_empty() -> None:
    tray = [
        (0.15, -0.043),
        (0.25, -0.043),
        (0.25, 0.043),
        (0.15, 0.043),
        (0.20, 0.0),
    ]
    dx, dy, yaw, residuals = geometry.rigid_fit(tray, tray)
    assert dx == 0.0 and dy == 0.0 and yaw == 0.0
    assert max(residuals) == 0.0


def test_correspondence_is_cyclic_invariant() -> None:
    tray = [
        (0.15, -0.043),
        (0.25, -0.043),
        (0.25, 0.043),
        (0.15, 0.043),
        (0.20, 0.0),
    ]
    shifted = [tray[2], tray[3], tray[0], tray[1], tray[4]]
    first = geometry.correspond(geometry.order(tray), geometry.order(tray), "nearest_cyclic")
    second = geometry.correspond(geometry.order(tray), geometry.order(shifted), "nearest_cyclic")
    assert first == second
