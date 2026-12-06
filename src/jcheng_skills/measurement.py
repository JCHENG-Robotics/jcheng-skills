"""Offline measurement toolkit.

Every function consumes JSON-shaped measurements and returns a deterministic
report. Nothing here opens a device, a camera, a DDS domain or a network path;
the tools are read-only analyzers and dry-run record builders. A hardware
session produces the input files elsewhere and under its own authorization.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

TOOLKIT_SCHEMA = "jcheng.skill.measurement_report.v1"


def _finite(value: Any, where: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{where} must be a finite number")
    return float(value)


def _distance(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != 3 or len(b) != 3:
        raise ValueError("points must be [x, y, z]")
    return math.dist(
        [_finite(v, "point") for v in a], [_finite(v, "point") for v in b]
    )


def tcp_record(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Record a flange-to-tip TCP measurement from two points."""

    flange = payload.get("flange_m")
    tip = payload.get("tip_m")
    if not isinstance(flange, (list, tuple)) or not isinstance(tip, (list, tuple)):
        raise ValueError("flange_m and tip_m must be [x, y, z]")
    distance = _distance(flange, tip)
    jaw_axis = payload.get("jaw_axis")
    if not isinstance(jaw_axis, (list, tuple)) or len(jaw_axis) != 3:
        raise ValueError("jaw_axis must be a 3-vector")
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "tcp_record",
        "flange_to_tip_m": distance,
        "jaw_axis": [float(v) for v in jaw_axis],
        "method": payload.get("method", "caliper"),
        "measured_on": payload.get("measured_on"),
        "scope": payload.get("scope", "single unit"),
        "evidence": list(payload.get("evidence", [])),
        "status": "measured" if payload.get("measured_on") else "unverified",
    }


def camera_check(
    payload: Mapping[str, Any],
    *,
    max_reprojection_px: float = 1.0,
    max_plane_rms_mm: float = 1.0,
) -> dict[str, Any]:
    """Check a camera calibration report against declared bounds."""

    reprojection = _finite(payload.get("reprojection_rms_px"), "reprojection_rms_px")
    plane_rms = _finite(payload.get("plane_rms_mm"), "plane_rms_mm")
    if reprojection < 0 or plane_rms < 0:
        raise ValueError("RMS values must be non-negative")
    samples = payload.get("samples")
    if type(samples) is not int or samples < 3:
        raise ValueError("samples must be an integer >= 3")
    problems = []
    if reprojection > max_reprojection_px:
        problems.append("reprojection")
    if plane_rms > max_plane_rms_mm:
        problems.append("plane")
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "camera_check",
        "reprojection_rms_px": reprojection,
        "plane_rms_mm": plane_rms,
        "samples": samples,
        "max_reprojection_px": max_reprojection_px,
        "max_plane_rms_mm": max_plane_rms_mm,
        "result": "pass" if not problems else "fail",
        "problems": problems,
    }


def cell_frame_check(
    pairs: Sequence[Mapping[str, Any]], *, max_rms_mm: float = 5.0
) -> dict[str, Any]:
    """Fit a 2-D rigid transform from corresponding cell/base points."""

    if len(pairs) < 3:
        raise ValueError("cell_frame_check needs at least 3 correspondences")
    source: list[tuple[float, float]] = []
    target: list[tuple[float, float]] = []
    for pair in pairs:
        a = pair.get("cell_mm")
        b = pair.get("base_mm")
        if not isinstance(a, (list, tuple)) or len(a) != 2:
            raise ValueError("cell_mm must be [x, y]")
        if not isinstance(b, (list, tuple)) or len(b) != 2:
            raise ValueError("base_mm must be [x, y]")
        source.append((float(a[0]), float(a[1])))
        target.append((float(b[0]), float(b[1])))
    n = len(source)
    for index in range(n):
        for other in range(index + 1, n):
            if math.dist(source[index], source[other]) < 1e-9:
                raise ValueError("duplicate cell correspondence")
    base = source[1]
    span_x = base[0] - source[0][0]
    span_y = base[1] - source[0][1]
    if all(
        abs((p[0] - source[0][0]) * span_y - (p[1] - source[0][1]) * span_x) < 1e-9
        for p in source[2:]
    ):
        raise ValueError("degenerate collinear cell correspondences")
    ca = (sum(p[0] for p in source) / n, sum(p[1] for p in source) / n)
    cb = (sum(p[0] for p in target) / n, sum(p[1] for p in target) / n)
    num = sum(
        (a[0] - ca[0]) * (b[1] - cb[1]) - (a[1] - ca[1]) * (b[0] - cb[0])
        for a, b in zip(source, target)
    )
    den = sum(
        (a[0] - ca[0]) * (b[0] - cb[0]) + (a[1] - ca[1]) * (b[1] - cb[1])
        for a, b in zip(source, target)
    )
    yaw = math.atan2(num, den)
    cos, sin = math.cos(yaw), math.sin(yaw)
    # translation from the centroid relation: target = R * source + t
    tx = cb[0] - (cos * ca[0] - sin * ca[1])
    ty = cb[1] - (sin * ca[0] + cos * ca[1])
    residuals = [
        math.hypot(
            (cos * a[0] - sin * a[1] + tx) - b[0],
            (sin * a[0] + cos * a[1] + ty) - b[1],
        )
        for a, b in zip(source, target)
    ]
    rms = math.sqrt(sum(r * r for r in residuals) / n)
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "cell_frame_check",
        "yaw_rad": yaw,
        "translation_mm": [tx, ty],
        "residuals_mm": residuals,
        "rms_mm": rms,
        "max_mm": max(residuals),
        "samples": n,
        "result": "pass" if rms <= max_rms_mm else "fail",
    }


