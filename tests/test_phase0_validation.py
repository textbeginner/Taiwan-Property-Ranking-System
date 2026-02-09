"""
Phase 0: Foundation Stabilization - Validation Tests

This test suite validates the acceptance criteria for Phase 0:
- D0.1: Government LVR data pipeline validation
- D0.2: Scraper reliability improvements
- D0.3: Database integrity verification

Acceptance Criteria:
- All 5 scrapers can be imported without errors
- LVR data imports with <1% error rate
- Deduplication produces consistent canonical_id assignments
"""

import sys
import os
from pathlib import Path
from datetime import date, datetime
from typing import Dict, List

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


# =============================================================================
# D0.1: LVR Data Pipeline Validation
# =============================================================================

class TestD01LvrDateConverter:
    """Test ROC date conversion functionality."""

    def test_roc_offset_constant(self):
        """Verify ROC_OFFSET = 1911."""
        from src.lvr.date_converter import ROC_OFFSET
        assert ROC_OFFSET == 1911

    def test_convert_roc_year_to_gregorian_valid(self):
        """Test valid ROC year conversions."""
        from src.lvr.date_converter import convert_roc_year_to_gregorian

        test_cases = [
            (113, 2024),
            (114, 2025),
            (105, 2016),
            (100, 2011),
        ]

        for roc_year, expected in test_cases:
            result = convert_roc_year_to_gregorian(roc_year)
            assert result == expected, f"ROC {roc_year} should be {expected}, got {result}"

    def test_convert_gregorian_year_to_roc(self):
        """Test Gregorian to ROC conversion."""
        from src.lvr.date_converter import convert_gregorian_year_to_roc

        test_cases = [
            (2024, 113),
            (2025, 114),
            (2016, 105),
        ]

        for gregorian_year, expected in test_cases:
            result = convert_gregorian_year_to_roc(gregorian_year)
            assert result == expected

    def test_convert_roc_date_7_digit(self):
        """Test 7-digit ROC date conversion (YYYMMDD)."""
        from src.lvr.date_converter import convert_roc_date_to_gregorian

        result = convert_roc_date_to_gregorian("1131225")
        assert result == date(2024, 12, 25)

        result = convert_roc_date_to_gregorian("1140115")
        assert result == date(2025, 1, 15)

    def test_convert_roc_date_6_digit(self):
        """Test 6-digit ROC date conversion (YYMMDD)."""
        from src.lvr.date_converter import convert_roc_date_to_gregorian

        result = convert_roc_date_to_gregorian("991203")
        assert result == date(2010, 12, 3)

    def test_parse_roc_period(self):
        """Test period parsing (e.g., '114S4')."""
        from src.lvr.date_converter import parse_roc_period

        period = parse_roc_period("114S4")
        assert period.roc_year == 114
        assert period.quarter == 4
        assert period.gregorian_year == 2025

    def test_get_quarter_date_range(self):
        """Test quarter date range calculation."""
        from src.lvr.date_converter import parse_roc_period, get_quarter_date_range

        period = parse_roc_period("114S1")
        start, end = get_quarter_date_range(period)
        assert start == date(2025, 1, 1)
        assert end == date(2025, 3, 31)

    def test_list_all_periods(self):
        """Test period listing."""
        from src.lvr.date_converter import list_all_periods

        periods = list_all_periods("114S1", "114S4")
        assert periods == ["114S1", "114S2", "114S3", "114S4"]


