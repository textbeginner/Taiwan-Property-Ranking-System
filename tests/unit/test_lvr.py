"""
Unit tests for LVR (Land Value Registration) module.

Tests cover:
- ROC date conversion
- LVR transaction filtering
- Government data loading
"""

import pytest
from datetime import date
from pathlib import Path

from src.lvr.date_converter import (
    ROC_OFFSET,
    convert_roc_year_to_gregorian,
    convert_gregorian_year_to_roc,
    convert_roc_date_to_gregorian,
    parse_roc_period,
    get_quarter_date_range,
    list_all_periods,
    parse_construction_date,
    RocPeriod,
)
from src.lvr.filter import (
    LvrFilter,
    LvrFilterResult,
    FilterReason,
    FILTER_KEYWORDS,
    is_arm_length_transaction,
    get_transaction_type_category,
)
from src.lvr.loader import (
    LvrDataLoader,
    LvrTransaction,
    LvrLoadResult,
    PING_TO_SQM,
    SQM_TO_PING,
)


class TestRocDateConverter:
    """Tests for ROC date conversion functions."""

    def test_roc_offset_constant(self):
        """ROC offset should be 1911."""
        assert ROC_OFFSET == 1911

    def test_convert_roc_year_to_gregorian_valid(self):
        """Test valid ROC year conversions."""
        assert convert_roc_year_to_gregorian(114) == 2025
        assert convert_roc_year_to_gregorian(105) == 2016
        assert convert_roc_year_to_gregorian(100) == 2011
        assert convert_roc_year_to_gregorian(80) == 1991
        assert convert_roc_year_to_gregorian(120) == 2031

    def test_convert_roc_year_invalid_strict(self):
        """Test invalid ROC year raises error in strict mode."""
        with pytest.raises(ValueError):
            convert_roc_year_to_gregorian(50, strict=True)
        with pytest.raises(ValueError):
            convert_roc_year_to_gregorian(150, strict=True)

    def test_convert_roc_year_invalid_non_strict(self):
        """Test invalid ROC year still converts in non-strict mode."""
        assert convert_roc_year_to_gregorian(50, strict=False) == 1961
        assert convert_roc_year_to_gregorian(150, strict=False) == 2061

    def test_convert_gregorian_to_roc(self):
        """Test Gregorian to ROC conversion."""
        assert convert_gregorian_year_to_roc(2025) == 114
        assert convert_gregorian_year_to_roc(2016) == 105
        assert convert_gregorian_year_to_roc(1991) == 80

    def test_convert_roc_date_7_digit(self):
        """Test 7-digit ROC date conversion (YYYMMDD)."""
        assert convert_roc_date_to_gregorian("1141203") == date(2025, 12, 3)
        assert convert_roc_date_to_gregorian(1141203) == date(2025, 12, 3)
        assert convert_roc_date_to_gregorian("1050115") == date(2016, 1, 15)
        assert convert_roc_date_to_gregorian("1140101") == date(2025, 1, 1)

    def test_convert_roc_date_6_digit(self):
        """Test 6-digit ROC date conversion (YYMMDD)."""
        assert convert_roc_date_to_gregorian("991231") == date(2010, 12, 31)
        assert convert_roc_date_to_gregorian("800101") == date(1991, 1, 1)

    def test_convert_roc_date_invalid(self):
        """Test invalid ROC date handling."""
        # Empty/zero
        assert convert_roc_date_to_gregorian("", strict=False) is None
        assert convert_roc_date_to_gregorian("0", strict=False) is None

        # Invalid format
        assert convert_roc_date_to_gregorian("12345", strict=False) is None

        # Invalid date components
        assert convert_roc_date_to_gregorian("1141332", strict=False) is None  # Month 13

    def test_convert_roc_date_strict_mode(self):
        """Test strict mode raises errors."""
        with pytest.raises(ValueError):
            convert_roc_date_to_gregorian("", strict=True)
        with pytest.raises(ValueError):
            convert_roc_date_to_gregorian("12345", strict=True)

    def test_parse_roc_period_valid(self):
        """Test valid period parsing."""
        period = parse_roc_period("114S4")
        assert period.roc_year == 114
        assert period.quarter == 4
        assert period.gregorian_year == 2025
        assert period.period_code == "114S4"

        period = parse_roc_period("105S1")
        assert period.roc_year == 105
        assert period.quarter == 1
        assert period.gregorian_year == 2016

    def test_parse_roc_period_case_insensitive(self):
        """Test period parsing is case-insensitive."""
        period = parse_roc_period("114s4")
        assert period.quarter == 4

    def test_parse_roc_period_invalid(self):
        """Test invalid period formats."""
        with pytest.raises(ValueError):
            parse_roc_period("2025Q4")  # Wrong format
        with pytest.raises(ValueError):
            parse_roc_period("114S5")  # Invalid quarter
        with pytest.raises(ValueError):
            parse_roc_period("50S1")  # Invalid year

    def test_get_quarter_date_range(self):
        """Test quarter date range calculation."""
        period = parse_roc_period("114S1")
        start, end = get_quarter_date_range(period)
        assert start == date(2025, 1, 1)
        assert end == date(2025, 3, 31)

        period = parse_roc_period("114S4")
        start, end = get_quarter_date_range(period)
        assert start == date(2025, 10, 1)
        assert end == date(2025, 12, 31)

    def test_list_all_periods(self):
        """Test period list generation."""
        periods = list_all_periods("114S1", "114S4")
        assert periods == ["114S1", "114S2", "114S3", "114S4"]

        periods = list_all_periods("113S4", "114S2")
        assert periods == ["113S4", "114S1", "114S2"]

    def test_parse_construction_date(self):
        """Test construction date parsing."""
        # Full date format
        assert parse_construction_date("0830801") == date(1994, 8, 1)
        assert parse_construction_date("1140605") == date(2025, 6, 5)

        # Month-only format (YYYMM)
        assert parse_construction_date("11406") == date(2025, 6, 1)

        # Empty/invalid
        assert parse_construction_date("") is None
        assert parse_construction_date("0") is None


