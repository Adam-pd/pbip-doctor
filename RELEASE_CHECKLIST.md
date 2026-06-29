# Release Checklist

Use this checklist before publishing a GitHub or PyPI release.

## Before Release

- Confirm `CHANGELOG.md` is updated.
- Confirm release notes exist in `docs/releases/`.
- Confirm `README.md` and `README.zh-CN.md` describe the same user-facing
  behavior.
- Run `python -m pip install -e .`.
- Run `pbip-doctor version`.
- Run `pbip-doctor init` in a temporary directory.
- Run `pbip-doctor config validate`.
- Run `pbip-doctor scan examples/healthy-project`.
- Run `pbip-doctor scan examples/broken-navigation --format sarif --output report.sarif`.
- Run `ruff check .`.
- Run `ruff format --check .`.
- Run `mypy src`.
- Run `pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80`.
- Run `pre-commit run --all-files`.
- Run `python -m build`.
- Run `twine check dist/*`.
- Inspect generated artifacts in `dist/`.
- Test installation in a clean virtual environment.
- Confirm no real Power BI project data is included.
- Remove generated local reports before committing.

## GitHub Release

- Tag the release, for example `v0.2.0`.
- Paste English and Chinese release notes.
- Attach built distributions only after local verification.

## PyPI Release

- Follow `publish_to_pypi.md`.
- Do not publish from an unclean working tree.
