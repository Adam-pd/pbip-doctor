"""PBIR report rules."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

from pbip_doctor.models import Finding, PageInfo, RuleMetadata, RuleStatus, Severity, VisualInfo
from pbip_doctor.rules.base import RuleContext
from pbip_doctor.rules.common import make_finding


class PageDefinitionRule:
    metadata = RuleMetadata(
        rule_id="PBIR001",
        title="Page definition missing or unreadable",
        default_severity=Severity.ERROR,
        description="A report appears to exist, but no readable PBIR page definition was found.",
        suggestion="Ensure the report has a definition/pages folder with page.json files.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        has_report = any(path.name == "definition.pbir" for path in context.files) or any(
            part.endswith(".Report") for path in context.files for part in path.parts
        )
        if not has_report:
            return ()
        findings: list[Finding] = []
        page_errors = [
            path
            for path in context.json_errors
            if path.name == "page.json" or path.name == "pages.json"
        ]
        for path in page_errors:
            findings.append(
                make_finding(
                    self.metadata,
                    "Page definition exists but could not be parsed as JSON.",
                    context,
                    path,
                )
            )
        if not context.pages:
            findings.append(
                make_finding(
                    self.metadata,
                    "No readable PBIR page definitions were found.",
                    context,
                    context.project_root,
                )
            )
        return tuple(findings)


class VisualOutOfBoundsRule:
    metadata = RuleMetadata(
        rule_id="PBIR002",
        title="Visual object is outside the page boundary",
        default_severity=Severity.WARNING,
        description="A visual has coordinates or dimensions that place it outside its page.",
        suggestion="Move or resize the visual so it fits within the page canvas.",
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        pages = _pages_by_name(context.pages)
        findings: list[Finding] = []
        for visual in context.visuals:
            page = pages.get(visual.page_name or "")
            if page is None or not _has_layout(visual) or page.width is None or page.height is None:
                continue
            assert visual.x is not None
            assert visual.y is not None
            assert visual.width is not None
            assert visual.height is not None
            outside_page = (
                visual.x < 0
                or visual.y < 0
                or visual.x + visual.width > page.width
                or visual.y + visual.height > page.height
            )
            if outside_page:
                findings.append(
                    make_finding(
                        self.metadata,
                        f"Visual '{visual.name}' extends outside page '{page.name}'.",
                        context,
                        visual.path,
                        page=page.name,
                        details={
                            "visual": visual.name,
                            "page_width": page.width,
                            "page_height": page.height,
                            "x": visual.x,
                            "y": visual.y,
                            "width": visual.width,
                            "height": visual.height,
                        },
                    )
                )
        return tuple(findings)


class VisualOverlapRule:
    metadata = RuleMetadata(
        rule_id="PBIR003",
        title="Visual objects have large overlap",
        default_severity=Severity.WARNING,
        description="Two visuals overlap by a large share of the smaller visual area.",
        suggestion="Adjust visual positions or layer intentionally with clear design rationale.",
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        by_page: dict[str, list[VisualInfo]] = defaultdict(list)
        options = context.rule_options.get(self.metadata.rule_id, {})
        threshold = _float_option(options, "overlap_threshold", 0.5)
        for visual in context.visuals:
            if visual.page_name and _has_layout(visual):
                by_page[visual.page_name].append(visual)
        findings: list[Finding] = []
        for page_name, visuals in by_page.items():
            for left, right in combinations(visuals, 2):
                overlap_ratio = _overlap_ratio(left, right)
                if overlap_ratio >= threshold:
                    findings.append(
                        make_finding(
                            self.metadata,
                            (
                                f"Visuals '{left.name}' and '{right.name}' "
                                f"overlap by {overlap_ratio:.0%}."
                            ),
                            context,
                            left.path,
                            page=page_name,
                            details={
                                "left_visual": left.name,
                                "right_visual": right.name,
                                "overlap_ratio": round(overlap_ratio, 4),
                            },
                        )
                    )
        return tuple(findings)


class DuplicatePageNameRule:
    metadata = RuleMetadata(
        rule_id="PBIR004",
        title="Duplicate page name or display name",
        default_severity=Severity.WARNING,
        description="Duplicate page identifiers make navigation, bookmarks, and reviews ambiguous.",
        suggestion="Give every page a unique internal name and display name.",
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        findings.extend(_duplicate_page_findings(self.metadata, context, "name"))
        findings.extend(_duplicate_page_findings(self.metadata, context, "display_name"))
        return tuple(findings)


class MissingNavigationTargetRule:
    metadata = RuleMetadata(
        rule_id="PBIR005",
        title="Navigation target page does not exist",
        default_severity=Severity.WARNING,
        description="A detected page navigation target does not match a known page.",
        suggestion="Update the navigation action to point at an existing page.",
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        valid_pages = _valid_page_names(context.pages)
        findings: list[Finding] = []
        for target in context.navigation_targets:
            if target.target_page not in valid_pages:
                findings.append(
                    make_finding(
                        self.metadata,
                        f"Navigation target page '{target.target_page}' does not exist.",
                        context,
                        target.path,
                        page=target.source_page,
                        details={
                            "target_page": target.target_page,
                            "source_visual": target.source_visual,
                        },
                    )
                )
        return tuple(findings)


class MissingBookmarkTargetRule:
    metadata = RuleMetadata(
        rule_id="PBIR006",
        title="Bookmark target does not exist",
        default_severity=Severity.WARNING,
        description="A detected bookmark target does not match a known page.",
        suggestion="Update or recreate the bookmark so it references an existing page.",
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        valid_pages = _valid_page_names(context.pages)
        findings: list[Finding] = []
        for bookmark in context.bookmarks:
            if bookmark.target_page and bookmark.target_page not in valid_pages:
                findings.append(
                    make_finding(
                        self.metadata,
                        (
                            f"Bookmark '{bookmark.name}' references missing page "
                            f"'{bookmark.target_page}'."
                        ),
                        context,
                        bookmark.path,
                        details={"bookmark": bookmark.name, "target_page": bookmark.target_page},
                    )
                )
        return tuple(findings)


class InconsistentPageSizeRule:
    metadata = RuleMetadata(
        rule_id="PBIR007",
        title="Page sizes are inconsistent",
        default_severity=Severity.WARNING,
        description="Pages in the same report use clearly different canvas dimensions.",
        suggestion="Use a consistent report page size unless the variation is intentional.",
        status=RuleStatus.EXPERIMENTAL,
    )

    def check(self, context: RuleContext) -> tuple[Finding, ...]:
        sized_pages = [
            page for page in context.pages if page.width is not None and page.height is not None
        ]
        if len(sized_pages) < 2:
            return ()
        size_counts = Counter((page.width, page.height) for page in sized_pages)
        baseline_width, baseline_height = size_counts.most_common(1)[0][0]
        findings: list[Finding] = []
        for page in sized_pages:
            assert page.width is not None
            assert page.height is not None
            width_delta = abs(page.width - baseline_width) / baseline_width if baseline_width else 0
            height_delta = (
                abs(page.height - baseline_height) / baseline_height if baseline_height else 0
            )
            if width_delta > 0.05 or height_delta > 0.05:
                findings.append(
                    make_finding(
                        self.metadata,
                        f"Page '{page.name}' size {page.width:g}x{page.height:g} differs from "
                        f"common size {baseline_width:g}x{baseline_height:g}.",
                        context,
                        page.path,
                        page=page.name,
                        details={
                            "width": page.width,
                            "height": page.height,
                            "baseline_width": baseline_width,
                            "baseline_height": baseline_height,
                        },
                    )
                )
        return tuple(findings)


def _pages_by_name(pages: tuple[PageInfo, ...]) -> dict[str, PageInfo]:
    mapping: dict[str, PageInfo] = {}
    for page in pages:
        mapping[page.name] = page
        if page.display_name:
            mapping[page.display_name] = page
    return mapping


def _valid_page_names(pages: tuple[PageInfo, ...]) -> set[str]:
    names: set[str] = set()
    for page in pages:
        names.add(page.name)
        if page.display_name:
            names.add(page.display_name)
    return names


def _float_option(options: dict[str, object], key: str, default: float) -> float:
    value = options.get(key, default)
    return value if isinstance(value, float | int) and not isinstance(value, bool) else default


def _has_layout(visual: VisualInfo) -> bool:
    return all(
        value is not None
        for value in (visual.x, visual.y, visual.width, visual.height)
    )


def _overlap_ratio(left: VisualInfo, right: VisualInfo) -> float:
    assert left.x is not None
    assert left.y is not None
    assert left.width is not None
    assert left.height is not None
    assert right.x is not None
    assert right.y is not None
    assert right.width is not None
    assert right.height is not None
    x_overlap = max(0.0, min(left.x + left.width, right.x + right.width) - max(left.x, right.x))
    y_overlap = max(0.0, min(left.y + left.height, right.y + right.height) - max(left.y, right.y))
    overlap_area = x_overlap * y_overlap
    if overlap_area == 0:
        return 0.0
    left_area = left.width * left.height
    right_area = right.width * right.height
    smaller_area = min(left_area, right_area)
    if smaller_area <= 0:
        return 0.0
    return overlap_area / smaller_area


def _duplicate_page_findings(
    metadata: RuleMetadata,
    context: RuleContext,
    attr: str,
) -> list[Finding]:
    by_value: dict[str, list[PageInfo]] = defaultdict(list)
    for page in context.pages:
        value = getattr(page, attr)
        if isinstance(value, str) and value:
            by_value[value.casefold()].append(page)
    findings: list[Finding] = []
    for pages in by_value.values():
        if len(pages) < 2:
            continue
        value = getattr(pages[0], attr)
        for page in pages:
            findings.append(
                make_finding(
                    metadata,
                    f"Duplicate page {attr.replace('_', ' ')} '{value}'.",
                    context,
                    page.path,
                    page=page.name,
                    details={"duplicate_value": value, "field": attr},
                )
            )
    return findings
