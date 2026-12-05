"""Deterministic offline mock provider.

The provider performs geometric checks and returns a simulated outcome. It
never opens a device, calls a gateway, publishes a message or commands motion.
A "simulated_success" means the mock's preconditions and geometry were
satisfied; it is not evidence that a physical robot can perform the skill.
"""

from __future__ import annotations

import math
from typing import Any, Callable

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


def _yaw(pose: dict) -> float:
    w, x, y, z = pose["qw"], pose["qx"], pose["qy"], pose["qz"]
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def _angle_difference(a: float, b: float) -> float:
    difference = (a - b + math.pi) % (2 * math.pi) - math.pi
    return abs(difference)


def _midpoint(a: dict, b: dict) -> dict:
    pose = {axis: (a[axis] + b[axis]) / 2 for axis in ("x", "y", "z")}
    pose.update({key: a[key] for key in ("qw", "qx", "qy", "qz")})
    norm = math.sqrt(sum(pose[key] ** 2 for key in ("qw", "qx", "qy", "qz")))
    for key in ("qw", "qx", "qy", "qz"):
        pose[key] /= norm
    return pose


def _failure(code: str, stage: str, message: str) -> Failure:
    return {"code": code, "stage": stage, "message": message}


def _pick(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    workspace = _workspace(profile)
    target = values["target"]
    if not _inside(target, workspace):
        raise InvocationError(
            "target_out_of_workspace",
            "target pose is outside the mock workspace envelope",
            stage="capability",
        )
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
    workspace = _workspace(profile)
    start = values["start"]
    goal = values["goal"]
    for label, pose in (("start", start), ("goal", goal), ("midpoint", _midpoint(start, goal))):
        if not _inside(pose, workspace):
            raise InvocationError(
                "target_out_of_workspace",
                f"{label} pose is outside the mock workspace envelope",
                stage="capability",
            )
    outputs = {
        "midpoint": _midpoint(start, goal),
        "path_length_m": _distance(start, goal),
    }
    return "completed", "simulated", None, outputs, "Mock transport path is inside the fixture envelope."


def _align(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    current = values["current"]
    target = values["target"]
    residual = _distance(current, target)
    yaw_error = _angle_difference(_yaw(current), _yaw(target))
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
            "Mock alignment computed a residual outside the declared tolerance.",
        )
    return "completed", "simulated", None, outputs, "Mock alignment residual is inside tolerance."


def _insert(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    depth = float(values["insertion_depth_m"])
    maximum_depth = float(values["max_depth_m"])
    clearance = float(values["clearance_m"])
    residual = float(values["residual_m"])
    outputs = {
        "residual_margin_m": clearance - residual,
        "depth_m": depth,
        "predicted_contact": "side" if residual > clearance / 2 else "none",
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
            "Mock insertion refused a depth beyond the declared bound.",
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
            "Mock insertion predicts contact before the depth is reached.",
        )
    return "completed", "simulated", None, outputs, "Mock insertion is inside the declared clearance."


def _verify_insertion(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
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
            "Mock verification did not confirm the insertion.",
        )
    return "completed", "simulated", None, outputs, "Mock verification confirms a simulated insertion."


def _retreat(skill: dict, binding: dict, profile: dict, values: dict) -> HandlerResult:
    workspace = _workspace(profile)
    current = values["current"]
    distance = float(values["distance_m"])
    direction = values["direction"]
    axis = direction[-1]
    sign = -1.0 if direction.startswith("-") else 1.0
    target = dict(current)
    target[axis] = current[axis] + sign * distance
    if not _inside(target, workspace):
        raise InvocationError(
            "retreat_out_of_workspace",
            "retreat target is outside the mock workspace envelope",
            stage="capability",
        )
    outputs = {"retreat_pose": target, "distance_m": distance}
    return "completed", "simulated", None, outputs, "Mock retreat pose is inside the fixture envelope."


HANDLERS: dict[str, Callable[[dict, dict, dict, dict], HandlerResult]] = {
    "manipulation.pick": _pick,
    "manipulation.transport": _transport,
    "precision.align": _align,
    "precision.insert": _insert,
    "verification.verify_insertion": _verify_insertion,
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
