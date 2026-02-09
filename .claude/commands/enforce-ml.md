# /enforce-ml

Run ML pipeline enforcement checks.

## Usage
```
/enforce-ml [--check-leakage] [--validate-model] [--golden-dataset]
```

## ML Pipeline Checks

### 1. Time Leakage Detection (CRITICAL)
```bash
# Scan ML code for time leakage patterns
python -m src.ml.validation.time_leakage_check src/ml/
```

Forbidden patterns:
- `datetime.now()`
- `datetime.utcnow()`
- `datetime.today()`
- `date.today()`
- `time.time()`

### 2. LvrFilter Verification
- [ ] LvrFilter applied FIRST to transaction data
- [ ] Removal rate within expected range (0.5-3%)
- [ ] Special transactions properly filtered

### 3. Model Configuration Validation
```bash
# Validate model configuration
python -m src.ml.validation.model_config --model ensemble
```

Checks:
- [ ] Required base models (XGBoost, LightGBM, CatBoost)
- [ ] Meta-learner is Ridge regression
- [ ] 5-fold cross-validation configured
- [ ] Scope weights sum to 1.0

### 4. Golden Dataset Validation
```bash
# Run golden dataset regression tests
python -m src.ml.validation.golden_dataset --model models/latest
```

Requirements:
- [ ] 95% of predictions within 5% tolerance
- [ ] Quality grades match expected
- [ ] No regressions from previous version

### 5. Performance Metrics
```bash
# Validate model meets targets
python -m src.ml.validation.metrics --model models/latest
```

Targets:
| Metric | Target | Blocking |
|--------|--------|----------|
| MAPE | ≤15% | ≤20% |
| Coverage | ≥85% | ≥75% |
| Quality A+B | ≥40% | ≥30% |

---

## Critical Constants Validation

```python
# These must be correct
PING_TO_SQM = 3.30579  # 坪 to m²
WAN = 10000            # 萬

# Quality grades
QUALITY_A_N_EFF = 30
QUALITY_B_N_EFF = 15
QUALITY_C_N_EFF = 5

# Scope weights (must sum to 1.0)
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,
    "COMMUNITY": 0.20,
    "RADIUS_100M": 0.15,
    "RADIUS_300M": 0.15,
    "RADIUS_500M": 0.10,
    "ROAD_SECTION": 0.15,
}
```

---

## Quick Commands

```bash
# Full ML validation
python -m src.ml.validation.full_pipeline

# Time leakage only
python -m src.ml.validation.time_leakage_check src/ml/

# Golden dataset only
python -m src.ml.validation.golden_dataset --model models/latest

# ML tests with coverage
pytest tests/ml -v --cov=src/ml --cov-fail-under=85
```

---

## Blocking Violations

- datetime.now() in ML code (CRITICAL)
- LvrFilter not applied (CRITICAL)
- MAPE > 20% (HIGH)
- Golden dataset regression (HIGH)
- Scope weights not summing to 1.0 (HIGH)
- Wrong constant values (HIGH)

---

## Agent Reference
This command invokes: `ml-pipeline-enforcement-agent`
