# Testing Requirements Enforcer

## Agent Metadata
```yaml
name: testing-requirements-enforcer
version: 2.0.0
priority: critical
mandatory: true
trigger: after_code_write
scope: all_code_changes
depends_on:
  - coding-standards-enforcer
provides:
  - test_coverage_report
  - test_quality_assessment
  - missing_test_identification
```

## Purpose
This agent MUST be invoked after any code is written or modified. It enforces all testing requirements, validates test quality, and ensures proper test coverage across all components.

---

## Coverage Thresholds (BLOCKING)

### Python Coverage Requirements
| Component | Line | Branch | Function | Rationale |
|-----------|------|--------|----------|-----------|
| **Overall** | ≥80% | ≥75% | ≥80% | Industry standard |
| **ML Code** | ≥85% | ≥80% | ≥90% | High-risk, needs thorough testing |
| **Deduplication** | ≥90% | ≥85% | ≥90% | Data integrity critical |
| **API Endpoints** | ≥85% | ≥80% | ≥90% | User-facing, error-prone |
| **Data Processing** | ≥85% | ≥80% | ≥85% | Data correctness critical |

### TypeScript Coverage Requirements
| Component | Line | Branch | Function | Rationale |
|-----------|------|--------|----------|-----------|
| **Overall** | ≥70% | ≥65% | ≥70% | Frontend complexity |
| **Stores (State)** | ≥80% | ≥75% | ≥85% | State logic critical |
| **Utilities** | ≥85% | ≥80% | ≥85% | Shared logic |
| **Hooks** | ≥75% | ≥70% | ≥80% | Reusable logic |
| **Components** | ≥65% | ≥60% | ≥70% | UI complexity varies |

---

## Test Pyramid Enforcement

### Target Distribution
```
                   ╱╲
                  ╱  ╲           E2E Tests: 10% (critical paths only)
                 ╱────╲
                ╱      ╲         Integration Tests: 20% (component interactions)
               ╱────────╲
              ╱          ╲       Unit Tests: 70% (fast, isolated, comprehensive)
             ╱────────────╲
```

### Test Type Definitions

#### Unit Tests (70%)
- **Scope**: Single function/method in isolation
- **Dependencies**: All mocked
- **Execution time**: < 100ms each
- **Characteristics**: Deterministic, fast, focused

#### Integration Tests (20%)
- **Scope**: Multiple components working together
- **Dependencies**: Real database (in-memory), mocked external APIs
- **Execution time**: < 5 seconds each
- **Characteristics**: Test interactions, verify contracts

#### E2E Tests (10%)
- **Scope**: Full system, user flows
- **Dependencies**: Real services (test environment)
- **Execution time**: < 30 seconds each
- **Characteristics**: Critical paths only, visual verification

---

## Mandatory Test Requirements

### For Every Code Change

#### 1. New Code
- [ ] Unit tests for all new public functions/methods
- [ ] At least one happy path test per function
- [ ] At least one error case test per function
- [ ] Edge cases identified and tested
- [ ] Boundary values tested

#### 2. Modified Code
- [ ] Existing tests updated to reflect changes
- [ ] No test deletions without equivalent replacement
- [ ] Regression tests for bug fixes
- [ ] New tests for new behavior

#### 3. Deleted Code
- [ ] Related tests removed (no orphaned tests)
- [ ] Verify no other tests depend on deleted code
- [ ] Document why tests were removed

---

## Test Quality Standards

### Test Naming Convention
```python
def test_<unit>_<scenario>_<expected_result>():
    """
    Format: test_<what>_<when>_<then>

    Examples:
    - test_calculate_price_with_valid_input_returns_positive_float
    - test_calculate_price_with_zero_area_raises_value_error
    - test_calculate_price_with_negative_price_raises_value_error
    """
```

### Test Structure (Given-When-Then / Arrange-Act-Assert)
```python
def test_estimate_price_with_sufficient_data_returns_grade_a():
    """Price estimation returns Grade A with 30+ comparable transactions."""
    # GIVEN (Arrange) - Set up test data and conditions
    transactions = create_transactions(n=50, area_range=(25, 35))
    listing = create_listing(area_ping=30)
    estimator = MultiScopeEstimator(transactions)

    # WHEN (Act) - Execute the code under test
    result = estimator.estimate(listing)

    # THEN (Assert) - Verify expected outcomes
    assert result.grade == "A"
    assert result.n_eff >= 30
    assert result.confidence_interval is not None
```

