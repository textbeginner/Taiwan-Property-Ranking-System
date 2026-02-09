"""
Unit tests for data validation module.

Tests the DataValidator and EdgeCaseHandler classes for correct
validation of property listing data.
"""

import pytest
from datetime import datetime
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_validation import (
    DataValidator,
    EdgeCaseHandler,
    ValidationResult,
    ValidationIssue,
    ValidationSeverity,
    RecordValidationResult,
    validate_listing,
    normalize_listing,
    VALIDATION_THRESHOLDS,
)


# =============================================================================
# Test Fixtures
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
def valid_listing():
    """Create a valid listing for testing."""
    return {
        "source_platform": "591",
        "source_listing_id": "12345678",
        "asking_price_wan": 1500,
        "building_area_ping": 35,
        "building_type": "電梯大樓",
        "floor": 8,
        "total_floors": 15,
        "rooms": 3,
        "halls": 1,
        "bathrooms": 2,
        "building_age_years": 10,
        "lat": 24.99,
        "lon": 121.30,
        "district": "桃園區",
        "raw_address": "桃園市桃園區中正路100號8樓",
    }


# =============================================================================
# Price Validation Tests
# =============================================================================

class TestPriceValidation:
    """Tests for price validation."""

    def test_normal_price_range(self, validator):
        """Test that normal prices pass validation."""
        result = validator.validate_price(1500)
        assert result.is_valid
        assert not result.has_errors

    def test_typical_low_price(self, validator):
        """Test prices in typical low range."""
        result = validator.validate_price(500)
        assert result.is_valid
        assert not result.has_errors

    def test_typical_high_price(self, validator):
        """Test prices in typical high range."""
        result = validator.validate_price(5000)
        assert result.is_valid
        assert not result.has_errors

    def test_extreme_low_price_warning(self, validator):
        """Test that unusually low price triggers warning."""
        result = validator.validate_price(100)  # Below typical_min (300)
        assert result.is_valid  # Still valid, just warning
        assert result.has_warnings
        assert not result.has_errors

    def test_extreme_high_price_warning(self, validator):
        """Test that unusually high price triggers warning."""
        result = validator.validate_price(20000)  # Above typical_max (10000)
        assert result.is_valid  # Still valid, just warning
        assert result.has_warnings

    def test_price_below_minimum_error(self, validator):
        """Test that price below minimum triggers error."""
        result = validator.validate_price(30)  # Below min (50)
        assert not result.is_valid
        assert result.has_errors
        assert result.corrected_value == VALIDATION_THRESHOLDS["price_wan"]["min"]

    def test_price_above_maximum_error(self, validator):
        """Test that price above maximum triggers error."""
        result = validator.validate_price(150000)  # Above max (100000)
        assert not result.is_valid
        assert result.has_errors
        assert result.corrected_value == VALIDATION_THRESHOLDS["price_wan"]["max"]

    def test_negative_price_critical(self, validator):
        """Test that negative price is critical error."""
        result = validator.validate_price(-500)
        assert not result.is_valid
        assert any(i.severity == ValidationSeverity.CRITICAL for i in result.issues)

    def test_zero_price_critical(self, validator):
        """Test that zero price is critical error."""
        result = validator.validate_price(0)
        assert not result.is_valid

    def test_null_price_error(self, validator):
        """Test that null price is error."""
        result = validator.validate_price(None)
        assert not result.is_valid
        assert result.has_errors


# =============================================================================
# Area Validation Tests
# =============================================================================

