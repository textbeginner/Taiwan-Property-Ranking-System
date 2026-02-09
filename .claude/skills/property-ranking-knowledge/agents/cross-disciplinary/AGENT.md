---
name: cross-disciplinary-agent
description: |
  Cross-disciplinary approaches for property analysis.
  Physics, network science, behavioral economics, and game theory.
parent: property-ranking-knowledge
version: 1.0.0
---

# Cross-Disciplinary Sub-Agent

Innovative approaches from other fields applied to property valuation.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Physics Methods | `physics-spatial-methods.md` | Heat diffusion, wave propagation |
| Network Science | `network-science.md` | Neighborhood influence, connectivity |
| Complexity Theory | `complexity-theory.md` | Market regimes, phase transitions |
| Systems Thinking | `systems-thinking.md` | Feedback loops, emergence |
| Behavioral Economics | `behavioral-economics.md` | Buyer/seller psychology |
| Game Theory | `game-theory.md` | Negotiation, auctions, signaling |

## Quick Reference

### Cross-Disciplinary Insights

| Field | Key Insight | Property Application |
|-------|-------------|---------------------|
| Physics | Heat diffuses from hot to cold | Price trends spread spatially |
| Network Science | Connected nodes influence each other | Neighborhood effects |
| Complexity | Systems have phase transitions | Market regime changes |
| Systems | Feedback loops create dynamics | Price-demand spirals |
| Behavioral | Bounded rationality | Pricing anomalies |
| Game Theory | Strategic interaction | Negotiation tactics |

### When to Apply

```python
# Cross-disciplinary methods enhance standard models

class EnhancedEstimator:
    def __init__(self):
        self.core_model = StackingEnsemble()
        self.spatial_smoother = HeatDiffusion()  # Physics
        self.network_effect = NeighborhoodGraph()  # Network science

    def predict(self, listing):
        # Core prediction
        base_pred = self.core_model.predict(listing)

        # Apply spatial smoothing
        smoothed = self.spatial_smoother.apply(listing, base_pred)

        # Add neighborhood network effects
        network_adj = self.network_effect.compute(listing)

        return {
            "prediction": smoothed + network_adj,
            "methods": ["ensemble", "diffusion", "network"]
        }
```

## Innovation Philosophy

These methods are **inspirational** rather than prescriptive:
- Use them to generate new features
- Validate insights with standard ML
- Combine multiple perspectives
- Test rigorously before production

## Topic Loading

To load a specific topic:
```
Read agents/cross-disciplinary/{topic}.md
```

## Related Sub-Agents

- `advanced-ml/` - Advanced statistical methods
- `ml-statistics/` - Core ML foundations
