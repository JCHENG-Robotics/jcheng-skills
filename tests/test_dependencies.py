"""Dependency direction, import hygiene and acyclic modules."""

from __future__ import annotations

import ast
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "jcheng_skills"

ALLOWED_THIRD_PARTY = {"yaml", "jsonschema"}
ALLOWED_STDLIB = {
    "__future__",
    "argparse",
    "collections",
    "dataclasses",
    "datetime",
    "functools",
    "hashlib",
    "json",
    "math",
    "pathlib",
    "sys",
    "time",
    "typing",
}


def _modules() -> dict[str, ast.Module]:
    return {
        path.stem: ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for path in sorted(PACKAGE.glob("*.py"))
    }


def test_imports_stay_within_stdlib_yaml_jsonschema_and_this_package() -> None:
    problems = []
    for name, tree in _modules().items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root not in ALLOWED_STDLIB | ALLOWED_THIRD_PARTY:
                        problems.append(f"{name}: absolute import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                root = (node.module or "").split(".")[0]
                if root not in ALLOWED_STDLIB | ALLOWED_THIRD_PARTY:
                    problems.append(f"{name}: absolute import from {node.module}")
    assert not problems, "\n".join(problems)


def test_no_cross_repository_imports() -> None:
    text = "\n".join(path.read_text(encoding="utf-8") for path in PACKAGE.glob("*.py"))
    for forbidden in (
        "jcheng_system",
        "jcheng_perception",
        "jcheng_learning",
        "jcheng_mobile",
        "jcheng_devices",
        "jcheng_applications",
        "jcheng_interfaces",
        "rclpy",
    ):
        assert forbidden not in text, forbidden


def test_no_dynamic_imports() -> None:
    for path in PACKAGE.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "__import__" not in text
        assert "importlib" not in text


def _graph() -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    for name, tree in _modules().items():
        edges: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level:
                module = node.module or ""
                target = module.split(".")[0] if module else ""
                if target in _modules():
                    edges.add(target)
        graph[name] = edges
    return graph


def test_relative_imports_are_acyclic() -> None:
    graph = _graph()
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str, trail: tuple[str, ...]) -> None:
        if node in visited:
            return
        assert node not in visiting, f"import cycle: {' -> '.join(trail + (node,))}"
        visiting.add(node)
        for target in graph.get(node, set()):
            visit(target, trail + (node,))
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node, ())


def test_pyproject_pins_the_offline_dependency_set() -> None:
    document = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert document["project"]["dependencies"] == ["PyYAML==6.0.2", "jsonschema==4.26.0"]
    assert document["project"]["optional-dependencies"]["test"] == ["pytest==8.3.4"]
    assert document["project"]["requires-python"] == ">=3.10"


def test_python_312_is_the_target() -> None:
    assert sys.version_info >= (3, 10)