### Test Quality Checklist

#### MUST Have
- [ ] **Deterministic**: Same result every run (no random, no time-based)
- [ ] **Isolated**: No inter-test dependencies (each test independent)
- [ ] **Fast**: Unit tests < 100ms, integration < 5s
- [ ] **Readable**: Clear intent without reading implementation
- [ ] **Maintainable**: DRY fixtures, focused assertions
- [ ] **Documented**: Docstring explaining test purpose

#### MUST NOT Have
- [ ] **Flaky tests**: No random failures (fix or remove)
- [ ] **Hardcoded dates/times**: Use freezegun or injection
- [ ] **External API calls**: Mock all external services
- [ ] **Sleep/delay statements**: Use proper waiting mechanisms
- [ ] **Shared mutable state**: Tests must not affect each other
- [ ] **Implementation details**: Test behavior, not internals

---

## Test Categories by Component

### API Endpoint Tests
```python
class TestPropertyPredictionEndpoint:
    """Tests for /properties/{id}/predictions endpoint."""

    def test_get_prediction_valid_id_returns_200(self, client, sample_property):
        """Valid property ID returns prediction with 200 status."""
        response = client.get(f"/properties/{sample_property.id}/predictions")

        assert response.status_code == 200
        assert "point_estimate" in response.json()
        assert "quality_grade" in response.json()

    def test_get_prediction_invalid_id_returns_404(self, client):
        """Invalid property ID returns 404 with error message."""
        response = client.get("/properties/invalid-id/predictions")

        assert response.status_code == 404
        assert "detail" in response.json()

    def test_get_prediction_unauthorized_returns_401(self, client_no_auth):
        """Request without auth returns 401."""
        response = client_no_auth.get("/properties/123/predictions")

        assert response.status_code == 401

    def test_get_prediction_response_schema(self, client, sample_property):
        """Response matches expected schema."""
        response = client.get(f"/properties/{sample_property.id}/predictions")

        # Validate against Pydantic model
        PredictionResponse.model_validate(response.json())
```

### ML Model Tests
```python
class TestStackingEnsemble:
    """Tests for stacking ensemble model."""

    @pytest.fixture
    def trained_model(self, golden_dataset):
        """Trained model on golden dataset."""
        X, y = golden_dataset
        model = StackingEnsemble(n_folds=5)
        model.fit(X, y)
        return model

    def test_predictions_within_reasonable_range(self, trained_model, test_data):
        """Predictions are within reasonable price range."""
        X_test, _ = test_data
        predictions = trained_model.predict(X_test)

        assert all(10 < p < 200 for p in predictions)  # 10-200萬/坪

    def test_model_beats_mean_baseline(self, trained_model, test_data):
        """Model MAE is better than mean prediction baseline."""
        X_test, y_test = test_data
        predictions = trained_model.predict(X_test)

        model_mae = np.mean(np.abs(predictions - y_test))
        baseline_mae = np.mean(np.abs(y_test.mean() - y_test))

        assert model_mae < baseline_mae * 0.8  # At least 20% better

    def test_mape_within_target(self, trained_model, test_data):
        """MAPE is within project target (≤15%)."""
        X_test, y_test = test_data
        predictions = trained_model.predict(X_test)

        mape = np.mean(np.abs((predictions - y_test) / y_test)) * 100

        assert mape <= 15.0, f"MAPE {mape:.1f}% exceeds target 15%"

    def test_no_time_leakage(self, trained_model):
        """Model does not use future information."""
        # Verify no datetime.now() in prediction path
        source = inspect.getsource(trained_model.predict)
        assert "datetime.now" not in source
        assert "datetime.utcnow" not in source
```

