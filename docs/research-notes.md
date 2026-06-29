# PBIP Doctor research notes

This document records the public Microsoft documentation and schema boundaries used
by PBIP Doctor. The project intentionally favors conservative, read-only analysis
over guessing undocumented Power BI internals.

## Sources

- Microsoft Learn: Power BI Desktop projects
  <https://learn.microsoft.com/power-bi/developer/projects/projects-overview>
- Microsoft Learn: Power BI Desktop project report folder
  <https://learn.microsoft.com/power-bi/developer/projects/projects-report>
- Microsoft Learn: Power BI Desktop project semantic model folder
  <https://learn.microsoft.com/power-bi/developer/projects/projects-dataset>
- Microsoft Learn: Enhanced report format, PBIR
  <https://learn.microsoft.com/power-bi/developer/projects/projects-report#pbir-report-format>
- Microsoft Learn: Tabular Model Definition Language overview
  <https://learn.microsoft.com/analysis-services/tmdl/tmdl-overview>
- Microsoft Learn: TMDL language reference
  <https://learn.microsoft.com/analysis-services/tmdl/tmdl-reference>
- Microsoft Learn: Power BI Desktop project Git integration
  <https://learn.microsoft.com/power-bi/developer/projects/projects-git>
- Microsoft official JSON schemas repository
  <https://github.com/microsoft/json-schemas>

Access date for the v0.2 review: 2026-06-29.

## Public format facts used by the tool

### PBIP projects

- A Power BI project is source-control friendly and uses a `.pbip` entry file.
- A project commonly contains report and semantic model folders, typically named
  with `.Report` and `.SemanticModel` suffixes.
- PBIP projects are text-file based, but they are not equivalent to PBIX files.
  PBIP Doctor must not parse or modify binary `.pbix` files.
- Project references can point from the `.pbip` file to report or semantic model
  artifacts. PBIP Doctor can check whether referenced paths exist when those
  references are visible in public JSON files.

### PBIR report format

- PBIR is the enhanced report format for Power BI project reports.
- PBIR stores report definitions in a folder structure instead of a single large
  `report.json` file.
- `definition.pbir` is required for the report folder. Microsoft documents that
  version `1.0` requires PBIR-Legacy in `report.json`, while version `4.0` or
  higher can use either PBIR-Legacy (`report.json`) or PBIR (`definition/`).
- Publicly documented PBIR report files include `definition.pbir` and a
  `definition/` directory containing `version.json`, `report.json`, optional
  `reportExtensions.json`, `pages/pages.json`, page-level `page.json`, visual
  `visual.json`, optional mobile layout files, bookmark files, and
  `bookmarks/bookmarks.json`.
- PBIP Doctor v0.2 treats `page.json` files as page definitions and
  `*.bookmark.json` files as bookmark definitions. It treats `pages.json` and
  `bookmarks.json` as collection metadata rather than individual pages or
  bookmarks.
- Microsoft documents that some legacy report files, including files such as
  `report.json`, `mobileState.json`, and `diagramLayout.json`, should not be
  edited externally. PBIP Doctor therefore treats undocumented report internals as
  read-only evidence and avoids schema guesses.
- PBIR-Legacy `report.json` is not deeply parsed by PBIP Doctor. PBIR checks are
  limited to publicly documented PBIR `definition/` folder files.
- Layout-oriented checks in PBIP Doctor are based on page and visual JSON files
  when coordinates and dimensions are present in a recognizable public PBIR
  structure. If those fields are absent or not reliable, the corresponding rule
  reports a limitation instead of inventing a finding.

### TMDL semantic model format

- TMDL is the Tabular Model Definition Language for tabular models.
- TMDL is text based and intended for source control and collaboration.
- Microsoft documents TMDL as a folder structure with subfolders such as
  `tables`, `roles`, `cultures`, and `perspectives`, plus root files such as
  `database.tmdl`, `model.tmdl`, `relationships.tmdl`, `expressions.tmdl`, and
  `dataSources.tmdl`.
- Power BI semantic model projects use `definition.pbism`; version `1.0` stores
  the semantic model as TMSL in `model.bim`, while version `4.0` or above can use
  TMSL or TMDL in the `definition/` folder.
- TMDL files represent model metadata such as tables, columns, measures,
  partitions, relationships, roles, cultures, perspectives, expressions, and
  data sources.
- PBIP Doctor only performs lightweight textual and structural checks for TMDL in
  v0.1. It does not attempt to fully parse semantic expressions or execute DAX.

### JSON schemas

- Microsoft publishes public JSON schemas in the `microsoft/json-schemas`
  repository.
- PBIP Doctor may validate JSON files only against schemas that are publicly
  documented or discoverable through schema metadata such as `$schema`.
- Files without public schemas are still checked for JSON syntax, but structural
  validation is limited to conservative checks described in the rule
  documentation.

## Explicit non-goals for v0.1

- No PBIX parsing, extraction, or modification.
- No automatic repair of PBIP, PBIR, or TMDL files.
- No editing of report, model, cache, or local settings files.
- No validation of undocumented Power BI file structures.
- No calls to Power BI Desktop, Fabric, or tenant APIs during `scan`.

## Conservative implementation choices

- Scans are read-only and deterministic.
- JSON syntax errors are always reported when a JSON file cannot be parsed.
- Rules that depend on uncertain structure are marked `experimental`.
- Experimental rules either produce findings only when evidence is explicit, or
  add a limitation explaining why the rule could not be evaluated reliably.
- Example projects are synthetic and intentionally minimal.