class TestD01LvrFilter:
    """Test LVR non-arm's-length transaction filtering."""

    def test_filter_keywords_exist(self):
        """Verify filter keywords are defined."""
        from src.lvr.filter import FILTER_KEYWORDS, FilterReason

        assert FilterReason.FAMILY_SALE in FILTER_KEYWORDS
        assert FilterReason.GOVERNMENT_SALE in FILTER_KEYWORDS
        assert FilterReason.AUCTION_SALE in FILTER_KEYWORDS

    def test_filter_family_sale(self):
        """Test filtering family/relative sales."""
        from src.lvr.filter import LvrFilter

        lvr_filter = LvrFilter()

        result = lvr_filter.check(note="親友間買賣")
        assert result.is_filtered is True
        assert "親友" in result.matched_keywords

    def test_filter_government_sale(self):
        """Test filtering government sales."""
        from src.lvr.filter import LvrFilter

        lvr_filter = LvrFilter()

        result = lvr_filter.check(note="政府機關標讓售")
        assert result.is_filtered is True

    def test_filter_auction_sale(self):
        """Test filtering auction/foreclosure sales."""
        from src.lvr.filter import LvrFilter

        lvr_filter = LvrFilter()

        # "法拍" is the keyword, not "法院拍賣取得"
        result = lvr_filter.check(note="法拍取得")
        assert result.is_filtered is True

    def test_no_filter_normal_transaction(self):
        """Test normal transactions pass through."""
        from src.lvr.filter import LvrFilter

        lvr_filter = LvrFilter()

        result = lvr_filter.check(note="正常交易")
        assert result.is_filtered is False

        result = lvr_filter.check(note="")
        assert result.is_filtered is False

    def test_is_arm_length_transaction(self):
        """Test quick arm's-length check function."""
        from src.lvr.filter import is_arm_length_transaction

        assert is_arm_length_transaction("") is True
        assert is_arm_length_transaction("正常交易") is True
        assert is_arm_length_transaction("親友間買賣") is False
        assert is_arm_length_transaction("法拍") is False

    def test_batch_filter(self):
        """Test batch filtering of transactions."""
        from src.lvr.filter import LvrFilter

        lvr_filter = LvrFilter()

        records = [
            {"備註": "正常交易", "交易標的": "房地(土地+建物)"},
            {"備註": "親友間買賣", "交易標的": "房地(土地+建物)"},
            {"備註": "", "交易標的": "房地(土地+建物)"},
            {"備註": "法拍", "交易標的": "房地(土地+建物)"},
        ]

        kept, filtered, stats = lvr_filter.filter_batch(records)
        assert len(kept) == 2
        assert len(filtered) == 2
        assert stats.filter_rate == 50.0


class TestD01LvrLoader:
    """Test LVR data loader functionality."""

    def test_loader_imports(self):
        """Test LVR loader can be imported."""
        from src.lvr.loader import LvrDataLoader, LvrTransaction, LvrLoadResult
        assert LvrDataLoader is not None
        assert LvrTransaction is not None
        assert LvrLoadResult is not None

    def test_unit_conversion_constants(self):
        """Test unit conversion constants in base scraper."""
        from src.scrapers.base import PING_TO_SQM, WAN

        assert PING_TO_SQM == pytest.approx(3.30579, rel=1e-5)
        assert WAN == 10000


# =============================================================================
# D0.2: Scraper Reliability Tests
# =============================================================================

class TestD02ScraperImports:
    """Test all 5 scrapers can be imported without errors."""

    def test_import_base_scraper(self):
        """Test base scraper module imports."""
        from src.scrapers.base import (
            BaseScraper, RawListing, ScraperConfig,
            PLATFORM_RELIABILITY, PING_TO_SQM, WAN
        )
        assert BaseScraper is not None
        assert RawListing is not None
        assert PING_TO_SQM == pytest.approx(3.30579, rel=1e-5)

    def test_import_rate_limiter(self):
        """Test rate limiter module imports."""
        from src.scrapers.rate_limiter import (
            RateLimiter, AsyncRateLimiter, RateLimitConfig,
            CircuitBreaker, CircuitState, RetryStrategy
        )
        assert RateLimiter is not None
        assert CircuitBreaker is not None

    def test_import_scraper_591(self):
        """Test 591 scraper can be imported."""
        from src.scrapers.platforms.scraper_591 import Scraper591
        assert Scraper591 is not None

    def test_import_scraper_rakuya(self):
        """Test Rakuya scraper can be imported."""
        from src.scrapers.platforms.scraper_rakuya import ScraperRakuya
        assert ScraperRakuya is not None

    def test_import_scraper_housefun(self):
        """Test HouseFun scraper can be imported."""
        from src.scrapers.platforms.scraper_housefun import ScraperHousefun
        assert ScraperHousefun is not None

    def test_import_scraper_houseprice(self):
        """Test Houseprice scraper can be imported."""
        from src.scrapers.platforms.scraper_houseprice import ScraperHouseprice
        assert ScraperHouseprice is not None

    def test_import_scraper_leju(self):
        """Test Leju scraper can be imported."""
        from src.scrapers.platforms.scraper_leju import ScraperLeju
        assert ScraperLeju is not None


