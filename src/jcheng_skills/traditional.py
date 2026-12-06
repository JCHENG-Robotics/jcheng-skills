"""Deterministic offline geometry provider.

The provider reproduces algorithms that already existed in the ecosystem:

* ``precision.align`` - the five-point rigid planar fit from
  ``jcheng-perception/scripts/five_point_align.py`` (angle sort, cyclic corner
  correspondence, least-squares rotation and translation, per-point residuals).
* ``precision.insert`` - the slot footprint/clearance admission from the
  placement gate and the declared slot/object geometry.
* ``verification.verify_insertion`` - the depth-error and side-contour seating
  classifier; the side-contour bands come from four historical frames
  (seated 68 px, rim 44/24 px, empty 0 px).
* ``verification.verify_grasp`` - the close-travel band check used by the PiPER
  pick gate (58.1 mm good; 54.1/47.1 mm bad; band 57.0-59.5 mm).

It uses only the standard library: the planar rigid fit is solved analytically
rather than with numpy. It has no device, gateway, DDS participant or motion
executor. Every result is evidence class ``offline``; an offline computation is
not a new hardware experiment.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from . import geometry
from .errors import InvocationError
from .providers import _distance, _failure, _inside, _workspace
from .results import build_result
from .validation import prepare_invocation

Failure = dict[str, str] | None
HandlerResult = tuple[str, str, Failure, dict[str, Any], str]


def _align(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    if values["point_source"] == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the shape provenance is unknown; an unattributed annotation cannot support a verdict",
            stage="precondition",
        )
    if len(values["tray_points"]) != 5 or len(values["slot_points"]) != 5:
        raise InvocationError(
            "point_count_mismatch",
            "both shapes must contain exactly four corners and one centre",
            stage="validation",
        )
    plane_tolerance = values.get("plane_tolerance_m")
    tray_degenerate, tray_tilted = geometry.shape_guard(values["tray_points"], plane_tolerance)
    slot_degenerate, slot_tilted = geometry.shape_guard(values["slot_points"], plane_tolerance)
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
    tray = [geometry.planar(pose) for pose in values["tray_points"]]
    slot = [geometry.planar(pose) for pose in values["slot_points"]]
    tray_ordered, slot_ordered = geometry.correspond(
        geometry.order(tray), geometry.order(slot), values.get("correspondence", "nearest_cyclic")
    )
    dx, dy, yaw, residuals = geometry.rigid_fit(tray_ordered, slot_ordered)
    residual_max = max(residuals)
    residual_rms = math.sqrt(sum(value * value for value in residuals) / len(residuals))
    tolerance = float(values["position_tolerance_m"])
    yaw_tolerance = float(values["yaw_tolerance_rad"])
    yaw_error = geometry.angle_difference(yaw, 0.0)
    aligned = residual_max <= tolerance and yaw_error <= yaw_tolerance
    outputs = {
        "dx_m": dx,
        "dy_m": dy,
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
                f"residual {residual_max:.6f} m / yaw {yaw_error:.6f} rad exceeds the declared tolerance",
            ),
            outputs,
            "Five-point rigid fit computed a residual outside the declared tolerance; no motion was commanded.",
        )
    return (
        "completed",
        "verified",
        None,
        outputs,
        f"Five-point rigid fit is inside tolerance; shapes are {values['point_source']}; "
        "this is a measurement verdict, not a robot motion.",
    )


def _insert(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    workspace = _workspace(profile)
    pre_insert = values["pre_insert"]
    slot = values["slot"]
    if not _inside(pre_insert, workspace):
        raise InvocationError(
            "target_out_of_workspace",
            "pre-insert pose is outside the binding envelope",
            stage="capability",
        )
    if not _inside(slot, workspace):
        raise InvocationError(
            "target_out_of_workspace",
            "slot pose is outside the binding envelope",
            stage="capability",
        )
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
                f"({plan['clearance_x_m']:.6f}, {plan['clearance_y_m']:.6f}) m; contact is predicted",
            ),
            outputs,
            "Geometric admission predicts lateral or corner contact before the requested depth; no motion was commanded.",
        )
    return (
        "completed",
        "not_assessed",
        _failure(
            "physical_outcome_not_observed",
            "verification",
            "geometric admission passed; the offline provider did not execute or observe the insertion",
        ),
        outputs,
        "Geometry admits the plan, but no motion or physical outcome was observed; manual execution is required.",
    )


def _verify_insertion(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    source = values["measurement_source"]
    if source == "unknown":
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
            verdict = "seated"
            failure = None
            physical = "verified"
            reason = f"Depth {measured:.6f} m is within {tolerance:.6f} m of the expected {expected:.6f} m."
        elif measured <= tolerance:
            verdict = "empty"
            failure = _failure(
                "insertion_slot_empty",
                "verification",
                f"measured depth {measured:.6f} m is at the empty level; expected {expected:.6f} m",
            )
            physical = "not_verified"
            reason = "The depth measurement is consistent with an empty slot."
        elif measured < expected - tolerance:
            verdict = "partial_insertion"
            failure = _failure(
                "insertion_not_verified",
                "verification",
                f"measured depth {measured:.6f} m is short of the expected {expected:.6f} m by more than {tolerance:.6f} m",
            )
            physical = "not_verified"
            reason = "The object stopped above the expected seating depth."
        else:
            verdict = "unknown"
            failure = _failure(
                "insertion_unclassified",
                "verification",
                f"measured depth {measured:.6f} m exceeds the expected {expected:.6f} m; over-insertion is not classified",
            )
            physical = "unknown"
            reason = "The measurement does not match a supported seated, partial or empty class."
        outputs = {
            "verdict": verdict,
            "verification_mode": "depth",
            "depth_error_m": error,
            "contour_drop_px": 0.0,
            "lateral_assessed": False,
        }
        return "completed", physical, failure, outputs, reason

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
        verdict, physical, failure = "seated", "verified", None
        reason = (
            f"Contour drop {drop:g} px is at or above the seated bound {seated_min:g} px; "
            "this separates down from not-down and does not assess lateral error."
        )
    elif drop <= empty_max:
        verdict = "empty"
        physical = "not_verified"
        failure = _failure(
            "insertion_slot_empty",
            "verification",
            f"contour drop {drop:g} px is at or below the empty bound {empty_max:g} px",
        )
        reason = "The side view shows no object over the plate."
    elif values.get("band_calibration", "labelled") == "uncalibrated":
        verdict = "unknown"
        physical = "unknown"
        failure = _failure(
            "insertion_unclassified",
            "verification",
            f"contour drop {drop:g} px is between the empty and seated bounds; the band is uncalibrated",
        )
        reason = (
            "The side view sees something over the slot but the middle band has no labelled "
            "rim frames for this session; the verdict is unknown, not rim_blocked."
        )
    else:
        verdict = "rim_blocked"
        physical = "not_verified"
        failure = _failure(
            "insertion_not_verified",
            "verification",
            f"contour drop {drop:g} px is between the empty and seated bounds; the labelled rim frames fall in this band",
        )
        reason = "The object is over the slot but not down; this is the rim-blocked band."
    outputs = {
        "verdict": verdict,
        "verification_mode": "side_contour",
        "depth_error_m": 0.0,
        "contour_drop_px": drop,
        "lateral_assessed": False,
    }
    return "completed", physical, failure, outputs, reason


def _verify_grasp(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    source = values["measurement_source"]
    if source == "unknown":
        raise InvocationError(
            "provenance_unknown",
            "the close measurement source is unknown; the verdict cannot be attributed",
            stage="precondition",
        )
    closed = float(values["closed_width_m"])
    expected = float(values["expected_closed_width_m"])
    tolerance = float(values["tolerance_m"])
    error = abs(closed - expected)
    outputs = {
        "closed_width_m": closed,
        "expected_closed_width_m": expected,
        "width_error_m": error,
        "verdict": "verified" if error <= tolerance else "failed",
        "measurement_source": source,
    }
    if error <= tolerance:
        return (
            "completed",
            "verified",
            None,
            outputs,
            f"Close travel {closed:.4f} m is within {tolerance:.4f} m of the expected {expected:.4f} m; "
            "this is consistent with the object, not proof of retention.",
        )
    return (
        "completed",
        "not_verified",
        _failure(
            "grasp_not_verified",
            "verification",
            f"close travel {closed:.4f} m is {error:.4f} m from the expected {expected:.4f} m",
        ),
        outputs,
        f"Close travel is outside the expected band; the {source} measurement does not support a grasp.",
    )


def _verify_retention(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    source = values["observation_source"]
    if source == "unknown":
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
        retention, physical, failure = "retained", "verified", None
        reason = (
            "The retention observer reported HELD; "
            + ("slip was assessed." if slip_assessed else "slip was not assessed (fewer than 3 relative-motion samples).")
        )
    elif state == "SLIPPING":
        retention, physical, failure = (
            "not_retained",
            "not_verified",
            _failure("slip_detected", "verification", "the retention observer reported SLIPPING"),
        )
        reason = "The observer detected a monotonic relative shift beyond the caller threshold."
    elif state == "NOT_HELD":
        retention, physical, failure = (
            "not_retained",
            "not_verified",
            _failure("retention_not_verified", "verification", "the retention observer reported NOT_HELD"),
        )
        reason = "The observer confirmed the object was absent, not merely occluded."
    else:
        retention, physical, failure = (
            "unknown",
            "unknown",
            _failure(
                "measurement_missing",
                "verification",
                f"the retention observer reported {state}; the object was not observable",
            ),
        )
        reason = "The object was occluded or the window was insufficient; this is not an absence."
    outputs = {
        "retention": retention,
        "retention_state": state,
        "slip_detected": slip_detected,
        "slip_assessed": slip_assessed,
        "observation_source": source,
    }
    return "completed", physical, failure, outputs, reason


HANDLERS: dict[str, Callable[[dict, dict, dict, dict], HandlerResult]] = {
    "precision.align": _align,
    "precision.insert": _insert,
    "verification.verify_insertion": _verify_insertion,
    "verification.verify_grasp": _verify_grasp,
    "verification.verify_retention": _verify_retention,
}


def run(
    skill: dict,
    binding: dict,
    profile: dict,
    entry: dict,
    invocation: dict,
    provider: dict,
) -> dict:
    """Run one deterministic offline computation and return a result document."""

    try:
        values = prepare_invocation(skill, binding, profile, entry, invocation, provider)
        handler = HANDLERS.get(skill["id"])
        if handler is None:
            raise InvocationError(
                "skill_not_implemented",
                f"traditional provider has no implementation for {skill['id']!r}",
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
            f"Rejected before computation: {error.message}",
            simulated=False,
            evidence_class="offline",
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
        simulated=False,
        evidence_class="offline",
    )
