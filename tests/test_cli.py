from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from pbip_doctor.cli import app

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
runner = CliRunner()


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert "PBIP Doctor 0.1.0" in result.stdout


def test_scan_healthy_project_json() -> None:
    result = runner.invoke(app, ["scan", str(EXAMPLES / "healthy-project"), "--format", "json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["summary"] == {"errors": 0, "infos": 0, "warnings": 0}


def test_scan_sarif_output() -> None:
    result = runner.invoke(app, ["scan", str(EXAMPLES / "broken-navigation"), "--format", "sarif"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["version"] == "2.1.0"


def test_scan_warning_exit_code_can_be_relaxed() -> None:
    warning_path = EXAMPLES / "overlapping-visuals"

    strict_result = runner.invoke(app, ["scan", str(warning_path), "--fail-on", "warning"])
    relaxed_result = runner.invoke(app, ["scan", str(warning_path), "--fail-on", "error"])
    default_result = runner.invoke(app, ["scan", str(warning_path)])

    assert strict_result.exit_code == 1
    assert relaxed_result.exit_code == 0
    assert default_result.exit_code == 0


def test_scan_error_exit_code() -> None:
    result = runner.invoke(app, ["scan", str(EXAMPLES / "missing-reference")])

    assert result.exit_code == 2


def test_config_file_can_override_rule_severity(tmp_path: Path) -> None:
    config_path = tmp_path / "pbip-doctor.yml"
    config_path.write_text("rules:\n  PBIR003:\n    severity: error\n", encoding="utf-8")

    result = runner.invoke(
        app,
        ["scan", str(EXAMPLES / "overlapping-visuals"), "--config", str(config_path)],
    )

    assert result.exit_code == 2


def test_cli_fail_on_overrides_config(tmp_path: Path) -> None:
    config_path = tmp_path / "pbip-doctor.yml"
    config_path.write_text("ci:\n  fail_on: warning\n", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "scan",
            str(EXAMPLES / "overlapping-visuals"),
            "--config",
            str(config_path),
            "--fail-on",
            "error",
        ],
    )

    assert result.exit_code == 0


def test_config_validate_command(tmp_path: Path) -> None:
    config_path = tmp_path / "pbip-doctor.yml"
    config_path.write_text("version: 1\n", encoding="utf-8")

    result = runner.invoke(app, ["config", "validate", "--config", str(config_path)])

    assert result.exit_code == 0
    assert "Configuration is valid" in result.stdout