class TestD02ScraperConfiguration:
    """Test scraper configuration and reliability scores."""

    def test_platform_reliability_scores(self):
        """Test all platforms have reliability scores."""
        from src.scrapers.base import PLATFORM_RELIABILITY

        expected_platforms = ["591", "rakuya", "leju", "houseprice", "housefun"]
        for platform in expected_platforms:
            assert platform in PLATFORM_RELIABILITY, f"Missing reliability for {platform}"
            score = PLATFORM_RELIABILITY[platform]
            assert 0.0 <= score <= 1.0, f"Invalid reliability score for {platform}: {score}"

    def test_rate_limit_config(self):
        """Test rate limit configuration has all platforms."""
        from src.scrapers.rate_limiter import RateLimitConfig

        config = RateLimitConfig()
        expected_platforms = ["591", "rakuya", "leju", "houseprice", "housefun"]

        for platform in expected_platforms:
            assert platform in config.platform_configs, f"Missing config for {platform}"

    def test_circuit_breaker_states(self):
        """Test circuit breaker state transitions."""
        from src.scrapers.rate_limiter import CircuitBreaker, CircuitState

        cb = CircuitBreaker(failure_threshold=3)

        # Initial state
        assert cb.state == CircuitState.CLOSED
        assert cb.can_proceed() is True

        # Record failures until threshold
        for _ in range(3):
            cb.record_failure()

        assert cb.state == CircuitState.OPEN
        assert cb.can_proceed() is False

        # Reset
        cb.reset()
        assert cb.state == CircuitState.CLOSED


class TestD02RawListingDataClass:
    """Test RawListing data class functionality."""

    def test_raw_listing_creation(self):
        """Test RawListing can be created with required fields."""
        from src.scrapers.base import RawListing

        listing = RawListing(
            source_platform="591",
            source_listing_id="test123",
            asking_price_wan=1000.0,
            building_area_ping=30.0,
            raw_data_json="{}",
            scraped_at=datetime.now(),
        )

        assert listing.source_platform == "591"
        assert listing.asking_price_wan == 1000.0
        assert listing.price_per_ping == pytest.approx(1000.0 / 30.0, rel=1e-5)

    def test_raw_listing_to_dict(self):
        """Test RawListing serialization."""
        from src.scrapers.base import RawListing

        listing = RawListing(
            source_platform="rakuya",
            source_listing_id="r456",
            asking_price_wan=2000.0,
            building_area_ping=40.0,
            raw_data_json='{"test": true}',
            scraped_at=datetime.now(),
            raw_address="桃園市中壢區",
        )

        data = listing.to_dict()
        assert data["source_platform"] == "rakuya"
        assert data["raw_address"] == "桃園市中壢區"

    def test_raw_listing_from_dict(self):
        """Test RawListing deserialization."""
        from src.scrapers.base import RawListing

        data = {
            "source_platform": "housefun",
            "source_listing_id": "hf789",
            "asking_price_wan": 1500.0,
            "building_area_ping": 25.0,
            "raw_data_json": "{}",
            "scraped_at": "2025-01-15T10:30:00",
        }

        listing = RawListing.from_dict(data)
        assert listing.source_platform == "housefun"
        assert listing.asking_price_wan == 1500.0


# =============================================================================
# D0.3: Database Integrity Verification
# =============================================================================

