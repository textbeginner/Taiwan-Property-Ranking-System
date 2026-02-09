# Confidence Intervals

Bootstrap and t-distribution methods for property price prediction uncertainty.

## Kish Effective Sample Size

**Problem**: Weighted samples don't provide n independent observations.

**Solution**: Kish ESS quantifies information content of weighted data.

```python
def kish_effective_n(weights: np.ndarray) -> float:
    """
    Kish Effective Sample Size: (Σw)² / Σ(w²)

    Properties:
    - If all weights equal: n_eff = n
    - If one weight dominates: n_eff ≈ 1
    - Range: 1 ≤ n_eff ≤ n

    Example:
    - Weights [1, 1, 1, 1]: n_eff = 4 (all equal)
    - Weights [10, 1, 1, 1]: n_eff = 1.56 (one dominates)
    """
    w_sum = weights.sum()
    w_sq_sum = (weights ** 2).sum()
    return w_sum ** 2 / w_sq_sum
```

## Two-Tier CI Strategy

Choose method based on effective sample size:

```
n_eff >= 15: Bootstrap CI (distribution-free)
n_eff < 15:  t-distribution CI (small sample correction)
```

## Bootstrap Confidence Intervals

### Basic Bootstrap
```python
def bootstrap_ci(values: np.ndarray, weights: np.ndarray,
                 alpha: float = 0.10, n_bootstrap: int = 2000) -> tuple:
    """
    Weighted bootstrap confidence interval.

    Args:
        alpha: 1 - confidence level (0.10 for 90% CI)
        n_bootstrap: Number of bootstrap samples
    """
    n = len(values)
    bootstrap_means = []

    # Normalize weights to probabilities
    probs = weights / weights.sum()

    for _ in range(n_bootstrap):
        # Sample WITH replacement using weights as probabilities
        indices = np.random.choice(n, size=n, replace=True, p=probs)
        sample = values[indices]
        sample_weights = weights[indices]

        # Weighted mean of bootstrap sample
        bootstrap_mean = np.average(sample, weights=sample_weights)
        bootstrap_means.append(bootstrap_mean)

    # Percentile method
    lower = np.percentile(bootstrap_means, alpha / 2 * 100)
    upper = np.percentile(bootstrap_means, (1 - alpha / 2) * 100)

    return (lower, upper)
```

### BCa Bootstrap (Bias-Corrected and Accelerated)
```python
def bca_bootstrap_ci(values: np.ndarray, weights: np.ndarray,
                     alpha: float = 0.10, n_bootstrap: int = 2000) -> tuple:
    """
    BCa bootstrap for more accurate intervals.

    Advantages over percentile method:
    - Corrects for bias in bootstrap distribution
    - Corrects for skewness (acceleration)
    """
    from scipy import stats

    n = len(values)
    probs = weights / weights.sum()
    theta_hat = np.average(values, weights=weights)

    # Bootstrap samples
    bootstrap_means = []
    for _ in range(n_bootstrap):
        indices = np.random.choice(n, size=n, replace=True, p=probs)
        bootstrap_means.append(np.average(values[indices], weights=weights[indices]))
    bootstrap_means = np.array(bootstrap_means)

    # Bias correction factor
    z0 = stats.norm.ppf(np.mean(bootstrap_means < theta_hat))

    # Acceleration factor (jackknife)
    jackknife_means = []
    for i in range(n):
        mask = np.ones(n, dtype=bool)
        mask[i] = False
        jk_mean = np.average(values[mask], weights=weights[mask])
        jackknife_means.append(jk_mean)
    jackknife_means = np.array(jackknife_means)

    jk_mean_of_means = jackknife_means.mean()
    num = np.sum((jk_mean_of_means - jackknife_means) ** 3)
    den = 6 * (np.sum((jk_mean_of_means - jackknife_means) ** 2)) ** 1.5
    a = num / den if den != 0 else 0

    # BCa percentiles
    z_alpha_low = stats.norm.ppf(alpha / 2)
    z_alpha_high = stats.norm.ppf(1 - alpha / 2)

    p_low = stats.norm.cdf(z0 + (z0 + z_alpha_low) / (1 - a * (z0 + z_alpha_low)))
    p_high = stats.norm.cdf(z0 + (z0 + z_alpha_high) / (1 - a * (z0 + z_alpha_high)))

    lower = np.percentile(bootstrap_means, p_low * 100)
    upper = np.percentile(bootstrap_means, p_high * 100)

    return (lower, upper)
```

## t-Distribution CI (Small Samples)

```python
from scipy import stats

def t_distribution_ci(values: np.ndarray, weights: np.ndarray,
                      alpha: float = 0.10) -> tuple:
    """
    t-distribution CI for small effective samples.

    Uses degrees of freedom = n_eff - 1 for small sample correction.
    """
    n_eff = kish_effective_n(weights)
    df = max(n_eff - 1, 1)  # At least 1 degree of freedom

    # Weighted mean
    mean = np.average(values, weights=weights)

    # Weighted standard deviation (Bessel correction)
    variance = np.average((values - mean) ** 2, weights=weights)
    # Bessel correction for weighted data
    correction = 1 / (1 - np.sum((weights / weights.sum()) ** 2))
    std = np.sqrt(variance * correction)

    # Standard error
    se = std / np.sqrt(n_eff)

    # t critical value
    t_crit = stats.t.ppf(1 - alpha / 2, df)

    lower = mean - t_crit * se
    upper = mean + t_crit * se

    return (lower, upper)
```

