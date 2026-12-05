"""Strict YAML and JSON loading.

A duplicated mapping key is an authoring error, not a silent last-wins
override. Only SafeLoader subclasses are used.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

import yaml

from .errors import SkillError


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that fails on duplicate mapping keys."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in mapping:
                mark = key_node.start_mark
                raise SkillError(
                    mark.name,
                    f"duplicate mapping key {key!r} at line {mark.line + 1}",
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def _normalise(value: Any) -> Any:
    """Convert implicit YAML dates to ISO 8601 strings."""

    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _normalise(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalise(item) for item in value]
    return value


def load_yaml(path: Path) -> Any:
    """Load one YAML document, rejecting duplicate keys."""

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise SkillError(path, f"cannot read: {error}") from error
    try:
        return _normalise(yaml.load(text, Loader=_UniqueKeyLoader))
    except SkillError:
        raise
    except yaml.YAMLError as error:
        raise SkillError(path, f"invalid YAML: {error}") from error


def load_json(path: Path) -> Any:
    """Load a JSON document with a path-qualified error."""

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise SkillError(path, f"cannot read: {error}") from error
    except json.JSONDecodeError as error:
        raise SkillError(path, f"invalid JSON: {error}") from error
