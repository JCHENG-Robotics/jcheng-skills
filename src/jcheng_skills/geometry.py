"""Pure planar geometry shared by the mock and traditional providers.

The module is deliberately small and dependency-free. It centralises the
five-point ordering/fit, the shape-quality guards and the slot admission so the
two providers cannot drift into different geometry. It has no device, motion or
runtime path.

The algorithms are re-implementations of the reference tools in
``jcheng-perception`` (``five_point_align.py`` and the slot footprint gate).
They are bounded by conformance tests; this module is not a second source of
device truth.
"""

from __future__ import annotations

import math

Point = tuple[float, float]


def planar(pose: dict) -> Point:
    return float(pose["x"]), float(pose["y"])


def yaw(pose: dict) -> float:
    w, x, y, z = pose["qw"], pose["qx"], pose["qy"], pose["qz"]
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def angle_difference(a: float, b: float) -> float:
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def order(points: list[Point]) -> list[Point]:
    """Four corners counter-clockwise about the centre, centre last."""

    corners, centre = points[:4], points[4]
    ordered = sorted(
        corners,
        key=lambda point: math.atan2(point[1] - centre[1], point[0] - centre[0]),
    )
    return ordered + [centre]


def correspond(tray: list[Point], slot: list[Point], strategy: str) -> tuple[list[Point], list[Point]]:
    """Return the tray/slot correspondence used by the rigid fit."""

    if strategy == "index":
        return tray, slot
    best: tuple[float, list[Point]] | None = None
    for shift in range(4):
        rotated = slot[shift:4] + slot[:shift] + slot[4:]
        cost = sum(
            math.hypot(tray[index][0] - rotated[index][0], tray[index][1] - rotated[index][1])
            for index in range(5)
        )
        if best is None or cost < best[0]:
            best = (cost, rotated)
    assert best is not None
    return tray, best[1]


def rigid_fit(moving: list[Point], target: list[Point]) -> tuple[float, float, float, list[float]]:
    """Least-squares planar rotation+translation.

    Returns ``(dx, dy, yaw_rad, residuals)``. The rotation is solved from the
    cross-covariance (the 2-D Procrustes solution), which matches the reference
    SVD implementation for a proper rotation.
    """

    count = len(moving)
    mcx = sum(point[0] for point in moving) / count
    mcy = sum(point[1] for point in moving) / count
    tcx = sum(point[0] for point in target) / count
    tcy = sum(point[1] for point in target) / count
    cross = 0.0
    dot = 0.0
    for (mx, my), (tx, ty) in zip(moving, target):
        mx -= mcx
        my -= mcy
        tx -= tcx
        ty -= tcy
        cross += mx * ty - my * tx
        dot += mx * tx + my * ty
    rotation = math.atan2(cross, dot)
    cosine, sine = math.cos(rotation), math.sin(rotation)
    dx = tcx - (cosine * mcx - sine * mcy)
    dy = tcy - (sine * mcx + cosine * mcy)
    residuals = []
    for (mx, my), (tx, ty) in zip(moving, target):
        moved_x = cosine * mx - sine * my + dx
        moved_y = sine * mx + cosine * my + dy
        residuals.append(math.hypot(moved_x - tx, moved_y - ty))
    return dx, dy, rotation, residuals


def shape_area(points: list[Point]) -> float:
    """Shoelace area of the four corners (absolute value)."""

    corners = points[:4]
    total = 0.0
    for index in range(4):
        x1, y1 = corners[index]
        x2, y2 = corners[(index + 1) % 4]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def shape_z_spread(points: list[dict]) -> float:
    values = [float(point["z"]) for point in points]
    return max(values) - min(values)


def duplicate_pair(points: list[Point], tolerance: float = 1e-9) -> bool:
    for left in range(len(points)):
        for right in range(left + 1, len(points)):
            if math.hypot(points[left][0] - points[right][0], points[left][1] - points[right][1]) <= tolerance:
                return True
    return False


def shape_guard(points: list[dict], plane_tolerance_m: float | None) -> tuple[bool, bool]:
    """Return ``(degenerate, plane_mismatch)`` for one five-point shape."""

    planar_points = [planar(point) for point in points]
    degenerate = (
        shape_area(planar_points) < 1e-8
        or duplicate_pair(planar_points)
        or max(
            math.hypot(planar_points[index][0] - planar_points[4][0], planar_points[index][1] - planar_points[4][1])
            for index in range(4)
        )
        < 1e-4
    )
    plane_mismatch = plane_tolerance_m is not None and shape_z_spread(points) > plane_tolerance_m
    return degenerate, plane_mismatch


def insert_admission(
    pre_insert: dict,
    slot: dict,
    slot_length_m: float,
    slot_width_m: float,
    object_length_m: float,
    object_width_m: float,
) -> dict:
    """Per-axis, yaw-aware geometric admission in the slot frame.

    The centroid distance alone is not enough for a rectangular slot: a lateral
    error on the short axis can consume the clearance even when the Euclidean
    distance looks small. The residual is therefore resolved along the slot
    axes, and the yaw error is charged as an extra corner sweep.
    """

    slot_yaw = yaw(slot)
    dx_world = float(pre_insert["x"]) - float(slot["x"])
    dy_world = float(pre_insert["y"]) - float(slot["y"])
    cosine, sine = math.cos(slot_yaw), math.sin(slot_yaw)
    dx = cosine * dx_world + sine * dy_world
    dy = -sine * dx_world + cosine * dy_world
    clearance_x = (float(slot_length_m) - float(object_length_m)) / 2.0
    clearance_y = (float(slot_width_m) - float(object_width_m)) / 2.0
    yaw_error = angle_difference(yaw(pre_insert), slot_yaw)
    corner_sweep = (float(object_length_m) / 2.0) * abs(math.sin(yaw_error)) + (
        float(object_width_m) / 2.0
    ) * (1.0 - math.cos(yaw_error))
    clearance = min(clearance_x, clearance_y)
    residual = max(abs(dx), abs(dy))
    margin = min(clearance_x - abs(dx), clearance_y - abs(dy)) - corner_sweep
    admitted = clearance_x > 0.0 and clearance_y > 0.0 and margin > 0.0
    return {
        "admitted": admitted,
        "clearance_m": clearance,
        "clearance_x_m": clearance_x,
        "clearance_y_m": clearance_y,
        "residual_m": residual,
        "residual_x_m": dx,
        "residual_y_m": dy,
        "residual_margin_m": margin,
        "yaw_error_rad": yaw_error,
        "corner_sweep_m": corner_sweep,
        "predicted_contact": "unknown" if clearance <= 0.0 else ("side" if not admitted else "none"),
    }