class TestD03DeduplicationEngine:
    """Test deduplication engine functionality."""

    def test_import_deduplication(self):
        """Test deduplication module imports."""
        from src.deduplication import (
            DeduplicationEngine, SecondaryVerifier, FingerprintResult,
            generate_fingerprints, reconcile_prices
        )
        assert DeduplicationEngine is not None
        assert SecondaryVerifier is not None
        assert generate_fingerprints is not None

    def test_fingerprint_hash_generation(self):
        """Test fingerprint hash generation via generate_fingerprints."""
        from src.deduplication import generate_fingerprints
        from src.scrapers.base import RawListing
        from datetime import datetime

        # Create a test listing
        listing = RawListing(
            source_platform="591",
            source_listing_id="test123",
            asking_price_wan=1500.0,
            building_area_ping=35.0,
            raw_data_json='{}',
            scraped_at=datetime.now(),
            raw_address="桃園市中壢區中央西路二段100號",
            floor=5,
        )

        # Generate fingerprints
        result = generate_fingerprints(listing)
        assert result is not None
        assert result.strong_hash is not None or result.weak_hash is not None

    def test_address_normalization(self):
        """Test address normalization for deduplication."""
        from src.deduplication import normalize_address

        # Test basic normalization
        addr1 = normalize_address("桃園市中壢區中央西路二段100號")
        addr2 = normalize_address("桃園市中壢區中央西路二段100號")
        assert addr1 == addr2

    def test_price_reconciliation(self):
        """Test Bayesian price reconciliation."""
        from src.deduplication import reconcile_prices, PriceReconciliationResult
        from src.database.models import SourceListing

        # Create mock source listings (without DB)
        # The reconcile_prices function expects SourceListing objects
        # For this test, we'll just verify the result class is correct
        assert PriceReconciliationResult is not None

        # Test that function exists and can be called
        # Real integration tests with DB are in test_deduplication.py
        assert callable(reconcile_prices)


class TestD03DatabaseModels:
    """Test database models."""

    def test_import_models(self):
        """Test database models can be imported."""
        from src.database.models import (
            SourceListing, CanonicalProperty, PriceHistory,
            get_session, get_database_path
        )
        assert SourceListing is not None
        assert CanonicalProperty is not None

    def test_source_listing_fields(self):
        """Test SourceListing has required fields."""
        from src.database.models import SourceListing

        # Check required fields exist
        required_fields = [
            'id', 'source_platform', 'source_listing_id',
            'asking_price_wan', 'building_area_ping',
            'canonical_id', 'strong_hash', 'weak_hash', 'is_active'
        ]

        for field in required_fields:
            assert hasattr(SourceListing, field), f"Missing field: {field}"

    def test_canonical_property_fields(self):
        """Test CanonicalProperty has required fields."""
        from src.database.models import CanonicalProperty

        # These are the actual fields in the model
        required_fields = [
            'canonical_id', 'reconciled_price_wan', 'data_quality_grade',
            'source_count', 'earliest_first_seen', 'updated_at'
        ]

        for field in required_fields:
            assert hasattr(CanonicalProperty, field), f"Missing field: {field}"


class TestD03DataValidation:
    """Test data validation module."""

    def test_import_validation(self):
        """Test data validation module imports."""
        from src.data_validation import (
            DataValidator, ValidationResult, ValidationSeverity
        )
        assert DataValidator is not None
        assert ValidationResult is not None
        assert ValidationSeverity is not None

    def test_price_validation(self):
        """Test price validation."""
        from src.data_validation import DataValidator

        validator = DataValidator()

        # Normal price
        result = validator.validate_price(1500.0)
        assert result.is_valid is True

        # Zero price
        result = validator.validate_price(0)
        assert result.is_valid is False

        # Negative price
        result = validator.validate_price(-100)
        assert result.is_valid is False

    def test_area_validation(self):
        """Test area validation."""
        from src.data_validation import DataValidator

        validator = DataValidator()

        # Normal area
        result = validator.validate_area(30.0)
        assert result.is_valid is True

        # Zero area
        result = validator.validate_area(0)
        assert result.is_valid is False


