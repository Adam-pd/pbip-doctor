from __future__ import annotations

import json
from pathlib import Path, PureWindowsPath

from pbip_doctor.models import Finding, Location, Severity
from pbip_doctor.reports.sarif import path_to_artifact_uri, render_sarif
from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import scan_path


def test_sarif_has_required_shape_for_findings() -> None:
    result = scan_path(Path("examples/broken-navigation"), build_default_registry())
    payload = json.loads(render_sarif(result.project_root, result.findings))

    run = payload["runs"][0]
    assert payload["version"] == "2.1.0"
    assert run["tool"]["driver"]["name"] == "PBIP Doctor"
    assert run["tool"]["driver"]["rules"][0]["id"] == "PBIR005"
    assert run["results"][0]["ruleId"] == "PBIR005"
    assert run["results"][0]["level"] == "warning"


def test_sarif_handles_no_findings() -> None:
    result = scan_path(Path("examples/healthy-project"), build_default_registry())
    payload = json.loads(render_sarif(result.project_root, result.findings))

    assert payload["runs"][0]["results"] == []
    assert payload["runs"][0]["tool"]["driver"]["rules"] == []


def test_windows_path_conversion() -> None:
    uri = path_to_artifact_uri(PureWindowsPath("Report\\definition\\页面\\visual.json"))

    assert uri == "Report/definition/页面/visual.json"


def test_linux_path_conversion() -> None:
    assert (
        path_to_artifact_uri(Path("Report/definition/visual.json"))
        == "Report/definition/visual.json"
    )


def test_error_warning_and_info_levels_are_mapped(tmp_path: Path) -> None:
    findings = (
        Finding("PBIP001", Severity.ERROR, "error", Location(Path("a.json"))),
        Finding("PBIR003", Severity.WARNING, "warn", Location(Path("b.json"))),
        Finding("PBIP006", Severity.INFO, "info", Location(Path("c.json"))),
    )

    payload = json.loads(render_sarif(tmp_path, findings))
    levels = [result["level"] for result in payload["runs"][0]["results"]]

    assert levels == ["error", "warning", "note"]


def test_missing_line_is_not_faked(tmp_path: Path) -> None:
    finding = Finding("PBIP001", Severity.ERROR, "error", Location(Path("a.json")))
    payload = json.loads(render_sarif(tmp_path, (finding,)))

    physical = payload["runs"][0]["results"][0]["locations"][0]["physicalLocation"]
    assert "region" not in physical


def test_line_and_column_are_included_when_known(tmp_path: Path) -> None:
    finding = Finding(
        "PBIP003",
        Severity.ERROR,
        "bad json",
        Location(Path("report.json"), line=7, column=12),
    )

    payload = json.loads(render_sarif(tmp_path, (finding,)))
    region = payload["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["region"]

    assert region == {"startColumn": 12, "startLine": 7}


def test_project_external_absolute_path_is_preserved(tmp_path: Path) -> None:
    external = tmp_path.parent / "outside.json"

    uri = path_to_artifact_uri(external, tmp_path)

    assert uri.endswith("outside.json")


def test_finding_without_location_has_no_locations_array(tmp_path: Path) -> None:
    finding = Finding("PBIP001", Severity.ERROR, "missing")

    payload = json.loads(render_sarif(tmp_path, (finding,)))

    assert "locations" not in payload["runs"][0]["results"][0]


def test_sarif_output_is_stable(tmp_path: Path) -> None:
    findings = (
        Finding("PBIR003", Severity.WARNING, "warn", Location(Path("b.json"))),
        Finding("PBIP001", Severity.ERROR, "error", Location(Path("a.json"))),
    )

    assert render_sarif(tmp_path, findings) == render_sarif(tmp_path, findings)
