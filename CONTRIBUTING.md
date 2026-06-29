# Contributing

Thanks for considering a contribution to PBIP Doctor.

## Development Setup

```bash
python -m pip install -e ".[dev]"
pre-commit install
```

## Quality Checks

Run these before opening a pull request:

```bash
ruff check .
ruff format --check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## Rule Contributions

Rules should be:

- read-only
- deterministic
- backed by public documentation, public schemas, or explicit file evidence
- tested with synthetic fixtures only
- marked `experimental` when the underlying Power BI structure is not fully reliable

Do not add real customer, employer, course, or copyrighted Power BI files.

## Pull Requests

Please include:

- the problem being solved
- rule IDs affected, if any
- test coverage for new behavior
- documentation updates for user-facing changes

Small, focused PRs are easier to review.

## GitHub Action Changes

Changes to `action.yml` should update `.github/workflows/action-test.yml` and the
example workflows in `.github/examples/`.

Do not add token-dependent behavior unless the permission model and privacy
impact are documented first.
