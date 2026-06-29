"""Default rule registry."""

from __future__ import annotations

from pbip_doctor.rules.git import LocalCacheTrackedRiskRule, MissingGitignoreRule
from pbip_doctor.rules.pbip import (
    AbsolutePathRule,
    JsonSyntaxRule,
    LocalCacheFileRule,
    MissingProjectRule,
    MissingReferenceRule,
    PathLengthRule,
)
from pbip_doctor.rules.pbir import (
    DuplicatePageNameRule,
    InconsistentPageSizeRule,
    MissingBookmarkTargetRule,
    MissingNavigationTargetRule,
    PageDefinitionRule,
    VisualOutOfBoundsRule,
    VisualOverlapRule,
)
from pbip_doctor.rules.registry import RuleRegistry
from pbip_doctor.rules.tmdl import DuplicateTmdlNameRule, TmdlReadableRule


def build_default_registry() -> RuleRegistry:
    """Return the default registry."""

    registry = RuleRegistry()
    for rule in (
        MissingProjectRule(),
        MissingReferenceRule(),
        JsonSyntaxRule(),
        LocalCacheFileRule(),
        AbsolutePathRule(),
        PathLengthRule(),
        PageDefinitionRule(),
        VisualOutOfBoundsRule(),
        VisualOverlapRule(),
        DuplicatePageNameRule(),
        MissingNavigationTargetRule(),
        MissingBookmarkTargetRule(),
        InconsistentPageSizeRule(),
        TmdlReadableRule(),
        DuplicateTmdlNameRule(),
        MissingGitignoreRule(),
        LocalCacheTrackedRiskRule(),
    ):
        registry.register(rule)
    return registry