class TestAreaValidation:
    """Tests for building area validation."""

    def test_normal_area_range(self, validator):
        """Test that normal areas pass validation."""
        result = validator.validate_area(35)
        assert result.is_valid
        assert not result.has_errors

    def test_small_unit_area(self, validator):
        """Test small unit area (studio)."""
        result = validator.validate_area(10)
        assert result.is_valid
        # May have warning for being below typical
        assert not result.has_errors

    def test_large_unit_area(self, validator):
        """Test large unit area."""
        result = validator.validate_area(80)
        assert result.is_valid
        assert not result.has_errors

    def test_area_below_minimum_error(self, validator):
        """Test area below minimum triggers error."""
        result = validator.validate_area(2)  # Below min (3)
        assert not result.is_valid
        assert result.has_errors

    def test_area_above_maximum_error(self, validator):
        """Test area above maximum triggers error."""
        result = validator.validate_area(600)  # Above max (500)
        assert not result.is_valid
        assert result.has_errors

    def test_negative_area_critical(self, validator):
        """Test that negative area is critical error."""
        result = validator.validate_area(-20)
        assert not result.is_valid

    def test_zero_area_critical(self, validator):
        """Test that zero area is critical error."""
        result = validator.validate_area(0)
        assert not result.is_valid

    def test_null_area_error(self, validator):
        """Test that null area is error."""
        result = validator.validate_area(None)
        assert not result.is_valid


# =============================================================================
# Floor Validation Tests
# =============================================================================

class TestFloorValidation:
    """Tests for floor logic validation."""

    def test_normal_floor(self, validator):
        """Test normal floor configuration."""
        result = validator.validate_floor_logic(8, 15)
        assert result.is_valid
        assert not result.has_errors

    def test_ground_floor(self, validator):
        """Test ground floor (1)."""
        result = validator.validate_floor_logic(1, 10)
        assert result.is_valid

    def test_top_floor(self, validator):
        """Test top floor."""
        result = validator.validate_floor_logic(10, 10)
        assert result.is_valid
        # May have info about penthouse

    def test_basement_floor(self, validator):
        """Test basement floor (negative)."""
        result = validator.validate_floor_logic(-1, 15)
        assert result.is_valid
        # Basement floors are valid

    def test_deep_basement(self, validator):
        """Test deep basement floor."""
        result = validator.validate_floor_logic(-3, 20)
        assert result.is_valid

    def test_floor_exceeds_total_error(self, validator):
        """Test that floor > total_floors is error."""
        result = validator.validate_floor_logic(20, 15)
        assert not result.is_valid
        assert result.has_errors

    def test_floor_too_high_error(self, validator):
        """Test floor exceeds maximum."""
        result = validator.validate_floor_logic(150, 200)
        assert not result.is_valid

    def test_total_floors_zero_error(self, validator):
        """Test total_floors = 0 is error."""
        result = validator.validate_floor_logic(5, 0)
        assert not result.is_valid

    def test_null_floors_info(self, validator):
        """Test null floor values (optional fields)."""
        result = validator.validate_floor_logic(None, None)
        assert result.is_valid  # Optional fields

    def test_partial_floor_info(self, validator):
        """Test only floor provided."""
        result = validator.validate_floor_logic(5, None)
        assert result.is_valid  # Partial is OK


# =============================================================================
# Building Age Validation Tests
# =============================================================================

class TestBuildingAgeValidation:
    """Tests for building age validation."""

    def test_new_building(self, validator):
        """Test new building (age 0)."""
        result = validator.validate_building_age(0)
        assert result.is_valid

    def test_typical_age(self, validator):
        """Test typical building age."""
        result = validator.validate_building_age(15)
        assert result.is_valid
        assert not result.has_errors
        assert not result.has_warnings

    def test_old_building_warning(self, validator):
        """Test old building triggers warning."""
        result = validator.validate_building_age(65)
        assert result.is_valid  # Still valid
        assert result.has_warnings

    def test_very_old_building_warning(self, validator):
        """Test very old building."""
        result = validator.validate_building_age(90)
        assert result.is_valid
        assert result.has_warnings

    def test_negative_age_error(self, validator):
        """Test negative age is error."""
        result = validator.validate_building_age(-5)
        assert not result.is_valid
        assert result.corrected_value == 0

    def test_null_age_info(self, validator):
        """Test null age (optional field)."""
        result = validator.validate_building_age(None)
        assert result.is_valid
        # Just info about missing, not error


