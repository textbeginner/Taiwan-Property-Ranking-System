---
name: ml-statistics-agent
description: |
  Machine learning and statistics knowledge for Taiwan property price prediction.
  Core algorithms: Stacking ensemble, Nadaraya-Watson kernel regression, Bayesian inference.
parent: property-ranking-knowledge
version: 1.0.0
---

# ML/Statistics Sub-Agent

Machine learning and statistical methods for property price prediction.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Ensemble Methods | `ensemble-methods.md` | Stacking architecture, OOF predictions, meta-learners |
| Gradient Boosting | `gradient-boosting.md` | XGBoost, LightGBM, CatBoost configuration |
| Kernel Regression | `kernel-regression.md` | Nadaraya-Watson, bandwidth selection, product kernels |
| Bayesian Statistics | `bayesian-statistics.md` | Prior/posterior, sigmoid scheduler, residual calibration |
| Time Series CV | `time-series-validation.md` | Walk-forward validation, temporal leakage prevention |
| Feature Engineering | `feature-engineering.md` | Numeric, categorical, interactions, PCA |
| Confidence Intervals | `confidence-intervals.md` | Bootstrap, t-distribution, Kish ESS |
| Ranking Algorithms | `ranking-algorithms.md` | Composite scoring, multi-scope weighting |
| Data Mining | `data-mining.md` | Pattern discovery, anomaly detection |

## Quick Reference

### Core Architecture
```
Stacking Ensemble (Global)
    └─ XGBoost + LightGBM + CatBoost
    └─ Ridge meta-learner
    └─ OOF predictions for training

Multi-Scope Estimator (Local)
    └─ Nadaraya-Watson kernel regression
    └─ Scopes: ML, Community, 30m-500m radius, Road
    └─ Product kernel with time decay

Bayesian System
    └─ Prior from historical data
    └─ Sigmoid-weighted posterior
    └─ Residual calibration
```

### Key Formulas Quick Reference
```python
# Nadaraya-Watson estimator
ŷ(x) = Σ K_h(x - xᵢ) × yᵢ / Σ K_h(x - xᵢ)

# Time decay kernel (365-day half-life)
K_time(days) = exp(-0.693 × days / 365)

# Kish effective sample size
n_eff = (Σw)² / Σ(w²)

# Sigmoid adaptive weight
w = 1 / (1 + exp(-(n - 50) / 10))
```

## Topic Loading

To load a specific topic:
```
Read agents/ml-statistics/{topic}.md
```

Example:
- For stacking ensemble: `Read ensemble-methods.md`
- For XGBoost tuning: `Read gradient-boosting.md`
- For kernel bandwidth: `Read kernel-regression.md`

## Related Sub-Agents

- `advanced-ml/` - Gaussian processes, spatial statistics, causal inference
- `data-engineering/` - Data validation, ETL pipelines
