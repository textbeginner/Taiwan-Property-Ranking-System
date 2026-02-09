---
name: advanced-ml-agent
description: |
  Advanced machine learning techniques for property price prediction.
  Divergent/inspirational methods beyond the core system.
parent: property-ranking-knowledge
version: 1.0.0
---

# Advanced ML Sub-Agent

Exploration of advanced ML techniques that could enhance property prediction.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Gaussian Processes | `gaussian-processes.md` | Principled uncertainty, sparse GP |
| Spatial Statistics | `spatial-statistics.md` | Kriging, variograms, geostatistics |
| Causal Inference | `causal-inference.md` | Policy impact, treatment effects |
| Quantile Regression | `quantile-regression.md` | Full distribution prediction |
| Survival Analysis | `survival-analysis.md` | Time-on-market modeling |
| Reinforcement Learning | `reinforcement-learning.md` | Dynamic bidding strategies |

## Quick Reference

### When to Consider Advanced Methods

| Scenario | Method | Benefit |
|----------|--------|---------|
| Data-sparse regions | Gaussian Processes | Principled uncertainty |
| Spatial autocorrelation | Kriging | Captures spatial structure |
| Policy changes | Causal inference | Unbiased impact estimates |
| Risk analysis | Quantile regression | Full distribution |
| Listing duration | Survival analysis | Time-to-event modeling |
| Dynamic pricing | RL | Adaptive strategies |

### Integration with Core System

```python
# Advanced methods complement, don't replace
class HybridEstimator:
    def __init__(self):
        self.core_ensemble = StackingEnsemble()
        self.gp_fallback = SparseGP()  # For low-data regions
        self.kriging = OrdinaryKriging()  # Spatial smoothing

    def predict(self, listing):
        core_pred = self.core_ensemble.predict(listing)

        if core_pred["n_eff"] < 10:
            # Low data: use GP for uncertainty
            gp_pred = self.gp_fallback.predict(listing)
            return self.combine_with_gp(core_pred, gp_pred)

        return core_pred
```

## Topic Loading

To load a specific topic:
```
Read agents/advanced-ml/{topic}.md
```

## Related Sub-Agents

- `ml-statistics/` - Core ML methods (ensemble, kernel)
- `cross-disciplinary/` - Physics, network science methods