# =============================================================================
# Room Count Validation Tests
# =============================================================================

class TestRoomCountValidation:
    """Tests for room count validation."""

    def test_normal_room_counts(self, validator):
        """Test normal room configuration."""
        result = validator.validate_room_counts(3, 1, 2)
        assert result.is_valid

    def test_studio_room_counts(self, validator):
        """Test studio apartment."""
        result = validator.validate_room_counts(1, 0, 1)
        assert result.is_valid

    def test_large_house_counts(self, validator):
        """Test large house room counts."""
        result = validator.validate_room_counts(6, 2, 4)
        assert result.is_valid

    def test_excessive_bathrooms_warning(self, validator):
        """Test too many bathrooms for rooms triggers warning."""
        result = validator.validate_room_counts(2, 1, 10)  # 10 bathrooms for 2 rooms
        assert result.is_valid  # Still valid
        assert result.has_warnings

    def test_negative_rooms_error(self, validator):
        """Test negative room count is error."""
        result = validator.validate_room_counts(-2, 1, 1)
        assert not result.is_valid

    def test_null_room_counts(self, validator):
        """Test null room counts (optional)."""
        result = validator.validate_room_counts(None, None, None)
        assert result.is_valid


# =============================================================================
# Coordinate Validation Tests
# =============================================================================

class TestCoordinateValidation:
    """Tests for geographic coordinate validation."""

    def test_valid_taoyuan_coordinates(self, validator):
        """Test valid Taoyuan coordinates."""
        result = validator.validate_coordinates(24.99, 121.30)
        assert result.is_valid

    def test_valid_taipei_coordinates(self, validator):
        """Test valid Taipei coordinates."""
        result = validator.validate_coordinates(25.03, 121.56)
        assert result.is_valid

    def test_latitude_outside_taiwan(self, validator):
        """Test latitude outside Taiwan bounds."""
        result = validator.validate_coordinates(35.0, 121.30)  # Too far north
        assert not result.is_valid

    def test_longitude_outside_taiwan(self, validator):
        """Test longitude outside Taiwan bounds."""
        result = validator.validate_coordinates(24.99, 130.0)  # Too far east
        assert not result.is_valid

    def test_null_coordinates_info(self, validator):
        """Test null coordinates (optional)."""
        result = validator.validate_coordinates(None, None)
        assert result.is_valid

    def test_partial_coordinates_warning(self, validator):
        """Test only one coordinate provided."""
        result = validator.validate_coordinates(24.99, None)
        assert result.is_valid  # But should have warning
        assert result.has_warnings


# =============================================================================
# Full Record Validation Tests
# =============================================================================

class TestRecordValidation:
    """Tests for complete record validation."""

    def test_valid_complete_record(self, validator, valid_listing):
        """Test that valid complete record passes."""
        result = validator.validate_record(valid_listing)
        assert result.is_valid
        assert result.error_count == 0

    def test_missing_required_price(self, validator, valid_listing):
        """Test missing required price field."""
        valid_listing["asking_price_wan"] = None
        result = validator.validate_record(valid_listing)
        assert not result.is_valid
        assert result.error_count > 0

    def test_missing_required_area(self, validator, valid_listing):
        """Test missing required area field."""
        valid_listing["building_area_ping"] = None
        result = validator.validate_record(valid_listing)
        assert not result.is_valid

    def test_missing_required_platform(self, validator, valid_listing):
        """Test missing required platform field."""
        valid_listing["source_platform"] = None
        result = validator.validate_record(valid_listing)
        assert not result.is_valid

    def test_record_with_corrections(self, validator, valid_listing):
        """Test record that needs corrections."""
        valid_listing["asking_price_wan"] = 30  # Below minimum
        result = validator.validate_record(valid_listing)
        assert not result.is_valid
        # Should have corrected value in corrected_record
        assert result.corrected_record["asking_price_wan"] == VALIDATION_THRESHOLDS["price_wan"]["min"]

    def test_record_summary(self, validator, valid_listing):
        """Test record summary generation."""
        result = validator.validate_record(valid_listing)
        summary = result.summary()
        assert "VALID" in summary or "INVALID" in summary


