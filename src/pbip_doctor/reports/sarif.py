"""SARIF 2.1.0 report renderer."""

from __future__ import annotations

import json
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any

from pbip_doctor import __version__
from pbip_doctor.models import Finding, RuleMetadata, Severity
from pbip_doctor.rules.defaults import build_default_registry

INFORMATION_URI = "https://github.com/Adam-pd/pbip-doctor"


def render_sarif(project_root: Path, findings: tuple[Finding, ...]) -> str:
    """Render findings as SARIF 2.1.0 JSON."""

    return json.dumps(_sarif_document(project_root, findings), indent=2, sort_keys=True)


def _sarif_document(project_root: Path, findings: tuple[Finding, ...]) -> dict[str, Any]:
    rules = _rules_for_findings(findings)
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "PBIP Doctor",
                        "version": __version__,
                        "informationUri": INFORMATION_URI,
                        "rules": [_rule_to_sarif(metadata) for metadata in rules],
                    }
                },
                "results": [
                    _finding_to_result(project_root, finding)
                    for finding in _stable_findings(findings)
                ],
            }
        ],
    }


def _rules_for_findings(findings: tuple[Finding, ...]) -> list[RuleMetadata]:
    used_rule_ids = {finding.rule_id for finding in findings}
    metadata = {
        rule.metadata.rule_id: rule.metadata
        for rule in build_default_registry().all()
        if rule.metadata.rule_id in used_rule_ids
    }
    return [metadata[rule_id] for rule_id in sorted(metadata)]


def _rule_to_sarif(metadata: RuleMetadata) -> dict[str, Any]:
    return {
        "id": metadata.rule_id,
        "name": metadata.title,
        "shortDescription": {"text": metadata.title},
        "fullDescription": {"text": metadata.description},
        "help": {"text": metadata.suggestion},
        "helpUri": f"{INFORMATION_URI}/blob/main/docs/rules.md#{metadata.rule_id.lower()}",
        "properties": {
            "defaultSeverity": _severity_to_sarif(metadata.default_severity),
            "status": metadata.status.value,
        },
    }


def _finding_to_result(project_root: Path, finding: Finding) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ruleId": finding.rule_id,
        "level": _severity_to_sarif(finding.severity),
        "message": {"text": finding.message},
        "properties": {
            "experimental": finding.experimental,
            "page": finding.page,
            "suggestion": finding.suggestion,
        },
    }
    if finding.location is not None:
        physical_location: dict[str, Any] = {
            "artifactLocation": {
                "uri": path_to_artifact_uri(finding.location.path, project_root),
                "uriBaseId": "%SRCROOT%",
            }
        }
        region: dict[str, int] = {}
        if finding.location.line is not None:
            region["startLine"] = finding.location.line
        if finding.location.column is not None:
            region["startColumn"] = finding.location.column
        if region:
            physical_location["region"] = region
        result["locations"] = [{"physicalLocation": physical_location}]
    return result


def path_to_artifact_uri(path: PurePath, project_root: Path | None = None) -> str:
    """Convert a local path to a stable SARIF artifact URI."""

    display_path = path
    if path.is_absolute() and project_root is not None:
        try:
            display_path = path.relative_to(project_root)
        except ValueError:
            display_path = path
    raw = str(display_path)
    if "\\" in raw:
        return PureWindowsPath(raw).as_posix()
    return PurePosixPath(raw).as_posix()


def _stable_findings(findings: tuple[Finding, ...]) -> list[Finding]:
    unique: dict[tuple[object, ...], Finding] = {}
    for finding in findings:
        location = finding.location
        key = (
            finding.rule_id,
            finding.severity.value,
            str(location.path) if location else "",
            location.line if location else None,
            location.column if location else None,
            finding.message,
            finding.page,
        )
        unique.setdefault(key, finding)
    return sorted(
        unique.values(),
        key=lambda item: (
            _severity_order(item.severity),
            item.rule_id,
            str(item.location.path) if item.location else "",
            item.message,
        ),
    )


def _severity_to_sarif(severity: Severity) -> str:
    return {
        Severity.ERROR: "error",
        Severity.WARNING: "warning",
        Severity.INFO: "note",
    }[severity]


def _severity_order(severity: Severity) -> int:
    return {
        Severity.ERROR: 0,
        Severity.WARNING: 1,
        Severity.INFO: 2,
    }[severity]
