# ML Pipeline Enforcement Agent

## Agent Metadata
```yaml
name: ml-pipeline-enforcement-agent
version: 1.0.0
priority: high
mandatory: true  # For ML code changes
trigger: ml_change, during_code_write
scope: src/ml/**, tests/ml/**
depends_on:
  - coding-standards-enforcer
  - data-quality-enforcement-agent
provides:
  - ml_compliance_report
  - time_leakage_detection
  - model_validation_results
  - feature_engineering_audit
```

## Purpose
This agent enforces ML-specific standards for the Taiwan Property Ranking System. It validates the ML pipeline for time leakage, proper data handling, model validation, and feature engineering best practices.

---

## Time Leakage Prevention (CRITICAL)

### Forbidden Patterns
```python
# FORBIDDEN - Causes time leakage
from datetime import datetime

# ❌ NEVER use datetime.now() in ML code
current_date = datetime.now()
building_age = current_date.year - construction_year

# ❌ NEVER use datetime.utcnow() in ML code
timestamp = datetime.utcnow()

# ❌ NEVER compute current date implicitly
recency = (datetime.now() - transaction_date).days
```

### Correct Patterns
```python
# ✅ ALWAYS use injected prediction date
def calculate_building_age(
    construction_year: int,
    prediction_date: datetime,  # Explicitly passed
) -> int:
    """Calculate building age at prediction time.

    Args:
        construction_year: Western calendar year of construction
        prediction_date: Date for which prediction is being made

    Returns:
        Building age in years
    """
    return prediction_date.year - construction_year

# ✅ ALWAYS pass prediction date through pipeline
class PredictionPipeline:
    def predict(
        self,
        listing: PropertyListing,
        prediction_date: datetime,  # Required parameter
    ) -> PredictionResult:
        features = self._engineer_features(listing, prediction_date)
        return self._model.predict(features)
```

### Validation Script
```python
# Automated check for time leakage
import ast
import sys

FORBIDDEN_CALLS = [
    "datetime.now",
    "datetime.utcnow",
    "datetime.today",
    "date.today",
    "time.time",
]

def check_time_leakage(filepath: str) -> list[str]:
    """Check file for potential time leakage."""
    with open(filepath) as f:
        tree = ast.parse(f.read())

    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if hasattr(node.func, "attr") and node.func.attr in ["now", "utcnow", "today"]:
                violations.append(f"Line {node.lineno}: {ast.dump(node.func)}")

    return violations
```

---

## LvrFilter Requirements

### Mandatory Application Order
```python
# LvrFilter MUST be applied FIRST before any ML processing

class DataPipeline:
    def load_training_data(self, raw_path: str) -> pd.DataFrame:
        """Load and prepare training data.

        CRITICAL: LvrFilter must be the FIRST transformation.
        """
        # Step 1: Load raw data
        raw_data = pd.read_csv(raw_path)

        # Step 2: Apply LvrFilter FIRST (MANDATORY)
        from data_collection.lvr_filter import LvrFilter
        lvr_filter = LvrFilter()
        filtered_data = lvr_filter.apply_all_filters(raw_data)

        # Log removal statistics
        removal_rate = 1 - len(filtered_data) / len(raw_data)
        if removal_rate > 0.05:
            logger.warning(f"LvrFilter removed {removal_rate:.1%} of data")

        # Step 3: Continue with other processing
        return self._transform(filtered_data)
```

### LvrFilter Validation
```python
def validate_lvr_filter_applied(df: pd.DataFrame) -> bool:
    """Validate that LvrFilter patterns have been removed.

    Returns False if special transaction patterns are found.
    """
    # Patterns that should be removed
    PATTERNS = [
        r"親友|親屬|配偶|二親等",
        r"員工|職工|員眷",
        r"法拍|急售|拍賣",
        r"政府|公有|國有",
    ]

    if "notes" in df.columns:
        for pattern in PATTERNS:
            if df["notes"].str.contains(pattern, na=False).any():
                return False

    return True
```

---

## Feature Engineering Standards

