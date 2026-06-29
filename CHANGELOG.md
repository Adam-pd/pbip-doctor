# Changelog

All notable changes to PBIP Doctor will be documented in this file.

The format is inspired by Keep a Changelog, and this project follows semantic
versioning once public releases begin.

## 0.2.0 - Unreleased

### Added

- Strict `pbip-doctor.yml` and `.pbip-doctor.yml` configuration support.
- `pbip-doctor init` and `pbip-doctor config validate`.
- SARIF 2.1.0 report output.
- GitHub Actions Job Summary and workflow command annotations.
- Reusable composite GitHub Action in `action.yml`.
- Example GitHub workflows for basic, SARIF, and matrix scans.
- Parent directory scanning for repositories with multiple PBIP/PBIR projects.
- CI-oriented integration tests for exit codes, config, SARIF, summaries, and
  annotations.

### Changed

- Default failure threshold is now `error`.
- JSON reports use the package version instead of a hard-coded version string.
- Synthetic PBIR examples now declare PBIR-compatible report versions.

### Notes

- PBIR layout, navigation, bookmark, SARIF, and GitHub Action support remain
  experimental in v0.2.
- No PBIX parsing, Power BI Desktop automation, PR comment bot, or Fabric
  deployment support was added.

## 0.1.0 - 2026-06-29

### Added

- Initial PBIP/PBIR/TMDL read-only scanner.
- CLI commands: `scan`, `rules`, and `version`.
- Console, JSON, Markdown, and standalone HTML reports.
- First rule set: PBIP001-PBIP006, PBIR001-PBIR007, TMDL001-TMDL002,
  GIT001-GIT002.
- Synthetic example projects for healthy and broken scenarios.
- pytest, Ruff, mypy, pre-commit, and GitHub Actions configuration.
