# Code Quality

Linting, formatting, and type checking configuration for Python projects.

## Tool Overview

| Tool | Purpose | Speed |
|------|---------|-------|
| Ruff | Linting + Formatting | Very Fast |
| Black | Formatting | Fast |
| isort | Import sorting | Fast |
| MyPy | Static type checking | Slow |
| Pylint | Deep linting | Slow |

**Recommended Stack**: Ruff (linting + formatting) + MyPy (type checking)

## Ruff Configuration

```toml
# pyproject.toml
[tool.ruff]
# Same as Black
line-length = 100
target-version = "py311"

# Exclude
exclude = [
    ".git",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    ".eggs",
]

[tool.ruff.lint]
select = [
    # Pyflakes
    "F",
    # pycodestyle
    "E", "W",
    # isort
    "I",
    # pep8-naming
    "N",
    # flake8-bugbear
    "B",
    # flake8-comprehensions
    "C4",
    # flake8-simplify
    "SIM",
    # pyupgrade
    "UP",
    # flake8-annotations
    "ANN",
    # flake8-async
    "ASYNC",
    # flake8-bandit (security)
    "S",
    # flake8-blind-except
    "BLE",
    # flake8-boolean-trap
    "FBT",
    # flake8-debugger
    "T10",
    # flake8-pie
    "PIE",
    # flake8-pytest-style
    "PT",
    # flake8-return
    "RET",
    # Ruff-specific
    "RUF",
]

ignore = [
    "E501",     # Line too long (formatter handles)
    "ANN101",   # Missing self type annotation
    "ANN102",   # Missing cls type annotation
    "S101",     # Use of assert (OK in tests)
]

# Allow autofix for all enabled rules
fixable = ["ALL"]
unfixable = []

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101", "ANN"]
"scripts/*" = ["T20"]  # Allow print

[tool.ruff.lint.isort]
known-first-party = ["src"]
force-single-line = false
lines-after-imports = 2

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
skip-magic-trailing-comma = false
line-ending = "auto"
```

## MyPy Configuration

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.11"

# Strict mode options
warn_return_any = true
warn_unused_ignores = true
warn_redundant_casts = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
strict_equality = true

# Output
show_error_codes = true
show_column_numbers = true
pretty = true

# Plugins
plugins = [
    "pydantic.mypy",
]