# =============================================================================
# EdgeCaseHandler Tests
# =============================================================================

class TestEdgeCaseHandler:
    """Tests for EdgeCaseHandler class."""

    def test_handle_negative_floor(self, edge_handler):
        """Test basement floor handling."""
        floor, desc = edge_handler.handle_negative_floor(-1)
        assert floor == -1
        assert "B1" in desc

    def test_handle_deep_basement(self, edge_handler):
        """Test deep basement handling."""
        floor, desc = edge_handler.handle_negative_floor(-3)
        assert floor == -3
        assert "B3" in desc

    def test_handle_positive_floor(self, edge_handler):
        """Test positive floor (no change)."""
        # The method is handle_negative_floor, positive should return as-is
        floor, desc = edge_handler.handle_negative_floor(5)
        assert floor == 5
        assert desc == "ground_or_above"

    def test_handle_extreme_low_price_clamp(self, edge_handler):
        """Test extreme low price clamping."""
        price, flag = edge_handler.handle_extreme_price(20, action="clamp")
        assert price == VALIDATION_THRESHOLDS["price_wan"]["min"]
        assert "clamped" in flag

    def test_handle_extreme_high_price_clamp(self, edge_handler):
        """Test extreme high price clamping."""
        price, flag = edge_handler.handle_extreme_price(150000, action="clamp")
        assert price == VALIDATION_THRESHOLDS["price_wan"]["max"]
        assert "clamped" in flag

    def test_handle_normal_price(self, edge_handler):
        """Test normal price (no change)."""
        price, flag = edge_handler.handle_extreme_price(1500)
        assert price == 1500
        assert flag == "price_normal"

    def test_normalize_building_type_exact(self, edge_handler):
        """Test exact building type match."""
        normalized, status = edge_handler.normalize_building_type("電梯大樓")
        assert normalized == "電梯大樓"
        assert status == "exact_match"

    def test_normalize_building_type_variant(self, edge_handler):
        """Test building type variant normalization."""
        normalized, status = edge_handler.normalize_building_type("大樓")
        assert normalized == "電梯大樓"

    def test_normalize_building_type_unknown(self, edge_handler):
        """Test unknown building type defaults to 其他."""
        normalized, status = edge_handler.normalize_building_type("奇特建築")
        assert normalized == "其他"

    def test_normalize_building_type_null(self, edge_handler):
        """Test null building type."""
        normalized, status = edge_handler.normalize_building_type(None)
        assert normalized == "其他"

    def test_handle_floor_total_mismatch(self, edge_handler):
        """Test floor > total_floors correction."""
        floor, total, action = edge_handler.handle_floor_total_mismatch(20, 15)
        assert floor == 20
        assert total == 20  # Corrected to match floor
        assert "updated" in action or "corrected" in action

    def test_handle_floor_total_valid(self, edge_handler):
        """Test valid floor/total relationship."""
        floor, total, action = edge_handler.handle_floor_total_mismatch(8, 15)
        assert floor == 8
        assert total == 15
        assert action == "no_correction_needed"

    def test_handle_missing_age_none(self, edge_handler):
        """Test missing age inference."""
        listing = {"building_age_years": None}
        age, method = edge_handler.handle_missing_age(listing)
        assert age is None
        assert method == "unknown"

    def test_handle_missing_age_provided(self, edge_handler):
        """Test age already provided."""
        listing = {"building_age_years": 10}
        age, method = edge_handler.handle_missing_age(listing)
        assert age == 10
        assert method == "provided"

    def test_handle_missing_age_new_construction(self, edge_handler):
        """Test inferring new construction from community name."""
        listing = {"building_age_years": None, "raw_community": "XX新建案"}
        age, method = edge_handler.handle_missing_age(listing)
        assert age == 0
        assert "new" in method

    def test_handling_log(self, edge_handler):
        """Test that handling actions are logged."""
        edge_handler.handle_extreme_price(20, action="clamp")
        log = edge_handler.get_handling_log()
        assert len(log) > 0
        assert log[0]["field"] == "price"

    def test_clear_handling_log(self, edge_handler):
        """Test clearing the handling log."""
        edge_handler.handle_extreme_price(20, action="clamp")
        edge_handler.clear_handling_log()
        assert len(edge_handler.get_handling_log()) == 0

    def test_normalize_address_components(self, edge_handler):
        """Test address component extraction."""
        address = "桃園市桃園區中正路100號5樓"
        components = edge_handler.normalize_address_components(address)
        # City should be extracted (may be 桃園市 or similar)
        assert components["city"] is not None
        assert "桃園" in components["city"]
        # District should be extracted
        assert components["district"] is not None
        assert "桃園" in components["district"]
        assert components["floor_from_address"] == 5

    def test_normalize_address_taipei(self, edge_handler):
        """Test Taipei address normalization."""
        address = "台北市中正區忠孝東路50號"
        components = edge_handler.normalize_address_components(address)
        # 台 should be normalized to 臺
        assert "臺北市" in components["normalized"]


