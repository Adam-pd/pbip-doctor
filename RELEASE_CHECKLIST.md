# Release Checklist

Use this checklist before publishing a GitHub or PyPI release.

## Before Release

- Confirm `CHANGELOG.md` is updated.
- Confirm release notes exist in `docs/releases/`.
- Run `ruff check .`.
- Run `mypy src`.
- Run `pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80`.
- Run `python -m build`.
- Inspect generated artifacts in `dist/`.
- Test installation in a clean virtual environment.
- Run `pbip-doctor scan examples/healthy-project`.
- Confirm no real Power BI project data is included.

## GitHub Release

- Tag the release, for example `v0.1.0`.
- Paste English and Chinese release notes.
- Attach built distributions only after local verification.

## PyPI Release

- Follow `publish_to_pypi.md`.
- Do not publish from an unclean working tree.
