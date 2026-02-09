# Testing Strategies

Comprehensive testing approaches for property price prediction systems.

## Test Pyramid

```
          ╱╲
         ╱  ╲     E2E Tests (few, slow)
        ╱────╲
       ╱      ╲   Integration Tests (moderate)
      ╱────────╲
     ╱          ╲ Unit Tests (many, fast)
    ╱────────────╲
```

**Target Ratio**: 70% Unit : 20% Integration : 10% E2E

## pytest Fundamentals

### Basic Test Structure
```python
# tests/unit/test_price_calculation.py
import pytest
from src.utils.price import calculate_price_per_ping

class TestPriceCalculation:
    """Tests for price per ping calculation."""

    def test_basic_calculation(self):
        """Standard price calculation."""
        result = calculate_price_per_ping(
            total_price=1000,  # 萬
            area_sqm=33.0579   # ~10 ping
        )
        assert result == pytest.approx(100.0, rel=0.01)

    def test_zero_area_raises_error(self):
        """Zero area should raise ValueError."""
        with pytest.raises(ValueError, match="Area must be positive"):
            calculate_price_per_ping(total_price=1000, area_sqm=0)

    def test_negative_price_raises_error(self):
        """Negative price should raise ValueError."""
        with pytest.raises(ValueError, match="Price must be positive"):
            calculate_price_per_ping(total_price=-100, area_sqm=33)
```

### Fixtures
```python
# tests/conftest.py
import pytest
import pandas as pd
from pathlib import Path

@pytest.fixture
def sample_transactions():
    """Sample transaction data for testing."""
    return pd.DataFrame({
        "id": ["t1", "t2", "t3"],
        "price_per_ping": [50.0, 55.0, 52.0],
        "building_age": [5, 10, 8],
        "area_ping": [30, 35, 32],
        "transaction_date": pd.date_range("2024-01-01", periods=3),
    })


@pytest.fixture
def mock_listing():
    """Sample property listing."""
    return {
        "id": "test-123",
        "address": "桃園市桃園區中正路100號",
        "asking_price": 800,
        "area_ping": 30,
        "floor": 5,
        "total_floors": 12,
        "building_age": 15,
    }


@pytest.fixture(scope="session")
def test_database(tmp_path_factory):
    """Session-scoped test database."""
    db_path = tmp_path_factory.mktemp("data") / "test.db"
    # Initialize test database
    init_database(db_path)
    yield db_path
    # Cleanup handled by tmp_path
```

### Parametrized Tests
```python
import pytest

@pytest.mark.parametrize("building_age,expected_bucket", [
    (3, "new"),
    (10, "new"),
    (15, "recent"),
    (25, "mature"),
    (35, "old"),
    (55, "ancient"),
])
def test_age_bucket_classification(building_age, expected_bucket):
    """Test building age classification."""
    result = classify_building_age(building_age)
    assert result == expected_bucket


@pytest.mark.parametrize("price,area,expected", [
    (1000, 33.0579, 100.0),  # 10 ping
    (500, 16.529, 100.0),    # 5 ping
    (2000, 99.174, 66.67),   # 30 ping
])
def test_price_per_ping_variants(price, area, expected):
    """Test price calculation with various inputs."""
    result = calculate_price_per_ping(price, area)
    assert result == pytest.approx(expected, rel=0.01)
```

### Markers
```python
# pytest.ini or pyproject.toml
# [pytest]
# markers =
#     slow: marks tests as slow
#     integration: marks integration tests
#     requires_gpu: requires GPU

@pytest.mark.slow
def test_full_model_training():
    """Full training cycle - slow test."""
    ...

@pytest.mark.integration
def test_database_persistence():
    """Tests database operations."""
    ...

@pytest.mark.skipif(not torch.cuda.is_available(), reason="GPU required")
def test_gpu_training():
    """Test GPU-accelerated training."""
    ...
```

## Mocking

### unittest.mock
```python
from unittest.mock import Mock, patch, MagicMock
import pytest

def test_scraper_with_mock_response():
    """Test scraper with mocked HTTP response."""
    mock_response = Mock()
    mock_response.json.return_value = {
        "id": "123",
        "price": 800,
        "area": 30,
    }
    mock_response.status_code = 200

    with patch("src.scraper.httpx.get", return_value=mock_response):
        result = scrape_listing("123")

    assert result["price"] == 800


def test_model_prediction():
    """Test prediction with mocked model."""
    mock_model = MagicMock()
    mock_model.predict.return_value = [55.0]

    estimator = PriceEstimator(model=mock_model)
    result = estimator.estimate({"area_ping": 30})

    mock_model.predict.assert_called_once()
    assert result == 55.0
```

### VCR.py for HTTP Recording
```python
import vcr

# Record HTTP interactions once, replay in tests
@vcr.use_cassette("tests/cassettes/listing_detail.yaml")
def test_real_api_call():
    """Test with recorded HTTP response."""
    result = fetch_listing_detail("real-listing-id")
    assert "price" in result
```

