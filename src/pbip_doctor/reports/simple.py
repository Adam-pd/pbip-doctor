"""Initial report renderers used by the CLI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pbip_doctor.models import ScanResult


def render_console(result: ScanResult) -> str:
    """Render a compact terminal report."""

    summary = result.summary
    lines = [
        f"PBIP Doctor scan: {result.project_root}",
        f"Project detected: {'yes' if result.is_project else 'no'}",
        (
            "Inventory: "
            f"pages={result.inventory.page_count}, "
            f"visuals={result.inventory.visual_count}, "
            f"bookmarks={result.inventory.bookmark_count}, "
            f"tables={result.inventory.semantic_model_table_count}, "
            f"measures={result.inventory.measure_count}"
        ),
        f"Findings: errors={summary.errors}, warnings={summary.warnings}, infos={summary.infos}",
    ]
    for finding in result.findings:
        location = _format_location(finding.location.path) if finding.location else "<project>"
        lines.append(f"{finding.severity} {finding.rule_id} {location}: {finding.message}")
    return "\n".join(lines)


def render_json(result: ScanResult) -> str:
    """Render the stable JSON report shape."""

    return json.dumps(_result_to_dict(result), indent=2, sort_keys=True)


def _result_to_dict(result: ScanResult) -> dict[str, Any]:
    summary = result.summary
    return {
        "tool": {"name": "PBIP Doctor", "version": "0.1.0"},
        "target_path": str(result.target_path),
        "project_root": str(result.project_root),
        "is_project": result.is_project,
        "summary": {
            "errors": summary.errors,
            "warnings": summary.warnings,
            "infos": summary.infos,
        },
        "inventory": {
            "page_count": result.inventory.page_count,
            "visual_count": result.inventory.visual_count,
            "bookmark_count": result.inventory.bookmark_count,
            "semantic_model_table_count": result.inventory.semantic_model_table_count,
            "measure_count": result.inventory.measure_count,
            "data_source_types": result.inventory.data_source_types,
        },
        "findings": [
            {
                "rule_id": finding.rule_id,
                "severity": finding.severity.value,
                "message": finding.message,
                "path": str(finding.location.path) if finding.location else None,
                "line": finding.location.line if finding.location else None,
                "column": finding.location.column if finding.location else None,
                "page": finding.page,
                "suggestion": finding.suggestion,
                "experimental": finding.experimental,
                "details": finding.details,
            }
            for finding in result.findings
        ],
        "limitations": list(result.limitations),
        "json_errors": {str(path): message for path, message in result.json_errors.items()},
    }


def _format_location(path: Path) -> str:
    return str(path)
