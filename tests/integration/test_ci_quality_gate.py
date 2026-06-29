from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

import pytest
from typer.testing import CliRunner

from pbip_doctor.cli import app

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
runner = CliRunner()


def copy_example(tmp_path: Path, name: str, target_name: str | None = None) -> Path:
    target = tmp_path / (target_name or name)
    shutil.copytree(EXAMPLES / name, target)
    return target


def load_json(stdout: str) -> dict[str, object]:
    return json.loads(stdout)


def test_quality_gate_exit_codes_for_healthy_warning_and_error_projects() -> None:
    healthy = EXAMPLES / "healthy-project"
    warning = EXAMPLES / "overlapping-visuals"
    error = EXAMPLES / "missing-reference"

    assert runner.invoke(app, ["scan", str(healthy)]).exit_code == 0
    assert runner.invoke(app, ["scan", str(warning), "--fail-on", "error"]).exit_code == 0
    assert runner.invoke(app, ["scan", str(warning), "--fail-on", "warning"]).exit_code == 1
    assert runner.invoke(app, ["scan", str(error), "--fail-on", "error"]).exit_code == 2
    assert runner.invoke(app, ["scan", str(error), "--fail-on", "none"]).exit_code == 0


def test_scan_without_config_keeps_default_behavior() -> None:
    result = runner.invoke(app, ["scan", str(EXAMPLES / "healthy-project"), "--format", "json"])

    payload = load_json(result.stdout)
    assert result.exit_code == 0
    assert payload["summary"] == {"errors": 0, "infos": 0, "warnings": 0}


def test_custom_config_path_and_rule_override(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "overlapping-visuals")
    config = tmp_path / "pbip-doctor.yml"
    config.write_text(
        "\n".join(
            [
                "version: 1",
                "scan:",
                "  paths:",
                "    - overlapping-visuals",
                "rules:",
                "  PBIR003:",
                "    enabled: false",
                "ci:",
                "  fail_on: warning",
                "",
            ]
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["scan", "--config", str(config), "--format", "json"])

    assert project.exists()
    assert result.exit_code == 0
    payload = load_json(result.stdout)
    assert payload["summary"]["warnings"] == 0


def test_sarif_output_file_and_stability(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "broken-navigation")
    first = tmp_path / "first.sarif"
    second = tmp_path / "second.sarif"

    first_result = runner.invoke(
        app,
        ["scan", str(project), "--format", "sarif", "--output", str(first)],
    )
    second_result = runner.invoke(
        app,
        ["scan", str(project), "--format", "sarif", "--output", str(second)],
    )

    assert first_result.exit_code == 0
    assert second_result.exit_code == 0
    assert first.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")
    payload = json.loads(first.read_text(encoding="utf-8"))
    assert payload["version"] == "2.1.0"
    assert payload["runs"][0]["results"]


def test_github_summary_and_annotations_are_emitted_in_actions(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "broken-navigation", "项目 with spaces")
    summary_path = tmp_path / "summary.md"

    result = runner.invoke(
        app,
        ["scan", str(project), "--format", "markdown"],
        env={"GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": str(summary_path)},
    )

    assert result.exit_code == 0
    assert "::warning " in result.stdout
    summary = summary_path.read_text(encoding="utf-8")
    assert "# PBIP Doctor Report" in summary
    assert "PBIR005" in summary


def test_github_annotations_can_be_disabled_by_config(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "broken-navigation")
    config = tmp_path / "pbip-doctor.yml"
    config.write_text("ci:\n  annotations: false\n", encoding="utf-8")

    result = runner.invoke(
        app,
        ["scan", str(project), "--config", str(config)],
        env={"GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")},
    )

    assert result.exit_code == 0
    assert "::warning " not in result.stdout


def test_parent_directory_scans_multiple_projects(tmp_path: Path) -> None:
    parent = tmp_path / "workspace"
    parent.mkdir()
    copy_example(parent, "healthy-project", "Healthy")
    copy_example(parent, "broken-navigation", "Broken")

    result = runner.invoke(app, ["scan", str(parent), "--format", "json"])

    payload = load_json(result.stdout)
    assert result.exit_code == 0
    assert payload["is_project"] is True
    assert payload["inventory"]["page_count"] == 2
    assert payload["summary"]["warnings"] >= 1
    assert all(finding["rule_id"] != "PBIP001" for finding in payload["findings"])


def test_scan_path_with_chinese_folder_name(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "healthy-project", "中文 项目")

    result = runner.invoke(app, ["scan", str(project), "--format", "json"])

    payload = load_json(result.stdout)
    assert result.exit_code == 0
    assert "中文 项目" in payload["project_root"]


def test_nonexistent_scan_path_reports_project_error(tmp_path: Path) -> None:
    result = runner.invoke(app, ["scan", str(tmp_path / "missing"), "--format", "json"])

    payload = load_json(result.stdout)
    assert result.exit_code == 2
    assert payload["summary"]["errors"] == 1
    assert payload["findings"][0]["rule_id"] == "PBIP001"


def test_damaged_json_is_reported_as_error(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "invalid-json")

    result = runner.invoke(app, ["scan", str(project), "--format", "json"])

    payload = load_json(result.stdout)
    assert result.exit_code == 2
    assert any(finding["rule_id"] == "PBIP003" for finding in payload["findings"])


def test_broken_config_returns_tool_failure(tmp_path: Path) -> None:
    config = tmp_path / "pbip-doctor.yml"
    config.write_text("version: [", encoding="utf-8")

    result = runner.invoke(
        app,
        ["scan", str(EXAMPLES / "healthy-project"), "--config", str(config)],
    )

    assert result.exit_code == 3
    assert "Configuration error" in result.stderr


def test_pbir_version_limitation_is_reported(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "healthy-project")
    definition = project / "Contoso.Report" / "definition.pbir"
    payload = json.loads(definition.read_text(encoding="utf-8"))
    payload["version"] = "1.0"
    definition.write_text(json.dumps(payload), encoding="utf-8")

    result = runner.invoke(app, ["scan", str(project), "--format", "json"])

    report = load_json(result.stdout)
    assert result.exit_code == 0
    assert report["limitations"]
    assert "PBIR-Legacy" in report["limitations"][0]


def test_windows_style_exclude_pattern_from_config(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "healthy-project")
    skipped = project / "skip" / "bad.json"
    skipped.parent.mkdir()
    skipped.write_text("{ invalid", encoding="utf-8")
    config = tmp_path / "pbip-doctor.yml"
    config.write_text(
        f"scan:\n  exclude:\n    - \"{skipped.parent.name}\\\\**\"\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        ["scan", str(project), "--config", str(config), "--format", "json"],
    )

    report = load_json(result.stdout)
    assert result.exit_code == 0
    assert report["json_errors"] == {}


@pytest.mark.skipif(os.name == "nt", reason="Windows ACL behavior is not stable in local tests")
def test_unreadable_file_does_not_crash_scan(tmp_path: Path) -> None:
    project = copy_example(tmp_path, "healthy-project")
    locked = project / "locked.json"
    locked.write_text("{}", encoding="utf-8")
    locked.chmod(0)
    try:
        result = runner.invoke(app, ["scan", str(project), "--format", "json"])
        assert result.exit_code == 0
    finally:
        locked.chmod(stat.S_IRUSR | stat.S_IWUSR)
