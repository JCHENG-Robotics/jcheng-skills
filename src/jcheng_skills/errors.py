"""Errors shared by the loader, registry, matcher and mock provider."""

from __future__ import annotations

from pathlib import Path


class SkillError(Exception):
    """A skill document could not be read, parsed or resolved."""

    def __init__(self, path: Path | str, message: str) -> None:
        self.path = Path(path)
        self.message = message
        super().__init__(f"{self.path}: {message}")


class InvocationError(Exception):
    """An invocation is rejected before execution is attempted.

    ``stage`` names where the rejection happened: ``validation`` for a malformed
    or inconsistent invocation, ``precondition`` for an invalid or stale
    observation, and ``capability`` for a binding or workspace limitation.
    """

    def __init__(self, code: str, message: str, stage: str = "validation") -> None:
        self.code = code
        self.message = message
        self.stage = stage
        super().__init__(f"{code}: {message}")
