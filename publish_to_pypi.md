# Manual PyPI Publishing

PBIP Doctor should be published manually by a maintainer. Do not publish from CI
until the project has explicit release automation and trusted publishing
configured.

## 1. Prepare

```bash
python -m pip install --upgrade build twine
ruff check .
ruff format --check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## 2. Build

```bash
python -m build
twine check dist/*
```

## 3. Test Install Locally

Create a clean virtual environment and install the wheel:

```bash
python -m venv .venv-release-test
.venv-release-test\Scripts\python -m pip install dist\pbip_doctor-0.2.0-py3-none-any.whl
.venv-release-test\Scripts\pbip-doctor version
```

Use the equivalent `bin/python` and `bin/pbip-doctor` paths on macOS/Linux.

## 4. Publish

Only run this after a maintainer explicitly approves the release:

```bash
twine upload dist/*
```

Confirm the package page, installation command, and project links after upload.