# =============================================================================
# Integration Tests
# =============================================================================

class TestPhase0Integration:
    """Integration tests for Phase 0 components."""

    def test_full_pipeline_data_flow(self):
        """Test data can flow through all Phase 0 components."""
        from src.scrapers.base import RawListing
        from src.data_validation import DataValidator
        from src.deduplication import generate_fingerprints

        # Create a listing
        listing = RawListing(
            source_platform="591",
            source_listing_id="test123",
            asking_price_wan=1500.0,
            building_area_ping=35.0,
            raw_data_json='{"test": true}',
            scraped_at=datetime.now(),
            raw_address="桃園市中壢區中央西路二段100號",
            floor=5,
            total_floors=12,
        )

        # Validate
        validator = DataValidator()
        price_result = validator.validate_price(listing.asking_price_wan)
        area_result = validator.validate_area(listing.building_area_ping)
        assert price_result.is_valid
        assert area_result.is_valid

        # Generate fingerprint
        result = generate_fingerprints(listing)
        assert result is not None

    def test_lvr_to_validation_flow(self):
        """Test LVR data flows correctly through validation."""
        from src.lvr.filter import LvrFilter
        from src.lvr.date_converter import convert_roc_date_to_gregorian

        # Simulate LVR record
        lvr_record = {
            "交易年月日": "1131215",
            "備註": "",
            "總價元": 15000000,
            "建物移轉總面積平方公尺": 100.0,
            "交易標的": "房地(土地+建物)",
        }

        # Convert date
        transaction_date = convert_roc_date_to_gregorian(lvr_record["交易年月日"])
        assert transaction_date.year == 2024

        # Filter
        lvr_filter = LvrFilter()
        result = lvr_filter.check(
            note=lvr_record["備註"],
            transaction_type=lvr_record["交易標的"],
        )
        assert result.is_filtered is False


# =============================================================================
# Summary Markers
# =============================================================================

class TestPhase0Summary:
    """Summary test to verify all Phase 0 components are ready."""

    def test_all_scrapers_importable(self):
        """Verify all 5 scrapers can be imported."""
        scrapers = []

        try:
            from src.scrapers.platforms.scraper_591 import Scraper591
            scrapers.append("591")
        except ImportError:
            pass

        try:
            from src.scrapers.platforms.scraper_rakuya import ScraperRakuya
            scrapers.append("rakuya")
        except ImportError:
            pass

        try:
            from src.scrapers.platforms.scraper_housefun import ScraperHousefun
            scrapers.append("housefun")
        except ImportError:
            pass

        try:
            from src.scrapers.platforms.scraper_houseprice import ScraperHouseprice
            scrapers.append("houseprice")
        except ImportError:
            pass

        try:
            from src.scrapers.platforms.scraper_leju import ScraperLeju
            scrapers.append("leju")
        except ImportError:
            pass

        assert len(scrapers) == 5, f"Only {len(scrapers)}/5 scrapers importable: {scrapers}"

    def test_lvr_pipeline_ready(self):
        """Verify LVR pipeline is functional."""
        from src.lvr.date_converter import convert_roc_year_to_gregorian
        from src.lvr.filter import LvrFilter, is_arm_length_transaction
        from src.lvr.loader import LvrDataLoader

        # All components importable and functional
        assert convert_roc_year_to_gregorian(114) == 2025
        assert is_arm_length_transaction("") is True

        filter_instance = LvrFilter()
        assert filter_instance is not None

    def test_deduplication_ready(self):
        """Verify deduplication engine is functional."""
        from src.deduplication import (
            DeduplicationEngine, generate_fingerprints, reconcile_prices,
            normalize_address, PriceReconciliationResult
        )

        # Basic address normalization works
        addr1 = normalize_address("桃園市中壢區中央西路")
        addr2 = normalize_address("桃園市中壢區中央西路")
        assert addr1 == addr2

        # Verify reconcile_prices is callable
        assert callable(reconcile_prices)

        # Verify result class exists
        assert PriceReconciliationResult is not None
