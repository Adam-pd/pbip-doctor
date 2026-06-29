# SARIF

SARIF is the Static Analysis Results Interchange Format. GitHub Code Scanning
can ingest SARIF 2.1.0 files and display static analysis findings next to code.

## Generate SARIF

```bash
pbip-doctor scan examples/broken-navigation --format sarif --output pbip-doctor.sarif
```

PBIP Doctor includes:

- tool name, version, and information URI
- rule metadata for emitted rules
- `ruleId`, severity level, message, and location when known
- relative artifact URIs when paths are inside the scanned project
- no fabricated line numbers

Severity mapping:

| PBIP Doctor | SARIF |
| --- | --- |
| `ERROR` | `error` |
| `WARNING` | `warning` |
| `INFO` | `note` |

## Upload In GitHub Actions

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

## Common Upload Issues

- Code Scanning is not enabled or not available for the repository.
- The workflow token lacks `security-events: write`.
- The SARIF file path does not match the generated output path.
- A workflow failed before the upload step ran.
- The SARIF file is not valid JSON.

PBIP Doctor v0.2 has local structure tests for SARIF output. This repository has
not yet verified Code Scanning display through a completed GitHub workflow in
this development run.

