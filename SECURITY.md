# Security Policy

## Supported Versions

PBIP Doctor is pre-1.0. Security fixes are provided for the latest released
version.

## Reporting a Vulnerability

Please do not open a public issue for suspected security vulnerabilities.

Until a dedicated security email is published, contact the maintainers through a
private GitHub security advisory in the repository.

Include:

- affected version or commit
- operating system
- minimal reproduction steps
- whether sensitive project data could be exposed

## Privacy Expectations

PBIP Doctor is designed to run locally and read-only. It does not upload files or
call Power BI/Fabric APIs during scans. Generated reports may contain metadata
from scanned projects, so treat reports as project artifacts.

GitHub Actions annotations, Job Summary content, and SARIF output may include
file paths, page names, visual names, table names, measure names, and rule
messages. PBIP Doctor does not print secrets intentionally and does not require
OpenAI, Power BI, Fabric, or GitHub API tokens for scanning.
