"""Strict configuration loading and validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from pbip_doctor.models import FailOn, Severity

CONFIG_FILENAMES = ("pbip-doctor.yml", ".pbip-doctor.yml")


class ConfigError(ValueError):
    """Raised when a configuration file is invalid."""


@dataclass(frozen=True, slots=True)
class ScanConfig:
    paths: tuple[Path, ...] = (Path("."),)
    exclude: tuple[str, ...] = ("**/.venv/**", "**/node_modules/**", "**/dist/**")
    follow_symlinks: bool = False


@dataclass(frozen=True, slots=True)
class RuleConfig:
    enabled: bool = True
    severity: Severity | None = None
    options: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class OutputConfig:
    format: str = "console"
    path: Path | None = None


@dataclass(frozen=True, slots=True)
class CiConfig:
    fail_on: FailOn = FailOn.ERROR
    annotations: bool = True


@dataclass(frozen=True, slots=True)
class DoctorConfig:
    version: int = 1
    scan: ScanConfig = field(default_factory=ScanConfig)
    rules: dict[str, RuleConfig] = field(default_factory=dict)
    output: OutputConfig = field(default_factory=OutputConfig)
    ci: CiConfig = field(default_factory=CiConfig)
    path: Path | None = None

    @property
    def base_dir(self) -> Path:
        return self.path.parent if self.path is not None else Path.cwd()


@dataclass(frozen=True, slots=True)
class LoadedConfig:
    config: DoctorConfig
    warnings: tuple[str, ...] = ()


DEFAULT_CONFIG = DoctorConfig()


CONFIG_TEMPLATE = """# PBIP Doctor configuration
version: 1

scan:
  paths:
    - .
  exclude:
    - "**/.venv/**"
    - "**/node_modules/**"
    - "**/dist/**"
  follow_symlinks: false

rules:
  PBIR003:
    enabled: true
    severity: warning
    options:
      overlap_threshold: 0.60
  PBIP005:
    enabled: true
    severity: error
  PBIR007:
    enabled: false

output:
  format: console
  path: null

ci:
  fail_on: error
  annotations: true
