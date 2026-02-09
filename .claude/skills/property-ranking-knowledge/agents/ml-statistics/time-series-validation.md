# Time Series Cross-Validation

Temporal validation strategies for property price prediction to prevent data leakage.

## The Leakage Problem

**Standard K-Fold Issue**: Random splitting can use future data to predict past.

```
Timeline: ──────────────────────────────────────────►
           2020      2021      2022      2023      2024

Standard K-Fold:
Fold 1: [Train:2021,2023,2024] → [Test:2020,2022]  ❌ Future predicts past!
Fold 2: [Train:2020,2022,2024] → [Test:2021,2023]  ❌ Leakage!
```

**Property Market Reality**:
- Prices trend upward/downward over time
- Seasonal patterns exist
- Policy changes create regime shifts
- Model must predict future, not past

## Walk-Forward Validation

**Gold Standard** for time series: Only use past to predict future.

```
Timeline: ──────────────────────────────────────────►
           2020      2021      2022      2023      2024

Walk-Forward:
Fold 1: [Train: 2020      ] → [Test: 2021]  ✓ Past → Future
Fold 2: [Train: 2020-2021 ] → [Test: 2022]  ✓ Past → Future
Fold 3: [Train: 2020-2022 ] → [Test: 2023]  ✓ Past → Future
Fold 4: [Train: 2020-2023 ] → [Test: 2024]  ✓ Past → Future
```

### Implementation

```python
from sklearn.model_selection import TimeSeriesSplit

def temporal_cross_validation(df: pd.DataFrame, model, n_splits: int = 5):
    """
    Walk-forward validation for property price prediction.

    Requires: df sorted by transaction_date
    """
    # Sort by date
    df = df.sort_values("transaction_date")

    X = df[FEATURE_COLUMNS]
    y = df["price_per_ping"]

    tscv = TimeSeriesSplit(n_splits=n_splits)

    scores = []
    for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

        # Train on past
        model.fit(X_train, y_train)

        # Evaluate on future
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        mape = mean_absolute_percentage_error(y_test, y_pred)

        scores.append({
            "fold": fold,
            "train_size": len(train_idx),
            "test_size": len(test_idx),
            "train_end": df.iloc[train_idx[-1]]["transaction_date"],
            "test_start": df.iloc[test_idx[0]]["transaction_date"],
            "mae": mae,
            "mape": mape,
        })

    return scores
```

## Purged K-Fold

**When to Use**: Features include rolling statistics or lagged values.

**Problem**: Adjacent samples share information through rolling features.

```
Timeline with 30-day rolling mean:
Sample at day 100 uses data from days 70-100
Sample at day 105 uses data from days 75-105
→ Overlap! Can't have one in train and one in test.
```

### Implementation

```python
def purged_kfold_split(df: pd.DataFrame, n_splits: int,
                       purge_days: int = 30, embargo_days: int = 7):
    """
    Purged K-Fold: Remove samples near train/test boundary.

    Args:
        purge_days: Days of data to exclude before test set
        embargo_days: Days of data to exclude after test set
    """
    df = df.sort_values("transaction_date")
    n = len(df)
    fold_size = n // n_splits

    for fold in range(n_splits):
        test_start = fold * fold_size
        test_end = (fold + 1) * fold_size if fold < n_splits - 1 else n

        test_idx = list(range(test_start, test_end))

        # Get test date range
        test_start_date = df.iloc[test_start]["transaction_date"]
        test_end_date = df.iloc[test_end - 1]["transaction_date"]

        # Purge: Remove samples within purge_days before test
        purge_start = test_start_date - pd.Timedelta(days=purge_days)

        # Embargo: Remove samples within embargo_days after test
        embargo_end = test_end_date + pd.Timedelta(days=embargo_days)

        # Train indices: everything not in test, purge, or embargo
        train_idx = [
            i for i in range(n)
            if i not in test_idx
            and df.iloc[i]["transaction_date"] < purge_start
            or df.iloc[i]["transaction_date"] > embargo_end
        ]

        yield train_idx, test_idx
```

## Feature Engineering Considerations

### Rolling Features (DANGER!)
```python
# WRONG: Uses future data
df["price_avg_30d"] = df["price"].rolling(30).mean()  # ❌

# RIGHT: Use only past data at each point
def safe_rolling_mean(df, column, window):
    """Calculate rolling mean using only past data"""
    df = df.sort_values("transaction_date")
    result = []
    for i, row in df.iterrows():
        past = df[df["transaction_date"] < row["transaction_date"]]
        past = past.tail(window)
        if len(past) >= window // 2:  # Minimum required
            result.append(past[column].mean())
        else:
            result.append(np.nan)
    return result
```

