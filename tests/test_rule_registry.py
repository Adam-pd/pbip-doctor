from __future__ import annotations

from pbip_doctor.models import Finding, RuleMetadata, Severity
from pbip_doctor.rules import RuleContext, RuleRegistry


class ExampleRule:
    metadata = RuleMetadata(
        rule_id="TEST001",
        title="Example rule",
        default_severity=Severity.INFO,
        description="Used to verify the rule registry contract.",
        suggestion="No action required.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        return ()


def test_registry_returns_rules_in_registration_order() -> None:
    registry = RuleRegistry()
    rule = ExampleRule()

    registry.register(rule)

    assert registry.all() == (rule,)
    assert registry.get("TEST001") is rule


def test_registry_rejects_duplicate_rule_ids() -> None:
    registry = RuleRegistry()
    registry.register(ExampleRule())

    try:
        registry.register(ExampleRule())
    except ValueError as exc:
        assert "Duplicate rule id: TEST001" in str(exc)
    else:
        raise AssertionError("duplicate rule id should fail")
