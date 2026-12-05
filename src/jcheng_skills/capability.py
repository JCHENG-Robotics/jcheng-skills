"""Capability and frame matching between a skill and an embodiment binding.

A match answers one question: can this binding provide the roles, device
capabilities, numeric measures and frame mappings the skill declares? It says
nothing about physical feasibility, safety or hardware accuracy.
"""

from __future__ import annotations

from .hashing import document_hash
from .model import CompatibilityReport, MatchFinding

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def _role(profile: dict, name: str) -> dict | None:
    return next((item for item in profile["roles"] if item["name"] == name), None)


def _findings(skill: dict, binding: dict, profile: dict) -> list[MatchFinding]:
    findings: list[MatchFinding] = []
    selected = set(binding["roles"])
    mapped_frames = {item["skill_frame"]: item["embodiment_frame"] for item in binding["frames"]}

    if binding["embodiment_profile"] != profile["id"]:
        findings.append(
            MatchFinding(
                "error",
                "profile.id_mismatch",
                profile["id"],
                f"binding names profile {binding['embodiment_profile']!r}, loaded {profile['id']!r}",
            )
        )
    if binding["embodiment_ref"] != profile["embodiment_ref"]:
        findings.append(
            MatchFinding(
                "error",
                "profile.ref_mismatch",
                profile["id"],
                f"binding names {binding['embodiment_ref']!r}, profile names {profile['embodiment_ref']!r}",
            )
        )

    required_roles = {
        entry["role"] for entry in skill["required_capabilities"]
    } | {entry["role"] for entry in skill["required_measures"]}

    for role_name in sorted(required_roles):
        if role_name not in selected:
            findings.append(
                MatchFinding(
                    "error",
                    "role.missing",
                    role_name,
                    f"binding does not select the required {role_name!r} role",
                )
            )
            continue
        role = _role(profile, role_name)
        if role is None:
            findings.append(
                MatchFinding(
                    "error",
                    "role.undefined",
                    role_name,
                    f"profile {profile['id']!r} defines no {role_name!r} role",
                )
            )

    for requirement in skill["required_capabilities"]:
        role_name = requirement["role"]
        if role_name not in selected:
            continue
        role = _role(profile, role_name)
        if role is None:
            continue
        if requirement["id"] not in role["capabilities"]:
            findings.append(
                MatchFinding(
                    "error",
                    "capability.missing",
                    requirement["id"],
                    f"{role_name!r} role does not provide {requirement['id']!r}",
                )
            )

    for requirement in skill["required_measures"]:
        role_name = requirement["role"]
        if role_name not in selected:
            continue
        role = _role(profile, role_name)
        if role is None:
            continue
        measure = next((item for item in role["measures"] if item["key"] == requirement["key"]), None)
        if measure is None:
            findings.append(
                MatchFinding(
                    "error",
                    "measure.missing",
                    requirement["key"],
                    f"{role_name!r} role does not declare {requirement['key']!r}",
                )
            )
            continue
        if measure["unit"] != requirement["unit"]:
            findings.append(
                MatchFinding(
                    "error",
                    "measure.unit_mismatch",
                    requirement["key"],
                    f"skill requires {requirement['unit']!r}, binding declares {measure['unit']!r}",
                )
            )
            continue
        if measure["value"] < requirement["minimum"]:
            findings.append(
                MatchFinding(
                    "error",
                    "measure.below_minimum",
                    requirement["key"],
                    f"{measure['value']} < required minimum {requirement['minimum']} {requirement['unit']}",
                )
            )

    for frame in skill["frames"]:
        name = frame["name"]
        if name not in mapped_frames:
            findings.append(
                MatchFinding(
                    "error",
                    "frame.missing",
                    name,
                    f"binding maps no frame for {name!r}",
                )
            )

    arm = _role(profile, "arm")
    if arm is not None and "cell" in mapped_frames:
        workspace_frame = arm.get("workspace", {}).get("frame")
        if workspace_frame is not None and workspace_frame != mapped_frames["cell"]:
            findings.append(
                MatchFinding(
                    "error",
                    "frame.workspace_mismatch",
                    "cell",
                    f"skill frame 'cell' maps to {mapped_frames['cell']!r}, workspace frame is {workspace_frame!r}",
                )
            )

    if binding["simulated"] and profile["simulated"]:
        findings.append(
            MatchFinding(
                "info",
                "binding.simulated",
                binding["id"],
                "mock binding: a pass is a fixture check, not a device or hardware claim",
            )
        )

    findings.sort(key=lambda item: (SEVERITY_ORDER.get(item.severity, 9), item.code, item.subject))
    return findings


def match(skill: dict, binding: dict, profile: dict) -> CompatibilityReport:
    """Return a deterministic compatibility report for one pair."""

    skill_hash = document_hash(
        [(f"skill/{skill['id']}@{skill['version']}", skill)]
    )
    binding_hash = document_hash(
        [
            (f"binding/{binding['id']}", binding),
            (f"profile/{profile['id']}", profile),
        ]
    )
    return CompatibilityReport(
        skill_id=skill["id"],
        skill_version=skill["version"],
        binding_id=binding["id"],
        embodiment_ref=binding["embodiment_ref"],
        simulated=bool(binding["simulated"] and profile["simulated"]),
        skill_hash=skill_hash,
        binding_hash=binding_hash,
        findings=tuple(_findings(skill, binding, profile)),
    )
