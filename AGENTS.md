# Agent Instructions

This repository may be edited by coding agents.

## Ground Rules

- Keep PBIP Doctor read-only by default.
- Do not add real Power BI customer files, employer data, coursework, or
  copyrighted samples.
- Do not implement PBIX parsing.
- Do not infer undocumented Power BI structures as facts.
- Mark uncertain layout/navigation/bookmark checks as experimental.
- Add or update tests for every behavior change.

## Quality Commands

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## Documentation

User-facing changes should update both `README.md` and `README.zh-CN.md` when
relevant.
