"""Command-line interface for PBIP Doctor."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from pbip_doctor import __version__
from pbip_doctor.config import (
    ConfigError,
    disabled_rules,
    load_config,
    rule_options,
    severity_overrides,
    write_default_config,
)
from pbip_doctor.models import FailOn, ScanResult
from pbip_doctor.reports import (
    emit_annotations,
    is_github_actions,
    render_console,
    render_html,
    render_job_summary,
    render_json,
    render_markdown,
    render_sarif,
    write_step_summary,
)
from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import RuleExecutionConfig, scan_path

app = typer.Typer(
    name="pbip-doctor",
    help="Static analysis and quality checks for Power BI PBIP/PBIR/TMDL projects.",
    no_args_is_help=True,
)
config_app = typer.Typer(help="Configuration commands.")
app.add_typer(config_app, name="config")


class OutputFormat(StrEnum):
    """Supported scan output formats."""

    CONSOLE = "console"
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"
    SARIF = "sarif"


@app.command()
def version() -> None:
    """Print the PBIP Doctor version."""

    typer.echo(f"PBIP Doctor {__version__}")


@app.command()
def init(
    force: Annotated[
        bool,
        typer.Option("--force", help="Overwrite an existing pbip-doctor.yml."),
    ] = False,
) -> None:
    """Create a default pbip-doctor.yml file."""

    try:
        path = write_default_config(Path.cwd(), force=force)
    except ConfigError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=3) from exc
    typer.echo(f"Created {path}")


@config_app.command("validate")
def validate_config(
    config_path: Annotated[
        Path | None,
        typer.Option("--config", help="Path to a PBIP Doctor configuration file."),
    ] = None,
) -> None:
    """Validate configuration without scanning a project."""

    try:
        loaded = load_config(config_path, Path.cwd())
    except ConfigError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=3) from exc
    for warning in loaded.warnings:
        typer.echo(f"WARNING: {warning}", err=True)
    if loaded.config.path is None:
        typer.echo("No configuration file found. Built-in defaults are valid.")
    else:
        typer.echo(f"Configuration is valid: {loaded.config.path}")


@app.command()
def rules() -> None:
    """List available rules."""

    registry = build_default_registry()
    if not registry.all():
        typer.echo("No rules are registered yet.")
        return
    for rule in registry.all():
        metadata = rule.metadata
        typer.echo(
            f"{metadata.rule_id} [{metadata.default_severity}] {metadata.title} ({metadata.status})"
        )


@app.command()
def scan(
    path: Annotated[
        Path | None,
        typer.Argument(help="Path inside a PBIP/PBIR/TMDL project."),
    ] = None,
    output_format: Annotated[
        OutputFormat | None,
        typer.Option("--format", help="Report format."),
    ] = None,
    fail_on: Annotated[
        FailOn | None,
        typer.Option("--fail-on", help="Return non-zero only at or above this severity."),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write the report to a file instead of stdout."),
    ] = None,
    config_path: Annotated[
        Path | None,
        typer.Option("--config", help="Path to a PBIP Doctor configuration file."),
    ] = None,
) -> None:
    """Scan a project and print a report."""

    try:
        config_start = path or Path.cwd()
        loaded = load_config(config_path, config_start)
        for warning in loaded.warnings:
            typer.echo(f"WARNING: {warning}", err=True)
        config = loaded.config
        target_path = path or config.scan.paths[0]
        resolved_format = output_format or OutputFormat(config.output.format)
        resolved_output = output if output is not None else config.output.path
        resolved_fail_on = fail_on or config.ci.fail_on
        result = scan_path(
            target_path,
            build_default_registry(),
            RuleExecutionConfig(
                disabled_rules=disabled_rules(config),
                severity_overrides=severity_overrides(config),
                rule_options=rule_options(config),
                exclude=config.scan.exclude,
                follow_symlinks=config.scan.follow_symlinks,
            ),
        )
        rendered = _render(result, resolved_format)
        if resolved_output is not None:
            resolved_output.parent.mkdir(parents=True, exist_ok=True)
            resolved_output.write_text(rendered, encoding="utf-8")
        else:
            typer.echo(rendered)
        if is_github_actions():
            if config.ci.annotations:
                for command in emit_annotations(result.findings):
                    typer.echo(command)
            write_step_summary(render_job_summary(result))
        raise typer.Exit(
            code=_exit_code(result.summary.errors, result.summary.warnings, resolved_fail_on)
        )
    except typer.Exit:
        raise
    except ConfigError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=3) from exc
    except (OSError, RuntimeError, ValueError) as exc:
        typer.echo(f"PBIP Doctor failed: {exc}", err=True)
        raise typer.Exit(code=3) from exc


def _exit_code(errors: int, warnings: int, fail_on: FailOn) -> int:
    if fail_on is FailOn.NONE:
        return 0
    if errors and fail_on in {FailOn.ERROR, FailOn.WARNING}:
        return 2
    if warnings and fail_on is FailOn.WARNING:
        return 1
    return 0


def _render(result: ScanResult, output_format: OutputFormat) -> str:
    if output_format is OutputFormat.JSON:
        return render_json(result)
    if output_format is OutputFormat.MARKDOWN:
        return render_markdown(result)
    if output_format is OutputFormat.HTML:
        return render_html(result)
    if output_format is OutputFormat.SARIF:
        return render_sarif(result.project_root, result.findings)
    return render_console(result)
