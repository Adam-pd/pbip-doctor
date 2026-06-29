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


def test_scan_warning_exit_code_can_be_relaxed() -> None:
    warning_path = EXAMPLES / "overlapping-visuals"

    strict_result = runner.invoke(app, ["scan", str(warning_path)])
    relaxed_result = runner.invoke(app, ["scan", str(warning_path), "--fail-on", "error"])

    assert strict_result.exit_code == 1
    assert relaxed_result.exit_code == 0


def test_scan_error_exit_code() -> None:
    result = runner.invoke(app, ["scan", str(EXAMPLES / "missing-reference")])

    assert result.exit_code == 2
