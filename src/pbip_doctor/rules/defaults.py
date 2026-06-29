"""Default rule registry."""

from __future__ import annotations

from pbip_doctor.rules.registry import RuleRegistry


def build_default_registry() -> RuleRegistry:
    """Return the default registry.

    The first implementation stage wires the scanner and CLI before concrete
    rules are registered. Rule modules are added in the next stage.
    """

    return RuleRegistry()
