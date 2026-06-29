"""Git hygiene rules."""

from __future__ import annotations

from pathlib import Path

from pbip_doctor.models import Finding, RuleMetadata, RuleStatus, Severity
from pbip_doctor.rules.base import RuleContext
from pbip_doctor.rules.common import make_finding
from pbip_doctor.rules.pbip import _is_risky_local_file


class MissingGitignoreRule:
    metadata = RuleMetadata(
        rule_id="GIT001",
        title="Missing .gitignore",
        default_severity=Severity.WARNING,
        description="A repository without .gitignore is likely to commit generated or local files.",
        suggestion="Add a .gitignore that excludes Power BI cache, PBIX/PBIT files, Python caches, "
        "and editor files.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        if (context.project_root / ".gitignore").exists():
            return ()
        return (
            make_finding(
                self.metadata,
                "No .gitignore file was found at the project root.",
                context,
                context.project_root,
            ),
        )


class LocalCacheTrackedRiskRule:
    metadata = RuleMetadata(
        rule_id="GIT002",
        title="Local cache file may be tracked",
        default_severity=Severity.WARNING,
        description=(
            "A generated or local file exists and may be tracked if ignore rules are incomplete."
        ),
        suggestion=(
            "Ensure .gitignore excludes this path and remove it from Git if already tracked."
        ),
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        gitignore_patterns = _read_gitignore_patterns(context.project_root)
        findings: list[Finding] = []
        for path in context.files:
            if not _is_risky_local_file(path):
                continue
            if _simple_gitignore_match(path, context.project_root, gitignore_patterns):
                continue
            findings.append(
                make_finding(
                    self.metadata,
                    "This generated or local file is not covered by the simple .gitignore check.",
                    context,
                    path,
                )
            )
        return tuple(findings)


def _read_gitignore_patterns(root: Path) -> tuple[str, ...]:
    path = root / ".gitignore"
    if not path.exists():
        return ()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return ()
    return tuple(
        line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")
    )


def _simple_gitignore_match(path: Path, root: Path, patterns: tuple[str, ...]) -> bool:
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = path.as_posix()
    parts = relative.split("/")
    name = path.name
    for pattern in patterns:
        normalized = pattern.strip("/").replace("\\", "/")
        if not normalized:
            continue
        if pattern.endswith("/") and normalized in parts:
            return True
        if normalized == name or normalized == relative:
            return True
        if normalized.startswith("*.") and name.endswith(normalized[1:]):
            return True
        if normalized in parts:
            return True
    return False