## Prediction Intervals

**Confidence Interval**: Uncertainty in the mean estimate
**Prediction Interval**: Uncertainty for a single future observation

```python
def prediction_interval(values: np.ndarray, weights: np.ndarray,
                        point_estimate: float, alpha: float = 0.10) -> tuple:
    """
    Prediction interval = CI expanded by residual uncertainty.

    PI captures both:
    1. Uncertainty in mean estimate (CI)
    2. Natural variation in individual values
    """
    n_eff = kish_effective_n(weights)

    # Weighted standard deviation
    variance = np.average((values - point_estimate) ** 2, weights=weights)
    std = np.sqrt(variance)

    # Get CI first
    ci = bootstrap_ci(values, weights, alpha) if n_eff >= 15 else \
         t_distribution_ci(values, weights, alpha)

    # Expand CI to PI
    if n_eff >= 15:
        # Bootstrap: add weighted std scaled by confidence level
        z = stats.norm.ppf(1 - alpha / 2)
        expansion = std * z / np.sqrt(n_eff) * np.sqrt(1 + 1/n_eff)
    else:
        # t-distribution: use prediction interval formula
        expansion = std * np.sqrt(1 + 1/n_eff)

    pi_lower = ci[0] - expansion
    pi_upper = ci[1] + expansion

    return (pi_lower, pi_upper)
```

## Quality Grading Based on ESS

```python
def quality_grade(n_eff: float, temporal_span_days: int) -> str:
    """
    Assign quality grade based on effective sample size and time span.

    Grades:
    A: High reliability (n_eff >= 30, span >= 180 days)
    B: Reliable (n_eff >= 15, span >= 90 days)
    C: Reference only (n_eff >= 5, span >= 30 days)
    D: Insufficient data

    Thresholds:
    - n_eff 30: Central Limit Theorem fully applies
    - n_eff 15: Reasonable for t-distribution
    - n_eff 5: Minimum for any inference
    """
    thresholds = {
        "A": {"n_eff": 30, "span_days": 180},
        "B": {"n_eff": 15, "span_days": 90},
        "C": {"n_eff": 5, "span_days": 30},
    }

    for grade in ("A", "B", "C"):
        if n_eff >= thresholds[grade]["n_eff"] and \
           temporal_span_days >= thresholds[grade]["span_days"]:
            return grade
    return "D"
```

## Complete Estimation Function

```python
def estimate_with_uncertainty(values: np.ndarray, weights: np.ndarray,
                               dates: np.ndarray, alpha: float = 0.10) -> dict:
    """
    Complete estimation with CI, PI, and quality metrics.
    """
    # Point estimate
    point = np.average(values, weights=weights)

    # Effective sample size
    n_eff = kish_effective_n(weights)
    n_raw = len(values)

    # Temporal span
    temporal_span = (dates.max() - dates.min()).days

    # Choose CI method
    if n_eff >= 15:
        ci_method = "bootstrap"
        ci = bca_bootstrap_ci(values, weights, alpha)
    else:
        ci_method = "t_distribution"
        ci = t_distribution_ci(values, weights, alpha)

    # Prediction interval
    pi = prediction_interval(values, weights, point, alpha)

    # Quality grade
    grade = quality_grade(n_eff, temporal_span)

    return {
        "point_estimate": point,
        "ci_lower": ci[0],
        "ci_upper": ci[1],
        "ci_method": ci_method,
        "pi_lower": pi[0],
        "pi_upper": pi[1],
        "n_raw": n_raw,
        "n_eff": n_eff,
        "temporal_span_days": temporal_span,
        "quality_grade": grade,
        "confidence_level": 1 - alpha,
    }
```

## Interval Visualization

```python
import matplotlib.pyplot as plt

def plot_estimate_with_intervals(result: dict, title: str = "Price Estimate"):
    """
    Visualize point estimate with CI and PI.
    """
    fig, ax = plt.subplots(figsize=(10, 3))

    point = result["point_estimate"]

    # Prediction interval (wider)
    ax.barh(0, result["pi_upper"] - result["pi_lower"],
            left=result["pi_lower"], height=0.3, color="lightblue",
            label="Prediction Interval")

    # Confidence interval (narrower)
    ax.barh(0, result["ci_upper"] - result["ci_lower"],
            left=result["ci_lower"], height=0.5, color="steelblue",
            label="Confidence Interval")

    # Point estimate
    ax.scatter([point], [0], color="red", s=100, zorder=5,
               label=f"Estimate: {point:.1f}")

    ax.set_title(f"{title} (Grade: {result['quality_grade']}, n_eff: {result['n_eff']:.1f})")
    ax.legend()

    return fig
```

## Common Pitfalls

1. **Ignoring Weight Structure**
   - Raw n overstates information
   - Always use Kish ESS for inference

2. **CI vs PI Confusion**
   - CI for mean: narrower
   - PI for individual: wider
   - Use PI for property value predictions

3. **Too Few Bootstrap Samples**
   - Minimum 2000 for stable intervals
   - BCa needs more than basic percentile

4. **Ignoring Small Sample Issues**
   - Bootstrap unreliable for n_eff < 15
   - Use t-distribution with Bessel correction

## Related Topics

- `kernel-regression.md` - Weight calculation
- `bayesian-statistics.md` - Credible intervals
