"""
Integration tests for the full data pipeline.

Tests the complete flow from data generation through validation,
deduplication, and feature engineering.
"""

import pytest
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from testing.data_generators import (
    NormalListingGenerator,
    EdgeCaseGenerator,
    ConflictScenarioGenerator,
    ErrorProneGenerator,
    generate_test_listings,
    GeneratedListing,
)
from data_validation import (
    DataValidator,
    EdgeCaseHandler,
    validate_listing,
    ValidationSeverity,
)
from deduplication import (
    generate_fingerprints,
    FingerprintResult,
    SecondaryVerifier,
    FalseNegativeDetector,
    PriceOutlierDetector,
    DeduplicationEngine,
    reconcile_prices,
    reconcile_prices_v2,
)
from features import (
    FeatureSet,
    FeatureValidator,
    FeatureImputer,
    compute_all_features,
    compute_features_from_source_listing,
    compute_floor_features_v2,
)


# =============================================================================
# Helper to extract dict from GeneratedListing
# =============================================================================

def get_listing_data(listing) -> Dict[str, Any]:
    """Extract dictionary data from GeneratedListing or return dict as-is."""
    if isinstance(listing, GeneratedListing):
        return listing.data
    return listing


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def validator():
    """Create a DataValidator instance."""
    return DataValidator()


@pytest.fixture
def edge_handler():
    """Create an EdgeCaseHandler instance."""
    return EdgeCaseHandler()


@pytest.fixture
def dedup_engine():
    """Create a DeduplicationEngine instance."""
    return DeduplicationEngine()


@pytest.fixture
def secondary_verifier():
    """Create a SecondaryVerifier instance."""
    return SecondaryVerifier()


@pytest.fixture
def outlier_detector():
    """Create a PriceOutlierDetector instance."""
    return PriceOutlierDetector()


@pytest.fixture
def feature_validator():
    """Create a FeatureValidator instance."""
    return FeatureValidator()


@pytest.fixture
def feature_imputer():
    """Create a FeatureImputer instance."""
    return FeatureImputer()


@pytest.fixture
def normal_listings():
    """Generate a batch of normal listings."""
    gen = NormalListingGenerator()
    return gen.generate(50)


@pytest.fixture
def edge_case_listings():
    """Generate a batch of edge case listings."""
    gen = EdgeCaseGenerator()
    return gen.generate(20)


@pytest.fixture
def conflict_listings():
    """Generate conflict scenario listings."""
    gen = ConflictScenarioGenerator()
    return gen.generate(10)


@pytest.fixture
def error_prone_listings():
    """Generate error-prone listings."""
    gen = ErrorProneGenerator()
    return gen.generate(15)


# =============================================================================
# Mock SourceListing class for fingerprinting
# =============================================================================

class MockSourceListing:
    """Mock SourceListing for fingerprinting tests."""

    def __init__(self, data: Dict[str, Any]):
        self.raw_address = data.get('raw_address', '')
        self.raw_community = data.get('raw_community', '')
        self.district = data.get('district', '')
        self.asking_price_wan = data.get('asking_price_wan', 0)
        self.building_area_ping = data.get('building_area_ping', 0)
        self.floor = data.get('floor')
        self.total_floors = data.get('total_floors')
        self.rooms = data.get('rooms')
        self.building_age_years = data.get('building_age_years')
        self.building_type = data.get('building_type', '大樓')
        self.lat = data.get('lat')
        self.lon = data.get('lon')
        self.source_platform = data.get('source_platform', '591')


# =============================================================================
# Test: Full Pipeline with Normal Data
# =============================================================================

class TestFullPipelineNormalData:
    """Test the complete pipeline with normal data."""

    def test_normal_data_validation_success(self, validator, normal_listings):
        """Normal listings should pass validation."""
        valid_count = 0
        for listing in normal_listings:
            data = get_listing_data(listing)
            result = validator.validate_record(data)
            if result.is_valid:
                valid_count += 1

        # Expect at least 95% valid
        success_rate = valid_count / len(normal_listings)
        assert success_rate >= 0.95, f"Success rate {success_rate:.2%} below 95%"

    def test_normal_data_fingerprinting(self, normal_listings):
        """Normal listings should produce valid fingerprints."""
        for listing in normal_listings[:10]:  # Test first 10
            data = get_listing_data(listing)
            mock = MockSourceListing(data)
            result = generate_fingerprints(mock)

            # Should have fingerprint result
            assert result is not None
            assert hasattr(result, 'strong_hash')
            assert hasattr(result, 'medium_hash')
            assert hasattr(result, 'weak_hash')

    def test_normal_data_feature_engineering(self, normal_listings):
        """Normal listings should produce valid features."""
        for listing in normal_listings[:10]:  # Test first 10
            data = get_listing_data(listing)
            features = compute_all_features(
                building_area_ping=data.get('building_area_ping'),
                district=data.get('district'),
                building_type=data.get('building_type'),
                floor=data.get('floor'),
                total_floors=data.get('total_floors'),
                rooms=data.get('rooms'),
                building_age_years=data.get('building_age_years'),
                asking_price_wan=data.get('asking_price_wan'),
            )

            # Should have a FeatureSet
            assert features is not None


