# Bayesian Statistics

Bayesian prior-posterior system for property price prediction with adaptive weighting.

## Core Philosophy

**Problem**: ML models may be unreliable when:
- Few comparable transactions exist
- Property is atypical
- Area has limited data

**Solution**: Use Bayesian inference to blend:
- **Prior** (historical patterns): Stable but less specific
- **Likelihood** (ML prediction): Specific but may be unreliable

## Prior Distribution Design

### District + Building Type Prior
```python
def compute_prior(district: str, building_type: str, historical_df: pd.DataFrame):
    """
    Prior from historical district-type statistics.

    Source: All historical transactions for same district + building type
    """
    subset = historical_df[
        (historical_df["district"] == district) &
        (historical_df["building_type"] == building_type)
    ]

    prior_mean = subset["price_per_ping"].mean()
    prior_std = subset["price_per_ping"].std()

    # Prior confidence based on sample size
    n = len(subset)
    prior_confidence = min(n / 100, 1.0)

    return {
        "mean": prior_mean,
        "std": prior_std,
        "n": n,
        "confidence": prior_confidence,
    }
```

### Hierarchical Prior Structure
```
├── City-wide average (weakest prior)
│   └── District average
│       └── District + Building type average
│           └── Community average (strongest prior)
```

Use the most specific prior with sufficient data (n >= 30).

## Sigmoid Adaptive Weighting

**Key Insight**: Weight between prior and likelihood should depend on data availability.

```python
def adaptive_weight(n_samples: int, transition_point: int = 50) -> float:
    """
    Sigmoid scheduler: smooth transition from prior to likelihood.

    w = 1 / (1 + exp(-(n - transition_point) / 10))

    Behavior:
    - n < 30: Mainly use prior (w ≈ 0.12)
    - n = 50: Balanced (w = 0.5)
    - n > 70: Mainly use likelihood (w ≈ 0.88)
    """
    return 1 / (1 + np.exp(-(n_samples - transition_point) / 10))
```

**Visualization**:
```
Prior weight                     Likelihood weight
  1.0 |████████████              1.0 |              ████████████
      |        ████                  |          ████
  0.5 |            ████          0.5 |      ████
      |                ████          |  ████
  0.0 └─────────────────────     0.0 └─────────────────────
      0    30   50   70  100+        0    30   50   70  100+
                n_samples                      n_samples
```

## Posterior Calculation

```python
def compute_posterior(prior: dict, ml_prediction: float, prediction_var: float,
                      n_local: int) -> dict:
    """
    Posterior = weighted average of prior and ML prediction.

    posterior_mean = (1 - w) × prior_mean + w × ml_prediction
    posterior_var = (1 - w)² × prior_var + w² × prediction_var
    """
    w = adaptive_weight(n_local)

    posterior_mean = (1 - w) * prior["mean"] + w * ml_prediction
    posterior_var = (1 - w)**2 * prior["std"]**2 + w**2 * prediction_var
    posterior_std = np.sqrt(posterior_var)

    return {
        "mean": posterior_mean,
        "std": posterior_std,
        "prior_weight": 1 - w,
        "likelihood_weight": w,
    }
```

## Residual Calibration

**Purpose**: Learn and correct systematic biases in predictions.

```python
def residual_calibration(predictions: np.ndarray, actuals: np.ndarray,
                         features: pd.DataFrame) -> np.ndarray:
    """
    Residual calibration: learn systematic prediction errors.

    1. Compute residuals = actual - predicted
    2. Train lightweight model to predict residuals from features
    3. Adjust predictions: final = predicted + residual_correction
    """
    residuals = actuals - predictions

    # Use Ridge for stability
    residual_model = Ridge(alpha=1.0)
    residual_model.fit(features, residuals)

    corrections = residual_model.predict(features)
    calibrated = predictions + corrections

    return calibrated
```

**When to Use**:
- After training ensemble model
- When systematic biases exist (e.g., consistently underpricing new buildings)
- As final calibration step

## Temporal Consideration

**Critical**: Property values change over time. Bayesian system must account for this.

```python
def time_adjusted_prior(prior: dict, base_date: datetime, target_date: datetime,
                        annual_growth_rate: float = 0.03) -> dict:
    """
    Adjust prior mean for time difference.

    Assumes property values grow at annual_growth_rate.
    """
    years_diff = (target_date - base_date).days / 365
    time_factor = (1 + annual_growth_rate) ** years_diff

    return {
        "mean": prior["mean"] * time_factor,
        "std": prior["std"] * time_factor,  # Scale uncertainty too
    }
```

## Credible Intervals

Bayesian credible intervals (not confidence intervals):

```python
def credible_interval(posterior_mean: float, posterior_std: float,
                      alpha: float = 0.10) -> tuple:
    """
    Bayesian credible interval using normal approximation.

    For 90% CI: alpha = 0.10
    """
    from scipy import stats
    z = stats.norm.ppf(1 - alpha / 2)

    lower = posterior_mean - z * posterior_std
    upper = posterior_mean + z * posterior_std

    return (lower, upper)
```

**Interpretation**:
- Frequentist CI: "90% of such intervals contain the true value"
- Bayesian CI: "90% probability the true value is in this interval"

## Complete Workflow

```python
class BayesianPriceEstimator:
    def __init__(self, historical_df: pd.DataFrame):
        self.historical = historical_df
        self.residual_model = None

    def fit_residual_calibration(self, X, y, predictions):
        """Fit residual calibration model"""
        residuals = y - predictions
        self.residual_model = Ridge(alpha=1.0)
        self.residual_model.fit(X, residuals)

    def predict(self, target: dict, ml_prediction: float,
                prediction_var: float, n_local: int) -> dict:
        # 1. Compute prior
        prior = self.compute_prior(target["district"], target["building_type"])

        # 2. Adjust prior for time
        prior = self.time_adjusted_prior(prior, self.historical["date"].max(),
                                          datetime.now())

        # 3. Compute posterior
        posterior = self.compute_posterior(prior, ml_prediction,
                                           prediction_var, n_local)

        # 4. Apply residual calibration (if fitted)
        if self.residual_model:
            features = self.extract_features(target)
            correction = self.residual_model.predict([features])[0]
            posterior["mean"] += correction

        # 5. Compute credible interval
        ci_90 = self.credible_interval(posterior["mean"], posterior["std"], 0.10)

        return {
            "prediction": posterior["mean"],
            "ci_90": ci_90,
            "prior_mean": prior["mean"],
            "prior_weight": posterior["prior_weight"],
        }
```

## Common Pitfalls

1. **Ignoring Time in Prior**
   - Old historical means don't reflect current prices
   - Always adjust for price trends

2. **Overconfident Prior**
   - Too narrow prior std limits posterior flexibility
   - Use historical std, don't artificially shrink

3. **Wrong Transition Point**
   - Default 50 may not suit all scenarios
   - Tune based on domain knowledge

4. **Residual Overfitting**
   - Calibration model can overfit training data
   - Use regularization, validate on holdout

## Related Topics

- `confidence-intervals.md` - Bootstrap methods, Kish ESS
- `kernel-regression.md` - Local estimation for likelihood
- `time-series-validation.md` - Preventing temporal leakage
