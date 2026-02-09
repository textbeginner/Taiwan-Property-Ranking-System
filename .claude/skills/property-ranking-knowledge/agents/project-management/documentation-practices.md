# Documentation Practices

Living documentation for the property ranking system.

## Documentation Hierarchy

```
PROJECT_KNOWLEDGE_BASE.md  ← Algorithms & formulas (authoritative)
CLAUDE.md                  ← Constants & architecture
README.md                  ← Getting started
docs/
├── architecture/          ← System design
│   └── ADR-*.md          ← Architecture decisions
├── api/                   ← API documentation
└── guides/               ← How-to guides
```

## Architecture Decision Records (ADR)

### Template
```markdown
# ADR-001: Use SQLite for Local Development

## Status
Accepted | Proposed | Deprecated | Superseded by ADR-XXX

## Context
What is the issue that we're seeing that is motivating this decision?

## Decision
What is the change that we're proposing and/or doing?

## Consequences
What becomes easier or more difficult as a result?

### Positive
- Benefit 1
- Benefit 2

### Negative
- Tradeoff 1
- Tradeoff 2

## Alternatives Considered
- Alternative 1: Why rejected
- Alternative 2: Why rejected
```

### Example ADR
```markdown
# ADR-002: Use Stacking Ensemble with Ridge Meta-Learner

## Status
Accepted

## Context
We need to combine predictions from multiple ML models (XGBoost,
LightGBM, CatBoost) to improve accuracy and reduce variance.

## Decision
Use stacking ensemble with:
- Out-of-fold predictions to prevent leakage
- Ridge regression as meta-learner for stability
- TimeSeriesSplit for temporal data

## Consequences

### Positive
- Improved prediction accuracy (5-10% MAE reduction)
- Reduced model variance
- Can capture different patterns from each base model

### Negative
- More complex training pipeline
- Longer training time
- Need to maintain multiple models

## Alternatives Considered
- Simple averaging: Rejected - doesn't optimize weights
- Voting: Rejected - regression task, not classification
- Neural network meta-learner: Rejected - overkill, harder to interpret
```

## Code Documentation

### Module Docstring
```python
"""
Property price prediction using Nadaraya-Watson kernel regression.

This module implements multi-scope kernel regression for local price
estimation. It uses product kernels combining spatial, temporal, and
property feature similarity.

Key Components:
    - MultiScopeEstimator: Main estimator class
    - PredictionScope: Enum of available scopes
    - KernelConfig: Bandwidth configuration

Example:
    estimator = MultiScopeEstimator(transactions_df)
    result = estimator.estimate(target_property, scope="RADIUS_100M")
    print(f"Predicted: {result['point']:.1f} ± {result['std']:.1f}")

See Also:
    - ml-statistics/kernel-regression.md for theory
    - PROJECT_KNOWLEDGE_BASE.md section 3.3 for formulas
"""
```

### Function Docstring (Google Style)
```python
def calculate_kernel_weights(
    target: dict,
    candidates: pd.DataFrame,
    bandwidths: dict[str, float],
    adapt_factor: float = 1.0,
) -> np.ndarray:
    """Calculate product kernel weights for candidates.

    Uses Gaussian kernels for numeric features and exact matching
    multipliers for categorical features. Includes time decay.

    Args:
        target: Target property features as dict.
        candidates: DataFrame of candidate transactions.
        bandwidths: Feature name to bandwidth mapping.
        adapt_factor: Adaptive bandwidth scaling factor.

    Returns:
        Normalized weight array of shape (n_candidates,).

    Raises:
        ValueError: If required features are missing.

    Example:
        weights = calculate_kernel_weights(
            target={"area_ping": 30, "building_age": 10},
            candidates=transactions,
            bandwidths={"area_ping": 10, "building_age": 10},
        )
    """
```

### Class Docstring
```python
class StackingEnsemble:
    """Stacking ensemble combining XGBoost, LightGBM, and CatBoost.

    This ensemble uses out-of-fold predictions to train a Ridge
    meta-learner, avoiding data leakage while optimizing weights.

    Attributes:
        base_models: Dict of trained base model instances.
        meta_learner: Trained Ridge regression meta-learner.
        n_folds: Number of CV folds for OOF predictions.

    Example:
        ensemble = StackingEnsemble(n_folds=5, use_gpu=True)
        ensemble.fit(X_train, y_train, X_val, y_val)
        predictions = ensemble.predict(X_test)

    Note:
        For time series data, set use_temporal_cv=True to use
        TimeSeriesSplit instead of regular KFold.
    """
```

## README Template

```markdown
# Taiwan Property Ranking System

Property price prediction and investment opportunity ranking.

## Quick Start

```bash
# Install dependencies
pip install -e .

# Run scraper
python -m src.scraper.run_591

# Train models
python -m src.ml.train

# Start API
python -m src.api.main
```

## Project Structure

```
src/
├── data_collection/   # Scraping and data loading
├── ml/               # Machine learning models
├── analysis/         # Investment analysis
├── ranking/          # Ranking system
└── api/              # API endpoints
```

## Key Documents

- [PROJECT_KNOWLEDGE_BASE.md](PROJECT_KNOWLEDGE_BASE.md) - Algorithms
- [CLAUDE.md](CLAUDE.md) - System constants
- [docs/architecture/](docs/architecture/) - Design decisions

## Development

```bash
# Run tests
pytest

# Lint
ruff check .

# Type check
mypy src/
```

## License

MIT
```

## Changelog

### Format
```markdown
# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- New kernel regression scopes (30m, 50m, 200m)

### Changed
- Updated bandwidth defaults

### Fixed
- Price calculation for edge cases

## [0.2.0] - 2024-01-15

### Added
- Stacking ensemble implementation
- Multi-scope estimator

### Changed
- Switched to SQLite from CSV files

## [0.1.0] - 2024-01-01

### Added
- Initial project structure
- 591 scraper
- LVR data processor
```

## Inline Comments

### When to Comment
```python
# GOOD: Explain why, not what
# Use Kish ESS instead of raw n because kernel weights
# create effective sample sizes much smaller than n
n_eff = kish_effective_n(weights)

# BAD: States the obvious
# Calculate the sum of weights
weight_sum = weights.sum()

# GOOD: Explain business logic
# 365-day half-life matches Taiwan property market cycles
# where recent transactions are more indicative of current prices
half_life = 365

# GOOD: Reference external source
# Abramson adaptive bandwidth (Abramson 1982)
# h_local = h_ref × (n/100)^(-0.2)
adapt_factor = (n / 100) ** (-0.2)
```

### TODO Comments
```python
# TODO(username): Description - ISSUE-123
# TODO: Implement caching for repeated queries - #45
# FIXME: Handle edge case when n_eff < 1 - #67
# HACK: Temporary fix until proper geocoding - #89
```

## Related Topics

- `code-organization.md` - Project structure
- `agile-workflows.md` - Development process
