# Quantile Regression

Predicting the full distribution of property prices.

## Why Quantile Regression

### Beyond Mean Prediction
Standard regression predicts E[Y|X]. But for property investment:
- **Risk Assessment**: What's the worst-case (10th percentile)?
- **Upside Potential**: What's the best-case (90th percentile)?
- **Full Distribution**: Different quantiles for different decisions

### Applications
- Conservative valuation (25th percentile for lending)
- Aggressive bidding (75th percentile ceiling)
- Risk-adjusted returns
- Market volatility assessment

## Linear Quantile Regression

### Pinball Loss
```python
import numpy as np

def pinball_loss(y_true, y_pred, tau):
    """
    Quantile loss function.

    L(y, ŷ, τ) = τ * max(y - ŷ, 0) + (1-τ) * max(ŷ - y, 0)
    """
    residual = y_true - y_pred
    return np.where(
        residual >= 0,
        tau * residual,
        (tau - 1) * residual
    )


def quantile_loss_mean(y_true, y_pred, tau):
    """Average quantile loss for optimization."""
    return np.mean(pinball_loss(y_true, y_pred, tau))
```

### Statsmodels Implementation
```python
import statsmodels.api as sm
from statsmodels.regression.quantile_regression import QuantReg

def linear_quantile_regression(X, y, quantiles=[0.1, 0.25, 0.5, 0.75, 0.9]):
    """Fit linear quantile regression for multiple quantiles."""
    X = sm.add_constant(X)
    results = {}

    for q in quantiles:
        model = QuantReg(y, X)
        result = model.fit(q=q)

        results[q] = {
            "params": result.params,
            "pvalues": result.pvalues,
            "predictions": result.predict(X)
        }

    return results


def plot_quantile_effects(results, feature_names):
    """Plot how coefficients vary across quantiles."""
    import matplotlib.pyplot as plt

    quantiles = sorted(results.keys())
    n_features = len(feature_names)

    fig, axes = plt.subplots(1, n_features, figsize=(4*n_features, 4))

    for i, (ax, name) in enumerate(zip(axes, feature_names)):
        coefs = [results[q]["params"][i+1] for q in quantiles]  # +1 for constant
        ax.plot(quantiles, coefs, "b-o")
        ax.set_xlabel("Quantile")
        ax.set_ylabel("Coefficient")
        ax.set_title(name)
        ax.axhline(y=0, color="gray", linestyle="--")

    plt.tight_layout()
    return fig
```

## Gradient Boosting Quantile Regression

### LightGBM Quantile
```python
import lightgbm as lgb

def lgb_quantile_regression(X_train, y_train, X_test, tau=0.5):
    """LightGBM with quantile objective."""
    params = {
        "objective": "quantile",
        "alpha": tau,  # Quantile to predict
        "metric": "quantile",
        "boosting_type": "gbdt",
        "num_leaves": 31,
        "learning_rate": 0.05,
        "feature_fraction": 0.9,
        "bagging_fraction": 0.8,
        "bagging_freq": 5,
        "verbose": -1
    }

    train_data = lgb.Dataset(X_train, label=y_train)

    model = lgb.train(
        params,
        train_data,
        num_boost_round=500,
        valid_sets=[train_data],
        callbacks=[lgb.early_stopping(50, verbose=False)]
    )

    predictions = model.predict(X_test)

    return predictions, model


def multi_quantile_lgb(X_train, y_train, X_test, quantiles=[0.1, 0.5, 0.9]):
    """Train separate models for each quantile."""
    results = {}

    for q in quantiles:
        pred, model = lgb_quantile_regression(X_train, y_train, X_test, tau=q)
        results[q] = pred

    return results
```

### XGBoost Quantile
```python
import xgboost as xgb

def xgb_quantile_regression(X_train, y_train, X_test, tau=0.5):
    """XGBoost with quantile objective."""

    # Custom quantile objective
    def quantile_loss(preds, dtrain):
        labels = dtrain.get_label()
        residual = labels - preds

        grad = np.where(residual >= 0, -tau, -(tau - 1))
        hess = np.ones_like(preds)

        return grad, hess

    def quantile_eval(preds, dtrain):
        labels = dtrain.get_label()
        loss = quantile_loss_mean(labels, preds, tau)
        return "quantile_loss", loss

    dtrain = xgb.DMatrix(X_train, label=y_train)
    dtest = xgb.DMatrix(X_test)

    params = {
        "max_depth": 6,
        "eta": 0.1,
        "disable_default_eval_metric": 1
    }

    model = xgb.train(
        params,
        dtrain,
        num_boost_round=500,
        obj=quantile_loss,
        custom_metric=quantile_eval,
        evals=[(dtrain, "train")],
        verbose_eval=False
    )

    return model.predict(dtest)
```

## Conformal Prediction

### Split Conformal
```python
def split_conformal_prediction(X_train, y_train, X_calib, y_calib, X_test,
                                model, alpha=0.1):
    """
    Conformal prediction for valid prediction intervals.

    Guarantees: P(Y ∈ [lo, hi]) >= 1 - alpha
    """
    # Fit model on training data
    model.fit(X_train, y_train)

    # Compute conformity scores on calibration set
    calib_pred = model.predict(X_calib)
    conformity_scores = np.abs(y_calib - calib_pred)

    # Find quantile of conformity scores
    n = len(conformity_scores)
    q_level = np.ceil((n + 1) * (1 - alpha)) / n
    q_hat = np.quantile(conformity_scores, q_level)

    # Prediction intervals for test set
    test_pred = model.predict(X_test)

    return {
        "point": test_pred,
        "lower": test_pred - q_hat,
        "upper": test_pred + q_hat,
        "coverage": 1 - alpha
    }
```