# =============================================================================
# Convenience Function Tests
# =============================================================================

class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_validate_listing(self, valid_listing):
        """Test validate_listing convenience function."""
        result = validate_listing(valid_listing)
        assert isinstance(result, RecordValidationResult)
        assert result.is_valid

    def test_normalize_listing(self, valid_listing):
        """Test normalize_listing convenience function."""
        normalized, log = normalize_listing(valid_listing)
        assert isinstance(normalized, dict)
        assert isinstance(log, list)

    def test_normalize_listing_with_corrections(self, valid_listing):
        """Test normalize_listing with data needing corrections."""
        valid_listing["floor"] = 20
        valid_listing["total_floors"] = 15
        normalized, log = normalize_listing(valid_listing)
        assert normalized["total_floors"] == 20  # Corrected


# =============================================================================
# Integration Tests with Data Generators
# =============================================================================

class TestWithGeneratedData:
    """Tests using generated data."""

    def test_validate_normal_listings(self, validator):
        """Test validating generated normal listings."""
        try:
            from src.testing.data_generators import NormalListingGenerator
            gen = NormalListingGenerator(seed=42)
            listings = gen.generate(10)

            valid_count = 0
            for listing in listings:
                result = validator.validate_record(listing.data)
                if result.is_valid:
                    valid_count += 1

            # Most normal listings should be valid
            assert valid_count >= 8
        except ImportError:
            pytest.skip("Data generators not available")

    def test_validate_edge_case_listings(self, validator):
        """Test validating generated edge case listings."""
        try:
            from src.testing.data_generators import EdgeCaseGenerator
            gen = EdgeCaseGenerator(seed=42)
            listings = gen.generate(10)

            # Edge cases should trigger various validation results
            has_warning = False
            for listing in listings:
                result = validator.validate_record(listing.data)
                if result.warning_count > 0:
                    has_warning = True

            assert has_warning  # At least some edge cases should trigger warnings
        except ImportError:
            pytest.skip("Data generators not available")

    def test_validate_error_listings(self, validator):
        """Test that error-prone listings are caught."""
        try:
            from src.testing.data_generators import ErrorProneGenerator
            gen = ErrorProneGenerator(seed=42)
            listings = gen.generate(10)

            invalid_count = 0
            for listing in listings:
                result = validator.validate_record(listing.data)
                if not result.is_valid:
                    invalid_count += 1

            # Error-prone listings should be mostly invalid
            assert invalid_count >= 5
        except ImportError:
            pytest.skip("Data generators not available")


# =============================================================================
# Run tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