# Per-module overrides
[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false
disallow_incomplete_defs = false

[[tool.mypy.overrides]]
module = [
    "xgboost.*",
    "lightgbm.*",
    "catboost.*",
    "sklearn.*",
    "scipy.*",
    "pandas.*",
    "numpy.*",
]
ignore_missing_imports = true

[tool.pydantic-mypy]
init_forbid_extra = true
init_typed = true
warn_required_dynamic_aliases = true
```

## Common Patterns

### Type Hints for Data Science

```python
from typing import TypeAlias
import numpy as np
import pandas as pd
from numpy.typing import NDArray

# Type aliases
FloatArray: TypeAlias = NDArray[np.floating]
IntArray: TypeAlias = NDArray[np.integer]
DataFrame: TypeAlias = pd.DataFrame
Series: TypeAlias = pd.Series


def train_model(
    X: FloatArray,
    y: FloatArray,
    *,
    learning_rate: float = 0.1,
) -> tuple[object, float]:
    """Train model with typed arrays."""
    ...


def process_dataframe(
    df: DataFrame,
    columns: list[str],
) -> DataFrame:
    """Process DataFrame with type hints."""
    ...
```

### Protocol Types

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Predictor(Protocol):
    """Protocol for ML models."""

    def fit(self, X: FloatArray, y: FloatArray) -> "Predictor":
        ...

    def predict(self, X: FloatArray) -> FloatArray:
        ...


def train_and_evaluate(
    model: Predictor,
    X_train: FloatArray,
    y_train: FloatArray,
    X_test: FloatArray,
    y_test: FloatArray,
) -> float:
    """Train any model implementing Predictor protocol."""
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    return calculate_mae(predictions, y_test)
```

### Generics

```python
from typing import TypeVar, Generic

T = TypeVar("T")

class Repository(Generic[T]):
    """Generic repository pattern."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def get(self, id: str) -> T | None:
        ...

    def save(self, item: T) -> None:
        ...

    def list_all(self, limit: int = 100) -> list[T]:
        ...


# Usage
listing_repo: Repository[PropertyListing] = Repository(db)
```

## Code Organization

### Module Structure
```
src/
├── __init__.py
├── py.typed              # PEP 561 marker
├── config.py             # Settings with Pydantic
├── constants.py          # Global constants
├── types.py              # Type aliases and protocols
├── exceptions.py         # Custom exceptions
├── utils/
│   ├── __init__.py
│   ├── price.py
│   └── date.py
├── data_collection/
│   ├── __init__.py
│   ├── scraper.py
│   └── lvr_processor.py
├── ml/
│   ├── __init__.py
│   ├── ensemble.py
│   └── kernel.py
└── api/
    ├── __init__.py
    ├── main.py
    └── routers/
```

### Import Organization

```python
# Standard library
from __future__ import annotations
import asyncio
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

# Third party
import numpy as np
import pandas as pd
from pydantic import BaseModel

# Local
from src.config import Settings
from src.ml.ensemble import StackingEnsemble
from src.utils.price import calculate_price_per_ping

if TYPE_CHECKING:
    # Import-time only (for type hints)
    from src.database import Database
```

## Docstring Format

```python
def calculate_price_prediction(
    listing: PropertyListing,
    *,
    scopes: list[str] | None = None,
    include_ci: bool = True,
) -> PredictionResult:
    """
    Calculate price prediction across multiple scopes.

    Uses stacking ensemble for ML prediction and Nadaraya-Watson
    kernel regression for local predictions.

    Args:
        listing: Property listing to predict.
        scopes: Prediction scopes to include. If None, uses all available.
        include_ci: Whether to calculate confidence intervals.

    Returns:
        PredictionResult with point estimates and optional CIs.

    Raises:
        InsufficientDataError: If not enough comparable transactions.
        ValidationError: If listing data is invalid.

    Example:
        >>> listing = PropertyListing(address="...", area_ping=30)
        >>> result = calculate_price_prediction(listing)
        >>> print(f"Predicted: {result.composite_prediction:.1f} 萬/坪")
    """
    ...
```

## Pre-commit Configuration

```yaml
# .pre-commit-config.yaml
default_language_version:
  python: python3.11

repos:
  # Ruff (linting + formatting)
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.3.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format

  # MyPy
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies:
          - pydantic
          - types-requests

  # Security
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.7
    hooks:
      - id: bandit
        args: [-c, pyproject.toml]
        exclude: tests/

  # Conventional commits
  - repo: https://github.com/commitizen-tools/commitizen
    rev: v3.14.0
    hooks:
      - id: commitizen
        stages: [commit-msg]

  # General checks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict
```

## IDE Integration

### VS Code Settings
```json
// .vscode/settings.json
{
    "[python]": {
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.fixAll": "explicit",
            "source.organizeImports": "explicit"
        },
        "editor.defaultFormatter": "charliermarsh.ruff"
    },
    "python.analysis.typeCheckingMode": "basic",
    "python.analysis.diagnosticSeverityOverrides": {
        "reportMissingImports": "error"
    },
    "ruff.lint.args": ["--config=pyproject.toml"],
    "mypy-type-checker.args": ["--config-file=pyproject.toml"]
}
```

### PyCharm Settings

1. Enable Ruff: Settings → Tools → Ruff → Enable
2. Enable MyPy: Settings → Tools → MyPy → Enable
3. Set Black as formatter: Settings → Tools → Black

## Metrics and Thresholds

```python
# Quality gates
THRESHOLDS = {
    "test_coverage": 80,           # Minimum %
    "cyclomatic_complexity": 10,   # Max per function
    "cognitive_complexity": 15,    # Max per function
    "maintainability_index": 20,   # Min (higher = better)
    "lines_per_function": 50,      # Max
    "arguments_per_function": 5,   # Max
}
```

## Related Topics

- `testing-strategies.md` - Test coverage
- `qa-qc-practices.md` - CI/CD integration
