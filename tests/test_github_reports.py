from __future__ import annotations

from pathlib import Path

from pbip_doctor.models import Finding, Location, ProjectInventory, ScanResult, Severity
from pbip_doctor.reports.github import emit_annotations, render_job_summary


def test_annotations_escape_special_characters() -> None:
    finding = Finding(
        "PBIR005",
        Severity.ERROR,
        "bad % value\nnext",
        Location(Path("report,path/visual.json"), line=3),
        suggestion="fix it",
    )

    commands = emit_annotations((finding,))

    assert commands == [
        "::error file=report%2Cpath/visual.json,title=PBIR005,line=3::"
        "bad %25 value%0Anext Recommendation: fix it"
    ]


def test_job_summary_handles_success() -> None:
    result = ScanResult(
        target_path=Path("."),
        project_root=Path("."),
        is_project=True,
        inventory=ProjectInventory(),
        findings=(),
    )

    assert "No PBIP Doctor findings." in render_job_summary(result)


def test_job_summary_escapes_markdown_and_groups() -> None:
    result = ScanResult(
        target_path=Path("."),
        project_root=Path("."),
        is_project=True,
        inventory=ProjectInventory(),
        findings=(
            Finding(
                "PBIR005",
                Severity.WARNING,
                "Missing | target",
                Location(Path("页面/visual.json")),
                suggestion="Use <existing> page",
                page="中文页面",
            ),
        ),
    )

    summary = render_job_summary(result)

    assert "## Warnings" in summary
    assert "Missing \\| target" in summary
    assert "中文页面" in summary
    assert "&lt;existing&gt;" in summary
