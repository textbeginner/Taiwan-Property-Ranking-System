"""
LVR Government Data Loader Module

Loads and processes Taiwan government real estate transaction data.
Data source: Ministry of Interior (內政部) - https://plvr.land.moi.gov.tw

Data Structure:
- 41 quarters of data (105S1 - 114S4, i.e., 2016 Q1 - 2025 Q4)
- CSV format with UTF-8-BOM encoding
- Header rows: Chinese (row 1), English (row 2)
- Data starts from row 3

File Types:
- h_lvr_land_a.csv: Real estate purchase - main records
- h_lvr_land_a_build.csv: Building details
- h_lvr_land_a_land.csv: Land details
- h_lvr_land_a_park.csv: Parking details
- h_lvr_land_b.csv: Pre-sale records
"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple
import csv
import json
import logging

from src.lvr.date_converter import (
    convert_roc_date_to_gregorian,
    parse_construction_date,
    parse_roc_period,
    list_all_periods,
    RocPeriod,
)
from src.lvr.filter import LvrFilter, FilterStatistics

logger = logging.getLogger(__name__)

# Constants for unit conversion
PING_TO_SQM = 3.305785
SQM_TO_PING = 1 / PING_TO_SQM


@dataclass
class LvrTransaction:
    """
    Parsed LVR transaction record.

    All monetary values are in NTD.
    All areas are in square meters (original format).
    """
    # Identification
    serial_number: str
    period: str  # e.g., "114S4"

    # Location
    district: str  # 鄉鎮市區
    address: str  # 土地位置建物門牌

    # Transaction info
    transaction_date: Optional[date]
    transaction_type: str  # 交易標的: 房地(土地+建物), 土地, 車位, etc.
    total_price: float  # 總價元 (NTD)
    unit_price: Optional[float]  # 單價元平方公尺 (NTD per m²)

    # Building info
    building_area_sqm: float  # 建物移轉總面積平方公尺
    building_type: str  # 建物型態: 住宅大樓, 華廈, 公寓, 透天厝
    main_use: str  # 主要用途: 住家用, 辦公用, etc.
    main_material: str  # 主要建材: 鋼筋混凝土造, etc.
    construction_date: Optional[date]  # 建築完成年月
    has_elevator: bool  # 電梯

    # Floor info
    floor: Optional[str]  # 移轉層次: 一層, 二層, 全, etc.
    total_floors: Optional[int]  # 總樓層數

    # Room layout
    rooms: int  # 建物現況格局-房
    halls: int  # 建物現況格局-廳
    bathrooms: int  # 建物現況格局-衛
    has_compartment: bool  # 建物現況格局-隔間

    # Land info
    land_area_sqm: float  # 土地移轉總面積平方公尺
    land_use_zone: str  # 都市土地使用分區

    # Parking info
    parking_type: str  # 車位類別
    parking_area_sqm: float  # 車位移轉總面積平方公尺
    parking_price: float  # 車位總價元

    # Management
    has_management: bool  # 有無管理組織

    # Raw data
    note: str  # 備註
    raw_data: Dict = field(default_factory=dict)

    @property
    def building_area_ping(self) -> float:
        """Building area in 坪."""
        return self.building_area_sqm * SQM_TO_PING

    @property
    def land_area_ping(self) -> float:
        """Land area in 坪."""
        return self.land_area_sqm * SQM_TO_PING

    @property
    def price_per_ping(self) -> Optional[float]:
        """Price per 坪 in 萬 (10,000 NTD)."""
        if self.building_area_ping > 0:
            return (self.total_price / 10000) / self.building_area_ping
        return None

    @property
    def building_age_years(self) -> Optional[int]:
        """Building age in years (calculated from construction date)."""
        if self.construction_date and self.transaction_date:
            delta = self.transaction_date - self.construction_date
            return max(0, delta.days // 365)
        return None

    @property
    def is_residential(self) -> bool:
        """Check if transaction is for residential property."""
        return self.main_use in ("住家用", "住商用") or "住" in self.main_use

    @property
    def is_new_building(self) -> bool:
        """Check if building is new (age <= 5 years)."""
        age = self.building_age_years
        return age is not None and age <= 5


@dataclass
class LvrLoadResult:
    """Result of loading LVR data."""
    total_records: int = 0
    loaded_records: int = 0
    filtered_records: int = 0
    error_records: int = 0
    periods_loaded: List[str] = field(default_factory=list)
    filter_stats: Optional[FilterStatistics] = None
    errors: List[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        """Percentage of successfully loaded records."""
        if self.total_records == 0:
            return 0.0
        return self.loaded_records / self.total_records * 100


class LvrDataLoader:
    """
    Loader for Taiwan government real estate transaction data.

    Usage:
        loader = LvrDataLoader(
            data_dir="data/raw/government_real_estate/processed/桃園市"
        )

        # Load single period
        transactions = loader.load_period("114S4")

        # Load all periods
        all_transactions, stats = loader.load_all()

        # Load with filtering
        loader_with_filter = LvrDataLoader(
            data_dir="...",
            lvr_filter=LvrFilter()
        )
        filtered_transactions, stats = loader_with_filter.load_all()
    """

    # Column name mappings (Chinese -> attribute name)
    COLUMN_MAP = {
        "鄉鎮市區": "district",
        "交易標的": "transaction_type",
        "土地位置建物門牌": "address",
        "土地移轉總面積平方公尺": "land_area_sqm",
        "都市土地使用分區": "land_use_zone",
        "交易年月日": "transaction_date",
        "移轉層次": "floor",
        "總樓層數": "total_floors",
        "建物型態": "building_type",
        "主要用途": "main_use",
        "主要建材": "main_material",
        "建築完成年月": "construction_date",
        "建物移轉總面積平方公尺": "building_area_sqm",
        "建物現況格局-房": "rooms",
        "建物現況格局-廳": "halls",
        "建物現況格局-衛": "bathrooms",
        "建物現況格局-隔間": "has_compartment",
        "有無管理組織": "has_management",
        "總價元": "total_price",
        "單價元平方公尺": "unit_price",
        "車位類別": "parking_type",
        "車位移轉總面積平方公尺": "parking_area_sqm",
        "車位總價元": "parking_price",
        "備註": "note",
        "編號": "serial_number",
        "電梯": "has_elevator",
    }

    def __init__(
        self,
        data_dir: str | Path,
        lvr_filter: Optional[LvrFilter] = None,
        city: str = "桃園市",
    ):
        """
        Initialize LVR data loader.

        Args:
            data_dir: Path to processed government data directory
            lvr_filter: Optional filter for removing non-arm's-length transactions
            city: City name (default: 桃園市)
        """
        self.data_dir = Path(data_dir)
        self.lvr_filter = lvr_filter
        self.city = city

        # Verify data directory exists
        if not self.data_dir.exists():
            raise FileNotFoundError(f"Data directory not found: {self.data_dir}")

    def get_available_periods(self) -> List[str]:
        """
        Get list of available data periods.

        Returns:
            List of period codes (e.g., ["105S1", "105S2", ...])
        """
        periods = []
        for item in self.data_dir.iterdir():
            if item.is_dir() and item.name != "current":
                try:
                    # Validate it's a valid period format
                    parse_roc_period(item.name)
                    periods.append(item.name)
                except ValueError:
                    continue

        # Sort chronologically
        return sorted(periods, key=lambda p: (
            parse_roc_period(p).roc_year,
            parse_roc_period(p).quarter
        ))

    def load_period(
        self,
        period: str,
        file_type: str = "h_lvr_land_a",
    ) -> Tuple[List[LvrTransaction], LvrLoadResult]:
        """
        Load transactions from a single period.

        Args:
            period: Period code (e.g., "114S4")
            file_type: CSV file type to load

        Returns:
            Tuple of (transactions, load_result)
        """
        result = LvrLoadResult()
        result.periods_loaded.append(period)

        # Build file path
        file_path = self.data_dir / period / f"{file_type}.csv"
        if not file_path.exists():
            result.errors.append(f"File not found: {file_path}")
            return [], result

        transactions = []

        try:
            # Read CSV with UTF-8-BOM encoding
            with open(file_path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)

                # Skip English header row (row 2)
                next(reader, None)

                for row in reader:
                    result.total_records += 1

                    try:
                        transaction = self._parse_row(row, period)

                        # Apply filter if configured
                        if self.lvr_filter:
                            filter_result = self.lvr_filter.check(
                                note=transaction.note,
                                transaction_type=transaction.transaction_type,
                                building_area=transaction.building_area_sqm,
                                price=transaction.total_price,
                            )
                            if filter_result.is_filtered:
                                result.filtered_records += 1
                                continue

                        transactions.append(transaction)
                        result.loaded_records += 1

                    except Exception as e:
                        result.error_records += 1
                        if len(result.errors) < 100:  # Limit error messages
                            result.errors.append(
                                f"Row {result.total_records}: {str(e)}"
                            )

        except Exception as e:
            result.errors.append(f"Failed to read {file_path}: {str(e)}")

        return transactions, result

    def load_all(
        self,
        start_period: Optional[str] = None,
        end_period: Optional[str] = None,
        file_type: str = "h_lvr_land_a",
    ) -> Tuple[List[LvrTransaction], LvrLoadResult]:
        """
        Load all available periods.

        Args:
            start_period: Starting period (inclusive), defaults to earliest
            end_period: Ending period (inclusive), defaults to latest
            file_type: CSV file type to load

        Returns:
            Tuple of (all_transactions, combined_result)
        """
        available = self.get_available_periods()
        if not available:
            return [], LvrLoadResult(errors=["No data periods found"])

        # Determine range
        if start_period is None:
            start_period = available[0]
        if end_period is None:
            end_period = available[-1]

        # Filter to requested range
        periods_to_load = [
            p for p in available
            if start_period <= p <= end_period
        ]

        all_transactions = []
        combined_result = LvrLoadResult()

        for period in periods_to_load:
            logger.info(f"Loading period {period}...")
            transactions, result = self.load_period(period, file_type)

            all_transactions.extend(transactions)
            combined_result.total_records += result.total_records
            combined_result.loaded_records += result.loaded_records
            combined_result.filtered_records += result.filtered_records
            combined_result.error_records += result.error_records
            combined_result.periods_loaded.append(period)
            combined_result.errors.extend(result.errors)

        logger.info(
            f"Loaded {combined_result.loaded_records:,} transactions "
            f"from {len(periods_to_load)} periods "
            f"(filtered: {combined_result.filtered_records:,}, "
            f"errors: {combined_result.error_records:,})"
        )

        return all_transactions, combined_result

    def iter_transactions(
        self,
        periods: Optional[List[str]] = None,
        file_type: str = "h_lvr_land_a",
    ) -> Iterator[LvrTransaction]:
        """
        Iterate over transactions without loading all into memory.

        Args:
            periods: List of periods to load, defaults to all
            file_type: CSV file type to load

        Yields:
            LvrTransaction objects
        """
        if periods is None:
            periods = self.get_available_periods()

        for period in periods:
            transactions, _ = self.load_period(period, file_type)
            yield from transactions

    def _parse_row(self, row: Dict, period: str) -> LvrTransaction:
        """Parse a CSV row into LvrTransaction."""
        return LvrTransaction(
            serial_number=row.get("編號", ""),
            period=period,
            district=row.get("鄉鎮市區", ""),
            address=row.get("土地位置建物門牌", ""),
            transaction_date=convert_roc_date_to_gregorian(
                row.get("交易年月日", ""), strict=False
            ),
            transaction_type=row.get("交易標的", ""),
            total_price=self._safe_float(row.get("總價元", 0)),
            unit_price=self._safe_float(row.get("單價元平方公尺")),
            building_area_sqm=self._safe_float(row.get("建物移轉總面積平方公尺", 0)),
            building_type=row.get("建物型態", ""),
            main_use=row.get("主要用途", ""),
            main_material=row.get("主要建材", ""),
            construction_date=parse_construction_date(
                row.get("建築完成年月", ""), strict=False
            ),
            has_elevator=row.get("電梯", "") == "有",
            floor=row.get("移轉層次"),
            total_floors=self._safe_int(row.get("總樓層數")),
            rooms=self._safe_int(row.get("建物現況格局-房", 0)),
            halls=self._safe_int(row.get("建物現況格局-廳", 0)),
            bathrooms=self._safe_int(row.get("建物現況格局-衛", 0)),
            has_compartment=row.get("建物現況格局-隔間", "") == "有",
            land_area_sqm=self._safe_float(row.get("土地移轉總面積平方公尺", 0)),
            land_use_zone=row.get("都市土地使用分區", ""),
            parking_type=row.get("車位類別", ""),
            parking_area_sqm=self._safe_float(row.get("車位移轉總面積平方公尺", 0)),
            parking_price=self._safe_float(row.get("車位總價元", 0)),
            has_management=row.get("有無管理組織", "") == "有",
            note=row.get("備註", ""),
            raw_data=dict(row),
        )

    @staticmethod
    def _safe_float(value) -> float:
        """Safely convert value to float."""
        if value is None or value == "":
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _safe_int(value) -> int:
        """Safely convert value to int."""
        if value is None or value == "":
            return 0
        try:
            # Handle Chinese floor numbers (一層 -> 1)
            if isinstance(value, str):
                # Try to extract numeric part
                import re
                match = re.search(r'\d+', value)
                if match:
                    return int(match.group())
            return int(float(value))
        except (ValueError, TypeError):
            return 0


def load_all_quarters(
    data_dir: str = "data/raw/government_real_estate/processed/桃園市",
    apply_filter: bool = True,
) -> Tuple[List[LvrTransaction], LvrLoadResult]:
    """
    Convenience function to load all quarters of government data.

    Args:
        data_dir: Path to processed data directory
        apply_filter: Whether to apply LVR filter

    Returns:
        Tuple of (transactions, load_result)
    """
    lvr_filter = LvrFilter() if apply_filter else None
    loader = LvrDataLoader(data_dir=data_dir, lvr_filter=lvr_filter)
    return loader.load_all()


def get_district_statistics(
    transactions: List[LvrTransaction]
) -> Dict[str, Dict]:
    """
    Calculate statistics by district.

    Args:
        transactions: List of LVR transactions

    Returns:
        Dictionary with district-level statistics
    """
    from collections import defaultdict
    import statistics

    district_data = defaultdict(list)

    for t in transactions:
        if t.is_residential and t.price_per_ping:
            district_data[t.district].append({
                "price_per_ping": t.price_per_ping,
                "building_area_ping": t.building_area_ping,
                "building_age": t.building_age_years,
            })

    stats = {}
    for district, records in district_data.items():
        prices = [r["price_per_ping"] for r in records]
        areas = [r["building_area_ping"] for r in records]
        ages = [r["building_age"] for r in records if r["building_age"] is not None]

        stats[district] = {
            "count": len(records),
            "avg_price_per_ping": statistics.mean(prices) if prices else 0,
            "median_price_per_ping": statistics.median(prices) if prices else 0,
            "min_price_per_ping": min(prices) if prices else 0,
            "max_price_per_ping": max(prices) if prices else 0,
            "avg_area_ping": statistics.mean(areas) if areas else 0,
            "avg_building_age": statistics.mean(ages) if ages else 0,
        }

    return stats
