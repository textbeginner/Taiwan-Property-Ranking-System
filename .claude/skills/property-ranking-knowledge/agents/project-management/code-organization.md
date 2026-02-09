# Code Organization

Project structure and module organization for maintainability.

## Project Structure

```
taiwan-property-ranking/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── constants.py           # Global constants (PING_TO_SQM, etc.)
│   ├── types.py               # Type definitions
│   ├── exceptions.py          # Custom exceptions
│   │
│   ├── data_collection/
│   │   ├── __init__.py
│   │   ├── scraper_591/
│   │   │   ├── __init__.py
│   │   │   ├── client.py      # HTTP client
│   │   │   ├── parser.py      # Response parsing
│   │   │   ├── rate_limiter.py
│   │   │   └── models.py      # Pydantic models
│   │   └── lvr_processor/
│   │       ├── __init__.py
│   │       ├── loader.py      # CSV loading
│   │       ├── transformer.py # Data cleaning
│   │       └── filter.py      # LvrFilter
│   │
│   ├── ml/
│   │   ├── __init__.py
│   │   ├── ensemble/
│   │   │   ├── __init__.py
│   │   │   ├── stacking.py    # Main ensemble
│   │   │   ├── base_models.py # XGBoost, LightGBM, CatBoost
│   │   │   └── meta_learner.py
│   │   ├── kernel/
│   │   │   ├── __init__.py
│   │   │   ├── estimator.py   # MultiScopeEstimator
│   │   │   ├── kernels.py     # Kernel functions
│   │   │   └── bandwidth.py   # Bandwidth selection
│   │   ├── bayesian/
│   │   │   ├── __init__.py
│   │   │   ├── prior.py
│   │   │   ├── posterior.py
│   │   │   └── calibration.py
│   │   └── features/
│   │       ├── __init__.py
│   │       ├── engineering.py
│   │       └── selection.py
│   │
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── bargaining.py      # Bargaining rate estimation
│   │   ├── bidding.py         # Bidding strategy
│   │   └── investment.py      # ROI calculations
│   │
│   ├── ranking/
│   │   ├── __init__.py
│   │   ├── scorer.py          # Composite scoring
│   │   ├── consistency.py     # Consistency detection
│   │   └── ranker.py          # Main ranking logic
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── models.py          # SQLAlchemy models
│   │   └── repositories.py    # Data access
│   │
│   └── api/
│       ├── __init__.py
│       ├── main.py            # FastAPI app
│       ├── dependencies.py
│       ├── routers/
│       │   ├── predictions.py
│       │   ├── rankings.py
│       │   └── listings.py
│       └── schemas/
│           ├── requests.py
│           └── responses.py
│
├── tests/
│   ├── conftest.py            # Shared fixtures
│   ├── unit/
│   │   ├── test_transformer.py
│   │   ├── test_kernels.py
│   │   └── test_scorer.py
│   ├── integration/
│   │   ├── test_pipeline.py
│   │   └── test_api.py
│   └── fixtures/
│       ├── sample_transactions.csv
│       └── sample_listings.json
│
├── data/
│   ├── raw/                   # Raw downloaded data
│   │   └── lvr/
│   ├── processed/             # Cleaned data
│   └── models/                # Trained models
│
├── scripts/
│   ├── scrape_591.py
│   ├── train_models.py
│   └── generate_report.py
│
├── docs/
│   ├── architecture/
│   └── api/
│
├── PROJECT_KNOWLEDGE_BASE.md
├── CLAUDE.md
├── README.md
├── pyproject.toml
└── requirements.txt
```

## Module Organization

### Layered Architecture
```
┌─────────────────────────────────────────┐
│              API Layer                   │
│  (FastAPI routes, request/response)      │
├─────────────────────────────────────────┤
│            Service Layer                 │
│  (Business logic, orchestration)         │
├─────────────────────────────────────────┤
│            Domain Layer                  │
│  (ML models, ranking, analysis)          │
├─────────────────────────────────────────┤
│         Infrastructure Layer             │
│  (Database, external APIs, caching)      │
└─────────────────────────────────────────┘
```

### Dependency Direction
```python
# api/ → services/ → domain/ → infrastructure/
# Never reverse: domain should not import from api

# GOOD
from src.ml.ensemble import StackingEnsemble
from src.database.repositories import TransactionRepository

# BAD - domain importing from api
from src.api.schemas import PredictionRequest  # DON'T
```

