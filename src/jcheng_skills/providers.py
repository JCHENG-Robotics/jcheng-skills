"""Deterministic offline mock provider.

The provider performs geometric checks and returns a simulated outcome. It
never opens a device, calls a gateway, publishes a message or commands motion.
A "simulated_success" means the mock's preconditions and geometry were
satisfied; it is not evidence that a physical robot can perform the skill.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from . import geometry
from .errors import InvocationError
from .results import build_result
from .validation import prepare_invocation

Failure = dict[str, str] | None
HandlerResult = tuple[str, str, Failure, dict[str, Any], str]


def _role(profile: dict, name: str) -> dict:
    return next(item for item in profile["roles"] if item["name"] == name)


def _measure(profile: dict, role_name: str, key: str) -> float:
    role = _role(profile, role_name)
    return float(next(item for item in role["measures"] if item["key"] == key)["value"])


def _workspace(profile: dict) -> dict[str, tuple[float, float]]:
    workspace = _role(profile, "arm")["workspace"]
    return {axis: (float(workspace[axis][0]), float(workspace[axis][1])) for axis in ("x", "y", "z")}


def _inside(pose: dict, workspace: dict[str, tuple[float, float]]) -> bool:
    return all(workspace[axis][0] <= pose[axis] <= workspace[axis][1] for axis in ("x", "y", "z"))


def _distance(a: dict, b: dict) -> float:
    return math.sqrt(sum((a[axis] - b[axis]) ** 2 for axis in ("x", "y", "z")))


def _midpoint(a: dict, b: dict) -> dict:
    pose = {axis: (a[axis] + b[axis]) / 2 for axis in ("x", "y", "z")}
    pose.update({key: a[key] for key in ("qw", "qx", "qy", "qz")})
    norm = math.sqrt(sum(pose[key] ** 2 for key in ("qw", "qx", "qy", "qz")))
    for key in ("qw", "qx", "qy", "qz"):
        pose[key] /= norm
    return pose


def _failure(code: str, stage: str, message: str) -> Failure:
    return {"code": code, "stage": stage, "message": message}


def _require_workspace(profile: dict, poses: tuple[tuple[str, dict], ...]) -> None:
    workspace = _workspace(profile)
    for label, pose in poses:
        if not _inside(pose, workspace):
            raise InvocationError(
                "target_out_of_workspace",
                f"{label} pose is outside the mock workspace envelope",
                stage="capability",
            )


def _pick(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    target = values["target"]
    _require_workspace(profile, (("target", target),))
    width = float(values["grasp_width_m"])
    minimum = _measure(profile, "gripper", "gripper.aperture_min_m")
    maximum = _measure(profile, "gripper", "gripper.aperture_max_m")
    if not minimum <= width <= maximum:
        raise InvocationError(
            "grasp_width_out_of_range",
            f"grasp width {width} m is outside the fixture aperture [{minimum}, {maximum}] m",
            stage="capability",
        )
    outputs = {
        "target": target,
        "grasp_width_m": width,
        "grasp_state": "closed",
    }
    return "completed", "simulated", None, outputs, "Mock grasp geometry satisfied; no motion was commanded."


def _transport(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    start = values["start"]
    goal = values["goal"]
    _require_workspace(
        profile,
        (("start", start), ("goal", goal), ("midpoint", _midpoint(start, goal))),
    )
    retention_source = values.get("retention_source", "operator")
    if retention_source == "unknown":
        raise InvocationError(
            "retention_not_verified",
            "the held-object precondition has no declared source",
            stage="precondition",
        )
    outputs = {
        "midpoint": _midpoint(start, goal),
        "path_length_m": _distance(start, goal),
    }
    if any(item["name"] == "retention_source" for item in skill["outputs"]):
        outputs["retention_source"] = retention_source
    return "completed", "simulated", None, outputs, "Mock transport path is inside the fixture envelope."


def _move_to_pose(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    current = values["current"]
    target = values["target"]
    _require_workspace(profile, (("current", current), ("target", target)))
    outputs = {
        "target": target,
        "planned_distance_m": _distance(current, target),
        "motion_kind": values["motion_kind"],
        "arrival": "commanded",
    }
    return "completed", "simulated", None, outputs, "Mock pose request is inside the fixture envelope; no motion was commanded."


def _place(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    target = values["target"]
    _require_workspace(profile, (("target", target),))
    outputs = {
        "target": target,
        "release_state": "open",
        "placement_state": "not_assessed",
    }
    return "completed", "simulated", None, outputs, "Mock release geometry satisfied; seating is not assessed."


def _align(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if skill["version"] == "0.1.0":
        return _align_v1(values)
    if values["point_source"] == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the shape provenance is unknown; an unattributed annotation cannot support a verdict",
            stage="precondition",
        )
    tray = values["tray_points"]
    slot = values["slot_points"]
    if len(tray) != 5 or len(slot) != 5:
        raise InvocationError(
            "point_count_mismatch",
            "both shapes must contain exactly four corners and one centre",
            stage="validation",
        )
    plane_tolerance = values.get("plane_tolerance_m")
    tray_degenerate, tray_tilted = geometry.shape_guard(tray, plane_tolerance)
    slot_degenerate, slot_tilted = geometry.shape_guard(slot, plane_tolerance)
    if tray_degenerate or slot_degenerate:
        raise InvocationError(
            "degenerate_point_set",
            "a shape has duplicate, collinear or zero-extent points; the rigid fit is not identifiable",
            stage="validation",
        )
    if tray_tilted or slot_tilted:
        raise InvocationError(
            "point_plane_mismatch",
            f"a shape's z spread exceeds the declared plane tolerance {plane_tolerance} m",
            stage="validation",
        )
    tray_centre = (
        sum(point["x"] for point in tray) / 5.0,
        sum(point["y"] for point in tray) / 5.0,
    )
    slot_centre = (
        sum(point["x"] for point in slot) / 5.0,
        sum(point["y"] for point in slot) / 5.0,
    )
    tray_yaw = math.atan2(
        tray[0]["y"] - tray_centre[1], tray[0]["x"] - tray_centre[0]
    )
    slot_yaw = math.atan2(
        slot[0]["y"] - slot_centre[1], slot[0]["x"] - slot_centre[0]
    )
    yaw_error = geometry.angle_difference(tray_yaw, slot_yaw)
    residuals = [
        math.hypot(tray_point["x"] - slot_point["x"], tray_point["y"] - slot_point["y"])
        for tray_point, slot_point in zip(tray, slot)
    ]
    residual_max = max(residuals)
    residual_rms = math.sqrt(sum(value * value for value in residuals) / len(residuals))
    aligned = residual_max <= float(values["position_tolerance_m"]) and yaw_error <= float(
        values["yaw_tolerance_rad"]
    )
    outputs = {
        "dx_m": slot_centre[0] - tray_centre[0],
        "dy_m": slot_centre[1] - tray_centre[1],
        "yaw_error_rad": yaw_error,
        "residual_max_m": residual_max,
        "residual_rms_m": residual_rms,
        "residuals_m": residuals,
        "aligned": aligned,
        "point_source": values["point_source"],
    }
    if not aligned:
        return (
            "completed",
            "not_verified",
            _failure(
                "alignment_residual_exceeded",
                "verification",
                f"indexed residual {residual_max:.6f} m / yaw {yaw_error:.6f} rad exceeds the declared tolerance",
            ),
            outputs,
            "Mock alignment computed an indexed residual outside the declared tolerance.",
        )
    return "completed", "simulated", None, outputs, "Mock alignment is inside tolerance; no motion was commanded."


def _insert(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if skill["version"] == "0.1.0":
        return _insert_v1(skill, profile, values)
    pre_insert = values["pre_insert"]
    slot = values["slot"]
    _require_workspace(profile, (("pre-insert", pre_insert), ("slot", slot)))
    depth = float(values["insertion_depth_m"])
    maximum_depth = float(values["max_depth_m"])
    if depth > maximum_depth:
        raise InvocationError(
            "insertion_depth_exceeded",
            f"requested depth {depth} m exceeds the declared maximum {maximum_depth} m",
            stage="validation",
        )
    plan = geometry.insert_admission(
        pre_insert,
        slot,
        float(values["slot_length_m"]),
        float(values["slot_width_m"]),
        float(values["object_length_m"]),
        float(values["object_width_m"]),
    )
    if plan["clearance_x_m"] <= 0.0 or plan["clearance_y_m"] <= 0.0:
        raise InvocationError(
            "insertion_geometry_invalid",
            f"declared object {values['object_length_m']}x{values['object_width_m']} m does not fit "
            f"slot {values['slot_length_m']}x{values['slot_width_m']} m",
            stage="validation",
        )
    outputs = {
        "admitted": plan["admitted"],
        "clearance_m": plan["clearance_m"],
        "clearance_x_m": plan["clearance_x_m"],
        "clearance_y_m": plan["clearance_y_m"],
        "residual_m": plan["residual_m"],
        "residual_x_m": plan["residual_x_m"],
        "residual_y_m": plan["residual_y_m"],
        "residual_margin_m": plan["residual_margin_m"],
        "yaw_error_rad": plan["yaw_error_rad"],
        "corner_sweep_m": plan["corner_sweep_m"],
        "predicted_contact": plan["predicted_contact"],
        "depth_m": depth,
    }
    if not plan["admitted"]:
        return (
            "completed",
            "not_verified",
            _failure(
                "insertion_clearance",
                "verification",
                f"residual x={plan['residual_x_m']:.6f} m / y={plan['residual_y_m']:.6f} m, "
                f"yaw sweep {plan['corner_sweep_m']:.6f} m consumes the clearance "
                f"({plan['clearance_x_m']:.6f}, {plan['clearance_y_m']:.6f}) m; a jam is predicted",
            ),
            outputs,
            "Mock insertion predicts lateral or corner contact before the depth is reached.",
        )
    return "completed", "simulated", None, outputs, "Mock insertion is inside the derived clearance."


def _verify_insertion(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if skill["version"] == "0.1.0":
        return _verify_insertion_v1(values)
    if values["measurement_source"] == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the measurement source is unknown; the verdict cannot be attributed",
            stage="precondition",
        )
    mode = values["verification_mode"]
    if mode == "depth":
        missing = [
            name
            for name in ("measured_depth_m", "expected_depth_m", "tolerance_m")
            if name not in values
        ]
        if missing:
            raise InvocationError(
                "measurement_missing",
                f"depth mode requires {', '.join(missing)}",
                stage="precondition",
            )
        measured = float(values["measured_depth_m"])
        expected = float(values["expected_depth_m"])
        tolerance = float(values["tolerance_m"])
        error = abs(measured - expected)
        if error <= tolerance:
            verdict, physical, failure = "seated", "simulated", None
        elif measured <= tolerance:
            verdict = "empty"
            physical = "not_verified"
            failure = _failure(
                "insertion_slot_empty",
                "verification",
                f"measured depth {measured:.6f} m is at the empty level",
            )
        elif measured < expected - tolerance:
            verdict = "partial_insertion"
            physical = "not_verified"
            failure = _failure(
                "insertion_not_verified",
                "verification",
                f"measured depth {measured:.6f} m is short of {expected:.6f} m",
            )
        else:
            verdict = "unknown"
            physical = "unknown"
            failure = _failure(
                "insertion_unclassified",
                "verification",
                f"measured depth {measured:.6f} m exceeds the expected {expected:.6f} m",
            )
        outputs = {
            "verdict": verdict,
            "verification_mode": "depth",
            "depth_error_m": error,
            "contour_drop_px": 0.0,
            "lateral_assessed": False,
        }
        if failure is None:
            return "completed", physical, None, outputs, "Mock depth verdict is a simulated seated result."
        return "completed", physical, failure, outputs, f"Mock depth verdict: {verdict}."

    missing = [
        name
        for name in ("contour_drop_px", "seated_min_drop_px", "empty_max_drop_px")
        if name not in values
    ]
    if missing:
        raise InvocationError(
            "measurement_missing",
            f"side-contour mode requires {', '.join(missing)}",
            stage="precondition",
        )
    drop = float(values["contour_drop_px"])
    seated_min = float(values["seated_min_drop_px"])
    empty_max = float(values["empty_max_drop_px"])
    if seated_min <= empty_max:
        raise InvocationError(
            "measurement_untrusted",
            f"seated_min_drop_px {seated_min} must exceed empty_max_drop_px {empty_max}",
            stage="validation",
        )
    if drop >= seated_min:
        verdict, physical, failure = "seated", "simulated", None
    elif drop <= empty_max:
        verdict = "empty"
        physical = "not_verified"
        failure = _failure(
            "insertion_slot_empty",
            "verification",
            f"contour drop {drop:g} px is at or below the empty bound {empty_max:g} px",
        )
    elif values.get("band_calibration", "labelled") == "uncalibrated":
        verdict = "unknown"
        physical = "unknown"
        failure = _failure(
            "insertion_unclassified",
            "verification",
            f"contour drop {drop:g} px is between the empty and seated bounds; the band is uncalibrated",
        )
    else:
        verdict = "rim_blocked"
        physical = "not_verified"
        failure = _failure(
            "insertion_not_verified",
            "verification",
            f"contour drop {drop:g} px is between the empty and seated bounds",
        )
    outputs = {
        "verdict": verdict,
        "verification_mode": "side_contour",
        "depth_error_m": 0.0,
        "contour_drop_px": drop,
        "lateral_assessed": False,
    }
    if failure is None:
        return "completed", physical, None, outputs, "Mock side-contour verdict is a simulated seated result."
    return "completed", physical, failure, outputs, f"Mock side-contour verdict: {verdict}."


def _verify_grasp(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if values["measurement_source"] == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the close measurement source is unknown; the verdict cannot be attributed",
            stage="precondition",
        )
    closed = float(values["closed_width_m"])
    expected = float(values["expected_closed_width_m"])
    tolerance = float(values["tolerance_m"])
    error = abs(closed - expected)
    verified = error <= tolerance
    outputs = {
        "closed_width_m": closed,
        "expected_closed_width_m": expected,
        "width_error_m": error,
        "verdict": "verified" if verified else "failed",
        "measurement_source": values["measurement_source"],
    }
    if not verified:
        return (
            "completed",
            "not_verified",
            _failure(
                "grasp_not_verified",
                "verification",
                f"close travel {closed:.4f} m is {error:.4f} m from the expected {expected:.4f} m",
            ),
            outputs,
            "Mock close travel is outside the expected band.",
        )
    return "completed", "simulated", None, outputs, "Mock close travel is inside the expected band; not proof of retention."


def _verify_retention(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if values["observation_source"] == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the retention observation source is unknown; the verdict cannot be attributed",
            stage="precondition",
        )
    state = values["retention_state"]
    if state == "INVALID":
        raise InvocationError(
            "measurement_untrusted",
            "the retention observer reported INVALID; the window is not usable",
            stage="precondition",
        )
    slip_assessed = bool(values["slip_assessed"])
    slip_detected = state == "SLIPPING"
    if state == "HELD":
        retention, physical, failure = "retained", "simulated", None
        reason = "Mock retention verdict: HELD; " + (
            "slip was assessed." if slip_assessed else "slip was not assessed."
        )
    elif state == "SLIPPING":
        retention, physical, failure = "not_retained", "not_verified", _failure(
            "slip_detected", "verification", "the observer reported SLIPPING"
        )
        reason = "Mock retention verdict: SLIPPING."
    elif state == "NOT_HELD":
        retention, physical, failure = "not_retained", "not_verified", _failure(
            "retention_not_verified", "verification", "the observer reported NOT_HELD"
        )
        reason = "Mock retention verdict: NOT_HELD."
    else:
        retention, physical, failure = "unknown", "unknown", _failure(
            "measurement_missing",
            "verification",
            f"the observer reported {state}; the object was not observable",
        )
        reason = f"Mock retention verdict: {state}."
    outputs = {
        "retention": retention,
        "retention_state": state,
        "slip_detected": slip_detected,
        "slip_assessed": slip_assessed,
        "observation_source": values["observation_source"],
    }
    return "completed", physical, failure, outputs, reason


def _retreat(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    current = values["current"]
    distance = float(values["distance_m"])
    direction = values["direction"]
    axis = direction[-1]
    sign = -1.0 if direction.startswith("-") else 1.0
    target = dict(current)
    target[axis] = current[axis] + sign * distance
    if not _inside(target, _workspace(profile)):
        raise InvocationError(
            "retreat_out_of_workspace",
            "retreat target is outside the mock workspace envelope",
            stage="capability",
        )
    outputs = {"retreat_pose": target, "distance_m": distance}
    return "completed", "simulated", None, outputs, "Mock retreat pose is inside the fixture envelope."


def _align_v1(values: dict) -> HandlerResult:
    """The archived 0.1.0 pose-pair alignment fixture."""

    current = values["current"]
    target = values["target"]
    residual = _distance(current, target)
    yaw_error = geometry.angle_difference(geometry.yaw(current), geometry.yaw(target))
    aligned = residual <= float(values["position_tolerance_m"]) and yaw_error <= float(
        values["yaw_tolerance_rad"]
    )
    outputs = {"residual_m": residual, "yaw_error_rad": yaw_error, "aligned": aligned}
    if not aligned:
        return (
            "completed",
            "not_verified",
            _failure(
                "alignment_residual_exceeded",
                "verification",
                f"residual {residual:.6f} m / yaw {yaw_error:.6f} rad exceeds the declared tolerance",
            ),
            outputs,
            "Archived 0.1.0 mock alignment computed a residual outside tolerance.",
        )
    return "completed", "simulated", None, outputs, "Archived 0.1.0 mock alignment is inside tolerance."


def _insert_v1(skill: dict, profile: dict, values: dict) -> HandlerResult:
    """The archived 0.1.0 caller-supplied clearance/residual fixture."""

    pre_insert = values["pre_insert"]
    slot = values["slot"]
    _require_workspace(profile, (("pre-insert", pre_insert), ("slot", slot)))
    depth = float(values["insertion_depth_m"])
    maximum_depth = float(values["max_depth_m"])
    clearance = float(values["clearance_m"])
    residual = float(values["residual_m"])
    outputs = {
        "residual_margin_m": clearance - residual,
        "depth_m": depth,
        "predicted_contact": "side" if residual > clearance / 2.0 else "none",
    }
    if depth > maximum_depth:
        return (
            "completed",
            "not_verified",
            _failure(
                "insertion_depth_exceeded",
                "verification",
                f"requested depth {depth} m exceeds the declared maximum {maximum_depth} m",
            ),
            outputs,
            "Archived 0.1.0 mock insertion refused a depth beyond the declared bound.",
        )
    if residual >= clearance:
        return (
            "completed",
            "not_verified",
            _failure(
                "insertion_clearance",
                "verification",
                f"lateral residual {residual} m consumes the {clearance} m clearance; a jam is predicted",
            ),
            outputs,
            "Archived 0.1.0 mock insertion predicts contact before the depth is reached.",
        )
    return "completed", "simulated", None, outputs, "Archived 0.1.0 mock insertion is inside the declared clearance."


def _verify_insertion_v1(values: dict) -> HandlerResult:
    """The archived 0.1.0 depth-only insertion verdict."""

    measured = float(values["measured_depth_m"])
    expected = float(values["expected_depth_m"])
    tolerance = float(values["tolerance_m"])
    error = abs(measured - expected)
    seated = error <= tolerance
    outputs = {"verdict": "seated" if seated else "not_seated", "error_m": error}
    if not seated:
        return (
            "completed",
            "not_verified",
            _failure(
                "insertion_not_verified",
                "verification",
                f"measured depth {measured} m is {error} m from expected {expected} m",
            ),
            outputs,
            "Archived 0.1.0 mock verification did not confirm the insertion.",
        )
    return "completed", "simulated", None, outputs, "Archived 0.1.0 mock verification confirms a simulated insertion."


HANDLERS: dict[str, Callable[[dict, dict, dict, dict], HandlerResult]] = {
    "manipulation.pick": _pick,
    "manipulation.transport": _transport,
    "manipulation.move_to_pose": _move_to_pose,
    "manipulation.place": _place,
    "precision.align": _align,
    "precision.insert": _insert,
    "verification.verify_insertion": _verify_insertion,
    "verification.verify_grasp": _verify_grasp,
    "verification.verify_retention": _verify_retention,
    "recovery.retreat": _retreat,
}


def run(
    skill: dict,
    binding: dict,
    profile: dict,
    entry: dict,
    invocation: dict,
    provider: dict,
) -> dict:
    """Run one mock invocation and return a validated result document."""

    try:
        values = prepare_invocation(skill, binding, profile, entry, invocation, provider)
        handler = HANDLERS.get(skill["id"])
        if handler is None:
            raise InvocationError(
                "skill_not_implemented",
                f"mock provider has no implementation for {skill['id']!r}",
                stage="capability",
            )
        execution, physical, failure, outputs, reason = handler(skill, binding, profile, values)
    except InvocationError as error:
        return build_result(
            skill,
            binding,
            invocation["invocation_id"],
            "not_attempted",
            "not_assessed",
            _failure(error.code, error.stage, error.message),
            {},
            f"Rejected before execution: {error.message}",
            simulated=True,
        )
    return build_result(
        skill,
        binding,
        invocation["invocation_id"],
        execution,
        physical,
        failure,
        outputs,
        reason,
        simulated=True,
    )