"""


def find_config(start: Path) -> tuple[Path | None, tuple[str, ...]]:
    """Find the preferred config file for a path."""

    root = start.resolve() if start.is_dir() else start.resolve().parent
    primary = root / CONFIG_FILENAMES[0]
    secondary = root / CONFIG_FILENAMES[1]
    warnings: list[str] = []
    if primary.exists() and secondary.exists():
        warnings.append(
            "Both pbip-doctor.yml and .pbip-doctor.yml exist; using pbip-doctor.yml."
        )
        return primary, tuple(warnings)
    if primary.exists():
        return primary, ()
    if secondary.exists():
        return secondary, ()
    return None, ()


def load_config(path: Path | None, start: Path) -> LoadedConfig:
    """Load a configuration file or return defaults."""

    warnings: tuple[str, ...] = ()
    config_path = path
    if config_path is None:
        config_path, warnings = find_config(start)
    if config_path is None:
        return LoadedConfig(DEFAULT_CONFIG, warnings)
    resolved = config_path.resolve()
    try:
        raw_text = resolved.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Could not read configuration file {resolved}: {exc}") from exc
    try:
        raw = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {resolved}: {exc}") from exc
    config = parse_config(raw, resolved)
    return LoadedConfig(config, warnings)


def parse_config(raw: object, path: Path | None = None) -> DoctorConfig:
    """Parse and validate a raw YAML object."""

    if raw is None:
        raw = {}
    root = _object(raw, "configuration")
    _no_unknown(root, {"version", "scan", "rules", "output", "ci"}, "configuration")
    version = _int(root.get("version", 1), "version")
    if version != 1:
        raise ConfigError("Only configuration version 1 is supported.")
    return DoctorConfig(
        version=version,
        scan=_parse_scan(root.get("scan", {}), path),
        rules=_parse_rules(root.get("rules", {})),
        output=_parse_output(root.get("output", {}), path),
        ci=_parse_ci(root.get("ci", {})),
        path=path,
    )


def write_default_config(directory: Path, force: bool = False) -> Path:
    """Write the default annotated config file."""

    output_path = directory / CONFIG_FILENAMES[0]
    if output_path.exists() and not force:
        raise ConfigError(f"{output_path} already exists. Use --force to overwrite it.")
    output_path.write_text(CONFIG_TEMPLATE, encoding="utf-8")
    return output_path


def disabled_rules(config: DoctorConfig) -> frozenset[str]:
    return frozenset(rule_id for rule_id, rule in config.rules.items() if not rule.enabled)


def severity_overrides(config: DoctorConfig) -> dict[str, Severity]:
    return {
        rule_id: rule.severity
        for rule_id, rule in config.rules.items()
        if rule.enabled and rule.severity is not None
    }


def rule_options(config: DoctorConfig) -> dict[str, dict[str, object]]:
    return {
        rule_id: dict(rule.options)
        for rule_id, rule in config.rules.items()
        if rule.enabled and rule.options
    }


def _parse_scan(raw: object, path: Path | None) -> ScanConfig:
    obj = _object(raw, "scan")
    _no_unknown(obj, {"paths", "exclude", "follow_symlinks"}, "scan")
    base_dir = path.parent if path is not None else Path.cwd()
    paths = tuple(_path_list(obj.get("paths", ["."]), "scan.paths", base_dir))
    exclude = tuple(_str_list(obj.get("exclude", ScanConfig().exclude), "scan.exclude"))
    follow_symlinks = _bool(obj.get("follow_symlinks", False), "scan.follow_symlinks")
    return ScanConfig(paths=paths, exclude=exclude, follow_symlinks=follow_symlinks)


def _parse_rules(raw: object) -> dict[str, RuleConfig]:
    obj = _object(raw, "rules")
    parsed: dict[str, RuleConfig] = {}
    for rule_id, rule_raw in obj.items():
        if not isinstance(rule_id, str):
            raise ConfigError("Rule IDs must be strings.")
        rule_obj = _object(rule_raw, f"rules.{rule_id}")
        _no_unknown(rule_obj, {"enabled", "severity", "options"}, f"rules.{rule_id}")
        enabled = _bool(rule_obj.get("enabled", True), f"rules.{rule_id}.enabled")
        severity = _optional_severity(rule_obj.get("severity"), f"rules.{rule_id}.severity")
        options = _object(rule_obj.get("options", {}), f"rules.{rule_id}.options")
        _validate_rule_options(rule_id, options)
        parsed[rule_id] = RuleConfig(enabled=enabled, severity=severity, options=dict(options))
    return parsed


def _parse_output(raw: object, path: Path | None) -> OutputConfig:
    obj = _object(raw, "output")
    _no_unknown(obj, {"format", "path"}, "output")
    output_format = _str(obj.get("format", "console"), "output.format").lower()
    if output_format not in {"console", "json", "markdown", "html", "sarif"}:
        raise ConfigError("output.format must be one of console, json, markdown, html, sarif.")
    raw_path = obj.get("path")
    output_path: Path | None = None
    if raw_path is not None:
        base_dir = path.parent if path is not None else Path.cwd()
        output_path = _resolve_path(_str(raw_path, "output.path"), base_dir)
    return OutputConfig(format=output_format, path=output_path)


def _parse_ci(raw: object) -> CiConfig:
    obj = _object(raw, "ci")
    _no_unknown(obj, {"fail_on", "annotations"}, "ci")
    return CiConfig(
        fail_on=_fail_on(obj.get("fail_on", "error"), "ci.fail_on"),
        annotations=_bool(obj.get("annotations", True), "ci.annotations"),
    )


def _validate_rule_options(rule_id: str, options: dict[str, object]) -> None:
    if rule_id == "PBIR003" and "overlap_threshold" in options:
        value = options["overlap_threshold"]
        if not isinstance(value, int | float) or isinstance(value, bool):
            raise ConfigError("rules.PBIR003.options.overlap_threshold must be a number.")
        if not 0 < float(value) <= 1:
            raise ConfigError("rules.PBIR003.options.overlap_threshold must be > 0 and <= 1.")


def _object(raw: object, name: str) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise ConfigError(f"{name} must be a mapping.")
    if not all(isinstance(key, str) for key in raw):
        raise ConfigError(f"{name} keys must be strings.")
    return raw


def _no_unknown(obj: dict[str, object], allowed: set[str], name: str) -> None:
    unknown = sorted(set(obj) - allowed)
    if unknown:
        raise ConfigError(f"Unknown field(s) in {name}: {', '.join(unknown)}")


def _int(raw: object, name: str) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool):
        raise ConfigError(f"{name} must be an integer.")
    return raw


def _bool(raw: object, name: str) -> bool:
    if not isinstance(raw, bool):
        raise ConfigError(f"{name} must be true or false.")
    return raw


def _str(raw: object, name: str) -> str:
    if not isinstance(raw, str):
        raise ConfigError(f"{name} must be a string.")
    return raw


def _str_list(raw: object, name: str) -> list[str]:
    if not isinstance(raw, list | tuple) or not all(isinstance(item, str) for item in raw):
        raise ConfigError(f"{name} must be a list of strings.")
    return list(raw)


def _path_list(raw: object, name: str, base_dir: Path) -> list[Path]:
    return [_resolve_path(item, base_dir) for item in _str_list(raw, name)]


def _resolve_path(raw: str, base_dir: Path) -> Path:
    candidate = Path(raw)
    return candidate if candidate.is_absolute() else base_dir / candidate


def _optional_severity(raw: object, name: str) -> Severity | None:
    if raw is None:
        return None
    value = _str(raw, name).upper()
    try:
        return Severity(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be error, warning, or info.") from exc


def _fail_on(raw: object, name: str) -> FailOn:
    value = _str(raw, name).lower()
    try:
        return FailOn(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be none, warning, or error.") from exc
