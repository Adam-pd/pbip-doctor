"""Initial report renderers used by the CLI."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from pbip_doctor import __version__
from pbip_doctor.models import Finding, ScanResult


def render_console(result: ScanResult) -> str:
    """Render a compact terminal report."""

    summary = result.summary
    lines = [
        f"PBIP Doctor scan: {result.project_root}",
        f"Project detected: {'yes' if result.is_project else 'no'}",
        (
            "Inventory: "
            f"pages={result.inventory.page_count}, "
            f"visuals={result.inventory.visual_count}, "
            f"bookmarks={result.inventory.bookmark_count}, "
            f"tables={result.inventory.semantic_model_table_count}, "
            f"measures={result.inventory.measure_count}"
        ),
        f"Findings: errors={summary.errors}, warnings={summary.warnings}, infos={summary.infos}",
    ]
    for finding in result.findings:
        location = _finding_path(finding)
        suffix = " [experimental]" if finding.experimental else ""
        lines.append(f"{finding.severity} {finding.rule_id}{suffix} {location}: {finding.message}")
        if finding.suggestion:
            lines.append(f"  Fix: {finding.suggestion}")
    if result.limitations:
        lines.append("Limitations:")
        lines.extend(f"  - {item}" for item in result.limitations)
    return "\n".join(lines)


def render_json(result: ScanResult) -> str:
    """Render the stable JSON report shape."""

    return json.dumps(_result_to_dict(result), indent=2, sort_keys=True)


def render_markdown(result: ScanResult) -> str:
    """Render a GitHub-friendly Markdown report."""

    summary = result.summary
    lines = [
        "# PBIP Doctor Report",
        "",
        "## Project Summary",
        "",
        f"- Target: `{result.target_path}`",
        f"- Project root: `{result.project_root}`",
        f"- Project detected: `{'yes' if result.is_project else 'no'}`",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Pages | {result.inventory.page_count} |",
        f"| Visuals | {result.inventory.visual_count} |",
        f"| Bookmarks | {result.inventory.bookmark_count} |",
        f"| Semantic model tables | {result.inventory.semantic_model_table_count} |",
        f"| Measures | {result.inventory.measure_count} |",
        "",
        "## Finding Summary",
        "",
        "| Severity | Count |",
        "| --- | ---: |",
        f"| ERROR | {summary.errors} |",
        f"| WARNING | {summary.warnings} |",
        f"| INFO | {summary.infos} |",
        "",
        "## Findings",
        "",
    ]
    if not result.findings:
        lines.append("No findings.")
    else:
        lines.extend(
            [
                "| Severity | Rule | Page | Path | Message | Suggestion |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for finding in result.findings:
            rule = finding.rule_id + (" (experimental)" if finding.experimental else "")
            lines.append(
                "| "
                f"{_md(finding.severity.value)} | "
                f"{_md(rule)} | "
                f"{_md(finding.page or '')} | "
                f"{_md(str(_finding_path(finding)))} | "
                f"{_md(finding.message)} | "
                f"{_md(finding.suggestion or '')} |"
            )
    if result.limitations:
        lines.extend(["", "## Limitations", ""])
        lines.extend(f"- {_md(item)}" for item in result.limitations)
    return "\n".join(lines)


def render_html(result: ScanResult) -> str:
    """Render a self-contained HTML report with client-side filters."""

    data = _result_to_dict(result)
    pages = sorted({finding.page for finding in result.findings if finding.page})
    severity_options = "\n".join(
        f'<option value="{severity}">{severity}</option>'
        for severity in ("ERROR", "WARNING", "INFO")
    )
    page_options = "\n".join(f'<option value="{_h(page)}">{_h(page)}</option>' for page in pages)
    rows = "\n".join(_html_finding_row(finding) for finding in result.findings)
    rows = rows or '<tr><td colspan="6" class="empty">No findings.</td></tr>'
    limitations = "\n".join(f"<li>{_h(item)}</li>" for item in result.limitations)
    limitations_section = (
        f"""
    <section>
      <h2>Limitations</h2>
      <ul>
        {limitations}
      </ul>
    </section>"""
        if result.limitations
        else ""
    )
    summary = result.summary
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PBIP Doctor Report</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f8fa;
      --panel: #ffffff;
      --text: #20242a;
      --muted: #5d6673;
      --border: #d8dde6;
      --error: #b42318;
      --warning: #b54708;
      --info: #175cd3;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }}
    main {{
      width: min(1180px, calc(100% - 32px));
      margin: 32px auto;
    }}
    header, section {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 16px;
    }}
    h1, h2 {{
      margin: 0 0 12px;
      line-height: 1.2;
    }}
    .muted {{ color: var(--muted); }}
    .stats {{
      display: grid;
      gap: 12px;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      margin-top: 16px;
    }}
    .stat {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      background: #fbfcfe;
    }}
    .stat strong {{
      display: block;
      font-size: 1.55rem;
    }}
    .filters {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      align-items: end;
      margin-bottom: 14px;
    }}
    label {{
      display: grid;
      gap: 4px;
      font-size: 0.9rem;
      color: var(--muted);
    }}
    select {{
      min-width: 160px;
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: #ffffff;
      color: var(--text);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
    }}
    th, td {{
      border-bottom: 1px solid var(--border);
      padding: 10px;
      text-align: left;
      vertical-align: top;
      overflow-wrap: anywhere;
    }}
    th {{ color: var(--muted); font-weight: 600; }}
    .severity {{
      display: inline-block;
      min-width: 74px;
      border-radius: 999px;
      padding: 3px 8px;
      color: #ffffff;
      font-size: 0.78rem;
      font-weight: 700;
      text-align: center;
    }}
    .ERROR {{ background: var(--error); }}
    .WARNING {{ background: var(--warning); }}
    .INFO {{ background: var(--info); }}
    .empty {{ text-align: center; color: var(--muted); padding: 28px; }}
    code {{
      background: #eef1f6;
      border-radius: 4px;
      padding: 2px 4px;
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>PBIP Doctor Report</h1>
      <div class="muted">Project root: <code>{_h(str(result.project_root))}</code></div>
      <div class="stats">
        <div class="stat"><span>Errors</span><strong>{summary.errors}</strong></div>
        <div class="stat"><span>Warnings</span><strong>{summary.warnings}</strong></div>
        <div class="stat"><span>Info</span><strong>{summary.infos}</strong></div>
        <div class="stat"><span>Pages</span><strong>{result.inventory.page_count}</strong></div>
        <div class="stat"><span>Visuals</span><strong>{result.inventory.visual_count}</strong></div>
        <div class="stat"><span>Measures</span>
          <strong>{result.inventory.measure_count}</strong></div>
      </div>
    </header>
    <section>
      <h2>Project Overview</h2>
      <p>Project detected: <strong>{'yes' if result.is_project else 'no'}</strong></p>
      <p>Bookmarks: <strong>{result.inventory.bookmark_count}</strong>,
      semantic model tables: <strong>{result.inventory.semantic_model_table_count}</strong>.</p>
      <script type="application/json" id="pbip-doctor-data">
        {_h(json.dumps(data, sort_keys=True))}
      </script>
    </section>
    <section>
      <h2>Findings</h2>
      <div class="filters">
        <label>Severity
          <select id="severity-filter">
            <option value="">All severities</option>
            {severity_options}
          </select>
        </label>
        <label>Page
          <select id="page-filter">
            <option value="">All pages</option>
            {page_options}
          </select>
        </label>
      </div>
      <table>
        <thead>
          <tr>
            <th style="width: 110px;">Severity</th>
            <th style="width: 105px;">Rule</th>
            <th style="width: 130px;">Page</th>
            <th>Path</th>
            <th>Message</th>
            <th>Fix</th>
          </tr>
        </thead>
        <tbody id="findings-body">
          {rows}
        </tbody>
      </table>
    </section>
    {limitations_section}
  </main>
  <script>
    const severityFilter = document.getElementById('severity-filter');
    const pageFilter = document.getElementById('page-filter');
    const rows = Array.from(document.querySelectorAll('#findings-body tr[data-severity]'));
    function applyFilters() {{
      const severity = severityFilter.value;
      const page = pageFilter.value;
      for (const row of rows) {{
        const severityMatch = !severity || row.dataset.severity === severity;
        const pageMatch = !page || row.dataset.page === page;
        row.style.display = severityMatch && pageMatch ? '' : 'none';
      }}
    }}
    severityFilter.addEventListener('change', applyFilters);
    pageFilter.addEventListener('change', applyFilters);
  </script>
</body>
</html>"""


