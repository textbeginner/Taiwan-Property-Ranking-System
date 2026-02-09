# Survival Analysis

Time-to-event modeling for property markets.

## Why Survival Analysis for Property

### Applications
1. **Time-on-Market**: How long until a listing sells?
2. **Price Reduction**: When will seller reduce asking price?
3. **Holding Period**: How long until owner sells?
4. **Loan Default**: Time until mortgage default

### Advantages Over Standard Regression
- Handles **censoring**: We don't observe all events
- Models **time dynamics**: Hazard changes over time
- Provides **survival curves**: Probability of not selling by time t

## Core Concepts

### Survival and Hazard Functions
```python
import numpy as np

# Survival function: S(t) = P(T > t)
# Probability of surviving past time t

# Hazard function: h(t) = lim[P(t ≤ T < t+dt | T ≥ t)] / dt
# Instantaneous rate of event given survival to time t

# Relationship: S(t) = exp(-∫₀ᵗ h(u) du)
# Cumulative hazard: H(t) = ∫₀ᵗ h(u) du = -log(S(t))

def survival_from_hazard(hazard_func, t_grid):
    """Compute survival function from hazard."""
    dt = np.diff(t_grid)
    cum_hazard = np.cumsum(hazard_func(t_grid[:-1]) * dt)
    survival = np.exp(-cum_hazard)
    return np.insert(survival, 0, 1.0)


def hazard_from_survival(survival, t_grid):
    """Compute hazard from survival function."""
    dt = np.diff(t_grid)
    log_s = np.log(survival)
    hazard = -np.diff(log_s) / dt
    return hazard
```

### Censoring Types
```python
# Right censoring: Event hasn't occurred by observation end
# - Listing still on market when we stop collecting data
# - Owner still holds property

# Left censoring: Event occurred before observation start
# - Don't know exact listing date

# Interval censoring: Event occurred in time interval
# - Know property sold between visits
```

## Kaplan-Meier Estimator

### Non-parametric Survival
```python
from lifelines import KaplanMeierFitter

def kaplan_meier_analysis(durations, event_observed):
    """
    Non-parametric survival curve estimation.

    durations: Time on market (days)
    event_observed: 1 if sold, 0 if still listed (censored)
    """
    kmf = KaplanMeierFitter()
    kmf.fit(durations, event_observed, label="Time on Market")

    # Plot
    ax = kmf.plot_survival_function()
    ax.set_xlabel("Days on Market")
    ax.set_ylabel("Probability of Still Listed")

    # Key statistics
    median_time = kmf.median_survival_time_
    percentile_25 = kmf.percentile(0.25)
    percentile_75 = kmf.percentile(0.75)

    return {
        "median_days": median_time,
        "iqr": (percentile_25, percentile_75),
        "survival_30_days": kmf.predict(30),
        "survival_90_days": kmf.predict(90)
    }


def compare_groups(durations, events, groups):
    """Compare survival curves between groups."""
    from lifelines.statistics import logrank_test

    kmf = KaplanMeierFitter()
    fig, ax = plt.subplots()

    for group_name in groups.unique():
        mask = groups == group_name
        kmf.fit(durations[mask], events[mask], label=group_name)
        kmf.plot_survival_function(ax=ax)

    # Log-rank test for difference
    group1 = groups == groups.unique()[0]
    group2 = groups == groups.unique()[1]

    result = logrank_test(
        durations[group1], durations[group2],
        events[group1], events[group2]
    )

    return {"p_value": result.p_value, "test_statistic": result.test_statistic}
```

## Cox Proportional Hazards

### Model Fitting
```python
from lifelines import CoxPHFitter

def cox_time_on_market(listings_df):
    """
    Cox PH model for time-on-market analysis.

    Features might include:
    - price_per_ping: Asking price
    - price_diff_pct: % above/below market
    - area_ping: Property size
    - building_age: Age of building
    - floor: Floor number
    """
    cph = CoxPHFitter()

    # Prepare data
    df = listings_df[[
        "days_on_market",   # Duration
        "sold",             # Event (1 = sold, 0 = censored)
        "price_diff_pct",   # Covariates
        "area_ping",
        "building_age",
        "floor_ratio",      # floor / total_floors
        "is_first_floor"
    ]].copy()

    cph.fit(
        df,
        duration_col="days_on_market",
        event_col="sold"
    )

    # Print summary
    cph.print_summary()

    return cph


def interpret_cox_hazard_ratios(cph):
    """Interpret Cox model coefficients as hazard ratios."""
    summary = cph.summary

    interpretations = []
    for var in summary.index:
        hr = summary.loc[var, "exp(coef)"]
        ci_lower = summary.loc[var, "exp(coef) lower 95%"]
        ci_upper = summary.loc[var, "exp(coef) upper 95%"]
        p_value = summary.loc[var, "p"]

        if hr > 1:
            effect = "increases"
            pct = (hr - 1) * 100
        else:
            effect = "decreases"
            pct = (1 - hr) * 100

        interpretations.append({
            "variable": var,
            "hazard_ratio": hr,
            "ci_95": (ci_lower, ci_upper),
            "p_value": p_value,
            "interpretation": f"1-unit increase {effect} selling hazard by {pct:.1f}%"
        })

    return interpretations
```