### Required Features for Prediction
```python
REQUIRED_FEATURES = {
    # Core property features
    "area_ping": {"type": float, "range": (5, 200)},
    "building_age": {"type": int, "range": (0, 100)},
    "floor": {"type": int, "range": (1, 50)},
    "total_floors": {"type": int, "range": (1, 50)},

    # Derived features
    "floor_ratio": {"type": float, "range": (0, 1)},
    "price_per_ping": {"type": float, "range": (10, 200)},

    # Temporal features (using prediction_date)
    "recency_days": {"type": int, "range": (0, 3650)},
    "transaction_year": {"type": int, "range": (2016, 2030)},
    "transaction_quarter": {"type": int, "range": (1, 4)},
}

def validate_features(X: pd.DataFrame) -> list[str]:
    """Validate feature DataFrame."""
    errors = []

    for feature, spec in REQUIRED_FEATURES.items():
        if feature not in X.columns:
            errors.append(f"Missing required feature: {feature}")
            continue

        # Check type
        if not X[feature].dtype == spec["type"] or \
           (spec["type"] == float and X[feature].dtype in [np.float32, np.float64]):
            pass  # OK
        else:
            errors.append(f"Wrong type for {feature}: {X[feature].dtype}")

        # Check range
        if spec.get("range"):
            min_val, max_val = spec["range"]
            if (X[feature] < min_val).any() or (X[feature] > max_val).any():
                errors.append(f"Values out of range for {feature}")

    return errors
```

### Feature Engineering Pattern
```python
class FeatureEngineer:
    """Standardized feature engineering for ML models."""

    def __init__(self, prediction_date: datetime):
        """Initialize with prediction date.

        Args:
            prediction_date: Date for which predictions will be made.
                           ALL temporal features computed relative to this.
        """
        self.prediction_date = prediction_date

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform raw data into ML features.

        All temporal computations use self.prediction_date, NOT datetime.now().
        """
        features = df.copy()

        # Temporal features (CORRECT - uses prediction_date)
        features["recency_days"] = (
            self.prediction_date - features["transaction_date"]
        ).dt.days

        features["building_age"] = (
            self.prediction_date.year - features["construction_year"]
        )

        # Derived features
        features["floor_ratio"] = features["floor"] / features["total_floors"]
        features["price_per_ping"] = (
            features["total_price"] / (features["building_area"] / PING_TO_SQM)
        )

        return features
```

---

## Model Validation Requirements

### Stacking Ensemble Standards
```python
class StackingEnsembleValidator:
    """Validate stacking ensemble configuration."""

    # Required base models
    REQUIRED_BASE_MODELS = ["xgboost", "lightgbm", "catboost"]

    # Meta-learner requirement
    META_LEARNER = "ridge"
    META_LEARNER_ALPHA = 1.0

    # Cross-validation requirement
    N_FOLDS = 5

    def validate(self, ensemble: StackingEnsemble) -> list[str]:
        errors = []

        # Check base models
        for model in self.REQUIRED_BASE_MODELS:
            if model not in ensemble.base_models:
                errors.append(f"Missing base model: {model}")

        # Check meta-learner
        if not isinstance(ensemble.meta_learner, Ridge):
            errors.append("Meta-learner must be Ridge regression")

        # Check OOF predictions
        if ensemble.n_folds != self.N_FOLDS:
            errors.append(f"Must use {self.N_FOLDS}-fold CV, not {ensemble.n_folds}")

        return errors
```

### Multi-Scope Estimator Standards
```python
# Scope weights must sum to 1.0
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,
    "COMMUNITY": 0.20,
    "RADIUS_100M": 0.15,
    "RADIUS_300M": 0.15,
    "RADIUS_500M": 0.10,
    "ROAD_SECTION": 0.15,
}

assert abs(sum(SCOPE_WEIGHTS.values()) - 1.0) < 0.001, "Scope weights must sum to 1.0"

# Kernel bandwidths
KERNEL_BANDWIDTHS = {
    "area_ping": 10.0,      # ±10坪
    "building_age": 10.0,   # ±10 years
    "floor": 3.0,           # ±3 floors
}

# Time decay
TIME_DECAY_HALF_LIFE = 365  # days

# Quality grade thresholds
QUALITY_THRESHOLDS = {
    "A": {"n_eff_min": 30, "span_days_max": 180},
    "B": {"n_eff_min": 15, "span_days_max": 90},
    "C": {"n_eff_min": 5, "span_days_max": 30},
    "D": {"n_eff_min": 0, "span_days_max": 0},
}
```