### Target Encoding (DANGER!)
```python
# WRONG: Uses all data including future
encoder = TargetEncoder()
encoder.fit(df[["district"]], df["price"])  # ❌

# RIGHT: Fit only on training data
def temporal_target_encoding(train_df, test_df, column, target):
    """Target encoding using only past data"""
    encoder = TargetEncoder()
    encoder.fit(train_df[[column]], train_df[target])

    train_encoded = encoder.transform(train_df[[column]])
    test_encoded = encoder.transform(test_df[[column]])

    return train_encoded, test_encoded
```

## Market Regime Awareness

Property markets have distinct regimes:

```python
def detect_market_regimes(df: pd.DataFrame, window: int = 90):
    """
    Detect market regime shifts for stratified validation.

    Regimes: Bull (rising), Bear (falling), Stable
    """
    df = df.sort_values("transaction_date")

    # Calculate rolling price trend
    df["price_trend"] = df["price_per_ping"].rolling(window).apply(
        lambda x: (x[-1] - x[0]) / x[0] * 100  # % change
    )

    # Classify regime
    df["regime"] = pd.cut(
        df["price_trend"],
        bins=[-float("inf"), -5, 5, float("inf")],
        labels=["Bear", "Stable", "Bull"]
    )

    return df
```

**Validation Strategy**: Ensure each fold contains samples from current regime.

## Simulation of Production

**Best Practice**: Validate exactly as you would deploy.

```python
def production_simulation(df: pd.DataFrame, model,
                          train_months: int = 24, test_months: int = 3):
    """
    Simulate production: retrain every test_months with train_months history.

    Mimics: Model retrained quarterly on 2 years of data.
    """
    df = df.sort_values("transaction_date")

    min_date = df["transaction_date"].min()
    max_date = df["transaction_date"].max()

    current_date = min_date + pd.DateOffset(months=train_months)

    all_predictions = []

    while current_date + pd.DateOffset(months=test_months) <= max_date:
        # Training window
        train_start = current_date - pd.DateOffset(months=train_months)
        train_end = current_date

        # Test window
        test_start = current_date
        test_end = current_date + pd.DateOffset(months=test_months)

        train_df = df[(df["transaction_date"] >= train_start) &
                      (df["transaction_date"] < train_end)]
        test_df = df[(df["transaction_date"] >= test_start) &
                     (df["transaction_date"] < test_end)]

        # Train and predict
        model.fit(train_df[FEATURES], train_df["price_per_ping"])
        predictions = model.predict(test_df[FEATURES])

        test_df["prediction"] = predictions
        all_predictions.append(test_df)

        # Move forward
        current_date += pd.DateOffset(months=test_months)

    return pd.concat(all_predictions)
```

## Metrics for Time Series

```python
def temporal_metrics(y_true, y_pred, dates):
    """Calculate metrics with temporal breakdown"""
    results = {
        "overall_mae": mean_absolute_error(y_true, y_pred),
        "overall_mape": mean_absolute_percentage_error(y_true, y_pred),
    }

    # Monthly breakdown
    df = pd.DataFrame({
        "true": y_true,
        "pred": y_pred,
        "date": dates
    })
    df["month"] = df["date"].dt.to_period("M")

    for month, group in df.groupby("month"):
        results[f"mae_{month}"] = mean_absolute_error(
            group["true"], group["pred"]
        )

    # Trend in errors (are we getting worse over time?)
    df["error"] = np.abs(df["true"] - df["pred"])
    error_trend = df.groupby("month")["error"].mean()
    results["error_trend_slope"] = np.polyfit(
        range(len(error_trend)), error_trend, 1
    )[0]

    return results
```

## Common Pitfalls

1. **Random Shuffle Before Split**
   - Never shuffle time series data
   - Always sort by date first

2. **Feature Leakage**
   - Rolling stats, target encoding, lag features
   - Compute only from past data

3. **Ignoring Seasonality**
   - Q1 vs Q4 may have different patterns
   - Ensure test set covers full cycle if possible

4. **Single Train/Test Split**
   - One split may be lucky/unlucky
   - Use multiple walk-forward folds

## Related Topics

- `ensemble-methods.md` - OOF predictions with temporal CV
- `feature-engineering.md` - Safe feature computation
