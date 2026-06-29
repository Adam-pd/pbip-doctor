"""Top-level project scanner."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from pbip_doctor.discovery import DEFAULT_EXCLUDE_PATTERNS, collect_files, discover_project
from pbip_doctor.inventory import build_inventory
from pbip_doctor.json_tools import parse_json_files, walk_json
from pbip_doctor.models import Finding, ScanResult, Severity
from pbip_doctor.rules import RuleContext, RuleRegistry


@dataclass(frozen=True, slots=True)
class RuleExecutionConfig:
    """Rule execution overrides from configuration or CLI."""

    disabled_rules: frozenset[str] = frozenset()
    severity_overrides: dict[str, Severity] | None = None
    rule_options: dict[str, dict[str, object]] | None = None
    exclude: tuple[str, ...] = DEFAULT_EXCLUDE_PATTERNS
    follow_symlinks: bool = False


def scan_path(
    path: Path,
    registry: RuleRegistry | None = None,
    rule_config: RuleExecutionConfig | None = None,
) -> ScanResult:
    """Scan a target path and return a complete result."""

    rule_config = rule_config or RuleExecutionConfig()
    severity_overrides = rule_config.severity_overrides or {}
    rule_options = rule_config.rule_options or {}
    discovery = discover_project(path)
    files = collect_files(
        discovery.project_root,
        exclude=rule_config.exclude,
        follow_symlinks=rule_config.follow_symlinks,
    )
    json_files, json_errors = parse_json_files(files)
    inventory, pages, visuals, bookmarks, navigation_targets, tmdl_objects = build_inventory(
        discovery.project_root,
        files,
        json_files,
    )
    references = _extract_references(json_files)
    context = RuleContext(
        target_path=discovery.target_path,
        project_root=discovery.project_root,
        is_project=discovery.is_project,
        files=files,
        json_files=json_files,
        json_errors=json_errors,
        inventory=inventory,
        references=references,
        rule_options=rule_options,
        pages=pages,
        visuals=visuals,
        bookmarks=bookmarks,
        navigation_targets=navigation_targets,
        tmdl_objects=tmdl_objects,
    )
    findings: list[Finding] = []
    if registry is not None:
        for rule in registry.all():
            if rule.metadata.rule_id in rule_config.disabled_rules:
                continue
            findings.extend(rule.check(context))
    findings = [
        replace(finding, severity=severity_overrides[finding.rule_id])
        if finding.rule_id in severity_overrides
        else finding
        for finding in findings
    ]
    return ScanResult(
        target_path=discovery.target_path,
        project_root=discovery.project_root,
        is_project=discovery.is_project,
        inventory=inventory,
        findings=tuple(findings),
        limitations=context.limitations,
        json_errors=json_errors,
        references=references,
        pages=pages,
        visuals=visuals,
        bookmarks=bookmarks,
        navigation_targets=navigation_targets,
        tmdl_objects=tmdl_objects,
    )


def _extract_references(json_files: dict[Path, object]) -> dict[Path, tuple[Path, ...]]:
    references: dict[Path, tuple[Path, ...]] = {}
    for path, data in json_files.items():
        found: list[Path] = []
        for key, value in walk_json(data):
            if not isinstance(value, str) or not value:
                continue
            if _looks_like_reference_key(key) and _looks_like_local_reference(value):
                found.append((path.parent / value).resolve())
        if found:
            references[path] = tuple(dict.fromkeys(found))
    return references


def _looks_like_reference_key(key: str) -> bool:
    normalized = key.replace("_", "").replace("-", "").lower()
    return normalized.endswith("path") or normalized in {
        "file",
        "folder",
        "report",
        "semanticmodel",
        "semanticmodelpath",
    }


def _looks_like_local_reference(value: str) -> bool:
    lowered = value.lower()
    if lowered.startswith(("http://", "https://", "powerbi://")):
        return False
    return any(marker in lowered for marker in (".report", ".semanticmodel", "definition", ".pbir"))