### Conformalized Quantile Regression
```python
def cqr_prediction(X_train, y_train, X_calib, y_calib, X_test, alpha=0.1):
    """
    Conformalized Quantile Regression for better coverage.

    Combines quantile regression with conformal calibration.
    """
    # Train quantile models
    q_lo = alpha / 2
    q_hi = 1 - alpha / 2

    model_lo = lgb_quantile_model(X_train, y_train, tau=q_lo)
    model_hi = lgb_quantile_model(X_train, y_train, tau=q_hi)

    # Conformity scores on calibration set
    calib_lo = model_lo.predict(X_calib)
    calib_hi = model_hi.predict(X_calib)

    # Score: how much do we need to expand interval to cover truth?
    scores = np.maximum(calib_lo - y_calib, y_calib - calib_hi)

    # Quantile adjustment
    n = len(scores)
    q_level = np.ceil((n + 1) * (1 - alpha)) / n
    adjustment = np.quantile(scores, min(q_level, 1.0))

    # Predict on test
    test_lo = model_lo.predict(X_test) - adjustment
    test_hi = model_hi.predict(X_test) + adjustment

    return {
        "lower": test_lo,
        "upper": test_hi,
        "adjustment": adjustment
    }
```

## Property Prediction Application

### Multi-Quantile Price Prediction
```python
class QuantilePropertyEstimator:
    """Estimate price distribution for property valuation."""

    def __init__(self, quantiles=[0.1, 0.25, 0.5, 0.75, 0.9]):
        self.quantiles = quantiles
        self.models = {}

    def fit(self, X, y):
        """Train quantile models."""
        for q in self.quantiles:
            _, model = lgb_quantile_regression(X, y, X, tau=q)
            self.models[q] = model

    def predict(self, X):
        """Predict full distribution."""
        predictions = {}

        for q in self.quantiles:
            predictions[q] = self.models[q].predict(X)

        return predictions

    def interpret(self, listing_idx):
        """Interpret quantile predictions for a listing."""
        preds = {q: self.predictions[q][listing_idx] for q in self.quantiles}

        return {
            "conservative_value": preds[0.25],  # Lending valuation
            "expected_value": preds[0.5],        # Median
            "optimistic_value": preds[0.75],     # Aggressive bid
            "value_at_risk_10": preds[0.1],      # Downside risk
            "upside_potential": preds[0.9] - preds[0.5],
            "downside_risk": preds[0.5] - preds[0.1],
            "iqr": preds[0.75] - preds[0.25]     # Price uncertainty
        }
```

### Risk-Adjusted Ranking
```python
def rank_by_risk_adjusted_value(listings, predictions):
    """Rank listings by risk-adjusted value difference."""
    results = []

    for i, listing in listings.iterrows():
        asking = listing["asking_price_per_ping"]

        # Use conservative (25th percentile) for comparison
        pred_conservative = predictions[0.25][i]
        pred_median = predictions[0.5][i]
        pred_optimistic = predictions[0.75][i]

        # Risk-adjusted difference
        # Penalize high variance, reward consistent underpricing
        iqr = pred_optimistic - pred_conservative

        # Sharpe-like ratio: expected gain / uncertainty
        expected_gain = pred_median - asking
        sharpe = expected_gain / (iqr + 1)  # +1 to avoid division by zero

        results.append({
            "listing_id": listing["id"],
            "asking": asking,
            "pred_median": pred_median,
            "pred_25": pred_conservative,
            "pred_75": pred_optimistic,
            "expected_gain": expected_gain,
            "uncertainty": iqr,
            "sharpe_ratio": sharpe
        })

    # Rank by Sharpe ratio
    results = sorted(results, key=lambda x: x["sharpe_ratio"], reverse=True)

    return results
```

## Calibration Check

### Quantile Calibration
```python
def check_quantile_calibration(y_true, quantile_preds):
    """Check if predicted quantiles match empirical coverage."""
    calibration = {}

    for q, y_pred in quantile_preds.items():
        # Fraction of actuals below predicted quantile
        coverage = np.mean(y_true < y_pred)
        calibration[q] = {
            "expected": q,
            "observed": coverage,
            "gap": coverage - q
        }

    # Plot calibration
    import matplotlib.pyplot as plt

    expected = [c["expected"] for c in calibration.values()]
    observed = [c["observed"] for c in calibration.values()]

    plt.plot([0, 1], [0, 1], "k--", label="Perfect")
    plt.plot(expected, observed, "bo-", label="Model")
    plt.xlabel("Expected Quantile")
    plt.ylabel("Observed Coverage")
    plt.legend()
    plt.title("Quantile Calibration Plot")

    return calibration
```

## Common Pitfalls

1. **Quantile Crossing**: Higher quantiles may be lower than lower ones
2. **Underfitting Tails**: Extreme quantiles (0.01, 0.99) need more data
3. **Feature Scaling**: Some methods sensitive to scale
4. **Computational Cost**: Need separate model per quantile
5. **Interpretation**: Quantiles are conditional on X, not marginal

## Related Topics

- `../ml-statistics/confidence-intervals.md` - Bootstrap intervals
- `../ml-statistics/bayesian-statistics.md` - Posterior predictive distributions
- `gaussian-processes.md` - GP uncertainty quantification
