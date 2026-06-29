"""Core data models for scan results and rule findings."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


class Severity(StrEnum):
    """Finding severity used for reporting and exit codes."""

    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class FailOn(StrEnum):
    """Failure threshold used by CLI, configuration, and GitHub Actions."""

    NONE = "none"
    WARNING = "warning"
    ERROR = "error"


class RuleStatus(StrEnum):
    """Lifecycle state for rules exposed by the CLI."""

    STABLE = "stable"
    EXPERIMENTAL = "experimental"


@dataclass(frozen=True, slots=True)
class RuleMetadata:
    """Public metadata for a rule."""

    rule_id: str
    title: str
    default_severity: Severity
    description: str
    suggestion: str
    status: RuleStatus = RuleStatus.STABLE


@dataclass(frozen=True, slots=True)
class Location:
    """A finding location inside a file when known."""

    path: Path
    line: int | None = None
    column: int | None = None


@dataclass(frozen=True, slots=True)
class Finding:
    """A rule finding emitted during a scan."""

    rule_id: str
    severity: Severity
    message: str
    location: Location | None = None
    suggestion: str | None = None
    page: str | None = None
    experimental: bool = False
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ProjectInventory:
    """Summary counts extracted from a Power BI project."""

    page_count: int = 0
    visual_count: int = 0
    bookmark_count: int = 0
    semantic_model_table_count: int = 0
    measure_count: int = 0
    data_source_types: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PageInfo:
    """Extracted report page metadata."""

    path: Path
    name: str
    display_name: str | None = None
    width: float | None = None
    height: float | None = None


@dataclass(frozen=True, slots=True)
class VisualInfo:
    """Extracted report visual layout metadata."""

    path: Path
    page_name: str | None
    name: str
    x: float | None = None
    y: float | None = None
    width: float | None = None
    height: float | None = None
    visual_type: str | None = None


@dataclass(frozen=True, slots=True)
class BookmarkInfo:
    """Extracted report bookmark metadata."""

    path: Path
    name: str
    display_name: str | None = None
    target_page: str | None = None


@dataclass(frozen=True, slots=True)
class NavigationInfo:
    """Extracted page navigation target metadata."""

    path: Path
    target_page: str
    source_page: str | None = None
    source_visual: str | None = None


@dataclass(frozen=True, slots=True)
class TmdlObjectInfo:
    """Extracted TMDL object metadata."""

    path: Path
    kind: str
    name: str


@dataclass(frozen=True, slots=True)
class ScanSummary:
    """Aggregate finding counts."""

    errors: int = 0
    warnings: int = 0
    infos: int = 0


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Complete result returned by the scanner and consumed by reporters."""

    target_path: Path
    project_root: Path
    is_project: bool
    inventory: ProjectInventory
    findings: tuple[Finding, ...]
    limitations: tuple[str, ...] = ()
    json_errors: dict[Path, str] = field(default_factory=dict)
    references: dict[Path, tuple[Path, ...]] = field(default_factory=dict)
    pages: tuple[PageInfo, ...] = ()
    visuals: tuple[VisualInfo, ...] = ()
    bookmarks: tuple[BookmarkInfo, ...] = ()
    navigation_targets: tuple[NavigationInfo, ...] = ()
    tmdl_objects: tuple[TmdlObjectInfo, ...] = ()

    @property
    def summary(self) -> ScanSummary:
        """Return counts by severity."""

        return ScanSummary(
            errors=sum(1 for finding in self.findings if finding.severity is Severity.ERROR),
            warnings=sum(1 for finding in self.findings if finding.severity is Severity.WARNING),
            infos=sum(1 for finding in self.findings if finding.severity is Severity.INFO),
        )
