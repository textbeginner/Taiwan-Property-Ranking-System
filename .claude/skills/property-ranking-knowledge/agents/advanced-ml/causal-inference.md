# Causal Inference

Estimating causal effects for property value analysis.

## Why Causal Inference

### Beyond Correlation
Standard ML predicts prices but doesn't answer:
- What is the causal effect of MRT opening on nearby prices?
- How much does renovation actually increase value?
- What's the impact of a new school zone policy?

### Key Questions for Property
1. **Treatment Effects**: Impact of amenities, renovations, policies
2. **Counterfactuals**: What would price be without intervention?
3. **Policy Evaluation**: Effect of tax changes, zoning, development

## Fundamental Concepts

### Potential Outcomes Framework
```
Y(1) = Outcome if treated
Y(0) = Outcome if not treated

Individual Treatment Effect: ITE = Y(1) - Y(0)
Average Treatment Effect: ATE = E[Y(1) - Y(0)]

Fundamental Problem: Can never observe both Y(1) and Y(0)
```

### Identification Assumptions
```python
# Key assumptions for causal identification

# 1. SUTVA: No interference between units
# Property i's price doesn't affect property j's treatment

# 2. Ignorability (Unconfoundedness)
# Y(0), Y(1) ⊥ T | X
# Treatment assignment independent of outcomes given covariates

# 3. Positivity (Overlap)
# 0 < P(T=1|X) < 1
# Every unit has positive probability of each treatment
```

## Propensity Score Methods

### Propensity Score Estimation
```python
from sklearn.linear_model import LogisticRegression

def estimate_propensity_scores(X, treatment):
    """Estimate probability of treatment given covariates."""
    model = LogisticRegression(max_iter=1000)
    model.fit(X, treatment)
    propensity = model.predict_proba(X)[:, 1]
    return propensity


def check_overlap(propensity, treatment):
    """Check positivity assumption."""
    import matplotlib.pyplot as plt

    treated = propensity[treatment == 1]
    control = propensity[treatment == 0]

    plt.hist(treated, bins=50, alpha=0.5, label="Treated", density=True)
    plt.hist(control, bins=50, alpha=0.5, label="Control", density=True)
    plt.xlabel("Propensity Score")
    plt.legend()
    plt.title("Overlap Check")

    # Warn if poor overlap
    if treated.min() > 0.9 or control.max() < 0.1:
        print("WARNING: Poor overlap - causal estimates may be unreliable")
```

### Inverse Probability Weighting (IPW)
```python
def ipw_ate(y, treatment, propensity):
    """
    Estimate ATE using inverse probability weighting.

    ATE = E[Y*T/e(X)] - E[Y*(1-T)/(1-e(X))]
    """
    treated_weight = treatment / propensity
    control_weight = (1 - treatment) / (1 - propensity)

    # Normalize weights
    treated_weight /= treated_weight.sum()
    control_weight /= control_weight.sum()

    ate = np.sum(y * treated_weight) - np.sum(y * control_weight)

    return ate


def trimmed_ipw(y, treatment, propensity, trim=0.1):
    """IPW with propensity score trimming for stability."""
    # Trim extreme propensities
    keep = (propensity > trim) & (propensity < (1 - trim))

    return ipw_ate(
        y[keep],
        treatment[keep],
        propensity[keep]
    )
```

### Doubly Robust Estimation
```python
from sklearn.ensemble import RandomForestRegressor

def doubly_robust_ate(X, y, treatment):
    """
    Doubly robust estimator: consistent if either
    propensity OR outcome model is correct.
    """
    # Estimate propensity scores
    propensity = estimate_propensity_scores(X, treatment)

    # Estimate outcome models
    treated_idx = treatment == 1
    control_idx = treatment == 0

    mu1_model = RandomForestRegressor(n_estimators=100)
    mu0_model = RandomForestRegressor(n_estimators=100)

    mu1_model.fit(X[treated_idx], y[treated_idx])
    mu0_model.fit(X[control_idx], y[control_idx])

    mu1 = mu1_model.predict(X)
    mu0 = mu0_model.predict(X)

    # Doubly robust formula
    dr_treated = mu1 + treatment * (y - mu1) / propensity
    dr_control = mu0 + (1 - treatment) * (y - mu0) / (1 - propensity)

    ate = np.mean(dr_treated - dr_control)

    # Bootstrap for variance
    n_boot = 1000
    boot_ates = []
    n = len(y)

    for _ in range(n_boot):
        idx = np.random.choice(n, n, replace=True)
        boot_ate = np.mean(dr_treated[idx] - dr_control[idx])
        boot_ates.append(boot_ate)

    se = np.std(boot_ates)

    return {"ate": ate, "se": se, "ci_95": (ate - 1.96*se, ate + 1.96*se)}
```

## Matching Methods

### Propensity Score Matching
```python
from scipy.spatial import KDTree

def propensity_matching(X, y, treatment, n_matches=1):
    """Match treated units to similar controls."""
    propensity = estimate_propensity_scores(X, treatment)

    treated_idx = np.where(treatment == 1)[0]
    control_idx = np.where(treatment == 0)[0]

    # Build KD-tree on control propensity scores
    control_ps = propensity[control_idx].reshape(-1, 1)
    tree = KDTree(control_ps)

    matched_outcomes = []

    for t_idx in treated_idx:
        t_ps = propensity[t_idx].reshape(1, -1)

        # Find nearest control(s)
        distances, indices = tree.query(t_ps, k=n_matches)
        matched_controls = control_idx[indices.flatten()]

        # Outcome difference
        treated_y = y[t_idx]
        control_y = np.mean(y[matched_controls])
        matched_outcomes.append(treated_y - control_y)

    att = np.mean(matched_outcomes)
    se = np.std(matched_outcomes) / np.sqrt(len(matched_outcomes))

    return {"att": att, "se": se}
```