class TestLvrFilter:
    """Tests for LVR transaction filtering."""

    def test_filter_keywords_exist(self):
        """Verify filter keywords are defined."""
        assert FilterReason.FAMILY_SALE in FILTER_KEYWORDS
        assert FilterReason.EMPLOYEE_SALE in FILTER_KEYWORDS
        assert FilterReason.GOVERNMENT_SALE in FILTER_KEYWORDS
        assert FilterReason.AUCTION_SALE in FILTER_KEYWORDS

    def test_filter_family_sale(self):
        """Test family/relative sale filtering."""
        lvr_filter = LvrFilter()

        # Standard phrase
        result = lvr_filter.check(
            note="親友、員工、共有人或其他特殊關係間之交易"
        )
        assert result.is_filtered
        assert FilterReason.FAMILY_SALE in result.reasons

        # Partial match
        result = lvr_filter.check(note="親屬交易")
        assert result.is_filtered
        assert FilterReason.FAMILY_SALE in result.reasons

    def test_filter_government_sale(self):
        """Test government sale filtering."""
        lvr_filter = LvrFilter()

        result = lvr_filter.check(note="政府機關標讓售")
        assert result.is_filtered
        assert FilterReason.GOVERNMENT_SALE in result.reasons

        result = lvr_filter.check(note="公有土地")
        assert result.is_filtered
        assert FilterReason.GOVERNMENT_SALE in result.reasons

    def test_filter_auction_sale(self):
        """Test auction/foreclosure filtering."""
        lvr_filter = LvrFilter()

        result = lvr_filter.check(note="法拍屋")
        assert result.is_filtered
        assert FilterReason.AUCTION_SALE in result.reasons

    def test_filter_parking_only(self):
        """Test parking-only transaction filtering."""
        lvr_filter = LvrFilter()

        result = lvr_filter.check(
            note="僅車位交易",
            transaction_type="車位"
        )
        assert result.is_filtered
        assert FilterReason.PARKING_ONLY in result.reasons

    def test_no_filter_normal_transaction(self):
        """Test normal transactions pass through."""
        lvr_filter = LvrFilter()

        result = lvr_filter.check(
            note="",
            transaction_type="房地(土地+建物)",
            building_area=50.0,
            price=10000000,
        )
        assert not result.is_filtered
        assert len(result.reasons) == 0

    def test_filter_disabled(self):
        """Test individual filters can be disabled."""
        # Disable family filter
        lvr_filter = LvrFilter(filter_family=False)

        result = lvr_filter.check(note="親友交易")
        assert not result.is_filtered

    def test_filter_multiple_reasons(self):
        """Test transaction can have multiple filter reasons."""
        lvr_filter = LvrFilter()

        result = lvr_filter.check(
            note="親友、員工、共有人或其他特殊關係間之交易；政府機關標讓售"
        )
        assert result.is_filtered
        assert len(result.reasons) >= 2

    def test_filter_batch(self):
        """Test batch filtering."""
        lvr_filter = LvrFilter()

        records = [
            {"備註": "", "交易標的": "房地(土地+建物)"},
            {"備註": "親友交易", "交易標的": "土地"},
            {"備註": "政府機關標讓售", "交易標的": "土地"},
            {"備註": "", "交易標的": "房地(土地+建物)"},
        ]

        kept, filtered, stats = lvr_filter.filter_batch(records)

        assert len(kept) == 2
        assert len(filtered) == 2
        assert stats.total_records == 4
        assert stats.kept_records == 2
        assert stats.filtered_records == 2

    def test_is_arm_length_transaction(self):
        """Test convenience function for arm's-length check."""
        assert is_arm_length_transaction("") is True
        assert is_arm_length_transaction("正常交易") is True
        assert is_arm_length_transaction("親友交易") is False
        assert is_arm_length_transaction("政府機關標讓售") is False

    def test_get_transaction_type_category(self):
        """Test transaction type categorization."""
        assert get_transaction_type_category("房地(土地+建物)") == "building"
        assert get_transaction_type_category("房地(土地+建物)+車位") == "building_with_parking"
        assert get_transaction_type_category("土地") == "land"
        assert get_transaction_type_category("車位") == "parking"
        assert get_transaction_type_category("") == "other"


