"""Rule engine interfaces."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from pbip_doctor.models import (
    BookmarkInfo,
    Finding,
    NavigationInfo,
    PageInfo,
    ProjectInventory,
    RuleMetadata,
    TmdlObjectInfo,
    VisualInfo,
)


@dataclass(frozen=True, slots=True)
class RuleContext:
    """Read-only context passed to every rule."""

    target_path: Path
    project_root: Path
    is_project: bool
    files: tuple[Path, ...] = ()
    json_files: dict[Path, Any] = field(default_factory=dict)
    json_errors: dict[Path, str] = field(default_factory=dict)
    inventory: ProjectInventory = field(default_factory=ProjectInventory)
    references: dict[Path, tuple[Path, ...]] = field(default_factory=dict)
    limitations: tuple[str, ...] = ()
    rule_options: dict[str, dict[str, Any]] = field(default_factory=dict)
    pages: tuple[PageInfo, ...] = ()
    visuals: tuple[VisualInfo, ...] = ()
    bookmarks: tuple[BookmarkInfo, ...] = ()
    navigation_targets: tuple[NavigationInfo, ...] = ()
    tmdl_objects: tuple[TmdlObjectInfo, ...] = ()


class Rule(Protocol):
    """A stateless rule that inspects a read-only scan context."""

    metadata: RuleMetadata

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        """Return findings for the current context."""
