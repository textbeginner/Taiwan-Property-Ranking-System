# Kernel Regression (Nadaraya-Watson)

Multi-scope kernel regression for local property price estimation.

## Core Concept

Nadaraya-Watson estimator: weighted average where weights come from kernel functions.

```
ŷ(x) = Σ K_h(x - xᵢ) × yᵢ / Σ K_h(x - xᵢ)
```

Where:
- `K_h` = kernel function with bandwidth `h`
- `xᵢ` = comparable property features
- `yᵢ` = comparable property price

## Multi-Scope Architecture

```python
class PredictionScope(Enum):
    ML_ENSEMBLE = "ml_ensemble"      # ML model (global)
    COMMUNITY = "community"          # Same community
    RADIUS_30M = "radius_30m"        # 30m radius
    RADIUS_50M = "radius_50m"        # 50m radius
    RADIUS_100M = "radius_100m"      # 100m radius
    RADIUS_200M = "radius_200m"      # 200m radius
    RADIUS_300M = "radius_300m"      # 300m radius
    RADIUS_500M = "radius_500m"      # 500m radius
    ROAD_SECTION = "road_section"    # Same road segment
```

**Why Multiple Scopes?**
- Different scopes capture different price signals
- Narrow scope (30m): Hyperlocal pricing
- Wide scope (500m): Neighborhood trends
- Community: Building-specific effects

## Product Kernel Design

Combine multiple feature kernels:

```python
def _compute_kernel_weights(self, target: dict, candidates: pd.DataFrame) -> np.ndarray:
    """
    Product kernel: w_i = K_area × K_age × K_floor × K_rooms × K_time × M_categorical
    """
    n = len(candidates)
    weights = np.ones(n)

    # Adaptive bandwidth scaling (Abramson 1982)
    adapt_factor = max((n / 100) ** (-0.2), 0.5)

    # Gaussian kernels for numeric features
    for feature, bandwidth in BANDWIDTHS.items():
        h = bandwidth * adapt_factor
        delta = candidates[feature] - target[feature]
        kernel = np.exp(-(delta ** 2) / (2 * h ** 2))
        weights *= kernel

    # Exponential time decay kernel
    half_life = 365  # days
    days_ago = (now - candidates["transaction_date"]).dt.days
    time_kernel = np.exp(-0.693 * days_ago / half_life)
    weights *= time_kernel

    # Categorical multipliers
    weights *= np.where(candidates["has_elevator"] == target["has_elevator"], 1.3, 1.0)
    weights *= np.where(candidates["parking_type"] == target["parking_type"], 1.2, 1.0)

    # Normalize
    return weights / weights.sum()
```

## Bandwidth Configuration

Domain-informed bandwidths:

```python
BANDWIDTHS = {
    "area_ping": 10.0,      # ±10 ping (33 sqm) similarity
    "building_age": 10.0,   # ±10 years similarity
    "floor": 3.0,           # ±3 floors similarity
    "rooms": 1.0,           # ±1 room similarity
}
```

### Bandwidth Selection Methods

1. **Domain Knowledge** (Current approach)
   - Based on property market understanding
   - e.g., 10-ping difference matters for pricing

2. **Silverman's Rule of Thumb**
   ```python
   h = 1.06 * std(x) * n^(-1/5)
   ```

3. **Leave-One-Out Cross-Validation (LOOCV)**
   ```python
   def loocv_bandwidth(X, y, h_range):
       best_h, best_error = None, float('inf')
       for h in h_range:
           errors = []
           for i in range(len(X)):
               X_loo = np.delete(X, i)
               y_loo = np.delete(y, i)
               pred = nw_estimate(X[i], X_loo, y_loo, h)
               errors.append((y[i] - pred) ** 2)
           mse = np.mean(errors)
           if mse < best_error:
               best_h, best_error = h, mse
       return best_h
   ```

