"""GitHub Actions annotations and job summary support."""

from __future__ import annotations

import os
from collections import defaultdict
from pathlib import Path

from pbip_doctor.models import Finding, ScanResult, Severity

SUMMARY_LIMIT = 60


def is_github_actions() -> bool:
    """Return True when running inside GitHub Actions."""

    return os.environ.get("GITHUB_ACTIONS", "").lower() == "true"


def emit_annotations(findings: tuple[Finding, ...]) -> list[str]:
    """Return GitHub Workflow Command annotations for findings."""

    commands: list[str] = []
    seen: set[tuple[object, ...]] = set()
    for finding in findings:
        key = (
            finding.rule_id,
            finding.severity,
            str(finding.location.path) if finding.location else "",
            finding.location.line if finding.location else None,
            finding.message,
        )
        if key in seen:
            continue
        seen.add(key)
        command = _annotation_command(finding)
        if command is not None:
            commands.append(command)
    return commands


def render_job_summary(result: ScanResult) -> str:
    """Render a concise GitHub Job Summary."""

    summary = result.summary
    lines = [
        "# PBIP Doctor Report",
        "",
        f"Scanned project: `{_md(str(result.project_root))}`",
        "",
        "| Severity | Count |",
        "| -------- | ----: |",
        f"| Error | {summary.errors} |",
        f"| Warning | {summary.warnings} |",
        f"| Info | {summary.infos} |",
        "",
    ]
    if not result.findings:
        lines.extend(["No PBIP Doctor findings."])
        return "\n".join(lines)

    grouped: dict[Severity, list[Finding]] = defaultdict(list)
    for finding in result.findings:
        grouped[finding.severity].append(finding)

    emitted = 0
    for severity, heading in (
        (Severity.ERROR, "Errors"),
        (Severity.WARNING, "Warnings"),
        (Severity.INFO, "Info"),
    ):
        findings = grouped.get(severity, [])
        if not findings:
            continue
        lines.extend([f"## {heading}", ""])
        for finding in findings:
            if emitted >= SUMMARY_LIMIT:
                remaining = len(result.findings) - emitted
                lines.extend(
                    [
                        f"Report truncated after {SUMMARY_LIMIT} findings.",
                        f"{remaining} additional finding(s) are not shown.",
                        "Download the full report artifact or run PBIP Doctor locally.",
                    ]
                )
                return "\n".join(lines)
            lines.extend(_finding_summary_lines(finding))
            emitted += 1
    return "\n".join(lines)


def write_step_summary(markdown: str) -> bool:
    """Write a GitHub Step Summary if configured."""

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return False
    try:
        Path(summary_path).write_text(markdown, encoding="utf-8")
    except OSError:
        return False
    return True


def _annotation_command(finding: Finding) -> str | None:
    location = finding.location
    annotation = {
        Severity.ERROR: "error",
        Severity.WARNING: "warning",
        Severity.INFO: "notice",
    }[finding.severity]
    fields = [f"title={_escape_property(finding.rule_id)}"]
    if location is not None:
        fields.insert(0, f"file={_escape_property(location.path.as_posix())}")
        if location.line is not None:
            fields.append(f"line={location.line}")
        if location.column is not None:
            fields.append(f"col={location.column}")
    message = finding.message
    if finding.suggestion:
        message = f"{message} Recommendation: {finding.suggestion}"
    return f"::{annotation} {','.join(fields)}::{_escape_data(message)}"


def _finding_summary_lines(finding: Finding) -> list[str]:
    title = f"### {_md(finding.rule_id)} — {_md(finding.message)}"
    lines = [title, ""]
    if finding.location is not None:
        lines.append(f"* File: `{_md(finding.location.path.as_posix())}`")
    if finding.page:
        lines.append(f"* Page: {_md(finding.page)}")
    if finding.suggestion:
        lines.append(f"* Recommendation: {_md(finding.suggestion)}")
    lines.append("")
    return lines


def _escape_property(value: str) -> str:
    return (
        value.replace("%", "%25")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
        .replace(":", "%3A")
        .replace(",", "%2C")
    )


def _escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _md(value: str) -> str:
    return value.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
