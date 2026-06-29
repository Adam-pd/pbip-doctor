from __future__ import annotations

from pathlib import Path

import pytest

from pbip_doctor.config import ConfigError, load_config, parse_config, write_default_config
from pbip_doctor.models import FailOn, Severity


def test_parse_valid_config(tmp_path: Path) -> None:
    config = parse_config(
        {
            "version": 1,
            "scan": {
                "paths": ["reports", "C:/Projects/Demo"],
                "exclude": ["**/.venv/**"],
                "follow_symlinks": False,
            },
            "rules": {
                "PBIR003": {
                    "enabled": True,
                    "severity": "warning",
                    "options": {"overlap_threshold": 0.6},
                },
                "PBIP005": {"severity": "error"},
                "PBIR007": {"enabled": False},
            },
            "output": {"format": "json", "path": "out/report.json"},
            "ci": {"fail_on": "error", "annotations": True},
        },
        tmp_path / "pbip-doctor.yml",
    )

    assert config.scan.paths[0] == tmp_path / "reports"
    assert config.rules["PBIP005"].severity is Severity.ERROR
    assert config.rules["PBIR007"].enabled is False
    assert config.ci.fail_on is FailOn.ERROR


def test_missing_config_returns_defaults(tmp_path: Path) -> None:
    loaded = load_config(None, tmp_path)

    assert loaded.config.version == 1
    assert loaded.config.ci.fail_on is FailOn.ERROR


def test_invalid_yaml_reports_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "pbip-doctor.yml"
    path.write_text("version: [", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid YAML"):
        load_config(path, tmp_path)


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ConfigError, match="Unknown field"):
        parse_config({"version": 1, "unknown": True})


def test_invalid_severity_is_rejected() -> None:
    with pytest.raises(ConfigError, match="severity"):
        parse_config({"rules": {"PBIP005": {"severity": "critical"}}})


def test_invalid_threshold_is_rejected() -> None:
    with pytest.raises(ConfigError, match="overlap_threshold"):
        parse_config({"rules": {"PBIR003": {"options": {"overlap_threshold": 2}}}})


def test_two_config_files_warn_and_prefer_primary(tmp_path: Path) -> None:
    primary = tmp_path / "pbip-doctor.yml"
    secondary = tmp_path / ".pbip-doctor.yml"
    primary.write_text("ci:\n  fail_on: none\n", encoding="utf-8")
    secondary.write_text("ci:\n  fail_on: warning\n", encoding="utf-8")

    loaded = load_config(None, tmp_path)

    assert loaded.config.path == primary.resolve()
    assert loaded.config.ci.fail_on is FailOn.NONE
    assert loaded.warnings


def test_windows_and_linux_paths_are_resolved(tmp_path: Path) -> None:
    config = parse_config(
        {"scan": {"paths": ["folder with spaces", "/tmp/pbip"]}},
        tmp_path / "pbip-doctor.yml",
    )

    assert config.scan.paths[0] == tmp_path / "folder with spaces"
    assert config.scan.paths[1].is_absolute()
    assert config.scan.paths[1].as_posix().endswith("/tmp/pbip")


def test_init_does_not_overwrite_without_force(tmp_path: Path) -> None:
    path = write_default_config(tmp_path)

    with pytest.raises(ConfigError, match="already exists"):
        write_default_config(tmp_path)

    write_default_config(tmp_path, force=True)
    assert path.exists()
