# Testing Strategy
## Taiwan Property Ranking System

**Version**: 1.0.0
**Last Updated**: 2026-02-09
**Status**: Active

---

## Table of Contents

1. [Testing Philosophy](#1-testing-philosophy)
2. [Test Pyramid and Coverage Targets](#2-test-pyramid-and-coverage-targets)
3. [Directory Structure](#3-directory-structure)
4. [Unit Testing](#4-unit-testing)
5. [Integration Testing](#5-integration-testing)
6. [End-to-End Testing](#6-end-to-end-testing)
7. [ML-Specific Testing](#7-ml-specific-testing)
8. [Frontend Testing](#8-frontend-testing)
9. [Property-Based Testing](#9-property-based-testing)
10. [Performance Testing](#10-performance-testing)
11. [Security Testing](#11-security-testing)
12. [Test Data Management](#12-test-data-management)
13. [Continuous Integration](#13-continuous-integration)
14. [Test Reporting](#14-test-reporting)

---

## 1. Testing Philosophy

### 1.1 Core Principles

| Principle | Description |
|-----------|-------------|
| **Test Early, Test Often** | Write tests before or alongside code, not after |
| **Fast Feedback** | Unit tests < 100ms, integration < 1s, E2E < 30s |
| **Deterministic** | Same input = same output, no flaky tests |
| **Independent** | Tests don't depend on each other's execution order |
| **Readable** | Tests document expected behavior (Given-When-Then) |
| **Maintainable** | DRY fixtures, clear naming, minimal setup |

### 1.2 Testing Mindset

```
"Test the behavior, not the implementation"
"If it's worth building, it's worth testing"
"A bug found in development costs 10x less than in production"
```

### 1.3 Risk-Based Testing Priority

| Risk Level | Component Type | Testing Rigor |
|------------|---------------|---------------|
| **Critical** | ML predictions, price calculations, deduplication | 100% coverage, property-based, golden datasets |
| **High** | API endpoints, database operations, auth | 90% coverage, integration tests |
| **Medium** | Business logic, data transformations | 80% coverage, unit tests |
| **Low** | UI components, logging, utilities | 70% coverage, snapshot tests |

---

## 2. Test Pyramid and Coverage Targets

### 2.1 Test Pyramid

```
                    ╭─────────╮
                   │   E2E   │  10% of tests
                  │  Tests   │  Slowest, most realistic
                 ╰───────────╯
                ╭─────────────╮
               │ Integration │  20% of tests
              │    Tests     │  Medium speed, real dependencies
             ╰───────────────╯
            ╭─────────────────╮
           │   Unit Tests     │  70% of tests
          │   (Foundation)    │  Fast, isolated, deterministic
         ╰───────────────────╯
```

### 2.2 Coverage Targets by Component

| Component | Line Coverage | Branch Coverage | Function Coverage |
|-----------|--------------|-----------------|-------------------|
| **Python Overall** | ≥80% | ≥75% | ≥80% |
| **Python ML Core** | ≥85% | ≥80% | ≥90% |
| **Python Deduplication** | ≥90% | ≥85% | ≥90% |
| **Python Scrapers** | ≥75% | ≥70% | ≥80% |
| **TypeScript Overall** | ≥70% | ≥65% | ≥70% |
| **TypeScript Stores** | ≥80% | ≥75% | ≥85% |
| **TypeScript Components** | ≥65% | ≥60% | ≥70% |
| **E2E Critical Paths** | 100% | N/A | N/A |

### 2.3 Coverage Enforcement

```toml
# pyproject.toml
[tool.pytest.ini_options]
addopts = "--cov=src --cov-report=term-missing --cov-fail-under=80"

# Coverage per module
[tool.coverage.run]
branch = true
source = ["src"]

[tool.coverage.report]
fail_under = 80
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
```

---

## 3. Directory Structure

### 3.1 Backend Test Structure

```
tests/
├── __init__.py
├── conftest.py                    # Global fixtures
├── pytest.ini                     # Pytest configuration
│
├── unit/                          # Fast, isolated tests
│   ├── __init__.py
│   ├── conftest.py               # Unit test fixtures
│   ├── test_constants.py         # PING_TO_SQM, WAN, etc.
│   ├── test_price_calculator.py
│   ├── test_floor_parser.py
│   ├── test_date_converter.py
│   │
│   ├── scrapers/
│   │   ├── test_scraper_591.py
│   │   ├── test_scraper_rakuya.py
│   │   └── test_rate_limiter.py
│   │
│   ├── dedup/
│   │   ├── test_fingerprint.py
│   │   ├── test_community_matcher.py
│   │   ├── test_address_resolver.py
│   │   └── test_price_reconciler.py
│   │
│   └── ml/
│       ├── test_feature_engineering.py
│       ├── test_kernel_regression.py
│       ├── test_quality_grading.py
│       └── test_scope_estimator.py
│
├── integration/                   # Tests with real dependencies
│   ├── __init__.py
│   ├── conftest.py               # Integration fixtures (DB, etc.)
│   ├── test_database.py
│   ├── test_api_endpoints.py
│   ├── test_scraper_integration.py
│   └── test_ml_pipeline.py
│
├── e2e/                          # Full system tests
│   ├── __init__.py
│   ├── test_property_search.py
│   ├── test_prediction_workflow.py
│   └── test_ranking_generation.py
│
├── ml/                           # ML-specific validation
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_model_accuracy.py    # MAPE, MAE validation
│   ├── test_golden_dataset.py    # Regression tests
│   ├── test_cross_validation.py
│   ├── test_feature_stability.py
│   └── test_scope_consistency.py
│
├── performance/                   # Performance benchmarks
│   ├── __init__.py
│   ├── test_api_latency.py
│   ├── test_batch_prediction.py
│   └── test_database_queries.py
│
├── security/                      # Security tests
│   ├── __init__.py
│   ├── test_sql_injection.py
│   ├── test_input_validation.py
│   └── test_auth.py
│
├── property_based/                # Hypothesis tests
│   ├── __init__.py
│   ├── test_price_invariants.py
│   ├── test_dedup_idempotency.py
│   └── test_conversion_roundtrip.py
│
└── fixtures/                      # Shared test data
    ├── __init__.py
    ├── sample_listings.json
    ├── government_data_sample.csv
    ├── golden_predictions.json
    └── factory.py                # Test data factories
```

### 3.2 Frontend Test Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── PropertyCard/
│   │   │   ├── PropertyCard.tsx
│   │   │   ├── PropertyCard.test.tsx    # Co-located tests
│   │   │   └── PropertyCard.stories.tsx # Storybook
│   │   └── ...
│   │
│   ├── stores/
│   │   ├── propertyStore.ts
│   │   ├── propertyStore.test.ts
│   │   └── ...
│   │
│   └── test/
│       ├── setup.ts              # Test setup (jsdom, mocks)
│       ├── mocks/
│       │   ├── handlers.ts       # MSW handlers
│       │   └── server.ts         # MSW server
│       └── utils/
│           └── render.tsx        # Custom render with providers
│
├── e2e/                          # Playwright tests
│   ├── fixtures/
│   │   └── auth.fixture.ts
│   ├── pages/
│   │   └── property-search.spec.ts
│   └── workflows/
│       └── ranking-flow.spec.ts
│
├── vitest.config.ts
└── playwright.config.ts
```

---

## 4. Unit Testing

### 4.1 Python Unit Test Guidelines

#### Naming Convention
```python
def test_<function_name>_<scenario>_<expected_result>():
    """
    Test that <function_name> returns <expected_result> when <scenario>.
    """
    pass

# Examples:
def test_convert_roc_date_valid_date_returns_western_date():
    pass

def test_parse_floor_chinese_number_returns_integer():
    pass

def test_calculate_price_per_ping_zero_area_raises_value_error():
    pass
```

#### Given-When-Then Structure
```python
def test_price_per_ping_calculation():
    """Test price per ping calculation with typical values."""
    # Given
    total_price = 1500  # 萬
    building_area = 99.17  # m² (30 坪)

    # When
    result = calculate_price_per_ping(total_price, building_area)

    # Then
    expected = 50.0  # 萬/坪
    assert result == pytest.approx(expected, rel=0.01)
```

#### Parameterized Tests
```python
@pytest.mark.parametrize("roc_date,expected", [
    (1141203, datetime(2025, 12, 3)),
    (1130101, datetime(2024, 1, 1)),
    (1000101, datetime(2011, 1, 1)),
])
def test_convert_roc_date(roc_date: int, expected: datetime):
    assert convert_roc_date(roc_date) == expected
```

### 4.2 Critical Unit Tests (Must Have)

| Function | Test Cases |
|----------|-----------|
| `convert_roc_date()` | Valid dates, boundary years (80-120), invalid formats |
| `parse_chinese_floor()` | 一-十九層, 地下X層, edge cases |
| `calculate_price_per_ping()` | Normal, zero area, negative values |
| `PropertyFingerprint.hash()` | Tier 1/2/3 matching, normalization |
| `LvrFilter.is_valid()` | All exclusion patterns, edge cases |
| `QualityGrader.grade()` | A/B/C/D thresholds, edge cases |
| `KernelEstimator.estimate()` | Sufficient data, insufficient data |

### 4.3 Mocking Guidelines

```python
# Good: Mock at boundaries (external services, I/O)
@patch('src.scrapers.scraper_591.requests.get')
def test_scraper_handles_rate_limit(mock_get):
    mock_get.return_value.status_code = 429
    # ...

# Bad: Don't mock internal implementation details
# Avoid mocking utility functions within the same module
```

---

## 5. Integration Testing

### 5.1 Database Integration Tests

```python
@pytest.fixture
def test_db():
    """Create a temporary test database."""
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    yield engine
    db_path.unlink()

def test_property_crud_operations(test_db):
    """Test full CRUD cycle for properties."""
    # Given
    session = Session(test_db)
    property_data = PropertyFactory.build()

    # When - Create
    property_id = PropertyRepository(session).create(property_data)

    # Then
    assert property_id is not None

    # When - Read
    retrieved = PropertyRepository(session).get(property_id)

    # Then
    assert retrieved.address == property_data.address
```

### 5.2 API Integration Tests

```python
@pytest.fixture
def client():
    """Create test client with test database."""
    app.dependency_overrides[get_db] = lambda: test_db
    with TestClient(app) as client:
        yield client

def test_get_property_predictions(client, sample_property):
    """Test prediction endpoint returns all scopes."""
    # When
    response = client.get(f"/api/properties/{sample_property.id}/predictions")

    # Then
    assert response.status_code == 200
    data = response.json()
    assert "scopes" in data
    assert len(data["scopes"]) == 6  # All 6 scope types
    assert all(s["quality_grade"] in ["A", "B", "C", "D"] for s in data["scopes"])
```

### 5.3 Scraper Integration Tests

```python
@pytest.mark.integration
@pytest.mark.vcr  # Record/replay HTTP interactions
def test_scraper_591_fetches_listings():
    """Test 591 scraper retrieves valid listings."""
    # Given
    scraper = Scraper591(config=TestConfig)

    # When
    listings = scraper.search_listings(
        region="桃園市",
        filters={"min_price": 500, "max_price": 1000}
    )

    # Then
    assert len(listings) > 0
    assert all(l.platform == "591" for l in listings)
    assert all(l.price >= 500 and l.price <= 1000 for l in listings)
```

---

## 6. End-to-End Testing

### 6.1 E2E Test Scenarios (Critical Paths)

| Scenario | Description | Priority |
|----------|-------------|----------|
| Property Search | Search → Filter → Sort → View details | P0 |
| Prediction View | View property → See all 6 scope predictions | P0 |
| Ranking List | View rankings → Understand undervalued properties | P0 |
| Data Freshness | See listing age and urgency indicators | P1 |
| Cross-Platform Match | See matched listings from multiple platforms | P1 |

### 6.2 Playwright E2E Tests

```typescript
// e2e/workflows/property-search.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Property Search Workflow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/properties');
  });

  test('should search and filter properties', async ({ page }) => {
    // Given - User is on properties page
    await expect(page.getByRole('heading', { name: '物件搜尋' })).toBeVisible();

    // When - User applies filters
    await page.getByLabel('區域').selectOption('桃園市');
    await page.getByLabel('最低價格').fill('500');
    await page.getByLabel('最高價格').fill('1500');
    await page.getByRole('button', { name: '搜尋' }).click();

    // Then - Results are displayed
    await expect(page.getByTestId('property-card')).toHaveCount({ min: 1 });
    await expect(page.getByTestId('result-count')).toContainText('筆結果');
  });

  test('should show prediction details', async ({ page }) => {
    // Given - Search results are displayed
    await page.getByRole('button', { name: '搜尋' }).click();

    // When - User clicks on a property
    await page.getByTestId('property-card').first().click();

    // Then - Prediction details are shown
    await expect(page.getByTestId('prediction-panel')).toBeVisible();
    await expect(page.getByText('ML綜合估價')).toBeVisible();
    await expect(page.getByText('社區估價')).toBeVisible();
    await expect(page.getByText('品質評級')).toBeVisible();
  });
});
```

### 6.3 E2E Test Configuration

```typescript
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: [
    ['html'],
    ['junit', { outputFile: 'test-results/e2e-junit.xml' }],
  ],
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'mobile',
      use: { ...devices['iPhone 14'] },
    },
  ],
  webServer: {
    command: 'pnpm dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
```

---

## 7. ML-Specific Testing

### 7.1 Model Accuracy Validation

```python
# tests/ml/test_model_accuracy.py
import pytest
from src.ml.ensemble import StackingEnsemble

class TestModelAccuracy:
    """Validate ML model meets accuracy thresholds."""

    @pytest.fixture
    def trained_model(self):
        """Load pre-trained model for testing."""
        return StackingEnsemble.load("models/stacking_ensemble.pkl")

    @pytest.fixture
    def validation_set(self):
        """Load held-out validation dataset."""
        return pd.read_csv("tests/fixtures/validation_set.csv")

    def test_mape_below_threshold(self, trained_model, validation_set):
        """MAPE must be below 15%."""
        predictions = trained_model.predict(validation_set.drop("price", axis=1))
        actuals = validation_set["price"]

        mape = np.mean(np.abs((actuals - predictions) / actuals)) * 100

        assert mape < 15.0, f"MAPE {mape:.2f}% exceeds 15% threshold"

    def test_mae_per_ping_reasonable(self, trained_model, validation_set):
        """MAE should be within reasonable range."""
        predictions = trained_model.predict(validation_set.drop("price", axis=1))
        actuals = validation_set["price"]

        mae = np.mean(np.abs(actuals - predictions))

        # MAE should be less than 5萬/坪
        assert mae < 5.0, f"MAE {mae:.2f}萬/坪 exceeds threshold"

    def test_no_systematic_bias(self, trained_model, validation_set):
        """Predictions should not have systematic bias."""
        predictions = trained_model.predict(validation_set.drop("price", axis=1))
        actuals = validation_set["price"]

        mean_error = np.mean(predictions - actuals)

        # Mean error should be close to zero
        assert abs(mean_error) < 1.0, f"Systematic bias detected: {mean_error:.2f}"
```

### 7.2 Golden Dataset Regression Tests

```python
# tests/ml/test_golden_dataset.py
import json
import pytest

class TestGoldenDataset:
    """Regression tests against known-good predictions."""

    @pytest.fixture
    def golden_data(self):
        """Load golden dataset with expected predictions."""
        with open("tests/fixtures/golden_predictions.json") as f:
            return json.load(f)

    def test_predictions_match_golden(self, trained_model, golden_data):
        """Predictions should match golden dataset within tolerance."""
        for case in golden_data:
            prediction = trained_model.predict_single(case["features"])
            expected = case["expected_prediction"]

            # Allow 5% deviation from golden prediction
            tolerance = expected * 0.05
            assert abs(prediction - expected) < tolerance, (
                f"Prediction {prediction} differs from golden {expected} "
                f"for property {case['id']}"
            )

    def test_quality_grades_stable(self, estimator, golden_data):
        """Quality grades should not change unexpectedly."""
        for case in golden_data:
            result = estimator.estimate(case["features"])
            expected_grade = case["expected_quality_grade"]

            assert result.quality_grade == expected_grade, (
                f"Grade changed from {expected_grade} to {result.quality_grade}"
            )
```

### 7.3 Cross-Validation Verification

```python
# tests/ml/test_cross_validation.py
class TestCrossValidation:
    """Verify model generalizes across folds."""

    def test_cv_variance_acceptable(self, model, training_data):
        """CV scores should have low variance."""
        cv_scores = cross_val_score(
            model,
            training_data.X,
            training_data.y,
            cv=5,
            scoring='neg_mean_absolute_percentage_error'
        )

        mape_scores = -cv_scores * 100
        variance = np.std(mape_scores)

        # Variance between folds should be < 3%
        assert variance < 3.0, f"High CV variance: {variance:.2f}%"

    def test_no_fold_overfitting(self, model, training_data):
        """No single fold should be dramatically worse."""
        cv_scores = cross_val_score(model, training_data.X, training_data.y, cv=5)

        worst_fold = min(cv_scores)
        mean_score = np.mean(cv_scores)

        # Worst fold within 20% of mean
        assert worst_fold > mean_score * 0.8
```

### 7.4 Feature Importance Stability

```python
# tests/ml/test_feature_stability.py
class TestFeatureStability:
    """Ensure feature importances are stable."""

    def test_top_features_consistent(self, model):
        """Top 5 features should remain consistent."""
        expected_top_5 = [
            "building_area",
            "floor",
            "age",
            "district",
            "community"
        ]

        actual_top_5 = model.get_feature_importances()[:5]

        # At least 4 of 5 should match
        overlap = len(set(expected_top_5) & set(actual_top_5))
        assert overlap >= 4, f"Feature importance changed. Expected: {expected_top_5}, Got: {actual_top_5}"
```

### 7.5 Scope Consistency Tests

```python
# tests/ml/test_scope_consistency.py
class TestScopeConsistency:
    """Validate multi-scope estimator behavior."""

    def test_all_scopes_return_results(self, multi_scope_estimator, sample_property):
        """All 6 scopes should return estimates."""
        results = multi_scope_estimator.estimate_all_scopes(sample_property)

        assert len(results) == 6
        assert all(r.scope in [
            "ML_ENSEMBLE", "COMMUNITY", "RADIUS_100M",
            "RADIUS_300M", "RADIUS_500M", "ROAD_SECTION"
        ] for r in results)

    def test_composite_score_weighted_correctly(self, multi_scope_estimator, sample_property):
        """Composite score should use correct weights."""
        results = multi_scope_estimator.estimate_all_scopes(sample_property)

        expected_weights = {
            "ML_ENSEMBLE": 0.25,
            "COMMUNITY": 0.20,
            "RADIUS_100M": 0.15,
            "RADIUS_300M": 0.15,
            "RADIUS_500M": 0.10,
            "ROAD_SECTION": 0.15,
        }

        weighted_sum = sum(
            r.estimate * expected_weights[r.scope]
            for r in results
            if r.quality_grade != "D"
        )
        weight_sum = sum(
            expected_weights[r.scope]
            for r in results
            if r.quality_grade != "D"
        )

        expected_composite = weighted_sum / weight_sum
        actual_composite = multi_scope_estimator.get_composite_estimate(sample_property)

        assert abs(actual_composite - expected_composite) < 0.01
```

### 7.6 Data Drift Detection

```python
# tests/ml/test_data_drift.py
class TestDataDrift:
    """Detect data distribution changes."""

    def test_feature_distributions_stable(self, recent_data, historical_baseline):
        """Feature distributions should not drift significantly."""
        from scipy import stats

        for feature in ["price_per_ping", "building_area", "age"]:
            _, p_value = stats.ks_2samp(
                recent_data[feature],
                historical_baseline[feature]
            )

            # p < 0.01 indicates significant drift
            assert p_value > 0.01, f"Data drift detected in {feature}"

    def test_prediction_distribution_stable(self, model, recent_data, historical_predictions):
        """Prediction distribution should remain stable."""
        recent_predictions = model.predict(recent_data)

        _, p_value = stats.ks_2samp(recent_predictions, historical_predictions)

        assert p_value > 0.01, "Prediction distribution has drifted"
```

---

## 8. Frontend Testing

### 8.1 Component Testing with Vitest

```typescript
// src/components/PropertyCard/PropertyCard.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { PropertyCard } from './PropertyCard';
import { mockProperty } from '@/test/mocks/property';

describe('PropertyCard', () => {
  const defaultProps = {
    property: mockProperty,
    onSelect: vi.fn(),
  };

  it('renders property information correctly', () => {
    // Given
    render(<PropertyCard {...defaultProps} />);

    // Then
    expect(screen.getByText(mockProperty.address)).toBeInTheDocument();
    expect(screen.getByText(`${mockProperty.price}萬`)).toBeInTheDocument();
    expect(screen.getByText(`${mockProperty.area}坪`)).toBeInTheDocument();
  });

  it('displays quality grade badge', () => {
    // Given
    const propertyWithGradeA = { ...mockProperty, qualityGrade: 'A' };

    // When
    render(<PropertyCard {...defaultProps} property={propertyWithGradeA} />);

    // Then
    expect(screen.getByTestId('quality-badge')).toHaveTextContent('A');
    expect(screen.getByTestId('quality-badge')).toHaveClass('bg-green-500');
  });

  it('shows undervalued indicator when diff_pct is negative', () => {
    // Given
    const undervaluedProperty = { ...mockProperty, diffPct: -15 };

    // When
    render(<PropertyCard {...defaultProps} property={undervaluedProperty} />);

    // Then
    expect(screen.getByTestId('undervalued-badge')).toBeVisible();
    expect(screen.getByText('-15%')).toBeInTheDocument();
  });

  it('calls onSelect when clicked', async () => {
    // Given
    const onSelect = vi.fn();
    render(<PropertyCard {...defaultProps} onSelect={onSelect} />);

    // When
    fireEvent.click(screen.getByRole('article'));

    // Then
    expect(onSelect).toHaveBeenCalledWith(mockProperty.id);
  });
});
```

### 8.2 Store Testing

```typescript
// src/stores/propertyStore.test.ts
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { usePropertyStore } from './propertyStore';
import { renderHook, act } from '@testing-library/react';

describe('propertyStore', () => {
  beforeEach(() => {
    // Reset store state
    usePropertyStore.setState({
      properties: [],
      selectedProperty: null,
      filters: {},
      isLoading: false,
    });
  });

  describe('setFilters', () => {
    it('updates filters correctly', () => {
      // Given
      const { result } = renderHook(() => usePropertyStore());

      // When
      act(() => {
        result.current.setFilters({ minPrice: 500, maxPrice: 1500 });
      });

      // Then
      expect(result.current.filters).toEqual({
        minPrice: 500,
        maxPrice: 1500,
      });
    });
  });

  describe('fetchProperties', () => {
    it('sets loading state during fetch', async () => {
      // Given
      const { result } = renderHook(() => usePropertyStore());

      // When
      const fetchPromise = act(async () => {
        await result.current.fetchProperties();
      });

      // Then - loading should be true during fetch
      expect(result.current.isLoading).toBe(true);

      await fetchPromise;
      expect(result.current.isLoading).toBe(false);
    });
  });
});
```

### 8.3 Visual Regression Testing

```typescript
// Using Playwright for visual regression
import { test, expect } from '@playwright/test';

test('PropertyCard visual regression', async ({ page }) => {
  await page.goto('/storybook/iframe.html?id=components-propertycard--default');

  // Wait for component to render
  await page.waitForSelector('[data-testid="property-card"]');

  // Take screenshot and compare
  await expect(page.locator('[data-testid="property-card"]')).toHaveScreenshot('property-card.png');
});

test('PropertyCard undervalued variant', async ({ page }) => {
  await page.goto('/storybook/iframe.html?id=components-propertycard--undervalued');

  await expect(page.locator('[data-testid="property-card"]')).toHaveScreenshot('property-card-undervalued.png');
});
```

### 8.4 Accessibility Testing

```typescript
// e2e/accessibility.spec.ts
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Accessibility', () => {
  test('property list page meets WCAG 2.1 AA', async ({ page }) => {
    await page.goto('/properties');

    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();

    expect(results.violations).toEqual([]);
  });

  test('property detail modal is keyboard navigable', async ({ page }) => {
    await page.goto('/properties');

    // Tab to first property and open
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');

    // Modal should trap focus
    await expect(page.locator('[role="dialog"]')).toBeVisible();
    await expect(page.locator('[role="dialog"]')).toBeFocused();

    // Escape should close
    await page.keyboard.press('Escape');
    await expect(page.locator('[role="dialog"]')).not.toBeVisible();
  });
});
```

---

## 9. Property-Based Testing

### 9.1 Python Property-Based Tests (Hypothesis)

```python
# tests/property_based/test_price_invariants.py
from hypothesis import given, strategies as st
from hypothesis import settings, Verbosity

class TestPriceInvariants:
    """Property-based tests for price calculations."""

    @given(
        total_price=st.floats(min_value=100, max_value=100000),
        area_sqm=st.floats(min_value=10, max_value=500)
    )
    def test_price_per_ping_always_positive(self, total_price, area_sqm):
        """Price per ping should always be positive for valid inputs."""
        result = calculate_price_per_ping(total_price, area_sqm)
        assert result > 0

    @given(
        total_price=st.floats(min_value=100, max_value=100000),
        area_sqm=st.floats(min_value=10, max_value=500)
    )
    def test_roundtrip_conversion(self, total_price, area_sqm):
        """Converting to per-ping and back should preserve total."""
        price_per_ping = calculate_price_per_ping(total_price, area_sqm)
        area_ping = area_sqm / PING_TO_SQM
        recovered_total = price_per_ping * area_ping

        assert abs(recovered_total - total_price) < 0.01
```

### 9.2 Deduplication Idempotency

```python
# tests/property_based/test_dedup_idempotency.py
from hypothesis import given, strategies as st

class TestDedupIdempotency:
    """Deduplication should be idempotent."""

    @given(listings=st.lists(st.builds(RawListing), min_size=1, max_size=100))
    def test_dedup_is_idempotent(self, listings):
        """Running dedup twice should give same result."""
        first_pass = deduplicate_listings(listings)
        second_pass = deduplicate_listings(first_pass)

        assert len(first_pass) == len(second_pass)
        assert set(l.canonical_id for l in first_pass) == set(l.canonical_id for l in second_pass)

    @given(listings=st.lists(st.builds(RawListing), min_size=2, max_size=50))
    def test_order_independence(self, listings):
        """Dedup result should not depend on input order."""
        import random

        result_original = deduplicate_listings(listings)

        shuffled = listings.copy()
        random.shuffle(shuffled)
        result_shuffled = deduplicate_listings(shuffled)

        assert set(l.canonical_id for l in result_original) == set(l.canonical_id for l in result_shuffled)
```

### 9.3 Unit Conversion Roundtrip

```python
# tests/property_based/test_conversion_roundtrip.py
@given(roc_year=st.integers(min_value=80, max_value=120),
       month=st.integers(min_value=1, max_value=12),
       day=st.integers(min_value=1, max_value=28))
def test_roc_date_roundtrip(roc_year, month, day):
    """ROC to Western and back should preserve date."""
    roc_date = roc_year * 10000 + month * 100 + day
    western = convert_roc_to_western(roc_date)
    back_to_roc = convert_western_to_roc(western)

    assert back_to_roc == roc_date
```

---

## 10. Performance Testing

### 10.1 API Latency Tests

```python
# tests/performance/test_api_latency.py
import pytest
import time
from statistics import mean, stdev

class TestAPILatency:
    """Performance tests for API endpoints."""

    @pytest.mark.performance
    def test_property_detail_p95_latency(self, client, sample_properties):
        """Property detail endpoint p95 should be under 200ms."""
        latencies = []

        for prop in sample_properties[:100]:
            start = time.perf_counter()
            response = client.get(f"/api/properties/{prop.id}/predictions")
            latencies.append((time.perf_counter() - start) * 1000)

            assert response.status_code == 200

        latencies.sort()
        p95 = latencies[int(len(latencies) * 0.95)]

        assert p95 < 200, f"p95 latency {p95:.0f}ms exceeds 200ms threshold"

    @pytest.mark.performance
    def test_search_endpoint_p95_latency(self, client):
        """Search endpoint p95 should be under 500ms."""
        latencies = []

        for _ in range(50):
            start = time.perf_counter()
            response = client.get("/api/properties/search?region=桃園市&min_price=500")
            latencies.append((time.perf_counter() - start) * 1000)

        latencies.sort()
        p95 = latencies[int(len(latencies) * 0.95)]

        assert p95 < 500, f"p95 latency {p95:.0f}ms exceeds 500ms threshold"
```

### 10.2 Batch Prediction Performance

```python
# tests/performance/test_batch_prediction.py
@pytest.mark.performance
def test_batch_5000_predictions_under_5_minutes(trained_model, large_dataset):
    """Batch prediction of 5000 properties should complete in under 5 minutes."""
    assert len(large_dataset) >= 5000

    start = time.perf_counter()
    predictions = trained_model.predict_batch(large_dataset[:5000])
    elapsed = time.perf_counter() - start

    assert len(predictions) == 5000
    assert elapsed < 300, f"Batch prediction took {elapsed:.0f}s, exceeds 5 minute threshold"
```

### 10.3 Database Query Performance

```python
# tests/performance/test_database_queries.py
@pytest.mark.performance
def test_property_search_query_performance(db_session):
    """Complex search queries should execute quickly."""
    import time

    query = """
        SELECT p.*,
               COUNT(*) OVER() as total_count
        FROM canonical_properties p
        WHERE p.district = '中壢區'
          AND p.price BETWEEN 500 AND 1500
          AND p.building_area > 20
        ORDER BY p.created_at DESC
        LIMIT 50
    """

    start = time.perf_counter()
    results = db_session.execute(query).fetchall()
    elapsed = (time.perf_counter() - start) * 1000

    assert elapsed < 100, f"Query took {elapsed:.0f}ms, should be under 100ms"
```

---

## 11. Security Testing

### 11.1 SQL Injection Tests

```python
# tests/security/test_sql_injection.py
import pytest

class TestSQLInjection:
    """Verify SQL injection prevention."""

    @pytest.mark.parametrize("malicious_input", [
        "'; DROP TABLE properties; --",
        "1 OR 1=1",
        "1; SELECT * FROM users",
        "' UNION SELECT * FROM credentials --",
    ])
    def test_search_endpoint_sql_injection(self, client, malicious_input):
        """Search endpoint should sanitize inputs."""
        response = client.get(f"/api/properties/search?address={malicious_input}")

        # Should not crash or expose data
        assert response.status_code in [200, 400]

        # Verify tables still exist
        assert PropertyRepository.count() > 0
```

### 11.2 Input Validation Tests

```python
# tests/security/test_input_validation.py
class TestInputValidation:
    """Verify input validation."""

    @pytest.mark.parametrize("invalid_price", [-100, "abc", float('inf'), None])
    def test_rejects_invalid_price(self, client, invalid_price):
        """API should reject invalid price values."""
        response = client.get(f"/api/properties/search?min_price={invalid_price}")
        assert response.status_code == 422  # Validation error

    @pytest.mark.parametrize("xss_payload", [
        "<script>alert('xss')</script>",
        "javascript:alert(1)",
        "<img src=x onerror=alert(1)>",
    ])
    def test_xss_prevention(self, client, xss_payload):
        """XSS payloads should be sanitized."""
        response = client.get(f"/api/properties/search?address={xss_payload}")

        # Response should not contain raw script
        assert "<script>" not in response.text
        assert "javascript:" not in response.text
```

### 11.3 Authentication Tests

```python
# tests/security/test_auth.py
class TestAuthentication:
    """Verify authentication requirements."""

    def test_protected_endpoint_requires_auth(self, client):
        """Protected endpoints should require authentication."""
        response = client.get("/api/admin/properties")
        assert response.status_code == 401

    def test_expired_token_rejected(self, client, expired_token):
        """Expired tokens should be rejected."""
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = client.get("/api/admin/properties", headers=headers)
        assert response.status_code == 401
```

---

## 12. Test Data Management

### 12.1 Test Fixtures

```python
# tests/conftest.py
import pytest
from tests.fixtures.factory import PropertyFactory, ListingFactory

@pytest.fixture(scope="session")
def sample_properties():
    """Generate sample properties for testing."""
    return [PropertyFactory.build() for _ in range(100)]

@pytest.fixture(scope="function")
def db_session(test_db):
    """Provide a transactional database session."""
    session = Session(test_db)
    yield session
    session.rollback()
    session.close()
```

### 12.2 Factory Pattern

```python
# tests/fixtures/factory.py
from factory import Factory, Faker, LazyAttribute

class PropertyFactory(Factory):
    class Meta:
        model = Property

    id = Faker('uuid4')
    address = Faker('address', locale='zh_TW')
    district = Faker('random_element', elements=['中壢區', '桃園區', '平鎮區'])
    building_area = Faker('pyfloat', min_value=20, max_value=100)
    floor = Faker('random_int', min=1, max=15)
    total_floors = LazyAttribute(lambda o: o.floor + Faker('random_int', min=0, max=5).generate())
    age = Faker('random_int', min=0, max=50)
    price = Faker('random_int', min=300, max=3000)

    @classmethod
    def with_quality_a(cls, **kwargs):
        """Create property with Quality A characteristics."""
        return cls.build(n_eff=35, span_days=200, **kwargs)
```

### 12.3 Golden Dataset Management

```json
// tests/fixtures/golden_predictions.json
{
  "version": "1.0.0",
  "created_at": "2026-02-09",
  "model_version": "stacking_v1.0",
  "cases": [
    {
      "id": "golden_001",
      "features": {
        "building_area": 33.06,
        "floor": 5,
        "total_floors": 12,
        "age": 10,
        "district": "中壢區"
      },
      "expected_prediction": 45.2,
      "expected_quality_grade": "A",
      "tolerance_pct": 5
    }
  ]
}
```

---

## 13. Continuous Integration

### 13.1 CI Pipeline Stages

```
┌─────────────────────────────────────────────────────────────────┐
│                     CI Pipeline Stages                           │
├─────────────────────────────────────────────────────────────────┤
│ Stage 1: Lint & Format                                           │
│ ├── ruff check + format                                         │
│ ├── mypy --strict                                               │
│ └── ESLint + TypeScript check                                   │
├─────────────────────────────────────────────────────────────────┤
│ Stage 2: Security Scan                                           │
│ ├── bandit -r src/                                              │
│ ├── detect-secrets scan                                         │
│ └── pip-audit / npm audit                                       │
├─────────────────────────────────────────────────────────────────┤
│ Stage 3: Unit Tests                                              │
│ ├── pytest tests/unit/ --cov-fail-under=80                      │
│ └── pnpm test -- --coverage (≥70%)                              │
├─────────────────────────────────────────────────────────────────┤
│ Stage 4: Integration Tests                                       │
│ └── pytest tests/integration/                                    │
├─────────────────────────────────────────────────────────────────┤
│ Stage 5: ML Validation                                           │
│ ├── Verify constants (PING_TO_SQM, WAN)                         │
│ ├── Check no datetime.now() in ML code                          │
│ └── pytest tests/ml/                                            │
├─────────────────────────────────────────────────────────────────┤
│ Stage 6: E2E Tests                                               │
│ └── Playwright tests (critical paths)                           │
├─────────────────────────────────────────────────────────────────┤
│ Stage 7: Quality Gate                                            │
│ ├── Aggregate coverage reports                                   │
│ ├── Verify all thresholds met                                   │
│ └── Block merge if failed                                       │
└─────────────────────────────────────────────────────────────────┘
```

### 13.2 Test Commands

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html --cov-fail-under=80

# Run specific test category
pytest tests/unit/ -v
pytest tests/integration/ -v
pytest tests/ml/ -v
pytest tests/performance/ -v --performance

# Frontend tests
cd frontend && pnpm test -- --coverage
cd frontend && pnpm test:e2e

# Pre-commit validation
pre-commit run --all-files
```

---

## 14. Test Reporting

### 14.1 Report Formats

| Report Type | Tool | Output |
|-------------|------|--------|
| Coverage HTML | pytest-cov | `htmlcov/index.html` |
| JUnit XML | pytest | `test-results/junit.xml` |
| E2E Report | Playwright | `playwright-report/` |
| Performance | Custom | `performance-results/` |

### 14.2 Coverage Dashboard

```
┌──────────────────────────────────────────────────────────────┐
│                    Coverage Summary                           │
├──────────────────────────────────────────────────────────────┤
│ Component          │ Lines  │ Branch │ Funcs  │ Status       │
├──────────────────────────────────────────────────────────────┤
│ src/ml/            │ 87%    │ 82%    │ 91%    │ ✅ Pass      │
│ src/dedup/         │ 92%    │ 88%    │ 94%    │ ✅ Pass      │
│ src/scrapers/      │ 78%    │ 73%    │ 82%    │ ✅ Pass      │
│ src/api/           │ 81%    │ 76%    │ 85%    │ ✅ Pass      │
│ frontend/src/      │ 72%    │ 68%    │ 75%    │ ✅ Pass      │
├──────────────────────────────────────────────────────────────┤
│ TOTAL              │ 82%    │ 77%    │ 85%    │ ✅ Pass      │
└──────────────────────────────────────────────────────────────┘
```

### 14.3 Test Metrics to Track

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Test Suite Duration | <5 min | >10 min |
| Flaky Test Rate | 0% | >1% |
| Coverage Delta | ≥0% | <-2% |
| New Code Coverage | ≥80% | <70% |

---

## Appendix A: Quick Reference

### Running Tests

```bash
# Quick smoke test
pytest tests/unit/ -x --tb=short

# Full test suite
pytest tests/ --cov=src --cov-report=term-missing

# Watch mode (with pytest-watch)
ptw tests/unit/

# Specific file/test
pytest tests/unit/test_price_calculator.py::test_price_per_ping_calculation -v
```

### Test Markers

```python
# Skip slow tests
pytest -m "not slow"

# Run only ML tests
pytest -m ml

# Run integration tests
pytest -m integration

# Run performance tests
pytest -m performance
```

### Common Fixtures

```python
# Fixtures available in conftest.py
@pytest.fixture - sample_property
@pytest.fixture - sample_properties (list)
@pytest.fixture - db_session (transactional)
@pytest.fixture - test_db (fresh database)
@pytest.fixture - trained_model (ML model)
@pytest.fixture - client (FastAPI test client)
```

---

**Document Control**
- Created: 2026-02-09
- Author: Development Team
- Review Cycle: Quarterly
- Next Review: 2026-05-09
