from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def read_yaml(path: Path) -> dict[str, object]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


def test_action_metadata_has_required_inputs_and_outputs() -> None:
    action = read_yaml(ROOT / "action.yml")

    inputs = action["inputs"]
    outputs = action["outputs"]
    assert isinstance(inputs, dict)
    assert isinstance(outputs, dict)
    for key in (
        "path",
        "config",
        "format",
        "fail-on",
        "upload-sarif",
        "sarif-output",
        "python-version",
    ):
        assert key in inputs
    for key in ("errors", "warnings", "info", "total", "report-path", "sarif-path", "exit-code"):
        assert key in outputs


def test_action_self_test_calls_local_action() -> None:
    workflow = (ROOT / ".github" / "workflows" / "action-test.yml").read_text(encoding="utf-8")

    assert "uses: ./" in workflow
    assert "pbip-doctor scan" not in workflow


def test_example_workflows_use_current_owner() -> None:
    examples = (ROOT / ".github" / "examples").glob("*.yml")

    for path in examples:
        text = path.read_text(encoding="utf-8")
        assert "Adam-pd/pbip-doctor@v0.2.0" in text
        assert "xiaoxuming8" not in text