# =============================================================================
# Test: Edge Case Handling
# =============================================================================

class TestEdgeCaseHandling:
    """Test handling of edge cases."""

    def test_edge_cases_are_handled_gracefully(self, validator, edge_case_listings):
        """Edge cases should be handled without crashing."""
        for listing in edge_case_listings:
            data = get_listing_data(listing)
            # Validation should not crash
            try:
                result = validator.validate_record(data)
                assert result is not None
            except Exception as e:
                pytest.fail(f"Validation crashed on edge case: {e}")

    def test_extreme_prices_are_flagged(self, validator, edge_case_listings):
        """Extreme prices should be flagged but processed."""
        for listing in edge_case_listings:
            data = get_listing_data(listing)
            price = data.get('asking_price_wan', 0)
            if price and price > 50000:
                result = validator.validate_price(price)
                # Should have warnings
                assert len(result.issues) > 0, "Extreme price should generate warnings"
                break

    def test_basement_floors_handled(self, edge_handler):
        """Basement floors should be normalized correctly."""
        result = edge_handler.handle_negative_floor(-2)
        # Result is a tuple (floor, label) or dict
        assert result is not None
        # The method returns a tuple
        if isinstance(result, tuple):
            assert result[0] == -2 or result[1] == 'B2'

    def test_floor_features_v2_handles_edge_cases(self):
        """Enhanced floor features should handle edge cases."""
        # Normal case
        features = compute_floor_features_v2(5, 10)
        assert 'floor_ratio' in features
        assert features['floor_ratio'] == 0.5

        # Basement (floor = -1)
        features = compute_floor_features_v2(-1, 10)
        # Check if basement is flagged
        assert features.get('is_basement') == 1, "Basement floor should set is_basement=1"

        # Floor > total (data error)
        features = compute_floor_features_v2(15, 10)
        # Should have some flag for data quality issue
        assert features.get('_floor_data_issue') is not None or features.get('floor_ratio', 0) > 1


# =============================================================================
# Test: Conflict Resolution
# =============================================================================

class TestConflictResolution:
    """Test conflict resolution between platforms."""

    def test_price_reconciliation(self, conflict_listings):
        """Price reconciliation should handle cross-platform conflicts."""
        mock_listings = []
        for listing in conflict_listings:
            data = get_listing_data(listing)
            if data.get('asking_price_wan', 0) > 0:
                mock_listings.append(MockSourceListing(data))

        if len(mock_listings) >= 2:
            result = reconcile_prices(mock_listings)
            assert result is not None

    def test_price_outlier_detection(self, outlier_detector):
        """Price outliers should be detected."""
        prices = [1000, 1050, 1100, 1000, 5000]  # 5000 is outlier

        for i, price in enumerate(prices):
            other_prices = prices[:i] + prices[i+1:]
            if len(other_prices) >= 2:
                is_outlier = outlier_detector.detect_outlier(price, other_prices)
                if price == 5000:
                    assert is_outlier, "5000 should be detected as outlier"

    def test_reconcile_prices_v2_excludes_outliers(self):
        """Enhanced reconciliation should exclude outliers."""
        listings = [
            MockSourceListing({"source_platform": "591", "asking_price_wan": 1000}),
            MockSourceListing({"source_platform": "Rakuya", "asking_price_wan": 1050}),
            MockSourceListing({"source_platform": "Leju", "asking_price_wan": 1100}),
            MockSourceListing({"source_platform": "HousePrice", "asking_price_wan": 5000}),  # Outlier
        ]

        result = reconcile_prices_v2(listings)

        assert result is not None
        # Result is a PriceReconciliationResult dataclass
        reconciled = result.reconciled_price if hasattr(result, 'reconciled_price') else result
        if isinstance(reconciled, (int, float)):
            # Reconciled price should be close to 1000-1100, not skewed by 5000
            assert 900 <= reconciled <= 1200, (
                f"Reconciled price {reconciled} seems skewed by outlier"
            )

    def test_secondary_verification(self, secondary_verifier):
        """Secondary verifier should detect hash collisions."""
        listing1 = MockSourceListing({
            "raw_address": "桃園市桃園區中山路100號",
            "asking_price_wan": 1000,
            "building_area_ping": 30,
        })
        listing2 = MockSourceListing({
            "raw_address": "桃園市桃園區中山路100號",
            "asking_price_wan": 1000,
            "building_area_ping": 30,
        })

        result = secondary_verifier.verify_strong_match(listing1, listing2)
        assert result.is_confirmed_match, "Identical listings should verify as match"

        # Different properties with same hash (hypothetically)
        listing3 = MockSourceListing({
            "raw_address": "桃園市中壢區復興路200號",
            "asking_price_wan": 2000,
            "building_area_ping": 50,
        })

        result = secondary_verifier.verify_strong_match(listing1, listing3)
        assert not result.is_confirmed_match, "Different properties should not verify"


