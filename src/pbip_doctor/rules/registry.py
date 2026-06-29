"""Rule registration and lookup."""

from __future__ import annotations

from dataclasses import dataclass, field

from pbip_doctor.rules.base import Rule


@dataclass(slots=True)
class RuleRegistry:
    """Container for stateless rules."""

    _rules: list[Rule] = field(default_factory=list)

    def register(self, rule: Rule) -> None:
        """Register a rule by its metadata id."""

        rule_id = rule.metadata.rule_id
        if any(existing.metadata.rule_id == rule_id for existing in self._rules):
            msg = f"Duplicate rule id: {rule_id}"
            raise ValueError(msg)
        self._rules.append(rule)

    def all(self) -> tuple[Rule, ...]:
        """Return all rules in registration order."""

        return tuple(self._rules)

    def get(self, rule_id: str) -> Rule | None:
        """Return a rule by id, or None when it is not registered."""

        for rule in self._rules:
            if rule.metadata.rule_id == rule_id:
                return rule
        return None

