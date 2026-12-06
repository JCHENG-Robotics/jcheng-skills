"""Invocation validation against a skill contract and a binding.

Every declared input is checked for presence, type, unit and frame. Units are
compared as strings: the library performs no implicit conversion, so a caller
that sends millimetres where metres are declared is rejected rather than
silently scaled.
"""

from __future__ import annotations

import math
from typing import Any

from .bindings import frame_map
from .errors import InvocationError

POSE_KEYS = ("x", "y", "z", "qw", "qx", "qy", "qz")


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _pose(value: Any, name: str) -> None:
    if not isinstance(value, dict) or set(value) != set(POSE_KEYS):
        raise InvocationError("input_value", f"{name}: a pose needs exactly {POSE_KEYS}")
    if not all(_finite(value[key]) for key in POSE_KEYS):
        raise InvocationError("input_value", f"{name}: every pose component must be finite")
    norm = math.sqrt(sum(value[key] ** 2 for key in ("qw", "qx", "qy", "qz")))
    if abs(norm - 1.0) > 1e-3:
        raise InvocationError("input_value", f"{name}: quaternion norm {norm:.6f} is not 1")


def _items(declaration: dict, value: Any, name: str) -> list:
    if not isinstance(value, list):
        raise InvocationError("input_value", f"{name}: expected a list")
    minimum = declaration.get("min_items")
    maximum = declaration.get("max_items")
    if minimum is not None and len(value) < minimum:
        raise InvocationError("input_value", f"{name}: {len(value)} item(s) is below {minimum}")
    if maximum is not None and len(value) > maximum:
        raise InvocationError("input_value", f"{name}: {len(value)} item(s) is above {maximum}")
    return value


def _value(declaration: dict, value: Any, name: str) -> None:
    kind = declaration["type"]
    if kind == "pose":
        _pose(value, name)
        return
    if kind == "pose_list":
        for index, item in enumerate(_items(declaration, value, name)):
            _pose(item, f"{name}[{index}]")
        return
    if kind == "scalar_list":
        for index, item in enumerate(_items(declaration, value, name)):
            if not _finite(item):
                raise InvocationError("input_value", f"{name}[{index}]: expected a finite number")
            if "minimum" in declaration and item < declaration["minimum"]:
                raise InvocationError(
                    "input_value", f"{name}[{index}]: {item} is below {declaration['minimum']}"
                )
            if "maximum" in declaration and item > declaration["maximum"]:
                raise InvocationError(
                    "input_value", f"{name}[{index}]: {item} is above {declaration['maximum']}"
                )
        return
    if kind == "scalar":
        if not _finite(value):
            raise InvocationError("input_value", f"{name}: expected a finite number")
        if "minimum" in declaration and value < declaration["minimum"]:
            raise InvocationError("input_value", f"{name}: {value} is below {declaration['minimum']}")
        if "maximum" in declaration and value > declaration["maximum"]:
            raise InvocationError("input_value", f"{name}: {value} is above {declaration['maximum']}")
        return
    if kind == "boolean":
        if not isinstance(value, bool):
            raise InvocationError("input_value", f"{name}: expected a boolean")
        return
    if kind == "enum":
        if not isinstance(value, str) or value not in declaration.get("values", []):
            raise InvocationError(
                "input_value",
                f"{name}: {value!r} is not one of {declaration.get('values', [])}",
            )
        return
    if kind == "text":
        if not isinstance(value, str) or not value:
            raise InvocationError("input_value", f"{name}: expected non-empty text")
        return
    raise InvocationError("input_value", f"{name}: unsupported declared type {kind!r}")


def prepare_invocation(
    skill: dict,
    binding: dict,
    profile: dict,
    entry: dict,
    invocation: dict,
    provider: dict,
) -> dict[str, Any]:
    """Validate an invocation and return the declared input values.

    Raises :class:`InvocationError` on the first problem. The caller records a
    rejected result with ``execution: not_attempted``.
    """

    if invocation["skill"]["id"] != skill["id"] or invocation["skill"]["version"] != skill["version"]:
        raise InvocationError(
            "input_value",
            f"invocation targets {invocation['skill']['id']}@{invocation['skill']['version']}, "
            f"loaded {skill['id']}@{skill['version']}",
        )
    if invocation["binding"] != binding["id"]:
        raise InvocationError(
            "input_value",
            f"invocation names binding {invocation['binding']!r}, loaded {binding['id']!r}",
        )
    if not any(
        item["id"] == skill["id"] and item["version"] == skill["version"] for item in entry["skills"]
    ):
        raise InvocationError(
            "binding_unsupported",
            f"binding {binding['id']!r} does not declare {skill['id']}@{skill['version']}",
            stage="capability",
        )
    if skill["id"] not in provider["supported_skills"]:
        raise InvocationError(
            "provider_unsupported",
            f"provider {provider['id']!r} does not implement {skill['id']!r}",
            stage="capability",
        )

    observation = invocation["observation"]
    if not observation["valid"]:
        raise InvocationError(
            "observation_invalid",
            f"observation from {observation['source']!r} is not valid",
            stage="precondition",
        )
    if observation["age_ms"] > skill["observation"]["max_age_ms"]:
        raise InvocationError(
            "observation_stale",
            f"observation age {observation['age_ms']} ms exceeds {skill['observation']['max_age_ms']} ms",
            stage="precondition",
        )

    mapped = frame_map(binding)
    declared = {item["name"]: item for item in skill["inputs"]}
    supplied = invocation["inputs"]
    for name in sorted(set(supplied) - set(declared)):
        raise InvocationError("input_unknown", f"{name!r} is not a declared input")

    values: dict[str, Any] = {}
    for name, declaration in declared.items():
        if name not in supplied:
            if declaration["required"]:
                raise InvocationError("input_missing", f"required input {name!r} is missing")
            continue
        payload = supplied[name]
        if payload["type"] != declaration["type"]:
            raise InvocationError(
                "input_type",
                f"{name}: declared {declaration['type']!r}, supplied {payload['type']!r}",
            )
        if payload["unit"] != declaration["unit"]:
            raise InvocationError(
                "input_unit",
                f"{name}: declared {declaration['unit']!r}, supplied {payload['unit']!r}",
            )
        declared_frame = declaration.get("frame")
        supplied_frame = payload.get("frame")
        if declared_frame is not None:
            if supplied_frame is None:
                raise InvocationError("input_frame", f"{name}: frame {declared_frame!r} is required")
            if supplied_frame != declared_frame:
                raise InvocationError(
                    "input_frame",
                    f"{name}: declared frame {declared_frame!r}, supplied {supplied_frame!r}",
                )
            if supplied_frame not in mapped:
                raise InvocationError(
                    "input_frame",
                    f"{name}: binding {binding['id']!r} maps no frame for {supplied_frame!r}",
                )
        elif supplied_frame is not None:
            raise InvocationError("input_frame", f"{name}: this input declares no frame")
        _value(declaration, payload["value"], name)
        values[name] = payload["value"]

    for precondition in skill["preconditions"]:
        if precondition["checked_by"] == "observation" and not observation["valid"]:
            raise InvocationError(
                "observation_invalid",
                f"precondition {precondition['id']!r} is not satisfied",
                stage="precondition",
            )
        if precondition["checked_by"] == "binding":
            for required_role in {
                item["role"] for item in skill["required_capabilities"]
            } | {item["role"] for item in skill["required_measures"]}:
                if required_role not in binding["roles"]:
                    raise InvocationError(
                        "binding_unsupported",
                        f"precondition {precondition['id']!r}: role {required_role!r} is unavailable",
                        stage="capability",
                    )
    return values
