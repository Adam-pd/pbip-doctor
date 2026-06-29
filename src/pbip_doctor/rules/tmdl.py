"""TMDL semantic model rules."""

from __future__ import annotations

from collections import defaultdict

from pbip_doctor.models import Finding, RuleMetadata, Severity
from pbip_doctor.rules.base import RuleContext
from pbip_doctor.rules.common import make_finding


class TmdlReadableRule:
    metadata = RuleMetadata(
        rule_id="TMDL001",
        title="TMDL file cannot be read",
        default_severity=Severity.ERROR,
        description="A TMDL file is not readable as UTF-8 text.",
        suggestion="Save TMDL files as UTF-8 text and avoid binary or corrupt content.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for path in context.files:
            if path.suffix.lower() != ".tmdl":
                continue
            try:
                path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError as exc:
                findings.append(
                    make_finding(
                        self.metadata,
                        f"TMDL file cannot be read as UTF-8: {exc}",
                        context,
                        path,
                    )
                )
        return tuple(findings)


class DuplicateTmdlNameRule:
    metadata = RuleMetadata(
        rule_id="TMDL002",
        title="Duplicate TMDL table or measure name",
        default_severity=Severity.ERROR,
        description="Duplicate table or measure names can make model metadata ambiguous.",
        suggestion="Rename duplicate tables or measures so each object name is unique.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        by_name: dict[tuple[str, str], list[object]] = defaultdict(list)
        for item in context.tmdl_objects:
            by_name[(item.kind, item.name.casefold())].append(item)
        findings: list[Finding] = []
        for (kind, _name), items in by_name.items():
            if len(items) < 2:
                continue
            display_name = items[0].name  # type: ignore[attr-defined]
            for item in items:
                findings.append(
                    make_finding(
                        self.metadata,
                        f"Duplicate TMDL {kind} name '{display_name}'.",
                        context,
                        item.path,  # type: ignore[attr-defined]
                        details={"kind": kind, "name": display_name},
                    )
                )
        return tuple(findings)