def workspace_box(points: Sequence[Sequence[float]]) -> dict[str, Any]:
    """Return the axis-aligned workspace bounds of measured points."""

    if len(points) < 4:
        raise ValueError("workspace_box needs at least 4 points")
    if any(len(point) != 3 for point in points):
        raise ValueError("each point must be [x, y, z]")
    xs = [_finite(p[0], "x") for p in points]
    ys = [_finite(p[1], "y") for p in points]
    zs = [_finite(p[2], "z") for p in points]
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "workspace_box",
        "x": [min(xs), max(xs)],
        "y": [min(ys), max(ys)],
        "z": [min(zs), max(zs)],
        "samples": len(points),
        "result": "measured",
    }


def gripper_fit(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Fit command -> travel from (command, travel_mm) pairs."""

    if len(pairs) < 3:
        raise ValueError("gripper_fit needs at least 3 pairs")
    xs = [_finite(p.get("command"), "command") for p in pairs]
    ys = [_finite(p.get("travel_mm"), "travel_mm") for p in pairs]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        raise ValueError("command values must not all be equal")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    intercept = my - slope * mx
    residuals = [abs(y - (slope * x + intercept)) for x, y in zip(xs, ys)]
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "gripper_fit",
        "slope_mm_per_command": slope,
        "intercept_mm": intercept,
        "max_residual_mm": max(residuals),
        "samples": n,
        "note": "a fit is not a calibration until the residual bound is pre-registered",
    }


def stop_latency(samples_ms: Iterable[float]) -> dict[str, Any]:
    """Summarize stop-path latency samples."""

    data = sorted(_finite(v, "latency_ms") for v in samples_ms)
    if any(value < 0 for value in data):
        raise ValueError("latency samples must be non-negative")
    if len(data) < 3:
        raise ValueError("stop_latency needs at least 3 samples")
    p95 = data[max(math.ceil(0.95 * len(data)) - 1, 0)]
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "stop_latency",
        "count": len(data),
        "mean_ms": sum(data) / len(data),
        "p95_ms": p95,
        "max_ms": max(data),
        "samples": data,
    }


def pose_arrival(
    commanded: Mapping[str, Any],
    measured: Mapping[str, Any],
    *,
    position_tolerance_m: float,
    orientation_tolerance_rad: float,
) -> dict[str, Any]:
    """Compare a measured pose with a commanded pose."""

    cp = commanded.get("position_m")
    mp = measured.get("position_m")
    if not isinstance(cp, (list, tuple)) or not isinstance(mp, (list, tuple)):
        raise ValueError("positions must be [x, y, z]")
    position_error = _distance(cp, mp)
    cq = commanded.get("orientation_rad")
    mq = measured.get("orientation_rad")
    if not isinstance(cq, (list, tuple)) or not isinstance(mq, (list, tuple)):
        raise ValueError("orientations must be [roll, pitch, yaw]")
    def _wrap(delta: float) -> float:
        return (delta + math.pi) % (2 * math.pi) - math.pi

    orientation_error = math.sqrt(
        sum(
            _wrap(_finite(a, "angle") - _finite(b, "angle")) ** 2
            for a, b in zip(cq, mq)
        )
    )
    ok = (
        position_error <= position_tolerance_m
        and orientation_error <= orientation_tolerance_rad
    )
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "pose_arrival",
        "position_error_m": position_error,
        "orientation_error_rad": orientation_error,
        "position_tolerance_m": position_tolerance_m,
        "orientation_tolerance_rad": orientation_tolerance_rad,
        "result": "pass" if ok else "fail",
    }


def seating_check(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Classify a side-contour drop against declared bands."""

    drop = _finite(payload.get("drop_px"), "drop_px")
    bands = payload.get("bands")
    if not isinstance(bands, Mapping):
        raise ValueError("bands must be a mapping")
    seated = _finite(bands.get("seated_min_px"), "seated_min_px")
    empty = _finite(bands.get("empty_max_px"), "empty_max_px")
    if seated <= empty:
        raise ValueError("seated_min_px must be greater than empty_max_px")
    if "calibrated" in bands and bands["calibrated"] is False:
        return {
            "schema_version": TOOLKIT_SCHEMA,
            "tool": "seating_check",
            "drop_px": drop,
            "verdict": "unknown",
            "reason": "band_calibration is uncalibrated",
        }
    if drop >= seated:
        verdict = "seated"
    elif drop <= empty:
        verdict = "empty"
    else:
        verdict = "rim_blocked"
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "seating_check",
        "drop_px": drop,
        "verdict": verdict,
        "bands": {"seated_min_px": seated, "empty_max_px": empty},
    }