### Coarsened Exact Matching
```python
def coarsened_exact_matching(X, y, treatment, n_bins=5):
    """Match on coarsened covariates."""
    import pandas as pd

    df = pd.DataFrame(X)
    df["y"] = y
    df["treatment"] = treatment

    # Coarsen continuous variables
    for col in df.columns[:-2]:  # Exclude y and treatment
        df[f"{col}_bin"] = pd.qcut(df[col], n_bins, labels=False, duplicates="drop")

    bin_cols = [c for c in df.columns if c.endswith("_bin")]

    # Create strata
    df["stratum"] = df[bin_cols].astype(str).agg("-".join, axis=1)

    # Keep only strata with both treated and control
    strata_counts = df.groupby("stratum")["treatment"].agg(["sum", "count"])
    valid_strata = strata_counts[
        (strata_counts["sum"] > 0) &
        (strata_counts["sum"] < strata_counts["count"])
    ].index

    matched = df[df["stratum"].isin(valid_strata)]

    # Compute ATT within each stratum
    effects = []
    weights = []

    for stratum in valid_strata:
        s_data = matched[matched["stratum"] == stratum]
        treated_mean = s_data[s_data["treatment"] == 1]["y"].mean()
        control_mean = s_data[s_data["treatment"] == 0]["y"].mean()
        n_treated = (s_data["treatment"] == 1).sum()

        effects.append(treated_mean - control_mean)
        weights.append(n_treated)

    att = np.average(effects, weights=weights)

    return {"att": att, "n_matched": len(matched)}
```

## Difference-in-Differences

### Basic DiD
```python
def did_estimate(y_treated_pre, y_treated_post, y_control_pre, y_control_post):
    """
    Basic Difference-in-Differences estimator.

    DiD = (Y_T,post - Y_T,pre) - (Y_C,post - Y_C,pre)
    """
    treated_diff = np.mean(y_treated_post) - np.mean(y_treated_pre)
    control_diff = np.mean(y_control_post) - np.mean(y_control_pre)

    did = treated_diff - control_diff

    return did
```

### Regression DiD
```python
import statsmodels.api as sm

def did_regression(df):
    """
    DiD via regression:
    Y = beta0 + beta1*Treat + beta2*Post + beta3*Treat*Post + X*gamma + epsilon

    beta3 is the DiD estimate
    """
    df = df.copy()
    df["treat_post"] = df["treated"] * df["post"]

    covariates = ["treated", "post", "treat_post"] + [
        c for c in df.columns if c.startswith("X_")
    ]

    X = sm.add_constant(df[covariates])
    y = df["price_per_ping"]

    model = sm.OLS(y, X).fit(cov_type="HC3")  # Robust SE

    return {
        "did_effect": model.params["treat_post"],
        "se": model.bse["treat_post"],
        "pvalue": model.pvalues["treat_post"],
        "ci_95": model.conf_int().loc["treat_post"].values
    }
```

## Property Applications

### MRT Opening Effect
```python
def estimate_mrt_effect(transactions, mrt_station, opening_date):
    """Estimate causal effect of MRT station opening on prices."""
    from datetime import timedelta

    # Define treatment: within 500m of station
    distances = haversine_distance(
        transactions[["lat", "lon"]].values,
        mrt_station
    )
    transactions["treated"] = (distances < 0.5).astype(int)

    # Define pre/post
    transactions["post"] = (
        transactions["transaction_date"] > opening_date
    ).astype(int)

    # Window around opening (e.g., 2 years before/after)
    window = timedelta(days=730)
    in_window = (
        (transactions["transaction_date"] > opening_date - window) &
        (transactions["transaction_date"] < opening_date + window)
    )

    df = transactions[in_window].copy()

    return did_regression(df)
```

### Renovation Impact
```python
def estimate_renovation_impact(listings):
    """Estimate causal effect of renovation on price."""
    # Treatment: renovated (from listing description)
    # Covariates: area, age, floor, district

    X = listings[["area_ping", "building_age", "floor", "district_encoded"]]
    y = listings["price_per_ping"]
    treatment = listings["renovated"].astype(int)

    result = doubly_robust_ate(X.values, y.values, treatment.values)

    return {
        "renovation_premium": result["ate"],
        "se": result["se"],
        "interpretation": f"Renovation adds {result['ate']:.1f}萬/坪 on average"
    }
```

## Common Pitfalls

1. **Unmeasured Confounders**: Can never prove causation without randomization
2. **Selection on Unobservables**: Propensity score can't fix this
3. **Parallel Trends**: DiD requires careful assumption checking
4. **SUTVA Violations**: MRT effects may spill over to control areas
5. **Temporal Confounding**: Other events occurring simultaneously

## Related Topics

- `../ml-statistics/bayesian-statistics.md` - Bayesian causal inference
- `spatial-statistics.md` - Spatial spillover effects
- `../cross-disciplinary/behavioral-economics.md` - Behavioral effects
