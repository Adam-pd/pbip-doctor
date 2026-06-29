# PBIP Doctor

[中文文档](README.zh-CN.md)

PBIP Doctor is a read-only quality gate for Power BI source-controlled projects.
It scans PBIP, PBIR, and supported TMDL files locally or in GitHub Actions so
Power BI teams can catch structural, layout, navigation, and source-control
issues before code is merged.

![PBIP Doctor CLI demo](docs/assets/pbip-doctor-cli-demo.svg)

## Quick Start

Install from this repository:

```bash
python -m pip install -e .
pbip-doctor version
pbip-doctor scan examples/healthy-project
```

Common report formats:

```bash
pbip-doctor scan path/to/project --format console
pbip-doctor scan path/to/project --format json --output pbip-doctor.json
pbip-doctor scan path/to/project --format markdown --output pbip-doctor.md
pbip-doctor scan path/to/project --format html --output pbip-doctor.html
pbip-doctor scan path/to/project --format sarif --output pbip-doctor.sarif
```

## GitHub Action

Add this workflow to another repository to scan every push and pull request:

```yaml
name: PBIP Doctor

on:
  pull_request:
  push:
    branches:
      - main

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: Adam-pd/pbip-doctor@v0.2.0
        with:
          path: .
          fail-on: error
```

See [docs/github-action.md](docs/github-action.md) for SARIF upload, matrix, and
Windows examples.

## Configuration

Create a commented configuration file:

```bash
pbip-doctor init
pbip-doctor config validate
```

PBIP Doctor reads `pbip-doctor.yml` first and `.pbip-doctor.yml` second. CLI
arguments override configuration, and configuration overrides built-in defaults.
See [docs/configuration.md](docs/configuration.md).

## Exit Codes

- `0`: no finding reached the failure threshold
- `1`: warnings reached the failure threshold
- `2`: errors reached the failure threshold
- `3`: configuration, tool, or runtime failure

The default threshold is `--fail-on error`. Use `--fail-on warning` for stricter
pull requests or `--fail-on none` when you only want a report.

## Capability Status

| Capability               | Status       |
| ------------------------ | ------------ |
| PBIP structure scan      | Stable       |
| PBIR layout scan         | Experimental |
| Navigation validation    | Experimental |
| TMDL duplicate detection | Stable       |
| GitHub Action            | Experimental |
| SARIF                    | Experimental |
| PBIX parsing             | Not supported |

## Supported Scope

PBIP Doctor v0.2 supports:

- PBIP project root discovery, including parent directories with multiple
  project roots
- PBIR `definition/` report folders with conservative page, visual, bookmark,
  and navigation checks
- lightweight TMDL table, measure, and data source discovery
- JSON syntax validation for `.json`, `.pbip`, `.pbir`, and `.pbism` files
- project inventory counts for pages, visuals, bookmarks, semantic model tables,
  measures, and data source types
- console, JSON, Markdown, HTML, and SARIF reports
- GitHub Actions Job Summary and workflow command annotations
- strict YAML configuration

## Not Supported

PBIP Doctor does not:

- parse, extract, or modify binary `.pbix` or `.pbit` files
- operate Power BI Desktop
- deploy to Microsoft Fabric
- modify PBIP, PBIR, TMDL, cache, or local settings files
- guess undocumented Power BI structures
- execute DAX, Power Query M, model refreshes, or workspace operations
- publish pull request comments through the GitHub API
- use OpenAI or any external AI service

## Security And Privacy

The core scanner is offline and read-only. It does not upload project files,
credentials, report metadata, or model metadata. In GitHub Actions it writes only
reports, annotations, and optional SARIF generated from local findings.

Reports can contain file paths, page names, visual names, table names, and
measure names. Review artifacts before sharing them publicly.

## Documentation

- [Configuration](docs/configuration.md)
- [GitHub Action](docs/github-action.md)
- [SARIF](docs/sarif.md)
- [GitHub Job Summary](docs/github-summary.md)
- [Rules](docs/rules.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and run:

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

Use only synthetic fixtures. Do not add real customer, employer, coursework, or
copyrighted Power BI files.

## License

PBIP Doctor is licensed under the [MIT License](LICENSE).
