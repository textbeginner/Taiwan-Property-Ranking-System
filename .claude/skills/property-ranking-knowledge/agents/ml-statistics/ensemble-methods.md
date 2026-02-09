# Ensemble Methods

Stacking ensemble architecture combining XGBoost, LightGBM, and CatBoost with Ridge meta-learner.

## Core Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Training Phase                      │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │  XGBoost    │ │  LightGBM   │ │  CatBoost   │   │
│  │  (Base 1)   │ │  (Base 2)   │ │  (Base 3)   │   │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘   │
│         │               │               │           │
│         └───────────────┼───────────────┘           │
│                         ▼                           │
│              ┌─────────────────┐                    │
│              │  OOF Predictions │                   │
│              └────────┬────────┘                    │
│                       ▼                             │
│              ┌─────────────────┐                    │
│              │ Ridge Meta-Learner│                  │
│              └─────────────────┘                    │
└─────────────────────────────────────────────────────┘
```

## Out-of-Fold (OOF) Predictions

**Purpose**: Prevent data leakage when training meta-learner.

**Process**:
1. Split training data into K folds (default: 5)
2. For each fold:
   - Train base models on K-1 folds
   - Predict on held-out fold
3. Stack all predictions = OOF predictions
4. Train meta-learner on OOF predictions

```python
def _generate_oof_predictions(self, X, y):
    """Generate OOF predictions for meta-learner training"""
    n_samples = len(X)
    n_models = 3
    oof_preds = np.zeros((n_samples, n_models))

    if self.use_temporal_cv:
        kfold = TimeSeriesSplit(n_splits=self.n_folds)
    else:
        kfold = KFold(n_splits=self.n_folds, shuffle=True)

    for fold_idx, (train_idx, val_idx) in enumerate(kfold.split(X)):
        for model_idx, model_name in enumerate(["xgboost", "lightgbm", "catboost"]):
            model = self.base_models[model_name]
            model.fit(X[train_idx], y[train_idx])
            oof_preds[val_idx, model_idx] = model.predict(X[val_idx])

    return oof_preds
```

## Meta-Learner Configuration

### Ridge Regression (Recommended)
```python
from sklearn.linear_model import Ridge

meta_learner = Ridge(alpha=1.0)  # L2 regularization prevents overfitting
```

**Why Ridge?**
- Handles correlated base model predictions
- Regularization prevents meta-learner overfitting
- Simple, interpretable weights

### Alternative Meta-Learners
| Type | Use Case | Pros | Cons |
|------|----------|------|------|
| Ridge | Default | Stable, interpretable | Linear only |
| Lasso | Feature selection | Sparse weights | May zero useful models |
| Linear | No regularization | Unbiased | May overfit |
| LightGBM | Non-linear stacking | Captures interactions | More complex |

## Prediction Flow

```python
def predict(self, X):
    """Final prediction = meta_learner(base predictions)"""
    base_preds = np.column_stack([
        self.base_models["xgboost"].predict(X),
        self.base_models["lightgbm"].predict(X),
        self.base_models["catboost"].predict(X),
    ])
    return self.meta_learner.predict(base_preds)
```

## Model Agreement Score

Measures consistency across base models:

```python
def compute_model_agreement(xgb_pred, lgb_pred, cat_pred):
    """Model agreement = 1 - coefficient of variation"""
    std_preds = np.std([xgb_pred, lgb_pred, cat_pred], axis=0)
    mean_preds = np.mean([xgb_pred, lgb_pred, cat_pred], axis=0)
    cv = np.mean(std_preds / mean_preds)
    agreement = 1 - cv
    return agreement  # Higher = more agreement
```

**Interpretation**:
- Agreement > 0.95: High confidence
- Agreement 0.85-0.95: Normal
- Agreement < 0.85: Models disagree, investigate

## Common Pitfalls

1. **Data Leakage in OOF**
   - Always use held-out fold for predictions
   - Never include validation samples in training

2. **Correlated Base Models**
   - Use diverse algorithms (tree-based here)
   - Different hyperparameters add diversity

3. **Overfitting Meta-Learner**
   - Use regularization (Ridge)
   - Keep meta-learner simple

4. **Temporal Data**
   - Use `TimeSeriesSplit` instead of `KFold`
   - Prevents future-to-past leakage

## Implementation Template

```python
class StackingEnsemble:
    def __init__(self, n_folds=5, use_temporal_cv=False):
        self.n_folds = n_folds
        self.use_temporal_cv = use_temporal_cv
        self.meta_learner = Ridge(alpha=1.0)
        self.base_models = {
            "xgboost": XGBRegressor(...),
            "lightgbm": LGBMRegressor(...),
            "catboost": CatBoostRegressor(...),
        }

    def fit(self, X, y, X_val=None, y_val=None):
        # 1. Generate OOF predictions
        oof_preds = self._generate_oof_predictions(X, y)

        # 2. Train meta-learner on OOF
        self.meta_learner.fit(oof_preds, y)

        # 3. Retrain base models on full data
        for name, model in self.base_models.items():
            model.fit(X, y, eval_set=[(X_val, y_val)] if X_val else None)

        return self
```

## Related Topics

- `gradient-boosting.md` - Base model configuration
- `time-series-validation.md` - Temporal cross-validation