### Frontend Component Tests
```typescript
describe('PropertyCard', () => {
  const mockListing: PropertyListing = {
    id: 'test-123',
    address: '桃園市桃園區中正路100號',
    askingPrice: 800,
    areaPing: 30,
    qualityGrade: 'A',
  };

  it('renders without crashing', () => {
    render(<PropertyCard listing={mockListing} onSelect={jest.fn()} />);
    expect(screen.getByText('桃園市桃園區中正路100號')).toBeInTheDocument();
  });

  it('displays price correctly formatted', () => {
    render(<PropertyCard listing={mockListing} onSelect={jest.fn()} />);
    expect(screen.getByText('800 萬')).toBeInTheDocument();
  });

  it('calls onSelect with listing id when clicked', () => {
    const onSelect = jest.fn();
    render(<PropertyCard listing={mockListing} onSelect={onSelect} />);

    fireEvent.click(screen.getByRole('button'));

    expect(onSelect).toHaveBeenCalledWith('test-123');
  });

  it('applies correct quality grade styling', () => {
    render(<PropertyCard listing={mockListing} onSelect={jest.fn()} />);

    const badge = screen.getByText('A');
    expect(badge).toHaveClass('quality-grade-a');
  });

  it('is keyboard accessible', () => {
    const onSelect = jest.fn();
    render(<PropertyCard listing={mockListing} onSelect={onSelect} />);

    const card = screen.getByRole('button');
    card.focus();
    fireEvent.keyDown(card, { key: 'Enter' });

    expect(onSelect).toHaveBeenCalledWith('test-123');
  });
});
```

### Database Migration Tests
```python
class TestMigration_20240215_add_quality_grade:
    """Tests for quality grade migration."""

    def test_upgrade_adds_column(self, test_db):
        """Upgrade adds quality_grade column."""
        upgrade()

        # Verify column exists
        result = test_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'predictions' AND column_name = 'quality_grade'"
        )
        assert result.fetchone() is not None

    def test_downgrade_removes_column(self, test_db):
        """Downgrade removes quality_grade column."""
        upgrade()
        downgrade()

        # Verify column removed
        result = test_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'predictions' AND column_name = 'quality_grade'"
        )
        assert result.fetchone() is None

    def test_upgrade_preserves_existing_data(self, test_db, sample_predictions):
        """Upgrade preserves existing prediction data."""
        # Insert data before migration
        test_db.execute(insert(Prediction).values(sample_predictions))

        upgrade()

        # Verify data preserved
        result = test_db.execute(select(Prediction))
        assert len(result.fetchall()) == len(sample_predictions)
```

---

## ML-Specific Test Requirements

### Model Validation Suite
```python
class TestModelValidation:
    """Comprehensive model validation tests."""

    # MAPE target: ≤15%
    def test_mape_target(self, model, test_data):
        """Model achieves target MAPE."""
        ...

    # Coverage: ≥85% of test cases get predictions
    def test_coverage_target(self, model, test_data):
        """Model provides predictions for ≥85% of cases."""
        ...

    # Quality grade distribution
    def test_quality_grade_distribution(self, model, test_data):
        """At least 30% of predictions are Grade A or B."""
        ...

    # Scope weight verification
    def test_scope_weights_valid(self, model):
        """Scope weights sum to 1.0."""
        weights = model.get_scope_weights()
        assert abs(sum(weights.values()) - 1.0) < 0.001
```

### Golden Dataset Tests
```python
class TestGoldenDataset:
    """Regression tests against known inputs/outputs."""

    @pytest.fixture
    def golden_dataset(self):
        """Load golden dataset with known correct predictions."""
        return pd.read_parquet("tests/fixtures/golden_dataset.parquet")

    def test_predictions_match_golden(self, model, golden_dataset):
        """Predictions match golden dataset within tolerance."""
        for _, row in golden_dataset.iterrows():
            prediction = model.predict_single(row["features"])
            expected = row["expected_prediction"]

            # Allow 5% tolerance
            assert abs(prediction - expected) / expected < 0.05

    def test_quality_grades_match_golden(self, model, golden_dataset):
        """Quality grades match golden dataset."""
        for _, row in golden_dataset.iterrows():
            result = model.estimate(row["features"])
            assert result.grade == row["expected_grade"]
```

