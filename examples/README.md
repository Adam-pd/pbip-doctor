# Synthetic example projects

These examples are fully synthetic fixtures for PBIP Doctor tests and
documentation. They do not contain real company data, real reports, or binary
PBIX/PBIT files.

The report examples use the public PBIR `definition/` folder style documented by
Microsoft Learn. They include intentionally small JSON payloads so PBIP Doctor
can test structural and quality checks without copying full Microsoft schemas or
real Power BI project content.

PBIR-Legacy `report.json` projects are not represented as deep fixtures in v0.2.
PBIP Doctor treats PBIR-Legacy files conservatively because Microsoft documents
that `report.json` does not support external editing during preview.

## Projects

- `healthy-project`: minimal PBIP + PBIR + TMDL project expected to pass.
- `broken-navigation`: visual navigation target points to a missing page.
- `overlapping-visuals`: two visuals overlap significantly.
- `missing-reference`: `.pbip` points to a missing report folder.
- `invalid-json`: report definition file contains invalid JSON.