class TestLvrDataLoader:
    """Tests for LVR data loading."""

    def test_unit_conversion_constants(self):
        """Test unit conversion constants."""
        assert abs(PING_TO_SQM - 3.305785) < 0.001
        assert abs(SQM_TO_PING - 0.3025) < 0.001
        assert abs(PING_TO_SQM * SQM_TO_PING - 1.0) < 0.001

    def test_lvr_transaction_properties(self):
        """Test LvrTransaction property calculations."""
        transaction = LvrTransaction(
            serial_number="TEST001",
            period="114S4",
            district="桃園區",
            address="桃園市桃園區中正路100號",
            transaction_date=date(2025, 12, 1),
            transaction_type="房地(土地+建物)",
            total_price=10000000,
            unit_price=100000,
            building_area_sqm=100.0,
            building_type="華廈(10層含以下有電梯)",
            main_use="住家用",
            main_material="鋼筋混凝土造",
            construction_date=date(2015, 6, 1),
            has_elevator=True,
            floor="五層",
            total_floors=7,
            rooms=3,
            halls=2,
            bathrooms=2,
            has_compartment=True,
            land_area_sqm=20.0,
            land_use_zone="住",
            parking_type="",
            parking_area_sqm=0,
            parking_price=0,
            has_management=True,
            note="",
            raw_data={},
        )

        # Test area conversion
        assert abs(transaction.building_area_ping - 30.25) < 0.1

        # Test price per ping (萬)
        expected_price_per_ping = (10000000 / 10000) / 30.25  # ~33.06
        assert abs(transaction.price_per_ping - expected_price_per_ping) < 0.1

        # Test building age
        assert transaction.building_age_years == 10  # 2025 - 2015

        # Test booleans
        assert transaction.is_residential is True
        assert transaction.is_new_building is False  # Age > 5

    def test_lvr_transaction_new_building(self):
        """Test new building detection."""
        transaction = LvrTransaction(
            serial_number="TEST002",
            period="114S4",
            district="桃園區",
            address="新建案",
            transaction_date=date(2025, 12, 1),
            transaction_type="房地(土地+建物)",
            total_price=10000000,
            unit_price=None,
            building_area_sqm=100.0,
            building_type="住宅大樓(11層含以上有電梯)",
            main_use="住家用",
            main_material="鋼筋混凝土造",
            construction_date=date(2024, 1, 1),  # 1 year old
            has_elevator=True,
            floor=None,
            total_floors=15,
            rooms=3,
            halls=2,
            bathrooms=2,
            has_compartment=True,
            land_area_sqm=10.0,
            land_use_zone="住",
            parking_type="",
            parking_area_sqm=0,
            parking_price=0,
            has_management=True,
            note="",
            raw_data={},
        )

        assert transaction.is_new_building is True
        assert transaction.building_age_years == 1

    def test_lvr_load_result(self):
        """Test LvrLoadResult properties."""
        result = LvrLoadResult(
            total_records=100,
            loaded_records=95,
            filtered_records=3,
            error_records=2,
        )

        assert result.success_rate == 95.0

    def test_loader_initialization(self, tmp_path):
        """Test loader initialization."""
        # Create dummy data directory
        data_dir = tmp_path / "processed" / "桃園市"
        data_dir.mkdir(parents=True)

        loader = LvrDataLoader(data_dir=data_dir)
        assert loader.data_dir == data_dir
        assert loader.city == "桃園市"

    def test_loader_missing_directory(self):
        """Test loader raises error for missing directory."""
        with pytest.raises(FileNotFoundError):
            LvrDataLoader(data_dir="/nonexistent/path")

    def test_loader_get_available_periods(self, tmp_path):
        """Test period discovery."""
        data_dir = tmp_path / "processed" / "桃園市"
        data_dir.mkdir(parents=True)

        # Create period directories
        (data_dir / "114S1").mkdir()
        (data_dir / "114S2").mkdir()
        (data_dir / "114S3").mkdir()
        (data_dir / "current").mkdir()  # Should be ignored
        (data_dir / "invalid").mkdir()  # Should be ignored

        loader = LvrDataLoader(data_dir=data_dir)
        periods = loader.get_available_periods()

        assert "114S1" in periods
        assert "114S2" in periods
        assert "114S3" in periods
        assert "current" not in periods
        assert "invalid" not in periods