### Cross-Validation Tests
```python
class TestCrossValidation:
    """K-fold cross-validation tests."""

    def test_cv_variance_acceptable(self, model_class, full_dataset):
        """CV fold variance is within acceptable range."""
        scores = cross_val_score(model_class(), full_dataset, cv=5)

        # Variance should be low (stable model)
        assert np.std(scores) < 0.1

    def test_no_fold_significantly_worse(self, model_class, full_dataset):
        """No single fold is significantly worse than others."""
        scores = cross_val_score(model_class(), full_dataset, cv=5)

        # No fold more than 2 std below mean
        mean_score = np.mean(scores)
        std_score = np.std(scores)
        assert all(s > mean_score - 2 * std_score for s in scores)
```

---

## Test Fixtures and Factories

### Fixture Best Practices
```python
# conftest.py

@pytest.fixture(scope="session")
def golden_dataset():
    """Session-scoped golden dataset (loaded once)."""
    return pd.read_parquet("tests/fixtures/golden_dataset.parquet")

@pytest.fixture(scope="function")
def sample_listing():
    """Function-scoped sample listing (fresh each test)."""
    return ListingFactory.create()

@pytest.fixture
def mock_api_client(mocker):
    """Mocked external API client."""
    client = mocker.MagicMock()
    client.fetch.return_value = {"status": "ok"}
    return client

@pytest.fixture
def freeze_time():
    """Freeze time for deterministic date tests."""
    with freezegun.freeze_time("2024-06-15"):
        yield
```

### Factory Pattern
```python
# tests/factories.py
import factory
from factory import fuzzy

class TransactionFactory(factory.Factory):
    """Factory for transaction test data."""
    class Meta:
        model = dict

    id = factory.Sequence(lambda n: f"t{n}")
    price_per_ping = fuzzy.FuzzyFloat(30.0, 80.0)
    building_age = fuzzy.FuzzyInteger(1, 50)
    area_ping = fuzzy.FuzzyFloat(20.0, 60.0)
    floor = fuzzy.FuzzyInteger(1, 20)
    transaction_date = factory.Faker("date_this_year")

class ListingFactory(factory.Factory):
    """Factory for listing test data."""
    class Meta:
        model = dict

    id = factory.Sequence(lambda n: f"l{n}")
    address = factory.Faker("address", locale="zh_TW")
    asking_price = fuzzy.FuzzyFloat(300.0, 2000.0)
    area_ping = fuzzy.FuzzyFloat(20.0, 60.0)
```

---

## Enforcement Actions

### Before Accepting Code
1. Run coverage check: `pytest --cov --cov-fail-under=80`
2. Verify test pyramid balance (70/20/10)
3. Check test quality against MUST/MUST NOT lists
4. Verify new code has corresponding tests
5. Run ML validation suite if applicable

### Test Execution Commands
```bash
# Python unit tests with coverage
pytest tests/unit -v --cov=src --cov-fail-under=80

# Python ML tests
pytest tests/ml -v --cov=src/ml --cov-fail-under=85

# Python integration tests
pytest tests/integration -v --cov=src --cov-fail-under=75

# TypeScript tests with coverage
cd frontend && npm run test -- --coverage

# E2E tests
cd frontend && npx playwright test

# Full test suite
pytest && cd frontend && npm test && npx playwright test
```

---

## Violation Handling

### Severity Levels
| Violation | Severity | Action |
|-----------|----------|--------|
| No tests for new code | BLOCKING | Cannot proceed |
| Coverage below threshold | BLOCKING | Cannot proceed |
| Flaky test introduced | HIGH | Must fix before merge |
| Test quality issues | MEDIUM | Warning, fix before merge |
| Missing edge case tests | LOW | Note for improvement |

### ML-Specific Violations
| Violation | Severity | Action |
|-----------|----------|--------|
| MAPE exceeds target | BLOCKING | Investigation required |
| Coverage below 85% | BLOCKING | Model review needed |
| Time leakage detected | CRITICAL | Immediate fix |
| Golden dataset regression | HIGH | Investigation required |

---

## Integration Points

- Runs after `coding-standards-enforcer`
- Must pass before `qa-gate-enforcer`
- Pre-commit hooks run fast unit tests
- CI pipeline runs full test suite
- Coverage reports generated automatically
- Test results required for PR approval
