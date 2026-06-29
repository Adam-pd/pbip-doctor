# GitHub Action

`action.yml` provides a composite action named `PBIP Doctor`.

The action installs Python, installs PBIP Doctor from the action source, runs the
CLI, writes a Markdown Job Summary, emits workflow command annotations, and
returns the same quality gate exit code as the CLI.

## Basic Usage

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

## Inputs

| Input | Default | Description |
| --- | --- | --- |
| `path` | `.` | PBIP project or parent directory |
| `config` | empty | Optional configuration file |
| `format` | `markdown` | Report format |
| `fail-on` | `error` | `none`, `warning`, or `error` |
| `upload-sarif` | `false` | Generate a SARIF file for a later upload step |
| `sarif-output` | `pbip-doctor.sarif` | SARIF output path |
| `python-version` | `3.12` | Python version for the action |

## Outputs

- `errors`
- `warnings`
- `info`
- `total`
- `report-path`
- `sarif-path`
- `exit-code`

## SARIF Upload

```yaml
- uses: Adam-pd/pbip-doctor@v0.2.0
  with:
    path: .
    upload-sarif: "true"
    sarif-output: pbip-doctor.sarif

- uses: github/codeql-action/upload-sarif@v3
  if: always()
  with:
    sarif_file: pbip-doctor.sarif
```

GitHub Code Scanning availability depends on repository visibility, plan, and
security settings. PBIP Doctor only generates SARIF; it does not claim upload
success unless the workflow actually runs.

## Example Workflows

- `.github/examples/pbip-doctor-basic.yml`
- `.github/examples/pbip-doctor-sarif.yml`
- `.github/examples/pbip-doctor-matrix.yml`