RETENTION_STATES = frozenset(
    {"HELD", "NOT_HELD", "SLIPPING", "OCCLUDED", "UNKNOWN", "INVALID"}
)


def retention_dataset(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a retention dataset manifest without reading any image."""

    sessions = manifest.get("sessions")
    if not isinstance(sessions, list) or not sessions:
        raise ValueError("sessions must be a non-empty list")
    counts = {state: 0 for state in RETENTION_STATES}
    hashes: set[str] = set()
    trials = 0
    frames = 0
    problems: list[str] = []
    for session in sessions:
        if not isinstance(session, Mapping):
            raise ValueError("each session must be a mapping")
        for trial in session.get("trials", []):
            trials += 1
            for frame in trial.get("frames", []):
                frames += 1
                stamp = frame.get("source_stamp")
                if type(stamp) not in (int, float) or not math.isfinite(stamp):
                    problems.append("frame without source_stamp")
                state = frame.get("label")
                if state not in RETENTION_STATES:
                    problems.append(f"invalid label {state!r}")
                    continue
                counts[state] += 1
                digest = frame.get("sha256")
                if not isinstance(digest, str) or not digest.startswith("sha256:"):
                    problems.append("frame without sha256")
                elif digest in hashes:
                    problems.append(f"duplicate frame {digest}")
                else:
                    hashes.add(digest)
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "retention_dataset",
        "sessions": len(sessions),
        "trials": trials,
        "frames": frames,
        "unique_frames": len(hashes),
        "counts": counts,
        "result": "valid" if not problems else "invalid",
        "problems": problems,
        "note": "continuous frames are one sample unit per trial; they are not independent trials",
    }


def evidence_manifest(paths: Iterable[str | Path]) -> dict[str, Any]:
    """Hash a list of evidence files into a deterministic manifest."""

    entries = []
    for raw in sorted(Path(p) for p in paths):
        if not raw.is_file():
            raise ValueError(f"evidence file is missing: {raw}")
        data = raw.read_bytes()
        entries.append(
            {
                "path": raw.as_posix(),
                "bytes": len(data),
                "sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
            }
        )
    if not entries:
        raise ValueError("evidence manifest needs at least one file")
    return {
        "schema_version": TOOLKIT_SCHEMA,
        "tool": "evidence_manifest",
        "files": entries,
    }


TOOLS = {
    "tcp": tcp_record,
    "camera": camera_check,
    "cell": cell_frame_check,
    "workspace": workspace_box,
    "gripper": gripper_fit,
    "stop-latency": stop_latency,
    "pose-arrival": pose_arrival,
    "seating": seating_check,
    "retention": retention_dataset,
    "manifest": evidence_manifest,
}


def run_tool(tool: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch one offline tool from a JSON payload."""

    if tool == "tcp":
        return tcp_record(payload)
    if tool == "camera":
        return camera_check(
            payload,
            max_reprojection_px=float(payload.get("max_reprojection_px", 1.0)),
            max_plane_rms_mm=float(payload.get("max_plane_rms_mm", 1.0)),
        )
    if tool == "cell":
        return cell_frame_check(
            payload.get("pairs", []), max_rms_mm=float(payload.get("max_rms_mm", 5.0))
        )
    if tool == "workspace":
        return workspace_box(payload.get("points", []))
    if tool == "gripper":
        return gripper_fit(payload.get("pairs", []))
    if tool == "stop-latency":
        return stop_latency(payload.get("samples_ms", []))
    if tool == "pose-arrival":
        return pose_arrival(
            payload["commanded"],
            payload["measured"],
            position_tolerance_m=float(payload["position_tolerance_m"]),
            orientation_tolerance_rad=float(payload["orientation_tolerance_rad"]),
        )
    if tool == "seating":
        return seating_check(payload)
    if tool == "retention":
        return retention_dataset(payload)
    if tool == "manifest":
        return evidence_manifest(payload.get("paths", []))
    raise ValueError(f"unknown tool {tool!r}; choose one of {sorted(TOOLS)}")