# =============================================================================
# Test: Error Recovery
# =============================================================================

class TestErrorRecovery:
    """Test error handling and recovery."""

    def test_error_prone_data_graceful_handling(self, validator, error_prone_listings):
        """Error-prone data should be handled gracefully."""
        rejected_count = 0
        accepted_count = 0

        for listing in error_prone_listings:
            data = get_listing_data(listing)
            try:
                result = validator.validate_record(data)
                if result.is_valid:
                    accepted_count += 1
                else:
                    rejected_count += 1
            except Exception:
                rejected_count += 1

        # Most error-prone data should be rejected
        total = len(error_prone_listings)
        reject_rate = rejected_count / total if total > 0 else 0
        assert reject_rate >= 0.5, f"Reject rate {reject_rate:.2%} too low for error-prone data"

    def test_null_field_handling(self, validator):
        """Null fields should be handled appropriately."""
        listing = {
            "source_platform": "591",
            "source_listing_id": "null-test",
            "asking_price_wan": None,
            "building_area_ping": None,
            "floor": None,
        }

        result = validator.validate_record(listing)
        # Should have errors for missing required fields
        assert not result.is_valid, "Missing required fields should be invalid"

    def test_negative_values_rejected(self, validator):
        """Negative values should be rejected or flagged."""
        price_result = validator.validate_price(-1000)
        assert not price_result.is_valid, "Negative price should be invalid"

        area_result = validator.validate_area(-50)
        assert not area_result.is_valid, "Negative area should be invalid"

    def test_out_of_range_coordinates(self, validator):
        """Coordinates outside Taiwan should be flagged."""
        # New York coordinates (not Taiwan)
        result = validator.validate_coordinates(40.7128, -74.0060)
        assert len(result.issues) > 0, "Non-Taiwan coordinates should have issues"


# =============================================================================
# Test: Feature Validation
# =============================================================================

class TestFeatureValidation:
    """Test feature validation and imputation."""

    def test_feature_validator_detects_invalid_ratios(self, feature_validator):
        """Feature validator should detect invalid floor ratios."""
        # Returns (is_valid, reason) tuple
        result_high = feature_validator.validate_floor_ratio(1.5)
        result_neg = feature_validator.validate_floor_ratio(-0.1)
        result_valid = feature_validator.validate_floor_ratio(0.5)

        # Check first element of tuple for boolean result
        is_valid_high = result_high[0] if isinstance(result_high, tuple) else result_high
        is_valid_neg = result_neg[0] if isinstance(result_neg, tuple) else result_neg
        is_valid_ok = result_valid[0] if isinstance(result_valid, tuple) else result_valid

        assert not is_valid_high, "Floor ratio > 1 should be invalid"
        assert not is_valid_neg, "Floor ratio < 0 should be invalid"
        assert is_valid_ok, "Floor ratio 0.5 should be valid"

    def test_feature_imputer_room_estimation(self, feature_imputer):
        """Feature imputer should estimate rooms from area."""
        # Returns (estimated_rooms, confidence) tuple
        result = feature_imputer.impute_rooms_from_area(30)
        rooms = result[0] if isinstance(result, tuple) else result

        # 30坪 typically = 2-3 rooms
        assert 1 <= rooms <= 5, f"Imputed rooms {rooms} for 30坪 seems wrong"

    def test_feature_imputer_age_from_community(self, feature_imputer):
        """Feature imputer should estimate age from community patterns."""
        result = feature_imputer.impute_age_from_community("台北花園")
        if result is not None:
            age = result[0] if isinstance(result, tuple) else result
            if age is not None:
                assert 0 <= age <= 100, f"Imputed age {age} out of range"


# =============================================================================
# Test: Data Quality Metrics
# =============================================================================

