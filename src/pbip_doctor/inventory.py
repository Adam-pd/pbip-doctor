"""Extract conservative inventory metadata from PBIP/PBIR/TMDL files."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from pbip_doctor.json_tools import as_object, walk_json
from pbip_doctor.models import (
    BookmarkInfo,
    NavigationInfo,
    PageInfo,
    ProjectInventory,
    TmdlObjectInfo,
    VisualInfo,
)

TMDL_OBJECT_RE = re.compile(r"^\s*(table|measure)\s+(.+?)\s*(?:=|$)", re.IGNORECASE)
DATA_SOURCE_PATTERNS = {
    "AnalysisServices": "AnalysisServices.Database",
    "CSV": "Csv.Document",
    "Excel": "Excel.Workbook",
    "OData": "OData.Feed",
    "Oracle": "Oracle.Database",
    "SharePoint": "SharePoint.Files",
    "Snowflake": "Snowflake.Databases",
    "SQL": "Sql.Database",
    "Web": "Web.Contents",
}


def build_inventory(
    root: Path,
    files: tuple[Path, ...],
    json_files: dict[Path, Any],
) -> tuple[
    ProjectInventory,
    tuple[PageInfo, ...],
    tuple[VisualInfo, ...],
    tuple[BookmarkInfo, ...],
    tuple[NavigationInfo, ...],
    tuple[TmdlObjectInfo, ...],
]:
    """Build the inventory returned in every report."""

    pages = _extract_pages(root, json_files)
    visuals = _extract_visuals(root, json_files)
    bookmarks = _extract_bookmarks(root, json_files)
    navigation_targets = _extract_navigation_targets(root, json_files, visuals)
    tmdl_objects = _extract_tmdl_objects(files)
    data_sources = _extract_data_sources(files, json_files)
    inventory = ProjectInventory(
        page_count=len(pages),
        visual_count=len(visuals),
        bookmark_count=len(bookmarks),
        semantic_model_table_count=sum(1 for item in tmdl_objects if item.kind == "table"),
        measure_count=sum(1 for item in tmdl_objects if item.kind == "measure"),
        data_source_types=dict(sorted(data_sources.items())),
    )
    return inventory, pages, visuals, bookmarks, navigation_targets, tmdl_objects


def _extract_pages(root: Path, json_files: dict[Path, Any]) -> tuple[PageInfo, ...]:
    pages: list[PageInfo] = []
    for path, data in json_files.items():
        if path.name != "page.json" and not _is_pages_manifest(path):
            continue
        obj = as_object(data)
        if obj is None:
            continue
        if _is_pages_manifest(path):
            pages.extend(_pages_from_manifest(path, obj))
            continue
        page_name = _string_value(obj, "name", "id") or path.parent.name
        display_name = _string_value(obj, "displayName", "display_name")
        width = _number_from_candidates(obj, ("width", "canvas.width", "pageSize.width"))
        height = _number_from_candidates(obj, ("height", "canvas.height", "pageSize.height"))
        pages.append(
            PageInfo(
                path=_relative(path, root),
                name=page_name,
                display_name=display_name,
                width=width,
                height=height,
            )
        )
    return tuple(sorted(pages, key=lambda page: str(page.path)))


def _is_pages_manifest(path: Path) -> bool:
    return path.name == "pages.json"


def _pages_from_manifest(path: Path, obj: dict[str, Any]) -> list[PageInfo]:
    candidates = obj.get("pages")
    if not isinstance(candidates, list):
        return []
    pages: list[PageInfo] = []
    for index, item in enumerate(candidates):
        if not isinstance(item, dict):
            continue
        name = _string_value(item, "name", "id") or f"page-{index + 1}"
        pages.append(
            PageInfo(
                path=path,
                name=name,
                display_name=_string_value(item, "displayName", "display_name"),
                width=_number_from_candidates(item, ("width", "canvas.width", "pageSize.width")),
                height=_number_from_candidates(
                    item,
                    ("height", "canvas.height", "pageSize.height"),
                ),
            )
        )
    return pages


def _extract_visuals(root: Path, json_files: dict[Path, Any]) -> tuple[VisualInfo, ...]:
    visuals: list[VisualInfo] = []
    for path, data in json_files.items():
        if path.name != "visual.json" and "visuals" not in {part.lower() for part in path.parts}:
            continue
        obj = as_object(data)
        if obj is None:
            continue
        position = _position(obj)
        page_name = _page_name_from_path(path)
        visuals.append(
            VisualInfo(
                path=_relative(path, root),
                page_name=page_name,
                name=_string_value(obj, "name", "id") or path.parent.name,
                x=position.get("x"),
                y=position.get("y"),
                width=position.get("width"),
                height=position.get("height"),
                visual_type=_string_value(obj, "visualType", "type"),
            )
        )
    return tuple(sorted(visuals, key=lambda visual: str(visual.path)))


def _extract_bookmarks(root: Path, json_files: dict[Path, Any]) -> tuple[BookmarkInfo, ...]:
    bookmarks: list[BookmarkInfo] = []
    for path, data in json_files.items():
        if "bookmarks" not in {part.lower() for part in path.parts}:
            continue
        obj = as_object(data)
        if obj is None:
            continue
        target_page = _string_value(obj, "targetPage", "targetPageName", "activePageName")
        exploration_state = obj.get("explorationState")
        if target_page is None and isinstance(exploration_state, dict):
            target_page = _string_value(exploration_state, "activeSection", "activePageName")
        bookmarks.append(
            BookmarkInfo(
                path=_relative(path, root),
                name=_string_value(obj, "name", "id") or path.stem,
                display_name=_string_value(obj, "displayName", "display_name"),
                target_page=target_page,
            )
        )
    return tuple(sorted(bookmarks, key=lambda bookmark: str(bookmark.path)))


def _extract_navigation_targets(
    root: Path,
    json_files: dict[Path, Any],
    visuals: tuple[VisualInfo, ...],
) -> tuple[NavigationInfo, ...]:
    visual_by_path = {visual.path.name: visual for visual in visuals}
    targets: list[NavigationInfo] = []
    navigation_keys = {"targetpage", "targetpagename", "navigationtarget", "activepagename"}
    for path, data in json_files.items():
        if path.name != "visual.json" and "visuals" not in {part.lower() for part in path.parts}:
            continue
        source_visual = visual_by_path.get(path.name)
        for key, value in walk_json(data):
            normalized = key.replace("_", "").replace("-", "").lower()
            if normalized in navigation_keys and isinstance(value, str) and value:
                targets.append(
                    NavigationInfo(
                        path=_relative(path, root),
                        target_page=value,
                        source_page=(
                            source_visual.page_name
                            if source_visual
                            else _page_name_from_path(path)
                        ),
                        source_visual=source_visual.name if source_visual else path.parent.name,
                    )
                )
    return tuple(targets)


def _extract_tmdl_objects(files: tuple[Path, ...]) -> tuple[TmdlObjectInfo, ...]:
    objects: list[TmdlObjectInfo] = []
    for path in files:
        if path.suffix.lower() != ".tmdl":
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue
        for line in text.splitlines():
            match = TMDL_OBJECT_RE.match(line)
            if match:
                kind, name = match.groups()
                objects.append(
                    TmdlObjectInfo(path=path, kind=kind.lower(), name=_clean_tmdl_name(name))
                )
    return tuple(objects)


def _extract_data_sources(files: tuple[Path, ...], json_files: dict[Path, Any]) -> Counter[str]:
    counter: Counter[str] = Counter()
    for path in files:
        if path.suffix.lower() != ".tmdl":
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue
        for label, pattern in DATA_SOURCE_PATTERNS.items():
            if pattern in text:
                counter[label] += text.count(pattern)
    for data in json_files.values():
        for key, value in walk_json(data):
            if key.lower() in {"type", "kind", "datasourcetype"} and isinstance(value, str):
                if value.strip():
                    counter[value.strip()] += 1
    return counter


def _position(obj: dict[str, Any]) -> dict[str, float | None]:
    containers: list[Any] = [obj, obj.get("position"), obj.get("layout")]
    layouts = obj.get("layouts")
    if isinstance(layouts, list):
        containers.extend(layouts)
    for container in containers:
        if not isinstance(container, dict):
            continue
        nested = container.get("position")
        if isinstance(nested, dict):
            container = nested
        result = {
            "x": _number_from_candidates(container, ("x",)),
            "y": _number_from_candidates(container, ("y",)),
            "width": _number_from_candidates(container, ("width",)),
            "height": _number_from_candidates(container, ("height",)),
        }
        if any(value is not None for value in result.values()):
            return result
    return {"x": None, "y": None, "width": None, "height": None}


def _number_from_candidates(obj: dict[str, Any], candidates: tuple[str, ...]) -> float | None:
    for candidate in candidates:
        value: Any = obj
        for segment in candidate.split("."):
            if not isinstance(value, dict) or segment not in value:
                value = None
                break
            value = value[segment]
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
    return None


def _string_value(obj: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = obj.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _page_name_from_path(path: Path) -> str | None:
    parts = list(path.parts)
    lowered = [part.lower() for part in parts]
    if "pages" not in lowered:
        return None
    index = lowered.index("pages")
    if index + 1 < len(parts):
        return parts[index + 1]
    return None


def _clean_tmdl_name(name: str) -> str:
    cleaned = name.strip().strip("'\"")
    if cleaned.startswith("[") and cleaned.endswith("]"):
        cleaned = cleaned[1:-1]
    return cleaned


def _relative(path: Path, root: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return path