## Naming Conventions

### Files
```
module_name.py          # lowercase_with_underscores
test_module_name.py     # test_ prefix
_private_module.py      # _ prefix for internal
```

### Classes
```python
class StackingEnsemble:        # PascalCase
class MultiScopeEstimator:     # Descriptive
class PropertyListing:         # Noun

class ScraperError(Exception): # Exception suffix
```

### Functions
```python
def calculate_price_per_ping():  # verb_noun
def estimate_with_ci():          # descriptive
def _private_helper():           # _ prefix

# Avoid
def process():                   # too vague
def doTheThing():               # camelCase
```

### Variables
```python
price_per_ping = 50.0           # Descriptive
n_samples = 100                 # Common abbreviations OK
df = pd.DataFrame()             # Common in data science

# Constants
PING_TO_SQM = 3.30579           # UPPER_SNAKE
MAX_TRANSACTION_AGE = 24        # Months
```

## Import Organization

```python
# Standard library
from __future__ import annotations
import asyncio
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

# Third-party
import numpy as np
import pandas as pd
from pydantic import BaseModel

# Local - absolute imports
from src.config import Settings
from src.ml.ensemble import StackingEnsemble
from src.database import TransactionRepository

# Type checking only
if TYPE_CHECKING:
    from src.api.schemas import PredictionRequest
```

## Package Exports

### `__init__.py`
```python
# src/ml/__init__.py
"""Machine learning module for property price prediction."""

from src.ml.ensemble import StackingEnsemble
from src.ml.kernel import MultiScopeEstimator
from src.ml.bayesian import BayesianEstimator

__all__ = [
    "StackingEnsemble",
    "MultiScopeEstimator",
    "BayesianEstimator",
]
```

### Public API
```python
# Only export what users need
# Internal helpers stay private

# src/ml/kernel/__init__.py
from src.ml.kernel.estimator import MultiScopeEstimator

# Don't export
# from src.ml.kernel.kernels import _compute_gaussian_kernel
```

## Configuration

### Centralized Config
```python
# src/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///data/properties.db"

    # ML
    model_path: str = "data/models/"
    n_folds: int = 5
    use_gpu: bool = True

    # Scraping
    scraper_base_delay: float = 3.0
    scraper_max_retries: int = 3

    class Config:
        env_file = ".env"


settings = Settings()
```

### Constants File
```python
# src/constants.py
"""Global constants for property ranking system."""

# Unit conversions
PING_TO_SQM = 3.30579
WAN = 10_000
ROC_OFFSET = 1911

# Kernel bandwidths
BANDWIDTH_AREA = 10.0
BANDWIDTH_AGE = 10.0
BANDWIDTH_FLOOR = 3.0

# Quality thresholds
QUALITY_A_N_EFF = 30
QUALITY_B_N_EFF = 15
QUALITY_C_N_EFF = 5

# Rate limiting
SCRAPE_DELAY_SEARCH = 3.0
SCRAPE_DELAY_DETAIL = 5.0
```

## Dependency Injection

```python
# src/api/dependencies.py
from functools import lru_cache
from fastapi import Depends

from src.config import Settings
from src.database import Database
from src.ml import StackingEnsemble


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def get_database(settings: Settings = Depends(get_settings)) -> Database:
    return Database(settings.database_url)


@lru_cache()
def get_model(settings: Settings = Depends(get_settings)) -> StackingEnsemble:
    return StackingEnsemble.load(settings.model_path)
```

## Testing Organization

```python
# tests/conftest.py - Shared fixtures
import pytest
import pandas as pd

@pytest.fixture
def sample_transactions():
    return pd.DataFrame({...})

@pytest.fixture
def mock_model():
    return MagicMock(spec=StackingEnsemble)


# tests/unit/test_scorer.py - Unit tests
from src.ranking.scorer import compute_composite_score

class TestCompositeScore:
    def test_basic_calculation(self, sample_predictions):
        result = compute_composite_score(sample_predictions)
        assert -100 < result < 100

    def test_missing_scope(self):
        # Test with partial data
        pass


# tests/integration/test_pipeline.py - Integration tests
class TestPipeline:
    def test_full_prediction_flow(self, integration_db, trained_model):
        # End-to-end test
        pass
```

## Related Topics

- `documentation-practices.md` - Code documentation
- `agile-workflows.md` - Development process
