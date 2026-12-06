"""Report and summary types shared by the CLI, the matcher and the tests."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Issue:
    """One validation problem, addressed by code and document path."""

    code: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "path": self.path, "message": self.message}


@dataclass(frozen=True)
class SkillSummary:
    id: str
    version: str
    category: str
    lifecycle: str
    verification: str
    path: str
    providers: tuple[str, ...]
    inputs: int
    outputs: int

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "version": self.version,
            "category": self.category,
            "lifecycle": self.lifecycle,
            "verification": self.verification,
            "path": self.path,
            "providers": list(self.providers),
            "inputs": self.inputs,
            "outputs": self.outputs,
        }


@dataclass(frozen=True)
class ProviderSummary:
    id: str
    kind: str
    simulated: bool
    supported_skills: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "kind": self.kind,
            "simulated": self.simulated,
            "supported_skills": list(self.supported_skills),
        }


@dataclass(frozen=True)
class BindingSummary:
    id: str
    embodiment_ref: str
    embodiment_profile: str
    skills: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "embodiment_ref": self.embodiment_ref,
            "embodiment_profile": self.embodiment_profile,
            "skills": list(self.skills),
        }


@dataclass
class ValidationReport:
    """Aggregate result for one repository root."""

    root: str
    #: The active (highest) version of each skill ID.
    skills: list[SkillSummary] = field(default_factory=list)
    #: Every loaded version, including the archived historical definitions.
    versions: list[SkillSummary] = field(default_factory=list)
    providers: list[ProviderSummary] = field(default_factory=list)
    bindings: list[BindingSummary] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    def add(self, code: str, path: object, message: str) -> None:
        self.issues.append(Issue(code=code, path=str(path), message=message))

    def to_dict(self) -> dict[str, object]:
        return {
            "result": "pass" if self.ok else "fail",
            "root": self.root,
            "counts": {
                "skills": len(self.skills),
                "versions": len(self.versions),
                "providers": len(self.providers),
                "bindings": len(self.bindings),
                "errors": len(self.issues),
            },
            "skills": [item.to_dict() for item in self.skills],
            "versions": [item.to_dict() for item in self.versions],
            "providers": [item.to_dict() for item in self.providers],
            "bindings": [item.to_dict() for item in self.bindings],
            "issues": [item.to_dict() for item in self.issues],
        }


@dataclass(frozen=True)
class MatchFinding:
    """One capability or frame finding for a skill/binding pair."""

    severity: str
    code: str
    subject: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "code": self.code,
            "subject": self.subject,
            "message": self.message,
        }


@dataclass(frozen=True)
class CompatibilityReport:
    skill_id: str
    skill_version: str
    binding_id: str
    embodiment_ref: str
    simulated: bool
    skill_hash: str
    binding_hash: str
    findings: tuple[MatchFinding, ...]

    @property
    def ok(self) -> bool:
        return not any(finding.severity == "error" for finding in self.findings)

    def to_dict(self) -> dict[str, object]:
        return {
            "result": "pass" if self.ok else "fail",
            "compatible": self.ok,
            "skill": {"id": self.skill_id, "version": self.skill_version},
            "binding": self.binding_id,
            "embodiment_ref": self.embodiment_ref,
            "simulated": self.simulated,
            "skill_hash": self.skill_hash,
            "binding_hash": self.binding_hash,
            "findings": [finding.to_dict() for finding in self.findings],
        }
