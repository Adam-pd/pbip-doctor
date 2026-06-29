"""Command-line interface for PBIP Doctor."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from pbip_doctor import __version__
from pbip_doctor.models import ScanResult
from pbip_doctor.reports import render_console, render_html, render_json, render_markdown
from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import scan_path

app = typer.Typer(
    name="pbip-doctor",
    help="Static analysis and quality checks for Power BI PBIP/PBIR/TMDL projects.",
    no_args_is_help=True,
)


class OutputFormat(StrEnum):
    """Supported scan output formats."""

    CONSOLE = "console"
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"


class FailOn(StrEnum):
    """Exit-code threshold."""

    WARNING = "warning"
    ERROR = "error"


@app.command()
def version() -> None:
    """Print the PBIP Doctor version."""

    typer.echo(f"PBIP Doctor {__version__}")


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
            f"{metadata.rule_id} [{metadata.default_severity}] "
            f"{metadata.title} ({metadata.status})"
        )


@app.command()
def scan(
    path: Annotated[Path, typer.Argument(help="Path inside a PBIP/PBIR/TMDL project.")],
    output_format: Annotated[
        OutputFormat,
        typer.Option("--format", help="Report format."),
    ] = OutputFormat.CONSOLE,
    fail_on: Annotated[
        FailOn,
        typer.Option("--fail-on", help="Return non-zero only at or above this severity."),
    ] = FailOn.WARNING,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write the report to a file instead of stdout."),
    ] = None,
) -> None:
    """Scan a project and print a report."""

    try:
        result = scan_path(path, build_default_registry())
        rendered = _render(result, output_format)
        if output is not None:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered, encoding="utf-8")
        else:
            typer.echo(rendered)
        raise typer.Exit(code=_exit_code(result.summary.errors, result.summary.warnings, fail_on))
    except typer.Exit:
        raise
    except Exception as exc:
        typer.echo(f"PBIP Doctor failed: {exc}", err=True)
        raise typer.Exit(code=3) from exc


def _exit_code(errors: int, warnings: int, fail_on: FailOn) -> int:
    if errors:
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
    return render_console(result)
