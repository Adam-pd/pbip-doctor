from __future__ import annotations

from pathlib import Path

from pbip_doctor.rules.defaults import build_default_registry
from pbip_doctor.scanner import scan_path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def scan_example(name: str):
    return scan_path(EXAMPLES / name, build_default_registry())


def test_healthy_example_has_no_findings() -> None:
    result = scan_example("healthy-project")

    assert result.findings == ()
    assert result.inventory.page_count == 1
    assert result.inventory.visual_count == 2
    assert result.inventory.bookmark_count == 1
    assert result.inventory.semantic_model_table_count == 1
    assert result.inventory.measure_count == 1


def test_broken_navigation_example_reports_missing_target() -> None:
    result = scan_example("broken-navigation")

    assert {finding.rule_id for finding in result.findings} == {"PBIR005"}


def test_overlapping_visuals_example_reports_overlap_only() -> None:
    result = scan_example("overlapping-visuals")

    assert {finding.rule_id for finding in result.findings} == {"PBIR003"}


def test_missing_reference_example_reports_missing_reference() -> None:
    result = scan_example("missing-reference")

    assert {finding.rule_id for finding in result.findings} == {"PBIP002"}
    assert result.summary.errors == 1


def test_invalid_json_example_reports_json_and_page_errors() -> None:
    result = scan_example("invalid-json")

    assert {finding.rule_id for finding in result.findings} == {"PBIP003", "PBIR001"}
    assert result.summary.errors == 2
