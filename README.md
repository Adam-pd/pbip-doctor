# PBIP Doctor

[中文文档](README.zh-CN.md)

PBIP Doctor is an open-source, read-only static analysis tool for Microsoft
Power BI Project (PBIP), Power BI Enhanced Report Format (PBIR), and TMDL
semantic model projects.

It helps teams review Power BI source files in Git, CI/CD, and pull requests
without opening Power BI Desktop and without modifying project files.

## What Problem It Solves

Power BI projects are increasingly managed as source code. That makes reviews,
automation, and pull requests possible, but it also introduces quality risks:

- broken report or semantic model references
- invalid JSON committed to source control
- report navigation that points to missing pages
- overlapping or out-of-bounds visuals
- duplicated page, table, or measure names
- local machine paths and cache files leaking into Git

PBIP Doctor scans the project folder and reports actionable findings with stable
rule IDs suitable for CI systems.

## Installation

From a local checkout:

```bash
python -m pip install -e .
```

For development:

```bash
python -m pip install -e ".[dev]"
```

Python 3.11 or newer is required.

## Usage

```bash
pbip-doctor version
pbip-doctor rules
pbip-doctor scan examples/healthy-project
pbip-doctor scan examples/healthy-project --format json
pbip-doctor scan examples/healthy-project --format markdown
pbip-doctor scan examples/healthy-project --format html --output report.html
```

Exit codes:

- `0`: no errors
- `1`: warnings exist, but no errors
- `2`: errors exist
- `3`: PBIP Doctor itself failed

Use `--fail-on error` when warnings should not fail CI:

```bash
pbip-doctor scan path/to/project --fail-on error
```

## Example Report Screenshot

Screenshot placeholder: `docs/assets/report-screenshot.png`

## Supported Scope

PBIP Doctor v0.1 supports:

- PBIP project root discovery
- PBIR report folder discovery
- TMDL semantic model file discovery
- JSON syntax validation for `.json`, `.pbip`, `.pbir`, and `.pbism` files
- conservative structure checks based on publicly documented PBIP/PBIR/TMDL files
- synthetic project inventory:
  - page count
  - visual count
  - bookmark count
  - semantic model table count
  - measure count
  - data source type summary
- console, JSON, Markdown, and self-contained HTML reports
- rule severities: `ERROR`, `WARNING`, and `INFO`

## Not Supported

PBIP Doctor does not:

- parse, extract, or modify binary `.pbix` files
- call Power BI Desktop, Microsoft Fabric, or tenant APIs
- modify PBIP, PBIR, TMDL, cache, or local settings files
- guess undocumented Power BI file structures
- validate private or unpublished schemas
- execute DAX, Power Query M, or model refresh logic

Rules that rely on layout or navigation fields that can vary between format
versions are marked `experimental`.

## Security and Privacy

PBIP Doctor is local-first and read-only by default. The `scan` command reads the
target project directory and writes nothing unless you explicitly pass
`--output`.

The tool does not upload project content, credentials, report metadata, or model
metadata. It does not connect to Power BI Desktop, Fabric, or external services.

Report outputs can contain file paths, page names, visual names, table names, and
measure names. Review generated reports before sharing them publicly.

## Roadmap

See [ROADMAP.md](ROADMAP.md).

Near-term priorities include:

- broader official JSON schema coverage
- richer PBIR page and visual parsing
- SARIF output for GitHub code scanning
- improved TMDL parsing
- baseline and suppression support for large repositories

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and
[ARCHITECTURE.md](ARCHITECTURE.md).

Before opening a pull request, run:

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## License

PBIP Doctor is licensed under the [MIT License](LICENSE).
