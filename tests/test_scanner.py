from __future__ import annotations

import json
from pathlib import Path

from pbip_doctor.scanner import RuleExecutionConfig, scan_path


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_scan_extracts_inventory_from_synthetic_project(tmp_path: Path) -> None:
    report = tmp_path / "Demo.Report"
    model = tmp_path / "Demo.SemanticModel" / "definition" / "tables"
    write_json(tmp_path / "demo.pbip", {"artifacts": [{"path": "Demo.Report"}]})
    write_json(
        report / "definition.pbir",
        {"datasetReference": {"byPath": {"path": "../Demo.SemanticModel"}}},
    )
    write_json(
        report / "definition" / "pages" / "Page1" / "page.json",
        {"name": "Page1", "displayName": "Overview", "width": 1280, "height": 720},
    )
    write_json(
        report / "definition" / "pages" / "Page1" / "visuals" / "Visual1" / "visual.json",
        {"name": "Visual1", "position": {"x": 10, "y": 20, "width": 300, "height": 200}},
    )
    write_json(
        report / "definition" / "bookmarks" / "Bookmark1.json",
        {"name": "Bookmark1", "targetPage": "Page1"},
    )
    model.mkdir(parents=True)
    (model / "Sales.tmdl").write_text(
        "table Sales\n  measure Revenue = SUM(Sales[Amount])\n",
        encoding="utf-8",
    )

    result = scan_path(tmp_path)

    assert result.is_project is True
    assert result.inventory.page_count == 1
    assert result.inventory.visual_count == 1
    assert result.inventory.bookmark_count == 1
    assert result.inventory.semantic_model_table_count == 1
    assert result.inventory.measure_count == 1
    assert result.references


def test_scan_records_json_errors(tmp_path: Path) -> None:
    (tmp_path / "Demo.Report").mkdir()
    broken = tmp_path / "Demo.Report" / "definition.pbir"
    broken.write_text("{ invalid", encoding="utf-8")

    result = scan_path(tmp_path)

    assert result.is_project is True
    assert result.json_errors == {
        broken: "Expecting property name enclosed in double quotes at line 1, column 3"
    }
    assert result.findings == ()


def test_scan_respects_exclude_patterns(tmp_path: Path) -> None:
    write_json(tmp_path / "demo.pbip", {"artifacts": []})
    ignored = tmp_path / "ignored" / "bad.json"
    ignored.parent.mkdir()
    ignored.write_text("{ invalid", encoding="utf-8")

    result = scan_path(
        tmp_path,
        rule_config=RuleExecutionConfig(exclude=("ignored/**",)),
    )

    assert result.json_errors == {}
