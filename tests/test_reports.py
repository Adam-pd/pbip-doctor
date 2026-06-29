from __future__ import annotations

import json

from pbip_doctor.reports import render_html, render_json, render_markdown
from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import scan_path


def test_json_report_has_stable_top_level_shape(tmp_path) -> None:
    result = scan_path(tmp_path, build_default_registry())
    payload = json.loads(render_json(result))

    assert payload["schema_version"] == "1.0"
    assert set(payload) >= {
        "tool",
        "target_path",
        "project_root",
        "summary",
        "inventory",
        "findings",
    }
    assert payload["summary"]["errors"] == 1


def test_markdown_report_is_github_friendly(tmp_path) -> None:
    result = scan_path(tmp_path, build_default_registry())
    markdown = render_markdown(result)

    assert "# PBIP Doctor Report" in markdown
    assert "| Severity | Rule | Page | Path | Message | Suggestion |" in markdown


def test_html_report_is_self_contained_and_filterable(tmp_path) -> None:
    result = scan_path(tmp_path, build_default_registry())
    rendered = render_html(result)

    assert "<!doctype html>" in rendered
    assert "severity-filter" in rendered
    assert "page-filter" in rendered
    assert "https://cdn" not in rendered
