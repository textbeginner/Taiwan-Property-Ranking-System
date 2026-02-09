# QA/QC Practices

Quality assurance and quality control for property data systems.

## Code Review Checklist

### Functionality
- [ ] Code does what PR description claims
- [ ] Edge cases handled (null, empty, boundary values)
- [ ] Error handling is appropriate
- [ ] No silent failures

### Code Quality
- [ ] Clear, descriptive naming
- [ ] Functions are focused (single responsibility)
- [ ] No code duplication
- [ ] Complexity is reasonable

### Testing
- [ ] Unit tests for new functionality
- [ ] Edge cases tested
- [ ] Integration tests if needed
- [ ] Tests are readable and maintainable

### Security
- [ ] No hardcoded secrets
- [ ] Input validation present
- [ ] SQL queries use parameterization
- [ ] No sensitive data in logs

### Performance
- [ ] No N+1 queries
- [ ] Appropriate use of caching
- [ ] Memory-efficient for large data
- [ ] Rate limiting for external APIs

## Pull Request Template

```markdown
## Summary
<!-- Brief description of changes -->

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Refactoring
- [ ] Documentation
- [ ] Performance improvement

## Changes Made
<!-- List specific changes -->
-
-

## Testing
<!-- How was this tested? -->
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing performed

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No new warnings introduced
```

## Static Analysis

### Ruff (Linting + Formatting)
```toml
# pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # Pyflakes
    "I",    # isort
    "B",    # flake8-bugbear
    "C4",   # flake8-comprehensions
    "UP",   # pyupgrade
    "SIM",  # flake8-simplify
]
ignore = [
    "E501",  # line too long (handled by formatter)
]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101"]  # Allow assert in tests
```

### MyPy (Type Checking)
```toml
# pyproject.toml
[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_ignores = true
disallow_untyped_defs = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false

[[tool.mypy.overrides]]
module = [
    "xgboost.*",
    "lightgbm.*",
    "catboost.*",
]
ignore_missing_imports = true
```

### Bandit (Security)
```toml
# pyproject.toml
[tool.bandit]
exclude_dirs = ["tests", "venv"]
skips = ["B101"]  # Skip assert warning
```

## CI/CD Pipeline

### GitHub Actions
```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          pip install ruff mypy

      - name: Lint with ruff
        run: ruff check .

      - name: Type check with mypy
        run: mypy src/

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          pip install -e ".[dev]"

      - name: Run tests
        run: |
          pytest tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          files: ./coverage.xml

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Security scan
        run: |
          pip install bandit safety
          bandit -r src/
          safety check
```

## Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.3.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies:
          - types-requests
          - pydantic

  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.7
    hooks:
      - id: bandit
        args: [-c, pyproject.toml]

  - repo: https://github.com/commitizen-tools/commitizen
    rev: v3.14.0
    hooks:
      - id: commitizen
```

## Definition of Done

### Feature Complete
- [ ] All acceptance criteria met
- [ ] Code compiles without errors
- [ ] No known bugs
- [ ] Feature flag (if applicable)

### Code Quality
- [ ] Passes all linting checks
- [ ] Type hints complete
- [ ] No new technical debt
- [ ] Refactoring complete

### Testing
- [ ] Unit test coverage >= 80%
- [ ] Integration tests pass
- [ ] Performance requirements met
- [ ] Regression tests pass

### Documentation
- [ ] Code comments where needed
- [ ] README updated
- [ ] API docs updated
- [ ] Changelog updated

### Review
- [ ] Code reviewed by peer
- [ ] Review comments addressed
- [ ] Approved by maintainer

## Quality Metrics

### Code Coverage
```python
# Minimum thresholds
COVERAGE_THRESHOLDS = {
    "overall": 80,
    "core_ml": 85,
    "data_processing": 90,
    "api": 75,
}
```

### Cyclomatic Complexity
```python
# Target: < 10 per function
# Warning: 10-15
# Refactor required: > 15
```

### Technical Debt Tracking
```python
# Track with TODO comments
# TODO(username): Description of debt - ISSUE-123

# Categories:
# - FIXME: Bugs to fix
# - TODO: Improvements to make
# - HACK: Temporary solutions
# - XXX: Problematic code
```

## Incident Response

### Severity Levels
| Level | Description | Response Time |
|-------|-------------|---------------|
| P0 | System down | < 15 min |
| P1 | Major feature broken | < 1 hour |
| P2 | Minor feature broken | < 4 hours |
| P3 | Cosmetic issue | Next sprint |

### Post-Mortem Template
```markdown
## Incident Summary
- **Date**: YYYY-MM-DD
- **Duration**: X hours
- **Severity**: P1

## Impact
<!-- What was affected? -->

## Root Cause
<!-- Why did it happen? -->

## Timeline
<!-- Chronological events -->

## Resolution
<!-- How was it fixed? -->

## Prevention
<!-- How do we prevent recurrence? -->
- [ ] Action item 1
- [ ] Action item 2
```

## Monitoring

### Application Metrics
```python
# Key metrics to track
METRICS = {
    # Scraping
    "scrape_success_rate": "% of successful scrapes",
    "scrape_latency_p95": "95th percentile latency",

    # ML
    "prediction_mae": "Mean absolute error",
    "prediction_latency_p95": "Prediction time",

    # Data
    "data_freshness_hours": "Age of newest data",
    "data_completeness": "% of fields populated",
}
```

### Alerting Rules
```yaml
alerts:
  - name: HighScrapingFailureRate
    condition: scrape_success_rate < 0.95
    severity: warning
    action: page_oncall

  - name: StaleData
    condition: data_freshness_hours > 24
    severity: critical
    action: page_oncall

  - name: HighPredictionError
    condition: prediction_mae > 10
    severity: warning
    action: notify_channel
```

## Related Topics

- `testing-strategies.md` - Test implementation
- `code-quality.md` - Linting configuration
