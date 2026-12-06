"""Applications-facing consumer port over the offline skill catalog.

This module is the reference implementation of the M4 consumer contract:
resolve a skill version and binding, run one provider, validate the result and
fail closed on an unknown, timeout or cancellation. It is not an orchestrator:
it runs exactly one skill per call. Sequencing, branching and task-level
recovery stay in ``jcheng-applications``.

The port is transport-neutral. It has no device, DDS, gateway or network path.
A production adapter wraps this port; it does not replace the result rules.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .errors import SkillError
from .provider_modules import module_for
from .registry import Catalog, load_catalog
from .results import build_result, validate_result
from .schema import validate_document


class SkillResolutionError(SkillError):
    """The requested skill, version, binding or provider cannot be resolved."""


class SkillContractError(SkillError):
    """A provider produced a result that violates its own contract."""


@dataclass(frozen=True)
class ResolvedSkill:
    """Everything the consumer needs to run one skill invocation."""

    skill: dict
    binding: dict
    profile: dict
    entry: dict
    provider: dict
    binding_id: str


@dataclass
class SkillConsumer:
    """Offline, in-process consumer over one catalog root."""

    root: Path
    provider_id: str | None = None
    _catalog: Catalog | None = None

    def catalog(self) -> Catalog:
        if self._catalog is None:
            catalog = load_catalog(self.root)
            if not catalog.ok:
                detail = "; ".join(f"{issue.code} {issue.path}: {issue.message}" for issue in catalog.report.issues[:5])
                raise SkillResolutionError(self.root, f"catalog does not validate: {detail}")
            self._catalog = catalog
        return self._catalog

    def resolve(self, skill_id: str, version: str, binding_id: str) -> ResolvedSkill:
        """Resolve one skill version, binding and provider; fail closed."""

        catalog = self.catalog()
        try:
            skill = catalog.skill(skill_id, version)
        except SkillError as error:
            raise SkillResolutionError(
                self.root,
                f"skill {skill_id}@{version} is not loaded",
            ) from error
        if skill["version"] != version:
            raise SkillResolutionError(
                self.root,
                f"{skill_id} version {version!r} resolved to {skill['version']!r}",
            )
        binding_loaded = catalog.bindings.get(binding_id)
        if binding_loaded is None:
            raise SkillResolutionError(self.root, f"unknown binding {binding_id!r}")
        binding = binding_loaded[0]
        if not any(
            item["id"] == skill_id and item["version"] == version
            for item in catalog.binding_entries[binding_id]["skills"]
        ):
            raise SkillResolutionError(
                self.root,
                f"binding {binding_id!r} does not declare {skill_id}@{version}",
            )
        if self.provider_id is None:
            provider = catalog.provider_for(skill)
        else:
            provider = catalog.provider(self.provider_id)
        if skill_id not in provider["supported_skills"]:
            raise SkillResolutionError(
                self.root,
                f"provider {provider['id']!r} does not implement {skill_id!r}",
            )
        profile = catalog.profiles[binding["embodiment_profile"]][0]
        return ResolvedSkill(
            skill=skill,
            binding=binding,
            profile=profile,
            entry=catalog.binding_entries[binding_id],
            provider=provider,
            binding_id=binding_id,
        )

    def _fail_closed(
        self,
        resolved: ResolvedSkill,
        invocation_id: str,
        execution: str,
        physical: str,
        code: str,
        stage: str,
        message: str,
    ) -> dict:
        simulated = resolved.provider["kind"] == "mock"
        return build_result(
            resolved.skill,
            resolved.binding,
            invocation_id,
            execution,
            physical,
            {"code": code, "stage": stage, "message": message},
            {},
            f"Consumer fail-closed: {message}",
            simulated=simulated,
        )

    def invoke(
        self,
        resolved: ResolvedSkill,
        invocation: dict,
        deadline_s: float | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict:
        """Run one invocation and return a validated result.

        ``deadline_s`` is an absolute ``time.monotonic()`` deadline, not a
        sleep. A provider that returns after the deadline is downgraded to an
        UNKNOWN result. A cancellation observed before or after the call is a
        cancelled result. Neither condition is retried.
        """

        invocation_id = invocation.get("invocation_id", "consumer.invalid")
        issues = validate_document("skill_invocation", invocation, "<invocation>")
        if issues:
            return self._fail_closed(
                resolved,
                invocation_id,
                "not_attempted",
                "not_assessed",
                "input_value",
                "validation",
                f"invocation schema: {issues[0].message}",
            )
        if cancelled is not None and cancelled():
            return self._fail_closed(
                resolved,
                invocation_id,
                "not_attempted",
                "not_assessed",
                "cancelled_by_operator",
                "cancel",
                "the invocation was cancelled before it started",
            )
        module = module_for(resolved.provider)
        started = time.monotonic()
        result = module.run(
            resolved.skill,
            resolved.binding,
            resolved.profile,
            resolved.entry,
            invocation,
            resolved.provider,
        )
        elapsed = time.monotonic() - started
        problems = validate_result(result, resolved.skill)
        problems.extend(
            f"{issue.path}: {issue.message}"
            for issue in validate_document("skill_result", result, "<result>")
        )
        if problems:
            raise SkillContractError(
                self.root,
                f"{resolved.provider['id']} produced an inconsistent result: {problems[0]}",
            )
        if deadline_s is not None and time.monotonic() > deadline_s:
            return self._fail_closed(
                resolved,
                invocation_id,
                "unknown",
                "unknown",
                "timeout",
                "timeout",
                f"the invocation exceeded its deadline after {elapsed:.3f} s",
            )
        if cancelled is not None and cancelled():
            return self._fail_closed(
                resolved,
                invocation_id,
                "not_attempted",
                "not_assessed",
                "cancelled_by_operator",
                "cancel",
                "the invocation was cancelled while it ran",
            )
        return result

    def invoke_skill(
        self,
        skill_id: str,
        version: str,
        binding_id: str,
        invocation: dict,
        deadline_s: float | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict:
        resolved = self.resolve(skill_id, version, binding_id)
        return self.invoke(resolved, invocation, deadline_s=deadline_s, cancelled=cancelled)
