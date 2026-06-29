"""JSON parsing helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def parse_json_files(files: tuple[Path, ...]) -> tuple[dict[Path, Any], dict[Path, str]]:
    """Parse JSON-like Power BI files and return data plus syntax errors."""

    parsed: dict[Path, Any] = {}
    errors: dict[Path, str] = {}
    for path in files:
        if path.suffix.lower() not in {".json", ".pbip", ".pbir", ".pbism"}:
            continue
        try:
            parsed[path] = json.loads(path.read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError as exc:
            errors[path] = f"File is not valid UTF-8 text: {exc}"
        except json.JSONDecodeError as exc:
            errors[path] = f"{exc.msg} at line {exc.lineno}, column {exc.colno}"
    return parsed, errors


def as_object(value: Any) -> dict[str, Any] | None:
    """Return a JSON value as an object when possible."""

    return value if isinstance(value, dict) else None


def walk_json(value: Any) -> list[tuple[str, Any]]:
    """Return flattened key/value pairs from a JSON tree."""

    items: list[tuple[str, Any]] = []

    def visit(node: Any, key: str = "") -> None:
        if isinstance(node, dict):
            for child_key, child_value in node.items():
                visit(child_value, child_key)
        elif isinstance(node, list):
            for child_value in node:
                visit(child_value, key)
        else:
            items.append((key, node))

    visit(value)
    return items
