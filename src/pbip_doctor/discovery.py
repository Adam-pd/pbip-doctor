"""Project discovery and file collection."""

from __future__ import annotations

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

    for candidate in candidates:
        summary = _summarize(candidate)
        if summary.is_project:
            return ProjectDiscovery(target_path=target_path, project_root=candidate, **_as_kwargs(summary))

    summary = _summarize(start)
    return ProjectDiscovery(target_path=target_path, project_root=start, **_as_kwargs(summary))


def collect_files(root: Path) -> tuple[Path, ...]:
    """Collect project files while keeping cache directories visible to rules."""

    if root.is_file():
        return (root,)
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in IGNORED_DIRECTORIES for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return tuple(sorted(files))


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
    pbir_files = tuple(sorted(path.rglob("definition.pbir")))
    report_dirs = tuple(sorted(p for p in path.iterdir() if p.is_dir() and p.name.endswith(".Report")))
    semantic_model_dirs = tuple(
        sorted(p for p in path.iterdir() if p.is_dir() and p.name.endswith(".SemanticModel"))
    )
    definition_dirs = tuple(sorted(p for p in path.rglob("definition") if p.is_dir()))
    is_project = bool(pbip_files or pbir_files or report_dirs or semantic_model_dirs)
    return _Summary(
        is_project=is_project,
        pbip_files=pbip_files,
        pbir_files=pbir_files,
        report_dirs=report_dirs,
        semantic_model_dirs=semantic_model_dirs,
        definition_dirs=definition_dirs,
    )


def _as_kwargs(summary: _Summary) -> dict[str, object]:
    return {
        "is_project": summary.is_project,
        "pbip_files": summary.pbip_files,
        "pbir_files": summary.pbir_files,
        "report_dirs": summary.report_dirs,
        "semantic_model_dirs": summary.semantic_model_dirs,
        "definition_dirs": summary.definition_dirs,
    }