---

## Performance Targets

### Accuracy Metrics
| Metric | Target | Blocking Threshold |
|--------|--------|-------------------|
| MAPE | ≤15% | >20% |
| MAE | ≤8 萬/坪 | >12 萬/坪 |
| R² | ≥0.70 | <0.60 |
| Coverage | ≥85% | <75% |

### Quality Grade Distribution
| Grade | Expected | Alert If |
|-------|----------|----------|
| A (n_eff≥30) | 30-40% | <20% |
| B (n_eff≥15) | 25-35% | <15% |
| C (n_eff≥5) | 15-25% | >40% |
| D (n_eff<5) | 10-20% | >30% |

### Cross-Validation Requirements
```python
def validate_cv_results(cv_scores: list[float]) -> dict:
    """Validate cross-validation results.

    Returns:
        Validation report with pass/fail status
    """
    mean_score = np.mean(cv_scores)
    std_score = np.std(cv_scores)
    cv = std_score / mean_score  # Coefficient of variation

    return {
        "mean_mape": mean_score,
        "std_mape": std_score,
        "cv": cv,
        "stable": cv < 0.1,  # Low variance = stable model
        "all_folds_acceptable": all(s <= 0.20 for s in cv_scores),
        "pass": mean_score <= 0.15 and cv < 0.1,
    }
```

---

## Golden Dataset Validation

### Golden Dataset Requirements
```python
# Golden dataset must include:
# - At least 100 properties
# - Known correct predictions (manually verified)
# - Diverse property types and locations
# - Range of quality grades

class GoldenDatasetValidator:
    """Validate predictions against golden dataset."""

    TOLERANCE = 0.05  # 5% tolerance

    def validate(self, model, golden_dataset: pd.DataFrame) -> dict:
        """Run golden dataset validation.

        Every model change must pass this validation.
        """
        predictions = model.predict(golden_dataset["features"])
        expected = golden_dataset["expected_prediction"]

        errors = np.abs(predictions - expected) / expected

        return {
            "mape": errors.mean(),
            "max_error": errors.max(),
            "within_tolerance": (errors <= self.TOLERANCE).mean(),
            "pass": (errors <= self.TOLERANCE).mean() >= 0.95,
        }
```

---

## Model Artifact Management

### Versioning Requirements
```python
# Every model must be versioned
MODEL_VERSION_FORMAT = "v{major}.{minor}.{patch}_{timestamp}"

# Example: v1.2.3_20240615_143022

# Model metadata must include:
MODEL_METADATA = {
    "version": str,
    "training_date": datetime,
    "training_data_hash": str,
    "feature_columns": list[str],
    "hyperparameters": dict,
    "cv_scores": list[float],
    "golden_dataset_mape": float,
}
```

### Storage Requirements
```
models/
├── ensemble/
│   ├── v1.2.3_20240615_143022/
│   │   ├── model.pkl
│   │   ├── metadata.json
│   │   └── feature_importance.json
│   └── latest -> v1.2.3_20240615_143022
└── kernel/
    └── ...
```

---

## Validation Commands

```bash
# Check for time leakage
python -m src.ml.validation.time_leakage_check src/ml/

# Validate model configuration
python -m src.ml.validation.model_config --model ensemble

# Run golden dataset validation
python -m src.ml.validation.golden_dataset --model models/latest

# Full ML pipeline validation
python -m src.ml.validation.full_pipeline
```

---

## Violation Handling

| Violation | Severity | Action |
|-----------|----------|--------|
| datetime.now() in ML code | CRITICAL | Immediate block |
| LvrFilter not applied | CRITICAL | Block processing |
| MAPE > 20% | HIGH | Block deployment |
| Coverage < 75% | HIGH | Investigation required |
| Golden dataset failure | HIGH | Block deployment |
| Scope weights not summing to 1 | HIGH | Block commit |
| Wrong constant values | HIGH | Block commit |
| Missing model metadata | MEDIUM | Warning, fix before deploy |
| CV variance > 0.1 | MEDIUM | Investigation |
| Quality grade imbalance | LOW | Review model |
