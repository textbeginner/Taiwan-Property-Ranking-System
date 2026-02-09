"""
LVR Transaction Filter Module

Filters out non-arm's-length transactions from government real estate data.
These transactions don't represent true market prices and should be excluded
from ML training and price comparisons.

Filter Categories:
1. Family/Related Party Sales (親友/親屬/配偶/二親等)
2. Employee Sales (員工/職工)
3. Co-owner Sales (共有人)
4. Government Sales (政府機關/公有)
5. Auction Sales (法拍)
6. Special Circumstances (急售/協議價購)

Expected removal rate: 0.5-3% of total transactions
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set
import re


class FilterReason(Enum):
    """Reasons why a transaction may be filtered out."""
    FAMILY_SALE = "family_sale"
    EMPLOYEE_SALE = "employee_sale"
    COOWNER_SALE = "coowner_sale"
    GOVERNMENT_SALE = "government_sale"
    AUCTION_SALE = "auction_sale"
    SPECIAL_CIRCUMSTANCE = "special_circumstance"
    PARKING_ONLY = "parking_only"
    LAND_ONLY = "land_only"
    NO_BUILDING_AREA = "no_building_area"
    INVALID_PRICE = "invalid_price"


# Keywords for filtering non-arm's-length transactions
# Found in 備註 (notes) column of LVR data
FILTER_KEYWORDS: Dict[FilterReason, List[str]] = {
    FilterReason.FAMILY_SALE: [
        "親友",           # Friends/relatives
        "親屬",           # Relatives
        "配偶",           # Spouse
        "二親等",         # Second-degree relatives
        "三親等",         # Third-degree relatives
        "親友、員工、共有人或其他特殊關係間之交易",  # Full standard phrase
        "特殊關係",       # Special relationship
    ],
    FilterReason.EMPLOYEE_SALE: [
        "員工",           # Employee
        "職工",           # Staff
    ],
    FilterReason.COOWNER_SALE: [
        "共有人",         # Co-owner
    ],
    FilterReason.GOVERNMENT_SALE: [
        "政府機關",       # Government agency
        "政府機關標讓售", # Government sale/auction
        "公有",           # Public ownership
        "國有",           # State-owned
        "市有",           # City-owned
        "縣有",           # County-owned
    ],
    FilterReason.AUCTION_SALE: [
        "法拍",           # Court auction/foreclosure
        "急售",           # Urgent sale
        "強制執行",       # Forced execution
    ],
    FilterReason.SPECIAL_CIRCUMSTANCE: [
        "協議價購",       # Negotiated purchase (often below market)
        "公共設施保留地", # Reserved for public facilities
        "公共設施用地",   # Public facility land
        "道路用地",       # Road land
        "畸零地",         # Irregular-shaped land
        "無償移轉",       # Free transfer
        "贈與",           # Gift
    ],
    FilterReason.PARKING_ONLY: [
        "僅車位交易",     # Parking-only transaction
    ],
}


@dataclass
class LvrFilterResult:
    """Result of filtering a single transaction."""
    is_filtered: bool
    reasons: List[FilterReason] = field(default_factory=list)
    matched_keywords: List[str] = field(default_factory=list)

    @property
    def reason_codes(self) -> List[str]:
        """Get list of reason codes as strings."""
        return [r.value for r in self.reasons]

    def __bool__(self) -> bool:
        """Return True if transaction should be kept (not filtered)."""
        return not self.is_filtered


@dataclass
class FilterStatistics:
    """Statistics from filtering a batch of transactions."""
    total_records: int = 0
    kept_records: int = 0
    filtered_records: int = 0
    filter_reasons: Dict[str, int] = field(default_factory=dict)

    @property
    def filter_rate(self) -> float:
        """Percentage of records filtered out."""
        if self.total_records == 0:
            return 0.0
        return self.filtered_records / self.total_records * 100

    @property
    def keep_rate(self) -> float:
        """Percentage of records kept."""
        return 100.0 - self.filter_rate


class LvrFilter:
    """
    Filter for removing non-arm's-length transactions from LVR data.

    Usage:
        filter = LvrFilter()

        # Single record
        result = filter.check(note="親友、員工、共有人或其他特殊關係間之交易")
        if result.is_filtered:
            print(f"Filtered: {result.reasons}")

        # Batch filtering
        records = [...]
        kept, filtered = filter.filter_batch(records)
    """

    def __init__(
        self,
        filter_family: bool = True,
        filter_employee: bool = True,
        filter_coowner: bool = True,
        filter_government: bool = True,
        filter_auction: bool = True,
        filter_special: bool = True,
        filter_parking_only: bool = True,
        filter_land_only: bool = False,  # Land-only often useful for comparables
        min_building_area: float = 0.0,  # Minimum building area in m²
        min_price: float = 0.0,  # Minimum price in NTD
    ):
        """
        Initialize LVR filter with configurable options.

        Args:
            filter_family: Filter family/relative sales
            filter_employee: Filter employee sales
            filter_coowner: Filter co-owner sales
            filter_government: Filter government sales
            filter_auction: Filter auction/foreclosure sales
            filter_special: Filter special circumstances
            filter_parking_only: Filter parking-only transactions
            filter_land_only: Filter land-only transactions (no building)
            min_building_area: Minimum building area (m²) to keep
            min_price: Minimum transaction price (NTD) to keep
        """
        self.filter_family = filter_family
        self.filter_employee = filter_employee
        self.filter_coowner = filter_coowner
        self.filter_government = filter_government
        self.filter_auction = filter_auction
        self.filter_special = filter_special
        self.filter_parking_only = filter_parking_only
        self.filter_land_only = filter_land_only
        self.min_building_area = min_building_area
        self.min_price = min_price

        # Build active keyword sets based on configuration
        self._active_filters: Dict[FilterReason, Set[str]] = {}
        self._build_active_filters()

    def _build_active_filters(self) -> None:
        """Build set of active filter keywords based on configuration."""
        filter_config = {
            FilterReason.FAMILY_SALE: self.filter_family,
            FilterReason.EMPLOYEE_SALE: self.filter_employee,
            FilterReason.COOWNER_SALE: self.filter_coowner,
            FilterReason.GOVERNMENT_SALE: self.filter_government,
            FilterReason.AUCTION_SALE: self.filter_auction,
            FilterReason.SPECIAL_CIRCUMSTANCE: self.filter_special,
            FilterReason.PARKING_ONLY: self.filter_parking_only,
        }

        for reason, is_active in filter_config.items():
            if is_active and reason in FILTER_KEYWORDS:
                self._active_filters[reason] = set(FILTER_KEYWORDS[reason])

    def check(
        self,
        note: Optional[str] = None,
        transaction_type: Optional[str] = None,
        building_area: Optional[float] = None,
        price: Optional[float] = None,
    ) -> LvrFilterResult:
        """
        Check if a transaction should be filtered out.

        Args:
            note: 備註 (notes) field from LVR data
            transaction_type: 交易標的 field (e.g., "房地(土地+建物)", "土地", "車位")
            building_area: 建物移轉總面積平方公尺 field
            price: 總價元 field

        Returns:
            LvrFilterResult indicating if transaction should be filtered
        """
        reasons: List[FilterReason] = []
        matched_keywords: List[str] = []

        # Check note-based filters
        if note:
            note_lower = note.lower()
            for reason, keywords in self._active_filters.items():
                for keyword in keywords:
                    if keyword in note:
                        if reason not in reasons:
                            reasons.append(reason)
                        matched_keywords.append(keyword)
                        break  # One match per reason is enough

        # Check transaction type filters
        if transaction_type:
            # Filter parking-only
            if self.filter_parking_only and transaction_type == "車位":
                if FilterReason.PARKING_ONLY not in reasons:
                    reasons.append(FilterReason.PARKING_ONLY)
                    matched_keywords.append("車位")

            # Filter land-only
            if self.filter_land_only and transaction_type == "土地":
                if FilterReason.LAND_ONLY not in reasons:
                    reasons.append(FilterReason.LAND_ONLY)
                    matched_keywords.append("土地")

        # Check building area threshold
        if building_area is not None and self.min_building_area > 0:
            if building_area < self.min_building_area:
                if FilterReason.NO_BUILDING_AREA not in reasons:
                    reasons.append(FilterReason.NO_BUILDING_AREA)

        # Check price threshold
        if price is not None and self.min_price > 0:
            if price < self.min_price:
                if FilterReason.INVALID_PRICE not in reasons:
                    reasons.append(FilterReason.INVALID_PRICE)

        return LvrFilterResult(
            is_filtered=len(reasons) > 0,
            reasons=reasons,
            matched_keywords=matched_keywords,
        )

    def filter_batch(
        self,
        records: List[Dict],
        note_field: str = "備註",
        transaction_type_field: str = "交易標的",
        building_area_field: str = "建物移轉總面積平方公尺",
        price_field: str = "總價元",
    ) -> tuple[List[Dict], List[Dict], FilterStatistics]:
        """
        Filter a batch of transaction records.

        Args:
            records: List of transaction dictionaries
            note_field: Field name for notes
            transaction_type_field: Field name for transaction type
            building_area_field: Field name for building area
            price_field: Field name for price

        Returns:
            Tuple of (kept_records, filtered_records, statistics)
        """
        kept = []
        filtered = []
        stats = FilterStatistics(total_records=len(records))

        for record in records:
            # Extract fields with safe defaults
            note = record.get(note_field, "")
            transaction_type = record.get(transaction_type_field, "")
            building_area = self._safe_float(record.get(building_area_field))
            price = self._safe_float(record.get(price_field))

            # Check filter
            result = self.check(
                note=note,
                transaction_type=transaction_type,
                building_area=building_area,
                price=price,
            )

            if result.is_filtered:
                filtered.append(record)
                stats.filtered_records += 1

                # Track reasons
                for reason in result.reasons:
                    reason_str = reason.value
                    stats.filter_reasons[reason_str] = (
                        stats.filter_reasons.get(reason_str, 0) + 1
                    )
            else:
                kept.append(record)
                stats.kept_records += 1

        return kept, filtered, stats

    @staticmethod
    def _safe_float(value) -> Optional[float]:
        """Safely convert value to float."""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    def get_filter_summary(self) -> str:
        """Get human-readable summary of active filters."""
        active = []
        if self.filter_family:
            active.append("Family/Relatives")
        if self.filter_employee:
            active.append("Employees")
        if self.filter_coowner:
            active.append("Co-owners")
        if self.filter_government:
            active.append("Government")
        if self.filter_auction:
            active.append("Auctions")
        if self.filter_special:
            active.append("Special circumstances")
        if self.filter_parking_only:
            active.append("Parking-only")
        if self.filter_land_only:
            active.append("Land-only")

        constraints = []
        if self.min_building_area > 0:
            constraints.append(f"Min area: {self.min_building_area}m²")
        if self.min_price > 0:
            constraints.append(f"Min price: {self.min_price:,.0f} NTD")

        summary = "Active filters: " + ", ".join(active) if active else "No active filters"
        if constraints:
            summary += " | " + ", ".join(constraints)

        return summary


def is_arm_length_transaction(note: str) -> bool:
    """
    Quick check if a transaction is arm's-length (market price).

    This is a simplified check that returns True if no filtering keywords
    are found in the note. For more detailed analysis, use LvrFilter.

    Args:
        note: 備註 (notes) field from LVR data

    Returns:
        True if transaction appears to be arm's-length
    """
    if not note:
        return True

    # Check all filter keywords
    for keywords in FILTER_KEYWORDS.values():
        for keyword in keywords:
            if keyword in note:
                return False

    return True


def get_transaction_type_category(transaction_type: str) -> str:
    """
    Categorize transaction type for analysis.

    Args:
        transaction_type: 交易標的 field

    Returns:
        Category string: "building", "land", "parking", "presale", "other"
    """
    if not transaction_type:
        return "other"

    if "房地" in transaction_type or "建物" in transaction_type:
        if "車位" in transaction_type:
            return "building_with_parking"
        return "building"
    elif transaction_type == "土地":
        return "land"
    elif transaction_type == "車位":
        return "parking"
    elif "預售" in transaction_type:
        return "presale"
    else:
        return "other"
