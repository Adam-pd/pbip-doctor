# Configuration

PBIP Doctor supports strict YAML configuration in the project root.

Preferred file name:

```text
pbip-doctor.yml
```

Compatibility file name:

```text
.pbip-doctor.yml
```

If both files exist, `pbip-doctor.yml` wins and PBIP Doctor prints a warning. The
files are not merged.

## Create A Config

```bash
pbip-doctor init
pbip-doctor init --force
pbip-doctor config validate
```

`init` never overwrites an existing `pbip-doctor.yml` unless `--force` is used.

## Precedence

1. CLI arguments or GitHub Action inputs
2. Configuration file
3. Built-in defaults

Paths in the configuration file are resolved relative to the configuration file
location.

## Example

```yaml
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
```

Unknown fields are rejected. Invalid YAML, invalid severities, invalid rule
options, or unsupported configuration versions exit with code `3`.

## Rule Options

`PBIR003.options.overlap_threshold` accepts a number greater than `0` and less
than or equal to `1`.

Other rules currently support `enabled` and `severity` only.

