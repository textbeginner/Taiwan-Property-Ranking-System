# Gradient Boosting Models

Configuration and tuning for XGBoost, LightGBM, and CatBoost in property price prediction.

## Model Comparison

| Feature | XGBoost | LightGBM | CatBoost |
|---------|---------|----------|----------|
| Speed | Medium | Fast | Slow (train), Fast (predict) |
| Memory | High | Low | Medium |
| Categorical | Manual encoding | Native | Native (best) |
| GPU Support | Yes | Yes | Yes |
| Regularization | L1/L2 | L1/L2 | L2 + ordered boosting |

## XGBoost Configuration

```python
import xgboost as xgb

xgb_params = {
    # Core parameters
    "n_estimators": 1000,
    "max_depth": 6,
    "learning_rate": 0.05,
    "min_child_weight": 10,

    # Regularization
    "reg_alpha": 0.1,      # L1
    "reg_lambda": 1.0,     # L2
    "gamma": 0.1,          # Min loss reduction for split

    # Subsampling (reduce overfitting)
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "colsample_bylevel": 0.8,

    # GPU acceleration
    "tree_method": "gpu_hist" if use_gpu else "hist",
    "device": "cuda" if use_gpu else "cpu",

    # Early stopping
    "early_stopping_rounds": 50,

    # Reproducibility
    "random_state": 42,
}

model = xgb.XGBRegressor(**xgb_params)
```

## LightGBM Configuration

```python
import lightgbm as lgb

lgb_params = {
    # Core parameters
    "n_estimators": 1000,
    "num_leaves": 31,          # 2^max_depth - 1
    "max_depth": -1,           # No limit, controlled by num_leaves
    "learning_rate": 0.05,
    "min_child_samples": 20,

    # Regularization
    "reg_alpha": 0.1,
    "reg_lambda": 1.0,
    "min_split_gain": 0.01,

    # Subsampling
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "subsample_freq": 1,

    # Speed optimization
    "n_jobs": -1,
    "device": "gpu" if use_gpu else "cpu",

    # Early stopping
    "early_stopping_rounds": 50,

    # Reproducibility
    "random_state": 42,
    "verbose": -1,
}

model = lgb.LGBMRegressor(**lgb_params)
```

## CatBoost Configuration

```python
import catboost as cb

cb_params = {
    # Core parameters
    "iterations": 1000,
    "depth": 6,
    "learning_rate": 0.05,
    "min_data_in_leaf": 20,

    # Regularization
    "l2_leaf_reg": 3.0,
    "random_strength": 1.0,
    "bagging_temperature": 0.5,

    # Categorical features (CatBoost excels here)
    "cat_features": ["district", "building_type", "parking_type"],

    # Ordered boosting (reduces overfitting)
    "boosting_type": "Ordered",  # or "Plain" for speed

    # GPU acceleration
    "task_type": "GPU" if use_gpu else "CPU",

    # Early stopping
    "early_stopping_rounds": 50,

    # Reproducibility
    "random_seed": 42,
    "verbose": False,
}

model = cb.CatBoostRegressor(**cb_params)
```

## Hyperparameter Tuning

### Key Parameters by Priority

1. **Learning Rate & Iterations** (Most Important)
   - Lower learning_rate = more iterations needed
   - Start with 0.1, reduce to 0.01-0.05 for final model

2. **Tree Structure**
   - `max_depth`: 4-8 for tabular data
   - `num_leaves` (LightGBM): 15-127
   - Deeper trees = more overfitting risk

3. **Regularization**
   - `reg_lambda` (L2): 0.1-10.0
   - `reg_alpha` (L1): 0-1.0
   - `min_child_weight`/`min_child_samples`: 10-50

4. **Subsampling**
   - `subsample`: 0.6-0.9
   - `colsample_bytree`: 0.6-0.9

### Optuna Tuning Example

```python
import optuna

def objective(trial):
    params = {
        "learning_rate": trial.suggest_float("lr", 0.01, 0.1, log=True),
        "max_depth": trial.suggest_int("depth", 4, 8),
        "reg_lambda": trial.suggest_float("lambda", 0.1, 10.0, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 0.9),
        "colsample_bytree": trial.suggest_float("colsample", 0.6, 0.9),
    }

    model = xgb.XGBRegressor(**params, n_estimators=1000)

    # Use cross-validation
    cv_scores = cross_val_score(model, X, y, cv=5, scoring="neg_mean_absolute_error")
    return cv_scores.mean()

study = optuna.create_study(direction="maximize")
study.optimize(objective, n_trials=100)
```

## Feature Importance

```python
# XGBoost
importance = model.feature_importances_

# SHAP values (more accurate)
import shap
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X)
shap.summary_plot(shap_values, X)
```

## Property-Specific Considerations

### Categorical Encoding
- **CatBoost**: Pass categorical columns directly
- **XGBoost/LightGBM**: Use target encoding for high-cardinality (district)

```python
# Target encoding for district
from category_encoders import TargetEncoder
encoder = TargetEncoder(cols=["district"])
X_encoded = encoder.fit_transform(X, y)
```

### Building Age Importance
Building age is critical in Taiwan real estate:
```python
# Consider non-linear age effects
df["age_squared"] = df["building_age"] ** 2
df["age_bucket"] = pd.cut(df["building_age"],
    bins=[0, 10, 20, 30, 40, 50, float("inf")],
    labels=["new", "recent", "mature", "old", "very_old", "ancient"])
```

## Common Pitfalls

1. **Overfitting**
   - Use early stopping
   - Monitor train vs validation loss
   - Increase regularization

2. **GPU Memory Issues**
   - Reduce `max_bin` (LightGBM)
   - Use smaller batch sizes
   - Set `max_depth` limit

3. **Slow Training**
   - Use `hist` tree method (XGBoost)
   - Enable GPU if available
   - Reduce `n_estimators`, increase `learning_rate`

## Related Topics

- `ensemble-methods.md` - Stacking architecture
- `feature-engineering.md` - Input feature design
