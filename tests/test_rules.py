from __future__ import annotations

import json
from pathlib import Path

from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import scan_path


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def make_project(root: Path) -> None:
    write_json(root / "demo.pbip", {"artifacts": [{"path": "Demo.Report"}]})
    write_json(root / ".gitignore", {"note": "not a real gitignore but exists for tests"})
    write_json(root / "Demo.Report" / "definition.pbir", {"version": "1.0"})
    write_json(
        root / "Demo.Report" / "definition" / "pages" / "Page1" / "page.json",
        {"name": "Page1", "width": 100, "height": 100},
    )


def rule_ids_for(path: Path) -> set[str]:
    return {finding.rule_id for finding in scan_path(path, build_default_registry()).findings}


def test_missing_project_rule_reports_error(tmp_path: Path) -> None:
    result = scan_path(tmp_path, build_default_registry())

    assert result.summary.errors == 1
    assert rule_ids_for(tmp_path) == {"PBIP001", "GIT001"}


def test_json_syntax_rule_reports_invalid_json(tmp_path: Path) -> None:
    (tmp_path / "Demo.Report").mkdir()
    (tmp_path / "Demo.Report" / "definition.pbir").write_text("{ invalid", encoding="utf-8")

    assert "PBIP003" in rule_ids_for(tmp_path)


def test_pbir_layout_rules_detect_out_of_bounds_and_overlap(tmp_path: Path) -> None:
    make_project(tmp_path)
    visual_root = tmp_path / "Demo.Report" / "definition" / "pages" / "Page1" / "visuals"
    write_json(
        visual_root / "A" / "visual.json",
        {"name": "A", "position": {"x": 10, "y": 10, "width": 80, "height": 80}},
    )
    write_json(
        visual_root / "B" / "visual.json",
        {"name": "B", "position": {"x": 20, "y": 20, "width": 90, "height": 90}},
    )

    ids = rule_ids_for(tmp_path)

    assert "PBIR002" in ids
    assert "PBIR003" in ids


def test_tmdl_duplicate_names_are_reported(tmp_path: Path) -> None:
    make_project(tmp_path)
    table_dir = tmp_path / "Demo.SemanticModel" / "definition" / "tables"
    table_dir.mkdir(parents=True)
    (table_dir / "Sales.tmdl").write_text("table Sales\n  measure Revenue = 1\n", encoding="utf-8")
    (table_dir / "SalesCopy.tmdl").write_text(
        "table Sales\n  measure Revenue = 2\n",
        encoding="utf-8",
    )

    assert "TMDL002" in rule_ids_for(tmp_path)
