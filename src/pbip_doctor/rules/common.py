"""Shared helpers for concrete rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pbip_doctor.models import Finding, Location, RuleMetadata, RuleStatus, Severity
from pbip_doctor.rules.base import RuleContext


def make_finding(
    metadata: RuleMetadata,
    message: str,
    context: RuleContext,
    path: Path | None = None,
    severity: Severity | None = None,
    page: str | None = None,
    details: dict[str, Any] | None = None,
) -> Finding:
    """Create a finding using rule metadata defaults."""

    location = Location(_relative(path, context.project_root)) if path is not None else None
    return Finding(
        rule_id=metadata.rule_id,
        severity=severity or metadata.default_severity,
        message=message,
        location=location,
        suggestion=metadata.suggestion,
        page=page,
        experimental=metadata.status is RuleStatus.EXPERIMENTAL,
        details=details or {},
    )


def _relative(path: Path, root: Path) -> Path:
    if not path.is_absolute():
        return path
    try:
        return path.relative_to(root)
    except ValueError:
        return path
