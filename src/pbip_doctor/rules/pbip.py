"""PBIP and cross-project rules."""

from __future__ import annotations

import re
from pathlib import Path

from pbip_doctor.json_tools import walk_json
from pbip_doctor.models import Finding, RuleMetadata, Severity
from pbip_doctor.rules.base import RuleContext
from pbip_doctor.rules.common import make_finding

WINDOWS_ABSOLUTE_PATH_RE = re.compile(r"(?i)\b[A-Z]:[\\/][^\s\"']+")
UNC_PATH_RE = re.compile(r"\\\\[^\\/\s\"']+[\\/][^\\/\s\"']+")
POSIX_LOCAL_PATH_RE = re.compile(r"(?<![\w.])/(?:Users|home|var/folders)/[^\s\"']+")
RISKY_FILE_NAMES = {
    ".ds_store",
    "desktop.ini",
    "localsettings.json",
    "thumbs.db",
}
RISKY_SUFFIXES = {".log", ".pbix", ".pbit", ".tmp"}
RISKY_PARTS = {".pbi", ".cache", "cache"}


class MissingProjectRule:
    metadata = RuleMetadata(
        rule_id="PBIP001",
        title="No valid PBIP or PBIR project found",
        default_severity=Severity.ERROR,
        description="The target path does not look like a PBIP, PBIR, or TMDL project root.",
        suggestion="Run the tool from a directory containing a .pbip file, definition.pbir, "
        "or .Report/.SemanticModel folders.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        if context.is_project:
            return ()
        return (
            make_finding(
                self.metadata,
                "Could not find a valid PBIP or PBIR project.",
                context,
                context.target_path,
            ),
        )


class MissingReferenceRule:
    metadata = RuleMetadata(
        rule_id="PBIP002",
        title="Project reference does not exist",
        default_severity=Severity.ERROR,
        description="A visible project reference points to a file or directory that is missing.",
        suggestion="Fix the relative path or restore the referenced report, semantic model, "
        "or definition folder.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for source, references in context.references.items():
            for reference in references:
                if reference.exists():
                    continue
                findings.append(
                    make_finding(
                        self.metadata,
                        f"Referenced path does not exist: {reference}",
                        context,
                        source,
                        details={"reference_path": str(reference)},
                    )
                )
        return tuple(findings)


class JsonSyntaxRule:
    metadata = RuleMetadata(
        rule_id="PBIP003",
        title="JSON syntax error",
        default_severity=Severity.ERROR,
        description="A JSON, PBIP, PBIR, or PBISM file could not be parsed.",
        suggestion="Open the file in an editor and fix the reported JSON syntax error.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        return tuple(
            make_finding(
                self.metadata,
                f"JSON syntax error: {message}",
                context,
                path,
            )
            for path, message in sorted(context.json_errors.items(), key=lambda item: str(item[0]))
        )


class LocalCacheFileRule:
    metadata = RuleMetadata(
        rule_id="PBIP004",
        title="Cache or local settings file detected",
        default_severity=Severity.WARNING,
        description=(
            "Files that are usually local, generated, or binary Power BI artifacts were found."
        ),
        suggestion=(
            "Keep generated cache, local settings, and PBIX/PBIT files out of source control."
        ),
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for path in context.files:
            if _is_risky_local_file(path):
                findings.append(
                    make_finding(
                        self.metadata,
                        "Detected a cache, local settings, temporary, or binary Power BI file.",
                        context,
                        path,
                    )
                )
        return tuple(findings)


class AbsolutePathRule:
    metadata = RuleMetadata(
        rule_id="PBIP005",
        title="Local absolute path detected",
        default_severity=Severity.WARNING,
        description="Local absolute paths reduce portability across machines and CI runners.",
        suggestion="Use project-relative paths or documented deployment configuration instead.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for path, data in context.json_files.items():
            for _key, value in walk_json(data):
                if isinstance(value, str) and _contains_absolute_path(value):
                    findings.append(
                        make_finding(
                            self.metadata,
                            "Detected a local absolute path in a JSON value.",
                            context,
                            path,
                            details={"value": value},
                        )
                    )
                    break
        for path in context.files:
            if path.suffix.lower() != ".tmdl":
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                continue
            match = _find_absolute_path(text)
            if match is not None:
                findings.append(
                    make_finding(
                        self.metadata,
                        "Detected a local absolute path in a TMDL file.",
                        context,
                        path,
                        details={"value": match},
                    )
                )
        return tuple(findings)


class PathLengthRule:
    metadata = RuleMetadata(
        rule_id="PBIP006",
        title="Project path is close to Windows path length limits",
        default_severity=Severity.WARNING,
        description=(
            "Very long paths can fail in Windows tooling and older automation environments."
        ),
        suggestion="Shorten deeply nested report, page, visual, or semantic model paths.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for path in context.files:
            length = len(str(path))
            if length >= 260:
                severity = Severity.ERROR
                message = f"Path length is {length}, which exceeds the common Windows limit of 260."
            elif length >= 240:
                severity = Severity.WARNING
                message = (
                    f"Path length is {length}, which is close to the common Windows limit of 260."
                )
            else:
                continue
            findings.append(
                make_finding(
                    self.metadata,
                    message,
                    context,
                    path,
                    severity=severity,
                    details={"path_length": length},
                )
            )
        return tuple(findings)


def _is_risky_local_file(path: Path) -> bool:
    lowered_name = path.name.lower()
    lowered_parts = {part.lower() for part in path.parts}
    return (
        lowered_name in RISKY_FILE_NAMES
        or path.suffix.lower() in RISKY_SUFFIXES
        or bool(lowered_parts & RISKY_PARTS)
        or lowered_name.startswith("~$")
    )


def _contains_absolute_path(value: str) -> bool:
    return _find_absolute_path(value) is not None


def _find_absolute_path(value: str) -> str | None:
    for regex in (WINDOWS_ABSOLUTE_PATH_RE, UNC_PATH_RE, POSIX_LOCAL_PATH_RE):
        match = regex.search(value)
        if match:
            return match.group(0)
    return None
