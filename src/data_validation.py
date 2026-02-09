"""
Data validation module for property listing data.

Provides comprehensive validation, edge case handling, and data normalization
for scraped property data before database insertion and processing.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple, Union
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# Constants and Configuration
# =============================================================================

class ValidationSeverity(Enum):
    """Severity levels for validation issues."""
    INFO = "info"           # Informational, no action needed
    WARNING = "warning"     # Unusual but acceptable, flagged for review
    ERROR = "error"         # Invalid data, requires correction or rejection
    CRITICAL = "critical"   # Critical issue, must reject record


# Validation thresholds for Taiwan property market
VALIDATION_THRESHOLDS = {
    # Price in 萬 (10,000 TWD)
    "price_wan": {
        "min": 50,           # 50萬 = 500,000 TWD minimum
        "max": 100000,       # 100,000萬 = 1 billion TWD maximum
        "typical_min": 300,  # Typical minimum for Taoyuan
        "typical_max": 10000,  # Typical maximum for Taoyuan
    },
    # Area in 坪
    "area_ping": {
        "min": 3,            # Minimum livable space
        "max": 500,          # Maximum for single unit
        "typical_min": 15,   # Typical studio minimum
        "typical_max": 100,  # Typical house maximum
    },
    # Floor numbers
    "floor": {
        "min": -5,           # Basement levels
        "max": 100,          # Tallest buildings
    },
    "total_floors": {
        "min": 1,            # Minimum building height
        "max": 100,          # Maximum building height
    },
    # Building age in years
    "building_age": {
        "min": 0,            # Brand new
        "max": 100,          # Century-old buildings
        "typical_max": 60,   # Most common range
    },
    # Room counts
    "rooms": {"min": 0, "max": 20},
    "halls": {"min": 0, "max": 10},
    "bathrooms": {"min": 0, "max": 15},
}

# Building type variants mapping
BUILDING_TYPE_VARIANTS = {
    # Standard types
    "電梯大樓": ["電梯大樓", "大樓", "電梯", "住宅大樓"],
    "公寓": ["公寓", "無電梯公寓", "步行公寓"],
    "華廈": ["華廈", "電梯華廈"],
    "透天厝": ["透天厝", "透天", "獨棟", "獨立房屋"],
    "別墅": ["別墅", "Villa", "獨棟別墅"],
    "套房": ["套房", "雅房", "分租套房", "獨立套房"],
    "店面": ["店面", "店鋪", "商店"],
    "其他": ["其他", "特殊"],
}

# Reverse lookup for normalization
_BUILDING_TYPE_LOOKUP = {}
for standard, variants in BUILDING_TYPE_VARIANTS.items():
    for variant in variants:
        _BUILDING_TYPE_LOOKUP[variant] = standard


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class ValidationIssue:
    """Represents a single validation issue."""
    field: str
    severity: ValidationSeverity
    message: str
    original_value: Any = None
    corrected_value: Any = None

    def __str__(self) -> str:
        return f"[{self.severity.value.upper()}] {self.field}: {self.message}"


@dataclass
class ValidationResult:
    """Result of validating a single field or entire record."""
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    corrected_value: Any = None

    @property
    def errors(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity in (ValidationSeverity.ERROR, ValidationSeverity.CRITICAL)]

    @property
    def warnings(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == ValidationSeverity.WARNING]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0

    def add_issue(self, issue: ValidationIssue) -> None:
        self.issues.append(issue)
        if issue.severity in (ValidationSeverity.ERROR, ValidationSeverity.CRITICAL):
            self.is_valid = False


@dataclass
class RecordValidationResult:
    """Result of validating an entire listing record."""
    is_valid: bool
    field_results: Dict[str, ValidationResult] = field(default_factory=dict)
    corrected_record: Dict[str, Any] = field(default_factory=dict)
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity in (ValidationSeverity.ERROR, ValidationSeverity.CRITICAL))

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == ValidationSeverity.WARNING)

    def summary(self) -> str:
        status = "VALID" if self.is_valid else "INVALID"
        return f"{status} - {self.error_count} errors, {self.warning_count} warnings"


# =============================================================================
# DataValidator Class
# =============================================================================

class DataValidator:
    """
    Validates scraped property listing data.

    Performs validation on individual fields and complete records,
    checking for range violations, logical consistency, and data quality.
    """

    def __init__(self, thresholds: Optional[Dict] = None):
        """
        Initialize validator with optional custom thresholds.

        Args:
            thresholds: Custom validation thresholds (uses defaults if None)
        """
        self.thresholds = thresholds or VALIDATION_THRESHOLDS

    def validate_price(self, price_wan: Optional[float]) -> ValidationResult:
        """
        Validate asking price in 萬 units.

        Args:
            price_wan: Price in 萬 (10,000 TWD)

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        if price_wan is None:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.ERROR,
                message="Price is required but missing"
            ))
            return result

        thresholds = self.thresholds["price_wan"]

        # Check for invalid values
        if price_wan <= 0:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.CRITICAL,
                message=f"Price must be positive, got {price_wan}",
                original_value=price_wan
            ))
            return result

        # Check absolute bounds
        if price_wan < thresholds["min"]:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.ERROR,
                message=f"Price {price_wan}萬 below minimum {thresholds['min']}萬",
                original_value=price_wan,
                corrected_value=thresholds["min"]
            ))
            result.corrected_value = thresholds["min"]
        elif price_wan > thresholds["max"]:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.ERROR,
                message=f"Price {price_wan}萬 exceeds maximum {thresholds['max']}萬",
                original_value=price_wan,
                corrected_value=thresholds["max"]
            ))
            result.corrected_value = thresholds["max"]
        # Check typical range (warnings only)
        elif price_wan < thresholds["typical_min"]:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.WARNING,
                message=f"Price {price_wan}萬 is unusually low",
                original_value=price_wan
            ))
        elif price_wan > thresholds["typical_max"]:
            result.add_issue(ValidationIssue(
                field="asking_price_wan",
                severity=ValidationSeverity.WARNING,
                message=f"Price {price_wan}萬 is unusually high",
                original_value=price_wan
            ))

        return result

    def validate_area(self, area_ping: Optional[float]) -> ValidationResult:
        """
        Validate building area in 坪 units.

        Args:
            area_ping: Area in 坪

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        if area_ping is None:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.ERROR,
                message="Area is required but missing"
            ))
            return result

        thresholds = self.thresholds["area_ping"]

        if area_ping <= 0:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.CRITICAL,
                message=f"Area must be positive, got {area_ping}",
                original_value=area_ping
            ))
            return result

        if area_ping < thresholds["min"]:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.ERROR,
                message=f"Area {area_ping}坪 below minimum {thresholds['min']}坪",
                original_value=area_ping,
                corrected_value=thresholds["min"]
            ))
            result.corrected_value = thresholds["min"]
        elif area_ping > thresholds["max"]:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.ERROR,
                message=f"Area {area_ping}坪 exceeds maximum {thresholds['max']}坪",
                original_value=area_ping,
                corrected_value=thresholds["max"]
            ))
            result.corrected_value = thresholds["max"]
        elif area_ping < thresholds["typical_min"]:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.WARNING,
                message=f"Area {area_ping}坪 is unusually small",
                original_value=area_ping
            ))
        elif area_ping > thresholds["typical_max"]:
            result.add_issue(ValidationIssue(
                field="building_area_ping",
                severity=ValidationSeverity.WARNING,
                message=f"Area {area_ping}坪 is unusually large",
                original_value=area_ping
            ))

        return result

    def validate_floor_logic(
        self,
        floor: Optional[int],
        total_floors: Optional[int]
    ) -> ValidationResult:
        """
        Validate floor and total_floors for logical consistency.

        Args:
            floor: Current floor number
            total_floors: Total floors in building

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)
        floor_thresholds = self.thresholds["floor"]
        total_thresholds = self.thresholds["total_floors"]

        # Validate floor
        if floor is not None:
            if floor < floor_thresholds["min"]:
                result.add_issue(ValidationIssue(
                    field="floor",
                    severity=ValidationSeverity.ERROR,
                    message=f"Floor {floor} below minimum {floor_thresholds['min']}",
                    original_value=floor,
                    corrected_value=floor_thresholds["min"]
                ))
            elif floor > floor_thresholds["max"]:
                result.add_issue(ValidationIssue(
                    field="floor",
                    severity=ValidationSeverity.ERROR,
                    message=f"Floor {floor} exceeds maximum {floor_thresholds['max']}",
                    original_value=floor,
                    corrected_value=floor_thresholds["max"]
                ))

        # Validate total_floors
        if total_floors is not None:
            if total_floors < total_thresholds["min"]:
                result.add_issue(ValidationIssue(
                    field="total_floors",
                    severity=ValidationSeverity.ERROR,
                    message=f"Total floors {total_floors} below minimum {total_thresholds['min']}",
                    original_value=total_floors,
                    corrected_value=total_thresholds["min"]
                ))
            elif total_floors > total_thresholds["max"]:
                result.add_issue(ValidationIssue(
                    field="total_floors",
                    severity=ValidationSeverity.ERROR,
                    message=f"Total floors {total_floors} exceeds maximum {total_thresholds['max']}",
                    original_value=total_floors,
                    corrected_value=total_thresholds["max"]
                ))

        # Check logical consistency between floor and total_floors
        if floor is not None and total_floors is not None:
            # floor > total_floors is an error (unless floor is negative for basement)
            if floor > 0 and floor > total_floors:
                result.add_issue(ValidationIssue(
                    field="floor",
                    severity=ValidationSeverity.ERROR,
                    message=f"Floor {floor} exceeds total floors {total_floors}",
                    original_value=floor,
                    corrected_value=total_floors
                ))

            # Unusual: floor == total_floors for very tall building (penthouse warning)
            if floor == total_floors and total_floors > 20:
                result.add_issue(ValidationIssue(
                    field="floor",
                    severity=ValidationSeverity.INFO,
                    message=f"Top floor (penthouse) of {total_floors}-story building",
                    original_value=floor
                ))

        return result

    def validate_building_age(self, age_years: Optional[int]) -> ValidationResult:
        """
        Validate building age in years.

        Args:
            age_years: Building age in years

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        if age_years is None:
            # Age is optional, just note it's missing
            result.add_issue(ValidationIssue(
                field="building_age_years",
                severity=ValidationSeverity.INFO,
                message="Building age not provided"
            ))
            return result

        thresholds = self.thresholds["building_age"]

        if age_years < thresholds["min"]:
            result.add_issue(ValidationIssue(
                field="building_age_years",
                severity=ValidationSeverity.ERROR,
                message=f"Age {age_years} is negative",
                original_value=age_years,
                corrected_value=0
            ))
            result.corrected_value = 0
        elif age_years > thresholds["max"]:
            result.add_issue(ValidationIssue(
                field="building_age_years",
                severity=ValidationSeverity.WARNING,
                message=f"Age {age_years} exceeds typical maximum {thresholds['max']}",
                original_value=age_years,
                corrected_value=thresholds["max"]
            ))
            result.corrected_value = thresholds["max"]
        elif age_years > thresholds["typical_max"]:
            result.add_issue(ValidationIssue(
                field="building_age_years",
                severity=ValidationSeverity.WARNING,
                message=f"Building is {age_years} years old (quite old)",
                original_value=age_years
            ))

        return result

    def validate_room_counts(
        self,
        rooms: Optional[int],
        halls: Optional[int],
        bathrooms: Optional[int]
    ) -> ValidationResult:
        """
        Validate room counts for reasonableness.

        Args:
            rooms: Number of bedrooms
            halls: Number of living rooms
            bathrooms: Number of bathrooms

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        for field_name, value in [("rooms", rooms), ("halls", halls), ("bathrooms", bathrooms)]:
            if value is not None:
                thresholds = self.thresholds[field_name]
                if value < thresholds["min"]:
                    result.add_issue(ValidationIssue(
                        field=field_name,
                        severity=ValidationSeverity.ERROR,
                        message=f"{field_name} count {value} is negative",
                        original_value=value,
                        corrected_value=0
                    ))
                elif value > thresholds["max"]:
                    result.add_issue(ValidationIssue(
                        field=field_name,
                        severity=ValidationSeverity.WARNING,
                        message=f"{field_name} count {value} is unusually high",
                        original_value=value
                    ))

        # Check logical consistency
        if rooms is not None and bathrooms is not None:
            if bathrooms > rooms * 2:
                result.add_issue(ValidationIssue(
                    field="bathrooms",
                    severity=ValidationSeverity.WARNING,
                    message=f"Bathroom count {bathrooms} seems high for {rooms} rooms",
                    original_value=bathrooms
                ))

        return result

    def validate_coordinates(
        self,
        lat: Optional[float],
        lon: Optional[float]
    ) -> ValidationResult:
        """
        Validate geographic coordinates for Taiwan region.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        # Taiwan approximate bounding box
        TAIWAN_LAT_MIN, TAIWAN_LAT_MAX = 21.5, 26.5
        TAIWAN_LON_MIN, TAIWAN_LON_MAX = 119.0, 122.5

        if lat is None or lon is None:
            if lat is None and lon is None:
                result.add_issue(ValidationIssue(
                    field="coordinates",
                    severity=ValidationSeverity.INFO,
                    message="Geographic coordinates not provided"
                ))
            else:
                result.add_issue(ValidationIssue(
                    field="coordinates",
                    severity=ValidationSeverity.WARNING,
                    message="Incomplete coordinates (only one of lat/lon provided)"
                ))
            return result

        # Validate ranges
        if not (TAIWAN_LAT_MIN <= lat <= TAIWAN_LAT_MAX):
            result.add_issue(ValidationIssue(
                field="lat",
                severity=ValidationSeverity.ERROR,
                message=f"Latitude {lat} is outside Taiwan bounds ({TAIWAN_LAT_MIN}-{TAIWAN_LAT_MAX})",
                original_value=lat
            ))

        if not (TAIWAN_LON_MIN <= lon <= TAIWAN_LON_MAX):
            result.add_issue(ValidationIssue(
                field="lon",
                severity=ValidationSeverity.ERROR,
                message=f"Longitude {lon} is outside Taiwan bounds ({TAIWAN_LON_MIN}-{TAIWAN_LON_MAX})",
                original_value=lon
            ))

        return result

    def validate_required_fields(self, record: Dict[str, Any]) -> ValidationResult:
        """
        Validate that required fields are present and non-empty.

        Args:
            record: Dictionary containing listing data

        Returns:
            ValidationResult with any issues found
        """
        result = ValidationResult(is_valid=True)

        required_fields = [
            ("source_platform", "Source platform"),
            ("source_listing_id", "Listing ID"),
            ("asking_price_wan", "Asking price"),
            ("building_area_ping", "Building area"),
        ]

        for field_name, display_name in required_fields:
            value = record.get(field_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                result.add_issue(ValidationIssue(
                    field=field_name,
                    severity=ValidationSeverity.ERROR,
                    message=f"{display_name} is required but missing or empty"
                ))

        return result

    def validate_record(self, record: Dict[str, Any]) -> RecordValidationResult:
        """
        Validate an entire listing record.

        Args:
            record: Dictionary containing listing data

        Returns:
            RecordValidationResult with all validation results
        """
        result = RecordValidationResult(is_valid=True, corrected_record=dict(record))

        # Required fields check
        req_result = self.validate_required_fields(record)
        result.field_results["required_fields"] = req_result
        result.issues.extend(req_result.issues)
        if req_result.has_errors:
            result.is_valid = False

        # Price validation
        price_result = self.validate_price(record.get("asking_price_wan"))
        result.field_results["asking_price_wan"] = price_result
        result.issues.extend(price_result.issues)
        if price_result.has_errors:
            result.is_valid = False
        if price_result.corrected_value is not None:
            result.corrected_record["asking_price_wan"] = price_result.corrected_value

        # Area validation
        area_result = self.validate_area(record.get("building_area_ping"))
        result.field_results["building_area_ping"] = area_result
        result.issues.extend(area_result.issues)
        if area_result.has_errors:
            result.is_valid = False
        if area_result.corrected_value is not None:
            result.corrected_record["building_area_ping"] = area_result.corrected_value

        # Floor validation
        floor_result = self.validate_floor_logic(
            record.get("floor"),
            record.get("total_floors")
        )
        result.field_results["floor_logic"] = floor_result
        result.issues.extend(floor_result.issues)
        if floor_result.has_errors:
            result.is_valid = False

        # Age validation
        age_result = self.validate_building_age(record.get("building_age_years"))
        result.field_results["building_age_years"] = age_result
        result.issues.extend(age_result.issues)
        if age_result.corrected_value is not None:
            result.corrected_record["building_age_years"] = age_result.corrected_value

        # Room counts validation
        room_result = self.validate_room_counts(
            record.get("rooms"),
            record.get("halls"),
            record.get("bathrooms")
        )
        result.field_results["room_counts"] = room_result
        result.issues.extend(room_result.issues)

        # Coordinates validation
        coord_result = self.validate_coordinates(
            record.get("lat"),
            record.get("lon")
        )
        result.field_results["coordinates"] = coord_result
        result.issues.extend(coord_result.issues)
        if coord_result.has_errors:
            result.is_valid = False

        return result


# =============================================================================
# EdgeCaseHandler Class
# =============================================================================

class EdgeCaseHandler:
    """
    Handles and normalizes edge case data.

    Provides methods to handle unusual or boundary condition data,
    normalizing it to usable values while preserving data quality flags.
    """

    def __init__(self):
        self.handling_log: List[Dict[str, Any]] = []

    def handle_negative_floor(self, floor: int) -> Tuple[int, str]:
        """
        Handle negative floor numbers (basements).

        Args:
            floor: Floor number (negative for basement)

        Returns:
            Tuple of (normalized_floor, description)
        """
        if floor >= 0:
            return floor, "ground_or_above"

        # Map negative floors to basement levels
        basement_level = abs(floor)
        description = f"B{basement_level}"

        self._log_handling("floor", floor, floor, f"Basement level {description}")

        return floor, description

    def handle_extreme_price(
        self,
        price_wan: float,
        action: str = "clamp"
    ) -> Tuple[float, str]:
        """
        Handle extreme price values.

        Args:
            price_wan: Price in 萬
            action: "clamp" to limit to bounds, "flag" to just mark

        Returns:
            Tuple of (processed_price, flag_description)
        """
        min_price = VALIDATION_THRESHOLDS["price_wan"]["min"]
        max_price = VALIDATION_THRESHOLDS["price_wan"]["max"]

        if price_wan < min_price:
            if action == "clamp":
                self._log_handling("price", price_wan, min_price, "clamped_to_minimum")
                return min_price, "price_clamped_min"
            else:
                return price_wan, "price_below_minimum"

        if price_wan > max_price:
            if action == "clamp":
                self._log_handling("price", price_wan, max_price, "clamped_to_maximum")
                return max_price, "price_clamped_max"
            else:
                return price_wan, "price_above_maximum"

        return price_wan, "price_normal"

    def handle_missing_age(
        self,
        listing: Dict[str, Any]
    ) -> Tuple[Optional[int], str]:
        """
        Attempt to infer building age from other data.

        Args:
            listing: Listing data dictionary

        Returns:
            Tuple of (inferred_age or None, method_description)
        """
        # If age is already present, return it
        if listing.get("building_age_years") is not None:
            return listing["building_age_years"], "provided"

        # Try to infer from completion year if available
        completion_year = listing.get("completion_year")
        if completion_year:
            current_year = datetime.now().year
            inferred_age = current_year - completion_year
            if 0 <= inferred_age <= 100:
                self._log_handling("age", None, inferred_age, "inferred_from_completion_year")
                return inferred_age, "inferred_from_completion_year"

        # Try to infer from community/building name patterns
        community = listing.get("raw_community") or ""
        if "新建案" in community or "預售" in community:
            self._log_handling("age", None, 0, "inferred_from_community_new")
            return 0, "inferred_new_construction"

        return None, "unknown"

    def normalize_building_type(self, raw_type: Optional[str]) -> Tuple[str, str]:
        """
        Normalize building type to standard categories.

        Args:
            raw_type: Raw building type string

        Returns:
            Tuple of (normalized_type, normalization_status)
        """
        if raw_type is None or not raw_type.strip():
            return "其他", "default_other"

        raw_type = raw_type.strip()

        # Direct lookup
        if raw_type in _BUILDING_TYPE_LOOKUP:
            normalized = _BUILDING_TYPE_LOOKUP[raw_type]
            if normalized != raw_type:
                self._log_handling("building_type", raw_type, normalized, "normalized")
                return normalized, "normalized"
            return normalized, "exact_match"

        # Partial matching for variants
        for standard, variants in BUILDING_TYPE_VARIANTS.items():
            for variant in variants:
                if variant in raw_type or raw_type in variant:
                    self._log_handling("building_type", raw_type, standard, "partial_match")
                    return standard, "partial_match"

        # Unknown type
        self._log_handling("building_type", raw_type, "其他", "unknown_defaulted")
        return "其他", "unknown_defaulted"

    def handle_floor_total_mismatch(
        self,
        floor: int,
        total_floors: int
    ) -> Tuple[int, int, str]:
        """
        Handle cases where floor > total_floors.

        Args:
            floor: Reported floor number
            total_floors: Reported total floors

        Returns:
            Tuple of (corrected_floor, corrected_total, correction_type)
        """
        if floor <= total_floors:
            return floor, total_floors, "no_correction_needed"

        # Strategy: Assume total_floors is wrong, update to floor
        # (Floor number is usually more reliable from listing perspective)
        corrected_total = floor

        self._log_handling(
            "floor_total",
            {"floor": floor, "total_floors": total_floors},
            {"floor": floor, "total_floors": corrected_total},
            "total_floors_corrected_to_floor"
        )

        return floor, corrected_total, "total_floors_updated"

    def normalize_address_components(self, raw_address: str) -> Dict[str, str]:
        """
        Extract and normalize address components.

        Args:
            raw_address: Raw address string

        Returns:
            Dictionary with normalized components
        """
        result = {
            "original": raw_address,
            "normalized": raw_address,
            "city": None,
            "district": None,
            "road": None,
            "section": None,
            "lane": None,
            "alley": None,
            "number": None,
            "floor_from_address": None,
        }

        if not raw_address:
            return result

        # Normalize character variants
        normalized = raw_address
        normalizations = {
            "台": "臺",
            "　": " ",  # Full-width space
            "，": ",",
            "號": "號",
            "樓": "樓",
            "巷": "巷",
            "弄": "弄",
        }
        for old, new in normalizations.items():
            normalized = normalized.replace(old, new)

        result["normalized"] = normalized

        # Extract city
        city_patterns = [
            r"(臺北市|新北市|桃園市|臺中市|臺南市|高雄市)",
            r"(基隆市|新竹市|嘉義市)",
            r"(新竹縣|苗栗縣|彰化縣|南投縣|雲林縣|嘉義縣)",
            r"(屏東縣|宜蘭縣|花蓮縣|臺東縣|澎湖縣|金門縣|連江縣)",
        ]
        for pattern in city_patterns:
            match = re.search(pattern, normalized)
            if match:
                result["city"] = match.group(1)
                break

        # Extract district
        district_match = re.search(r"([\u4e00-\u9fff]{2,3}[區鄉鎮市])", normalized)
        if district_match:
            result["district"] = district_match.group(1)

        # Extract road
        road_match = re.search(r"([\u4e00-\u9fff]+[路街道])", normalized)
        if road_match:
            result["road"] = road_match.group(1)

        # Extract floor from address (e.g., "5樓" or "5F")
        floor_match = re.search(r"(\d+)[樓Ff]", normalized)
        if floor_match:
            result["floor_from_address"] = int(floor_match.group(1))

        return result

    def _log_handling(
        self,
        field: str,
        original: Any,
        corrected: Any,
        action: str
    ) -> None:
        """Log a handling action for audit purposes."""
        self.handling_log.append({
            "timestamp": datetime.now().isoformat(),
            "field": field,
            "original": original,
            "corrected": corrected,
            "action": action,
        })

    def get_handling_log(self) -> List[Dict[str, Any]]:
        """Get the log of all handling actions."""
        return self.handling_log.copy()

    def clear_handling_log(self) -> None:
        """Clear the handling log."""
        self.handling_log.clear()


# =============================================================================
# Convenience Functions
# =============================================================================

def validate_listing(listing: Dict[str, Any]) -> RecordValidationResult:
    """
    Convenience function to validate a listing record.

    Args:
        listing: Listing data dictionary

    Returns:
        RecordValidationResult
    """
    validator = DataValidator()
    return validator.validate_record(listing)


def normalize_listing(listing: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict]]:
    """
    Convenience function to normalize a listing with edge case handling.

    Args:
        listing: Listing data dictionary

    Returns:
        Tuple of (normalized_listing, handling_log)
    """
    handler = EdgeCaseHandler()
    normalized = dict(listing)

    # Handle building type
    if "building_type" in normalized:
        normalized["building_type"], _ = handler.normalize_building_type(
            normalized.get("building_type")
        )

    # Handle floor/total_floors mismatch
    if normalized.get("floor") and normalized.get("total_floors"):
        floor, total, _ = handler.handle_floor_total_mismatch(
            normalized["floor"],
            normalized["total_floors"]
        )
        normalized["floor"] = floor
        normalized["total_floors"] = total

    # Handle missing age
    age, method = handler.handle_missing_age(normalized)
    if age is not None and normalized.get("building_age_years") is None:
        normalized["building_age_years"] = age
        normalized["_age_inference_method"] = method

    # Handle extreme price
    if normalized.get("asking_price_wan"):
        price, flag = handler.handle_extreme_price(normalized["asking_price_wan"])
        normalized["asking_price_wan"] = price
        if flag != "price_normal":
            normalized["_price_flag"] = flag

    return normalized, handler.get_handling_log()