### Stratified Cox Model
```python
def stratified_cox(listings_df, strata_col="district"):
    """
    Allow baseline hazard to vary by group.

    Useful when proportional hazards violated within groups.
    """
    cph = CoxPHFitter()

    cph.fit(
        listings_df,
        duration_col="days_on_market",
        event_col="sold",
        strata=[strata_col]  # Different baseline by district
    )

    return cph
```

## Parametric Survival Models

### Weibull Model
```python
from lifelines import WeibullFitter, WeibullAFTFitter

def weibull_analysis(durations, events):
    """
    Parametric Weibull survival model.

    h(t) = λρ(λt)^(ρ-1)
    - λ: scale parameter
    - ρ: shape parameter
      - ρ < 1: decreasing hazard (easier to sell over time)
      - ρ = 1: constant hazard (exponential)
      - ρ > 1: increasing hazard (harder to sell over time)
    """
    wf = WeibullFitter()
    wf.fit(durations, events)

    rho = wf.rho_  # Shape
    lambda_ = wf.lambda_  # Scale

    # Hazard interpretation
    if rho < 1:
        hazard_trend = "decreasing (properties sell faster as time passes)"
    elif rho > 1:
        hazard_trend = "increasing (properties become stale)"
    else:
        hazard_trend = "constant"

    return {
        "shape": rho,
        "scale": lambda_,
        "median": wf.median_survival_time_,
        "hazard_trend": hazard_trend
    }


def weibull_aft_regression(df):
    """
    Accelerated Failure Time model with covariates.

    log(T) = mu + X'beta + sigma*epsilon

    Interprets coefficients as multiplicative effects on time.
    """
    aft = WeibullAFTFitter()

    aft.fit(
        df,
        duration_col="days_on_market",
        event_col="sold"
    )

    # Coefficient > 0 means longer time to event
    # exp(coef) is time ratio
    return aft
```

### Log-Normal Model
```python
from lifelines import LogNormalFitter

def lognormal_time_on_market(durations, events):
    """
    Log-normal model often fits real estate well.

    log(T) ~ Normal(μ, σ²)
    """
    lnf = LogNormalFitter()
    lnf.fit(durations, events)

    return {
        "mu": lnf.mu_,
        "sigma": lnf.sigma_,
        "median": np.exp(lnf.mu_),
        "mean": np.exp(lnf.mu_ + lnf.sigma_**2 / 2)
    }
```

## Property Market Applications

### Time to Sale Prediction
```python
class TimeOnMarketPredictor:
    """Predict probability of sale within time horizon."""

    def __init__(self):
        self.cph = CoxPHFitter()

    def fit(self, listings_df):
        """Fit Cox model on historical listings."""
        self.cph.fit(
            listings_df,
            duration_col="days_on_market",
            event_col="sold"
        )

    def predict_survival(self, listing, times=[30, 60, 90, 180]):
        """Predict survival probabilities at various horizons."""
        surv_func = self.cph.predict_survival_function(listing)

        return {
            t: 1 - surv_func.loc[t].values[0]  # P(sold by day t)
            for t in times
        }

    def predict_median_time(self, listing):
        """Predict median time to sale."""
        return self.cph.predict_median(listing).values[0]

    def price_sensitivity(self, listing, price_change_pct=5):
        """How much faster would it sell with lower price?"""
        baseline = self.predict_median_time(listing)

        listing_reduced = listing.copy()
        listing_reduced["price_diff_pct"] -= price_change_pct

        reduced = self.predict_median_time(listing_reduced)

        return {
            "current_median_days": baseline,
            "reduced_price_median_days": reduced,
            "days_saved": baseline - reduced,
            "price_reduction": f"{price_change_pct}%"
        }
```

### Optimal Pricing Strategy
```python
def optimal_listing_price(listing, market_price, max_days=90):
    """
    Find optimal asking price given time constraint.

    Trade-off: Higher price = longer time on market
    """
    price_diffs = np.arange(-20, 25, 5)  # -20% to +20% of market

    results = []
    for diff in price_diffs:
        listing["price_diff_pct"] = diff

        prob_sold = predict_sale_probability(listing, max_days)
        expected_price = market_price * (1 + diff/100)
        expected_value = prob_sold * expected_price

        results.append({
            "price_diff_pct": diff,
            "asking_price": expected_price,
            "prob_sold_in_time": prob_sold,
            "expected_value": expected_value
        })

    # Find optimal
    optimal = max(results, key=lambda x: x["expected_value"])

    return optimal
```

## Common Pitfalls

1. **Proportional Hazards Assumption**: Check with Schoenfeld residuals
2. **Censoring Mechanism**: Must be non-informative
3. **Time-Varying Covariates**: Price changes during listing
4. **Competing Risks**: Withdrawn vs sold
5. **Selection Bias**: Only see listings that were listed

## Related Topics

- `../ml-statistics/time-series-validation.md` - Temporal considerations
- `causal-inference.md` - Causal effects on survival
- `../data-engineering/incremental-updates.md` - Tracking listings over time
