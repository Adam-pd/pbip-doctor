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
- `pbip_doctor.config`: strict YAML configuration loading and validation
- `pbip_doctor.discovery`: project root discovery and file collection
- `pbip_doctor.json_tools`: JSON parsing helpers
- `pbip_doctor.inventory`: conservative extraction of pages, visuals, bookmarks,
  TMDL objects, and data source hints
- `pbip_doctor.rules`: rule protocol, registry, and concrete rule modules
- `pbip_doctor.scanner`: orchestration from path to `ScanResult`
- `pbip_doctor.reports`: console, JSON, Markdown, HTML, SARIF, GitHub
  annotation, and Job Summary renderers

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

## Configuration

CLI arguments have highest precedence, followed by `pbip-doctor.yml` or
`.pbip-doctor.yml`, followed by built-in defaults. Unknown YAML fields are
rejected so spelling mistakes cannot silently change CI behavior.

## GitHub Action

The repository action is a composite action. It installs Python with
`actions/setup-python@v5`, installs PBIP Doctor from the checked-out action
source, runs the CLI, writes the Job Summary through `GITHUB_STEP_SUMMARY`, and
returns the CLI quality gate exit code.

## Report Contract

JSON output includes a `schema_version` field. CI systems should rely on:

- `summary`
- `inventory`
- `findings[].rule_id`
- `findings[].severity`
- `findings[].path`
- `findings[].message`
- `findings[].suggestion`
- `limitations`

Fields may be added in minor releases, but existing field meanings should remain
stable.

SARIF output follows SARIF 2.1.0 and avoids fabricated line numbers. Artifact
URIs are rendered relative to the scanned project where possible.
