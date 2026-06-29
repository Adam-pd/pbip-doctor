"""Top-level project scanner."""

from __future__ import annotations

from pathlib import Path

from pbip_doctor.discovery import collect_files, discover_project
from pbip_doctor.inventory import build_inventory
from pbip_doctor.json_tools import parse_json_files, walk_json
from pbip_doctor.models import Finding, ScanResult
from pbip_doctor.rules import RuleContext, RuleRegistry


def scan_path(path: Path, registry: RuleRegistry | None = None) -> ScanResult:
    """Scan a target path and return a complete result."""

    discovery = discover_project(path)
    files = collect_files(discovery.project_root)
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
        pages=pages,
        visuals=visuals,
        bookmarks=bookmarks,
        navigation_targets=navigation_targets,
        tmdl_objects=tmdl_objects,
    )
    findings: list[Finding] = []
    if registry is not None:
        for rule in registry.all():
            findings.extend(rule.check(context))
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