def _result_to_dict(result: ScanResult) -> dict[str, Any]:
    summary = result.summary
    return {
        "schema_version": "1.0",
        "tool": {"name": "PBIP Doctor", "version": __version__},
        "target_path": str(result.target_path),
        "project_root": str(result.project_root),
        "is_project": result.is_project,
        "summary": {
            "errors": summary.errors,
            "warnings": summary.warnings,
            "infos": summary.infos,
        },
        "inventory": {
            "page_count": result.inventory.page_count,
            "visual_count": result.inventory.visual_count,
            "bookmark_count": result.inventory.bookmark_count,
            "semantic_model_table_count": result.inventory.semantic_model_table_count,
            "measure_count": result.inventory.measure_count,
            "data_source_types": result.inventory.data_source_types,
        },
        "findings": [
            {
                "rule_id": finding.rule_id,
                "severity": finding.severity.value,
                "message": finding.message,
                "path": str(finding.location.path) if finding.location else None,
                "line": finding.location.line if finding.location else None,
                "column": finding.location.column if finding.location else None,
                "page": finding.page,
                "suggestion": finding.suggestion,
                "experimental": finding.experimental,
                "details": finding.details,
            }
            for finding in result.findings
        ],
        "limitations": list(result.limitations),
        "json_errors": {str(path): message for path, message in result.json_errors.items()},
    }


def _html_finding_row(finding: Finding) -> str:
    severity = _h(finding.severity.value)
    rule = _h(finding.rule_id + ("*" if finding.experimental else ""))
    page = _h(finding.page or "")
    path = _h(str(_finding_path(finding)))
    message = _h(finding.message)
    suggestion = _h(finding.suggestion or "")
    return (
        f'<tr data-severity="{severity}" data-page="{page}">'
        f'<td><span class="severity {severity}">{severity}</span></td>'
        f"<td>{rule}</td>"
        f"<td>{page}</td>"
        f"<td><code>{path}</code></td>"
        f"<td>{message}</td>"
        f"<td>{suggestion}</td>"
        "</tr>"
    )


def _finding_path(finding: Finding) -> Path | str:
    return finding.location.path if finding.location else "<project>"


def _h(value: str) -> str:
    return html.escape(value, quote=True)


def _md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")
