# PBIP Doctor project completion report

Date: 2026-06-29

## Completed

- Created a Python 3.11+ open-source project using `src` layout.
- Added Typer-based CLI commands:
  - `pbip-doctor scan PATH`
  - `pbip-doctor rules`
  - `pbip-doctor version`
- Implemented scan output formats:
  - console
  - JSON
  - Markdown
  - standalone HTML without CDN dependencies
- Implemented exit codes:
  - `0`: no errors
  - `1`: warnings exist and `--fail-on warning`
  - `2`: errors exist
  - `3`: tool runtime failure
- Added `--fail-on warning` and `--fail-on error`.
- Implemented read-only PBIP/PBIR/TMDL discovery and inventory extraction.
- Added first rule set:
  - PBIP001-PBIP006
  - PBIR001-PBIR007
  - TMDL001-TMDL002
  - GIT001-GIT002
- Marked layout, navigation, bookmark, page-size, and tracked-cache risk checks as
  experimental where the evidence is version-sensitive.
- Added fully synthetic example projects:
  - `examples/healthy-project`
  - `examples/broken-navigation`
  - `examples/overlapping-visuals`
  - `examples/missing-reference`
  - `examples/invalid-json`
- Added English and Chinese documentation.
- Added MIT license, contribution guide, code of conduct, security policy,
  changelog, roadmap, architecture notes, agent instructions, release checklist,
  PyPI publishing instructions, and bilingual v0.1.0 release notes.
- Added GitHub issue templates, pull request template, pre-commit config, and CI
  workflow for Windows and Ubuntu on Python 3.11 and 3.12.

## Known limitations

- PBIX parsing is intentionally unsupported.
- The scanner is read-only and does not repair projects.
- PBIR layout, navigation, bookmark, and page-size rules use conservative
  extraction and are marked experimental.
- Full official Microsoft JSON schema coverage is not complete in v0.1. The tool
  performs JSON syntax checks and conservative structure/rule checks based on
  public documentation. Broader official schema validation is planned for v0.2.
- TMDL parsing is lightweight and textual; DAX and Power Query expressions are
  not executed.

## Validation results

Commands run successfully with the bundled Python 3.12 runtime:

```text
python -m pip install -e .
pbip-doctor version
pbip-doctor scan examples/healthy-project
pytest
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

Latest observed results:

- `pbip-doctor version`: `PBIP Doctor 0.1.0`
- `pbip-doctor scan examples/healthy-project`: 0 errors, 0 warnings, 0 info
- pytest: 20 passed
- Ruff: all checks passed
- mypy: no issues found in 19 source files
- coverage: 84.37%, above the 80% target

## File structure

```text
.
|-- .github/
|   |-- ISSUE_TEMPLATE/
|   |-- pull_request_template.md
|   `-- workflows/ci.yml
|-- docs/
|   |-- assets/
|   |-- releases/
|   `-- research-notes.md
|-- examples/
|   |-- broken-navigation/
|   |-- healthy-project/
|   |-- invalid-json/
|   |-- missing-reference/
|   `-- overlapping-visuals/
|-- src/pbip_doctor/
|   |-- cli.py
|   |-- discovery.py
|   |-- inventory.py
|   |-- json_tools.py
|   |-- models.py
|   |-- reports/
|   |-- rules/
|   `-- scanner.py
|-- tests/
|-- README.md
|-- README.zh-CN.md
|-- pyproject.toml
`-- LICENSE
```

## How to run locally

```bash
python -m pip install -e ".[dev]"
pbip-doctor version
pbip-doctor rules
pbip-doctor scan examples/healthy-project
pbip-doctor scan examples/broken-navigation --format markdown
pbip-doctor scan examples/overlapping-visuals --format html --output report.html
```

Quality checks:

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## How to create the GitHub repository

1. Create a new empty GitHub repository named `pbip-doctor`.
2. Do not initialize it with a README, license, or `.gitignore`; these files
   already exist locally.
3. From this local repository, add the remote:

   ```bash
   git remote add origin https://github.com/<owner>/pbip-doctor.git
   git branch -M main
   git push -u origin main
   ```

4. Confirm the CI workflow runs on GitHub.
5. Create the first release using `docs/releases/v0.1.0.md` and
   `docs/releases/v0.1.0.zh-CN.md`.

## Suggested next version

- Add broader official Microsoft JSON schema validation.
- Add SARIF output for GitHub code scanning.
- Add rule configuration for include/exclude and severity overrides.
- Add baseline files for existing findings.
- Improve PBIR action parsing for navigation and bookmarks.
- Add a richer TMDL parser or integrate a public parser when available.
- Publish a GitHub Action wrapper for easier CI adoption.
