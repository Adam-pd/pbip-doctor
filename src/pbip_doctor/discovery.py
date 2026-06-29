"""Project discovery and file collection."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path

IGNORED_DIRECTORIES = {
    ".git",
    ".hg",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "htmlcov",
    "node_modules",
    "venv",
}

DEFAULT_EXCLUDE_PATTERNS = ("**/.venv/**", "**/node_modules/**", "**/dist/**")


@dataclass(frozen=True, slots=True)
class ProjectDiscovery:
    """Result of locating a Power BI project root."""

    target_path: Path
    project_root: Path
    is_project: bool
    pbip_files: tuple[Path, ...]
    pbir_files: tuple[Path, ...]
    report_dirs: tuple[Path, ...]
    semantic_model_dirs: tuple[Path, ...]
    definition_dirs: tuple[Path, ...]


def discover_project(path: Path) -> ProjectDiscovery:
    """Locate the nearest PBIP/PBIR-like project root for a target path."""

    target_path = path.resolve()
    start = target_path if target_path.is_dir() else target_path.parent
    candidates = (start, *start.parents)
    matches: list[tuple[Path, _Summary]] = []

    for candidate in candidates:
        summary = _summarize(candidate)
        if summary.is_project:
            matches.append((candidate, summary))

    for candidate, summary in matches:
        if summary.pbip_files:
            return _make_discovery(target_path, candidate, summary)

    for candidate, summary in matches:
        if summary.report_dirs or summary.semantic_model_dirs:
            return _make_discovery(target_path, candidate, summary)

    if matches:
        candidate, summary = matches[0]
        return _make_discovery(target_path, candidate, summary)

    summary = _summarize(start)
    return _make_discovery(target_path, start, summary)


def discover_project_roots(
    path: Path,
    *,
    exclude: tuple[str, ...] = DEFAULT_EXCLUDE_PATTERNS,
    follow_symlinks: bool = False,
) -> tuple[ProjectDiscovery, ...]:
    """Find project roots under a parent directory without descending into them."""

    target_path = path.resolve()
    start = target_path if target_path.is_dir() else target_path.parent
    if not start.exists() or not start.is_dir():
        return ()

    patterns = tuple(_normalize_pattern(pattern) for pattern in exclude)
    discoveries: list[ProjectDiscovery] = []
    for current, dir_names, _file_names in os.walk(start, followlinks=follow_symlinks):
        current_path = Path(current)
        kept_dirs = _kept_directory_names(
            current_path,
            dir_names,
            start,
            patterns,
            follow_symlinks=follow_symlinks,
        )
        summary = _summarize(current_path)
        if summary.is_project:
            discoveries.append(_make_discovery(target_path, current_path, summary))
            dir_names[:] = []
            continue
        dir_names[:] = kept_dirs

    return tuple(sorted(discoveries, key=lambda item: str(item.project_root)))


def collect_files(
    root: Path,
    *,
    exclude: tuple[str, ...] = DEFAULT_EXCLUDE_PATTERNS,
    follow_symlinks: bool = False,
) -> tuple[Path, ...]:
    """Collect project files while honoring built-in and configured skips."""

    root = root.resolve()
    patterns = tuple(_normalize_pattern(pattern) for pattern in exclude)
    if root.is_file():
        if root.is_symlink() and not follow_symlinks:
            return ()
        if _is_excluded(root, root.parent, patterns):
            return ()
        return (root,)
    files: list[Path] = []
    for current, dir_names, file_names in os.walk(root, followlinks=follow_symlinks):
        current_path = Path(current)
        dir_names[:] = _kept_directory_names(
            current_path,
            dir_names,
            root,
            patterns,
            follow_symlinks=follow_symlinks,
        )

        for filename in sorted(file_names):
            path = current_path / filename
            if path.is_symlink() and not follow_symlinks:
                continue
            if _is_excluded(path, root, patterns):
                continue
            if path.is_file():
                files.append(path)
    return tuple(sorted(files))


def _kept_directory_names(
    current_path: Path,
    dir_names: list[str],
    root: Path,
    patterns: tuple[str, ...],
    *,
    follow_symlinks: bool,
) -> list[str]:
    kept_dirs: list[str] = []
    for dirname in sorted(dir_names):
        directory = current_path / dirname
        if dirname in IGNORED_DIRECTORIES:
            continue
        if directory.is_symlink() and not follow_symlinks:
            continue
        if _is_excluded(directory, root, patterns):
            continue
        kept_dirs.append(dirname)
    return kept_dirs


def _normalize_pattern(pattern: str) -> str:
    return pattern.replace("\\", "/").strip()


def _is_excluded(path: Path, root: Path, patterns: tuple[str, ...]) -> bool:
    if not patterns:
        return False
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = path.as_posix()
    candidates = (relative, f"{relative}/")
    for pattern in patterns:
        if _matches_any(candidate_patterns=candidates, pattern=pattern):
            return True
        if pattern.startswith("**/") and _matches_any(
            candidate_patterns=candidates,
            pattern=pattern[3:],
        ):
            return True
    return False


def _matches_any(*, candidate_patterns: tuple[str, ...], pattern: str) -> bool:
    return any(fnmatch.fnmatchcase(candidate, pattern) for candidate in candidate_patterns)


@dataclass(frozen=True, slots=True)
class _Summary:
    is_project: bool
    pbip_files: tuple[Path, ...]
    pbir_files: tuple[Path, ...]
    report_dirs: tuple[Path, ...]
    semantic_model_dirs: tuple[Path, ...]
    definition_dirs: tuple[Path, ...]


def _summarize(path: Path) -> _Summary:
    if not path.exists() or not path.is_dir():
        return _Summary(False, (), (), (), (), ())

    pbip_files = tuple(sorted(path.glob("*.pbip")))
    report_dirs = tuple(
        sorted(p for p in path.iterdir() if p.is_dir() and p.name.endswith(".Report"))
    )
    semantic_model_dirs = tuple(
        sorted(p for p in path.iterdir() if p.is_dir() and p.name.endswith(".SemanticModel"))
    )
    direct_pbir = (path / "definition.pbir",) if (path / "definition.pbir").is_file() else ()
    child_pbir = tuple(
        p / "definition.pbir" for p in report_dirs if (p / "definition.pbir").is_file()
    )
    pbir_files = tuple(sorted((*direct_pbir, *child_pbir)))
    direct_definition = (path / "definition",) if (path / "definition").is_dir() else ()
    child_definition = tuple(
        p / "definition"
        for p in (*report_dirs, *semantic_model_dirs)
        if (p / "definition").is_dir()
    )
    definition_dirs = tuple(sorted((*direct_definition, *child_definition)))
    is_project = bool(pbip_files or pbir_files or report_dirs or semantic_model_dirs)
    return _Summary(
        is_project=is_project,
        pbip_files=pbip_files,
        pbir_files=pbir_files,
        report_dirs=report_dirs,
        semantic_model_dirs=semantic_model_dirs,
        definition_dirs=definition_dirs,
    )


def _make_discovery(target_path: Path, project_root: Path, summary: _Summary) -> ProjectDiscovery:
    return ProjectDiscovery(
        target_path=target_path,
        project_root=project_root,
        is_project=summary.is_project,
        pbip_files=summary.pbip_files,
        pbir_files=summary.pbir_files,
        report_dirs=summary.report_dirs,
        semantic_model_dirs=summary.semantic_model_dirs,
        definition_dirs=summary.definition_dirs,
    )