4. **Abramson Adaptive Bandwidth**
   ```python
   h_local = h_ref × (n / n_ref)^(-0.2)
   # n_ref = 100 (reference sample size)
   # More data → smaller bandwidth (more local)
   ```

## Time Decay Kernel

Critical for real estate: recent transactions matter more.

```python
def time_decay_kernel(days_ago, half_life=365):
    """
    Exponential decay with 365-day half-life.

    After 1 year: weight = 0.5
    After 2 years: weight = 0.25
    After 3 years: weight = 0.125
    """
    return np.exp(-0.693 * days_ago / half_life)
```

**Why 365-day half-life?**
- Taiwan property market cycles ~1-2 years
- Recent data reflects current market conditions
- Older data still useful for rare property types

## Estimation with Confidence Intervals

```python
def estimate_with_ci(self, target, scope, alpha=0.10):
    candidates = self._filter_by_scope(target, scope)
    if len(candidates) < 2:
        return None

    weights = self._compute_kernel_weights(target, candidates)
    prices = candidates["price_per_ping"].values

    # Point estimate
    point = np.average(prices, weights=weights)

    # Kish effective sample size
    n_eff = kish_effective_n(weights)

    # Confidence interval
    if n_eff >= 15:
        # Bootstrap CI
        ci = bootstrap_ci(prices, weights, alpha)
    else:
        # t-distribution CI (small sample)
        ci = t_distribution_ci(prices, weights, alpha, df=n_eff-1)

    return {
        "point": point,
        "ci_lower": ci[0],
        "ci_upper": ci[1],
        "n_raw": len(candidates),
        "n_eff": n_eff,
    }
```

## Quality Grading

```python
def quality_grade(n_eff: float, temporal_span_days: int) -> str:
    """
    A: High reliability (n_eff >= 30, span >= 180 days)
    B: Reliable (n_eff >= 15, span >= 90 days)
    C: Reference only (n_eff >= 5, span >= 30 days)
    D: Insufficient data
    """
    if n_eff >= 30 and temporal_span_days >= 180:
        return "A"
    elif n_eff >= 15 and temporal_span_days >= 90:
        return "B"
    elif n_eff >= 5 and temporal_span_days >= 30:
        return "C"
    return "D"
```

## Implementation Template

```python
class MultiScopeEstimator:
    def __init__(self, transaction_df, max_age_months=24):
        self.df = self._filter_recent(transaction_df, max_age_months)
        self._build_spatial_index()  # For radius queries

    def estimate_all_scopes(self, target: dict) -> dict:
        results = {}
        for scope in PredictionScope:
            try:
                result = self.estimate_with_ci(target, scope)
                if result:
                    results[scope.value] = result
            except InsufficientDataError:
                continue
        return results

    def _filter_by_scope(self, target, scope):
        if scope == PredictionScope.COMMUNITY:
            return self.df[self.df["community"] == target["community"]]
        elif scope.value.startswith("radius_"):
            radius = int(scope.value.split("_")[1].replace("m", ""))
            return self._query_radius(target["lat"], target["lon"], radius)
        elif scope == PredictionScope.ROAD_SECTION:
            return self.df[self.df["road_section"] == target["road_section"]]
```

## Common Pitfalls

1. **Zero Weights**
   - Can happen if target is very different from all candidates
   - Solution: Add minimum weight floor or fall back to wider scope

2. **Bandwidth Too Small**
   - Results in high variance, few effective samples
   - Solution: Use adaptive bandwidth or increase base bandwidth

3. **Bandwidth Too Large**
   - Results in over-smoothing, loss of local patterns
   - Solution: Decrease bandwidth or use local adaptation

4. **Time Not Considered**
   - Old transactions weighted equally with new
   - Solution: Always include time decay kernel

## Related Topics

- `confidence-intervals.md` - Kish ESS, bootstrap methods
- `bayesian-statistics.md` - Prior adjustment for sparse areas