class TestIntegration:
    """Integration tests for the LVR module."""

    @pytest.fixture
    def sample_csv_content(self):
        """Sample CSV content for testing."""
        return """鄉鎮市區,交易標的,土地位置建物門牌,土地移轉總面積平方公尺,都市土地使用分區,非都市土地使用分區,非都市土地使用編定,交易年月日,交易筆棟數,移轉層次,總樓層數,建物型態,主要用途,主要建材,建築完成年月,建物移轉總面積平方公尺,建物現況格局-房,建物現況格局-廳,建物現況格局-衛,建物現況格局-隔間,有無管理組織,總價元,單價元平方公尺,車位類別,車位移轉總面積平方公尺,車位總價元,備註,編號,主建物面積,附屬建物面積,陽台面積,電梯,移轉編號
The villages and towns urban district,transaction sign,land sector position building sector house number plate,land shifting total area square meter,the use zoning or compiles and checks,the non-metropolis land use district,non-metropolis land use,transaction year month and day,transaction pen number,shifting level,total floor number,building state,main use,main building materials,construction to complete the years,building shifting total area,Building present situation pattern - room,building present situation pattern - hall,building present situation pattern - health,building present situation pattern - compartmented,Whether there is manages the organization,total price NTD,the unit price (NTD / square meter),the berth category,berth shifting total area square meter,the berth total price NTD,the note,serial number,main building area,auxiliary building area,balcony area,elevator,transaction number
桃園區,房地(土地+建物),桃園市桃園區中正路100號五樓,25.73,住,,,1141105,土地1建物1車位0,五層,七層,華廈(10層含以下有電梯),住家用,鋼筋混凝土造,1050801,100.0,3,2,2,有,有,10000000,100000,,0.0,0,,TEST001,80.0,5.0,15.0,有,
桃園區,房地(土地+建物),桃園市桃園區民富街50號,20.0,住,,,1141110,土地1建物1車位0,三層,六層,華廈(10層含以下有電梯),住家用,鋼筋混凝土造,0980501,80.0,2,1,1,有,有,8000000,100000,,0.0,0,親友、員工、共有人或其他特殊關係間之交易,TEST002,60.0,5.0,15.0,有,
"""

    def test_full_pipeline(self, tmp_path, sample_csv_content):
        """Test complete load-filter pipeline."""
        # Setup
        data_dir = tmp_path / "processed" / "桃園市"
        period_dir = data_dir / "114S4"
        period_dir.mkdir(parents=True)

        csv_path = period_dir / "h_lvr_land_a.csv"
        csv_path.write_text(sample_csv_content, encoding="utf-8-sig")

        # Load with filter
        lvr_filter = LvrFilter()
        loader = LvrDataLoader(data_dir=data_dir, lvr_filter=lvr_filter)

        transactions, result = loader.load_period("114S4")

        # Verify
        assert result.total_records == 2
        assert result.loaded_records == 1  # One filtered
        assert result.filtered_records == 1

        # Verify loaded transaction
        assert len(transactions) == 1
        t = transactions[0]
        assert t.district == "桃園區"
        assert t.total_price == 10000000
        assert t.rooms == 3
        assert t.has_elevator is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
