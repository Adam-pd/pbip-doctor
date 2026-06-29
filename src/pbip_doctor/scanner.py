"""Top-level project scanner."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from pbip_doctor.discovery import (
    DEFAULT_EXCLUDE_PATTERNS,
    ProjectDiscovery,
    collect_files,
    discover_project,
    discover_project_roots,
)
from pbip_doctor.inventory import build_inventory
from pbip_doctor.json_tools import parse_json_files, walk_json
from pbip_doctor.models import Finding, ProjectInventory, ScanResult, Severity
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
    discovery = discover_project(path)
    if not discovery.is_project:
        nested_projects = discover_project_roots(
            path,
            exclude=rule_config.exclude,
            follow_symlinks=rule_config.follow_symlinks,
        )
        if nested_projects:
            return _merge_results(
                discovery.target_path,
                discovery.project_root,
                tuple(
                    _scan_discovery(nested_project, registry, rule_config)
                    for nested_project in nested_projects
                ),
            )
    return _scan_discovery(discovery, registry, rule_config)


def _scan_discovery(
    discovery: ProjectDiscovery,
    registry: RuleRegistry | None,
    rule_config: RuleExecutionConfig,
) -> ScanResult:
    severity_overrides = rule_config.severity_overrides or {}
    rule_options = rule_config.rule_options or {}
    files = collect_files(
        discovery.project_root,
        exclude=rule_config.exclude,
        follow_symlinks=rule_config.follow_symlinks,
    )
    json_files, json_errors = parse_json_files(files)
    limitations = _detect_limitations(discovery.project_root, json_files)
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
        limitations=(*context.limitations, *limitations),
        json_errors=json_errors,
        references=references,
        pages=pages,
        visuals=visuals,
        bookmarks=bookmarks,
        navigation_targets=navigation_targets,
        tmdl_objects=tmdl_objects,
    )


def _merge_results(
    target_path: Path,
    project_root: Path,
    results: tuple[ScanResult, ...],
) -> ScanResult:
    return ScanResult(
        target_path=target_path,
        project_root=project_root,
        is_project=True,
        inventory=_merge_inventory(tuple(result.inventory for result in results)),
        findings=tuple(finding for result in results for finding in result.findings),
        limitations=tuple(limitation for result in results for limitation in result.limitations),
        json_errors={
            path: message for result in results for path, message in result.json_errors.items()
        },
        references={
            path: references for result in results for path, references in result.references.items()
        },
        pages=tuple(page for result in results for page in result.pages),
        visuals=tuple(visual for result in results for visual in result.visuals),
        bookmarks=tuple(bookmark for result in results for bookmark in result.bookmarks),
        navigation_targets=tuple(
            target for result in results for target in result.navigation_targets
        ),
        tmdl_objects=tuple(item for result in results for item in result.tmdl_objects),
    )


def _merge_inventory(inventories: tuple[ProjectInventory, ...]) -> ProjectInventory:
    data_source_types: dict[str, int] = {}
    for inventory in inventories:
        for source_type, count in inventory.data_source_types.items():
            data_source_types[source_type] = data_source_types.get(source_type, 0) + count
    return ProjectInventory(
        page_count=sum(inventory.page_count for inventory in inventories),
        visual_count=sum(inventory.visual_count for inventory in inventories),
        bookmark_count=sum(inventory.bookmark_count for inventory in inventories),
        semantic_model_table_count=sum(
            inventory.semantic_model_table_count for inventory in inventories
        ),
        measure_count=sum(inventory.measure_count for inventory in inventories),
        data_source_types=dict(sorted(data_source_types.items())),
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


def _detect_limitations(project_root: Path, json_files: dict[Path, object]) -> tuple[str, ...]:
    limitations: list[str] = []
    for path, data in sorted(json_files.items(), key=lambda item: str(item[0])):
        if path.name != "definition.pbir" or not isinstance(data, dict):
            continue
        version = data.get("version")
        if not isinstance(version, str):
            continue
        if _major_version(version) < 4 and (path.parent / "definition").is_dir():
            try:
                display_path = path.relative_to(project_root)
            except ValueError:
                display_path = path
            limitations.append(
                f"{display_path.as_posix()} declares definition.pbir version {version}. "
                "PBIP Doctor v0.2 only performs PBIR definition/ checks when version 4.0 "
                "or higher is declared; PBIR-Legacy report.json is not deeply parsed."
            )
    return tuple(limitations)


def _major_version(version: str) -> int:
    try:
        return int(version.split(".", maxsplit=1)[0])
    except ValueError:
        return 0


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