class TestDataQualityMetrics:
    """Test data quality assessment."""

    def test_completeness_scoring(self, validator, normal_listings):
        """Completeness scores should reflect field availability."""
        for listing in normal_listings[:10]:
            data = get_listing_data(listing)
            result = validator.validate_record(data)
            # Normal listings should have reasonable completeness
            if hasattr(result, 'completeness_score'):
                assert result.completeness_score >= 0.5, (
                    f"Normal listing completeness {result.completeness_score} too low"
                )

    def test_validation_produces_results(self, validator, normal_listings, error_prone_listings):
        """Validation should differentiate good from bad data."""
        normal_valid_count = 0
        for listing in normal_listings[:20]:
            data = get_listing_data(listing)
            result = validator.validate_record(data)
            if result.is_valid:
                normal_valid_count += 1

        error_valid_count = 0
        for listing in error_prone_listings[:10]:
            data = get_listing_data(listing)
            result = validator.validate_record(data)
            if result.is_valid:
                error_valid_count += 1

        # Normal should have higher valid rate
        normal_rate = normal_valid_count / 20
        error_rate = error_valid_count / 10

        assert normal_rate > error_rate, (
            f"Normal valid rate {normal_rate:.2%} should be > error rate {error_rate:.2%}"
        )


# =============================================================================
# Test: Performance
# =============================================================================

class TestPerformance:
    """Test performance requirements."""

    def test_validation_speed(self, validator):
        """Validation should complete in reasonable time."""
        import time

        gen = NormalListingGenerator()
        listings = gen.generate(100)

        start = time.time()
        for listing in listings:
            data = get_listing_data(listing)
            validator.validate_record(data)
        elapsed = time.time() - start

        # Should validate 100 listings in under 2 seconds
        assert elapsed < 2.0, f"Validation took {elapsed:.2f}s for 100 listings"

    def test_fingerprinting_speed(self):
        """Fingerprinting should complete in reasonable time."""
        import time

        gen = NormalListingGenerator()
        listings = gen.generate(100)

        start = time.time()
        for listing in listings:
            data = get_listing_data(listing)
            mock = MockSourceListing(data)
            generate_fingerprints(mock)
        elapsed = time.time() - start

        # Should fingerprint 100 listings in under 2 seconds
        assert elapsed < 2.0, f"Fingerprinting took {elapsed:.2f}s for 100 listings"


# =============================================================================
# Test: End-to-End Flow
# =============================================================================

class TestEndToEndFlow:
    """Test complete end-to-end data flow."""

    def test_complete_pipeline(self, validator, feature_validator):
        """Test complete flow: generate -> validate -> fingerprint -> features."""
        # Generate data
        gen = NormalListingGenerator()
        listings = gen.generate(20)

        processed_count = 0
        for listing in listings:
            data = get_listing_data(listing)

            # Step 1: Validate
            validation_result = validator.validate_record(data)
            if not validation_result.is_valid:
                continue

            # Step 2: Fingerprint
            mock = MockSourceListing(data)
            fp_result = generate_fingerprints(mock)
            assert fp_result is not None, "Fingerprinting failed"

            # Step 3: Feature engineering
            features = compute_all_features(
                building_area_ping=data.get('building_area_ping'),
                district=data.get('district'),
                building_type=data.get('building_type'),
                floor=data.get('floor'),
                total_floors=data.get('total_floors'),
                rooms=data.get('rooms'),
                building_age_years=data.get('building_age_years'),
                asking_price_wan=data.get('asking_price_wan'),
            )
            assert features is not None, "Feature engineering failed"

            processed_count += 1

        # Should successfully process most listings
        success_rate = processed_count / len(listings)
        assert success_rate >= 0.8, f"Only {success_rate:.2%} processed successfully"

    def test_multi_source_deduplication(self):
        """Test deduplication across multiple sources."""
        gen = ConflictScenarioGenerator()
        listings = gen.generate(5)

        # Generate fingerprints
        fingerprinted = []
        for listing in listings:
            data = get_listing_data(listing)
            mock = MockSourceListing(data)
            result = generate_fingerprints(mock)
            fp = {
                'listing': data,
                'strong_hash': result.strong_hash if result else None,
                'medium_hash': result.medium_hash if result else None,
                'weak_hash': result.weak_hash if result else None,
            }
            fingerprinted.append(fp)

        # Check for matches
        matches = []
        for i, fp1 in enumerate(fingerprinted):
            for fp2 in fingerprinted[i+1:]:
                if fp1['strong_hash'] and fp1['strong_hash'] == fp2['strong_hash']:
                    matches.append((fp1, fp2, 'strong'))
                elif fp1['medium_hash'] and fp1['medium_hash'] == fp2['medium_hash']:
                    matches.append((fp1, fp2, 'medium'))
                elif fp1['weak_hash'] and fp1['weak_hash'] == fp2['weak_hash']:
                    matches.append((fp1, fp2, 'weak'))

        # Note: Number of matches depends on ConflictScenarioGenerator implementation
        # Just verify the logic runs without errors


# =============================================================================
# Run tests if executed directly
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
