# Architecture

PBIP Doctor is a Python 3.11+ CLI project using a `src` layout.

## Design Principles

- Read-only by default
- CLI first
- Public documentation and public schemas only
- No PBIX parsing
- Conservative checks over undocumented guesses
- Stable rule IDs and report structures

## Main Components

- `pbip_doctor.cli`: Typer command-line interface
- `pbip_doctor.discovery`: project root discovery and file collection
- `pbip_doctor.json_tools`: JSON parsing helpers
- `pbip_doctor.inventory`: conservative extraction of pages, visuals, bookmarks,
  TMDL objects, and data source hints
- `pbip_doctor.rules`: rule protocol, registry, and concrete rule modules
- `pbip_doctor.scanner`: orchestration from path to `ScanResult`
- `pbip_doctor.reports`: console, JSON, Markdown, and HTML renderers

## Rule Lifecycle

Every rule exposes `RuleMetadata`:

- `rule_id`
- `title`
- `default_severity`
- `description`
- `suggestion`
- `status`

Rules receive a read-only `RuleContext` and return immutable `Finding` objects.

Rules that depend on partially documented or version-sensitive structures should
use `RuleStatus.EXPERIMENTAL`.

## Report Contract

JSON output includes a `schema_version` field. CI systems should rely on:

- `summary`
- `inventory`
- `findings[].rule_id`
- `findings[].severity`
- `findings[].path`
- `findings[].message`
- `findings[].suggestion`

Fields may be added in minor releases, but existing field meanings should remain
stable.