### responses Library
```python
import responses

@responses.activate
def test_api_client():
    """Test API client with mocked responses."""
    responses.add(
        responses.GET,
        "https://api.591.com.tw/listing/123",
        json={"id": "123", "price": 800},
        status=200,
    )

    client = APIClient()
    result = client.get_listing("123")

    assert result["price"] == 800
    assert len(responses.calls) == 1
```

## Property-Based Testing (Hypothesis)

```python
from hypothesis import given, strategies as st, assume

@given(
    price=st.floats(min_value=1, max_value=10000),
    area=st.floats(min_value=1, max_value=200)
)
def test_price_per_ping_always_positive(price, area):
    """Price per ping should always be positive for valid inputs."""
    result = calculate_price_per_ping(price, area)
    assert result > 0


@given(
    prices=st.lists(st.floats(min_value=1, max_value=100), min_size=3, max_size=100),
    weights=st.lists(st.floats(min_value=0.01, max_value=1), min_size=3, max_size=100)
)
def test_weighted_average_bounds(prices, weights):
    """Weighted average should be within min/max of inputs."""
    assume(len(prices) == len(weights))

    result = weighted_average(prices, weights)

    assert min(prices) <= result <= max(prices)


@given(st.lists(st.floats(min_value=0.1, max_value=1.0), min_size=1))
def test_kish_effective_n_bounds(weights):
    """Kish ESS should be between 1 and n."""
    weights = np.array(weights)
    n_eff = kish_effective_n(weights)

    assert 1 <= n_eff <= len(weights)
```

## Test Fixtures Factory

```python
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
    total_floors = fuzzy.FuzzyInteger(5, 25)


class ListingFactory(factory.Factory):
    """Factory for listing test data."""
    class Meta:
        model = dict

    id = factory.Sequence(lambda n: f"l{n}")
    address = factory.Faker("address", locale="zh_TW")
    asking_price = fuzzy.FuzzyFloat(300.0, 2000.0)
    area_ping = fuzzy.FuzzyFloat(20.0, 60.0)


# Usage in tests
def test_ranking_with_many_listings():
    listings = ListingFactory.create_batch(100)
    ranker = PropertyRanker()
    results = ranker.rank(listings)
    assert len(results) == 100
```

## Integration Testing

```python
import pytest
from sqlalchemy import create_engine

@pytest.fixture
def integration_db():
    """Real database for integration tests."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    # Seed test data
    with engine.connect() as conn:
        conn.execute(insert(Transaction).values(TEST_TRANSACTIONS))

    yield engine

    engine.dispose()


@pytest.mark.integration
class TestDatabaseIntegration:
    def test_save_and_retrieve_listing(self, integration_db):
        """Test full save/retrieve cycle."""
        repo = ListingRepository(integration_db)

        listing = PropertyListing(id="test", address="Test Address", ...)
        repo.save(listing)

        retrieved = repo.get("test")
        assert retrieved.address == "Test Address"

    def test_query_by_district(self, integration_db):
        """Test complex query operations."""
        repo = ListingRepository(integration_db)

        results = repo.find_by_district("桃園區", limit=10)
        assert all(r.district == "桃園區" for r in results)
```

## ML Model Testing

```python
import numpy as np
from sklearn.model_selection import train_test_split

class TestMLModel:
    @pytest.fixture
    def trained_model(self, sample_transactions):
        """Trained model fixture."""
        X = sample_transactions[FEATURE_COLS]
        y = sample_transactions["price_per_ping"]

        model = StackingEnsemble()
        model.fit(X, y)
        return model

    def test_predictions_are_reasonable(self, trained_model, sample_transactions):
        """Predictions should be within reasonable range."""
        X = sample_transactions[FEATURE_COLS]
        predictions = trained_model.predict(X)

        assert all(10 < p < 200 for p in predictions)  # Reasonable price range

    def test_model_not_worse_than_baseline(self, trained_model, sample_transactions):
        """Model should beat mean baseline."""
        X = sample_transactions[FEATURE_COLS]
        y = sample_transactions["price_per_ping"]

        predictions = trained_model.predict(X)

        model_mae = np.mean(np.abs(predictions - y))
        baseline_mae = np.mean(np.abs(y.mean() - y))

        assert model_mae < baseline_mae
```

## Test Configuration

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
markers = [
    "slow: marks tests as slow",
    "integration: integration tests",
    "requires_gpu: requires GPU",
]
addopts = [
    "-v",
    "--tb=short",
    "--strict-markers",
    "-x",  # Stop on first failure
]
filterwarnings = [
    "ignore::DeprecationWarning",
]

[tool.coverage.run]
source = ["src"]
omit = ["tests/*", "*/__init__.py"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

## Related Topics

- `qa-qc-practices.md` - CI/CD integration
- `code-quality.md` - Linting and type checking
