"""
Feature engineering module for ML prediction pipeline.

Computes the 51 features required for property price prediction:
- Numeric features (12): area, age, floors, rooms, etc.
- Age features (5): derived age features
- Categorical features (5): district, building_type, etc.
- Engineering features (ratio and position features)
- Market momentum features
- Seasonal features
"""

import math
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# =============================================================================
# Feature Configuration
# =============================================================================

# Standard age categories for Taiwan market
AGE_CATEGORIES = {
    "new": (0, 10),           # 新屋
    "slightly_old": (11, 20), # 新古屋
    "old": (21, 30),          # 老屋
    "very_old": (31, 40),     # 老舊
    "aged": (41, 50),         # 高齡
    "ancient": (51, float('inf'))  # 超高齡
}

# Building type standardization
BUILDING_TYPE_MAP = {
    "電梯大樓": "apartment_building",
    "公寓": "apartment",
    "透天厝": "townhouse",
    "別墅": "villa",
    "套房": "studio",
    "華廈": "apartment_building",
    "其他": "other",
}


# =============================================================================
# Feature Computation
# =============================================================================

@dataclass
class FeatureSet:
    """Container for computed features."""
    features: Dict[str, Any]
    available_count: int
    total_count: int
    availability_score: float
    missing_mandatory: List[str]
    missing_optional: List[str]


def compute_age_features(building_age: Optional[int]) -> Dict[str, Any]:
    """
    Compute age-related derived features.

    Args:
        building_age: Building age in years (can be None)

    Returns:
        Dictionary of age features
    """
    if building_age is None:
        return {
            "building_age": None,
            "building_age_squared": None,
            "building_age_log": None,
            "is_new_building": None,
            "is_post_2003": None,
            "is_shin_gu_wu": None,  # 新古屋 (10-20 years)
            "age_category": None,
        }

    age = max(0, building_age)

    # Determine age category
    age_cat = "ancient"
    for cat_name, (lower, upper) in AGE_CATEGORIES.items():
        if lower <= age <= upper:
            age_cat = cat_name
            break

    # Estimate completion year
    current_year = datetime.now().year
    completion_year = current_year - age

    return {
        "building_age": age,
        "building_age_squared": age ** 2,
        "building_age_log": math.log1p(age),
        "is_new_building": 1 if age <= 5 else 0,
        "is_post_2003": 1 if completion_year >= 2003 else 0,
        "is_shin_gu_wu": 1 if 10 <= age <= 20 else 0,
        "age_category": age_cat,
    }


def compute_floor_features(
    floor: Optional[int],
    total_floors: Optional[int]
) -> Dict[str, Any]:
    """
    Compute floor-related derived features.

    Args:
        floor: Current floor
        total_floors: Total floors in building

    Returns:
        Dictionary of floor features
    """
    features = {
        "floor": floor,
        "total_floors": total_floors,
        "floor_ratio": None,
        "is_top_floor": None,
        "is_ground_floor": None,
        "is_high_floor": None,
        "floor_total_interaction": None,
    }

    if floor is not None and total_floors is not None and total_floors > 0:
        floor_ratio = floor / total_floors
        features["floor_ratio"] = floor_ratio
        features["is_top_floor"] = 1 if floor == total_floors else 0
        features["is_ground_floor"] = 1 if floor == 1 else 0
        features["is_high_floor"] = 1 if floor >= 10 and total_floors >= 12 else 0
        features["floor_total_interaction"] = floor_ratio * total_floors

    return features


def compute_room_features(
    rooms: Optional[int],
    halls: Optional[int],
    bathrooms: Optional[int],
    area_ping: Optional[float]
) -> Dict[str, Any]:
    """
    Compute room-related derived features.

    Args:
        rooms: Number of rooms
        halls: Number of living rooms
        bathrooms: Number of bathrooms
        area_ping: Building area in ping

    Returns:
        Dictionary of room features
    """
    features = {
        "rooms": rooms,
        "halls": halls,
        "bathrooms": bathrooms,
        "room_density": None,
        "bathroom_ratio": None,
    }

    if rooms is not None and area_ping is not None and area_ping > 0:
        features["room_density"] = (rooms / area_ping) * 100

    if rooms is not None and bathrooms is not None and rooms > 0:
        features["bathroom_ratio"] = bathrooms / rooms

    return features


def compute_area_features(
    building_area_ping: Optional[float]
) -> Dict[str, Any]:
    """
    Compute area-related features.

    Args:
        building_area_ping: Building area in ping

    Returns:
        Dictionary of area features
    """
    # Convert ping to square meters for standard features
    # 1 ping = 3.305785 square meters
    PING_TO_M2 = 3.305785

    if building_area_ping is None:
        return {
            "building_area": None,
            "building_area_ping": None,
            "building_area_m2": None,
        }

    return {
        "building_area": building_area_ping,  # Keep ping as primary
        "building_area_ping": building_area_ping,
        "building_area_m2": building_area_ping * PING_TO_M2,
    }


def compute_seasonal_features(
    date: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Compute seasonal features using trigonometric encoding.

    Args:
        date: Date for seasonal encoding (uses current date if None)

    Returns:
        Dictionary of seasonal features
    """
    if date is None:
        date = datetime.now()

    month = date.month
    quarter = (month - 1) // 3 + 1

    return {
        "month": month,
        "quarter": quarter,
        "month_sin": math.sin(2 * math.pi * month / 12),
        "month_cos": math.cos(2 * math.pi * month / 12),
        "quarter_sin": math.sin(2 * math.pi * quarter / 4),
        "quarter_cos": math.cos(2 * math.pi * quarter / 4),
    }


def compute_price_features(
    asking_price_wan: Optional[float],
    building_area_ping: Optional[float]
) -> Dict[str, Any]:
    """
    Compute price-related features.

    Args:
        asking_price_wan: Asking price in 萬
        building_area_ping: Building area in ping

    Returns:
        Dictionary of price features
    """
    features = {
        "asking_price_wan": asking_price_wan,
        "price_per_ping": None,
    }

    if asking_price_wan is not None and building_area_ping is not None and building_area_ping > 0:
        features["price_per_ping"] = asking_price_wan / building_area_ping

    return features


def encode_building_type(building_type: Optional[str]) -> Dict[str, Any]:
    """
    Encode building type with one-hot encoding indicators.

    Args:
        building_type: Building type string

    Returns:
        Dictionary of building type features
    """
    # Standardize
    std_type = BUILDING_TYPE_MAP.get(building_type, "other")

    return {
        "building_type": building_type,
        "building_type_encoded": std_type,
        "is_apartment_building": 1 if std_type == "apartment_building" else 0,
        "is_apartment": 1 if std_type == "apartment" else 0,
        "is_townhouse": 1 if std_type == "townhouse" else 0,
        "is_villa": 1 if std_type == "villa" else 0,
        "is_studio": 1 if std_type == "studio" else 0,
    }


def compute_all_features(
    building_area_ping: Optional[float],
    district: Optional[str],
    building_type: Optional[str],
    floor: Optional[int] = None,
    total_floors: Optional[int] = None,
    rooms: Optional[int] = None,
    halls: Optional[int] = None,
    bathrooms: Optional[int] = None,
    building_age_years: Optional[int] = None,
    asking_price_wan: Optional[float] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    community: Optional[str] = None,
    date: Optional[datetime] = None,
) -> FeatureSet:
    """
    Compute all available features for a property.

    Args:
        building_area_ping: Building area in ping
        district: District name
        building_type: Building type
        floor: Current floor
        total_floors: Total floors
        rooms: Number of rooms
        halls: Number of living rooms
        bathrooms: Number of bathrooms
        building_age_years: Building age in years
        asking_price_wan: Asking price in 萬
        lat: Latitude
        lon: Longitude
        community: Community name
        date: Date for seasonal features

    Returns:
        FeatureSet with all computed features and availability metrics
    """
    features = {}

    # Mandatory features
    mandatory_fields = ["building_area", "district", "building_type"]
    missing_mandatory = []

    # Optional but important features
    optional_fields = [
        "floor", "total_floors", "building_age", "rooms",
        "lat", "lon", "community"
    ]
    missing_optional = []

    # Area features
    area_feats = compute_area_features(building_area_ping)
    features.update(area_feats)
    if building_area_ping is None:
        missing_mandatory.append("building_area")

    # District
    features["district"] = district
    if district is None:
        missing_mandatory.append("district")

    # Building type features
    type_feats = encode_building_type(building_type)
    features.update(type_feats)
    if building_type is None:
        missing_mandatory.append("building_type")

    # Floor features
    floor_feats = compute_floor_features(floor, total_floors)
    features.update(floor_feats)
    if floor is None:
        missing_optional.append("floor")
    if total_floors is None:
        missing_optional.append("total_floors")

    # Age features
    age_feats = compute_age_features(building_age_years)
    features.update(age_feats)
    if building_age_years is None:
        missing_optional.append("building_age")

    # Room features
    room_feats = compute_room_features(rooms, halls, bathrooms, building_area_ping)
    features.update(room_feats)
    if rooms is None:
        missing_optional.append("rooms")

    # Price features
    price_feats = compute_price_features(asking_price_wan, building_area_ping)
    features.update(price_feats)

    # Location features
    features["lat"] = lat
    features["lon"] = lon
    if lat is None:
        missing_optional.append("lat")
    if lon is None:
        missing_optional.append("lon")

    # Community
    features["community"] = community
    if community is None:
        missing_optional.append("community")

    # Seasonal features
    seasonal_feats = compute_seasonal_features(date)
    features.update(seasonal_feats)

    # Calculate availability metrics
    total_features = len(features)
    available_features = sum(1 for v in features.values() if v is not None)
    availability_score = available_features / total_features if total_features > 0 else 0

    return FeatureSet(
        features=features,
        available_count=available_features,
        total_count=total_features,
        availability_score=availability_score,
        missing_mandatory=missing_mandatory,
        missing_optional=missing_optional,
    )


# =============================================================================
# Feature Computation from Database Models
# =============================================================================

def compute_features_from_source_listing(listing) -> FeatureSet:
    """
    Compute features from a SourceListing model instance.

    Args:
        listing: SourceListing instance

    Returns:
        FeatureSet with computed features
    """
    return compute_all_features(
        building_area_ping=listing.building_area_ping,
        district=listing.district,
        building_type=listing.building_type,
        floor=listing.floor,
        total_floors=listing.total_floors,
        rooms=listing.rooms,
        halls=listing.halls,
        bathrooms=listing.bathrooms,
        building_age_years=listing.building_age_years,
        asking_price_wan=listing.asking_price_wan,
        lat=listing.lat,
        lon=listing.lon,
        community=listing.raw_community,
    )


def compute_features_from_canonical_property(canonical) -> FeatureSet:
    """
    Compute features from a CanonicalProperty model instance.

    Args:
        canonical: CanonicalProperty instance

    Returns:
        FeatureSet with computed features
    """
    return compute_all_features(
        building_area_ping=canonical.building_area_ping,
        district=canonical.district,
        building_type=canonical.building_type,
        floor=canonical.floor,
        total_floors=canonical.total_floors,
        rooms=canonical.rooms,
        halls=canonical.halls,
        bathrooms=canonical.bathrooms,
        building_age_years=canonical.building_age_years,
        asking_price_wan=canonical.reconciled_price_wan,
        lat=canonical.lat,
        lon=canonical.lon,
        community=canonical.inferred_community,
    )


# =============================================================================
# Feature Availability Report
# =============================================================================

# =============================================================================
# Feature Validation
# =============================================================================

class FeatureValidator:
    """
    Validates computed features for correctness and consistency.

    Catches logical errors in feature values that may result from
    data issues or computation bugs.
    """

    def __init__(self):
        self.validation_log: List[Dict[str, Any]] = []

    def validate_floor_ratio(self, ratio: Optional[float]) -> Tuple[bool, str]:
        """
        Validate floor ratio for logical correctness.

        Args:
            ratio: Floor ratio (floor / total_floors)

        Returns:
            Tuple of (is_valid, message)
        """
        if ratio is None:
            return True, "ratio_not_provided"

        if ratio < 0:
            self._log_issue("floor_ratio", ratio, "negative_ratio")
            return False, "floor_ratio_negative"

        if ratio > 1:
            self._log_issue("floor_ratio", ratio, "ratio_exceeds_one")
            return False, "floor_ratio_exceeds_one"

        if ratio == 0:
            # Could be valid (ground floor or data issue)
            return True, "floor_ratio_zero"

        return True, "floor_ratio_valid"

    def validate_age_features(self, age_dict: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate age-related features for consistency.

        Args:
            age_dict: Dictionary of age features

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []

        building_age = age_dict.get("building_age")
        building_age_squared = age_dict.get("building_age_squared")
        building_age_log = age_dict.get("building_age_log")
        is_new = age_dict.get("is_new_building")
        is_post_2003 = age_dict.get("is_post_2003")

        # Check consistency of squared
        if building_age is not None and building_age_squared is not None:
            expected_squared = building_age ** 2
            if abs(building_age_squared - expected_squared) > 0.01:
                issues.append("age_squared_mismatch")
                self._log_issue("building_age_squared", building_age_squared, f"expected {expected_squared}")

        # Check is_new consistency
        if building_age is not None and is_new is not None:
            expected_new = 1 if building_age <= 5 else 0
            if is_new != expected_new:
                issues.append("is_new_building_mismatch")

        # Check is_post_2003 consistency
        if building_age is not None and is_post_2003 is not None:
            current_year = datetime.now().year
            completion_year = current_year - building_age
            expected_post_2003 = 1 if completion_year >= 2003 else 0
            if is_post_2003 != expected_post_2003:
                issues.append("is_post_2003_mismatch")

        return len(issues) == 0, issues

    def validate_room_density(self, density: Optional[float]) -> Tuple[bool, str]:
        """
        Validate room density for reasonable values.

        Room density = (rooms / area_ping) * 100
        Typical values: 5-20 for normal apartments

        Args:
            density: Room density value

        Returns:
            Tuple of (is_valid, message)
        """
        if density is None:
            return True, "density_not_provided"

        if density < 0:
            self._log_issue("room_density", density, "negative_density")
            return False, "density_negative"

        if density > 100:
            # More than 1 room per ping - suspicious
            self._log_issue("room_density", density, "density_too_high")
            return False, "density_unreasonably_high"

        if density < 1:
            # Less than 1 room per 100 ping - probably luxury
            return True, "density_low_luxury"

        if density > 30:
            # Suspicious but could be valid
            return True, "density_high_warning"

        return True, "density_valid"

    def validate_price_per_ping(
        self,
        price_per_ping: Optional[float]
    ) -> Tuple[bool, str]:
        """
        Validate price per ping for reasonable values.

        Args:
            price_per_ping: Price per ping in 萬

        Returns:
            Tuple of (is_valid, message)
        """
        if price_per_ping is None:
            return True, "price_not_provided"

        # Typical Taoyuan range: 15-80 萬/坪
        if price_per_ping < 5:
            self._log_issue("price_per_ping", price_per_ping, "below_minimum")
            return False, "price_per_ping_too_low"

        if price_per_ping > 200:
            self._log_issue("price_per_ping", price_per_ping, "above_maximum")
            return False, "price_per_ping_too_high"

        if price_per_ping < 15:
            return True, "price_per_ping_low_warning"

        if price_per_ping > 80:
            return True, "price_per_ping_high_warning"

        return True, "price_per_ping_valid"

    def validate_feature_set(self, feature_set: FeatureSet) -> Tuple[bool, List[str]]:
        """
        Validate an entire feature set.

        Args:
            feature_set: FeatureSet to validate

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        all_issues = []
        features = feature_set.features

        # Validate floor ratio
        floor_valid, floor_msg = self.validate_floor_ratio(features.get("floor_ratio"))
        if not floor_valid:
            all_issues.append(floor_msg)

        # Validate age features
        age_dict = {k: v for k, v in features.items() if "age" in k.lower() or k.startswith("is_")}
        age_valid, age_issues = self.validate_age_features(age_dict)
        all_issues.extend(age_issues)

        # Validate room density
        density_valid, density_msg = self.validate_room_density(features.get("room_density"))
        if not density_valid:
            all_issues.append(density_msg)

        # Validate price per ping
        price_valid, price_msg = self.validate_price_per_ping(features.get("price_per_ping"))
        if not price_valid:
            all_issues.append(price_msg)

        return len(all_issues) == 0, all_issues

    def _log_issue(self, field: str, value: Any, issue: str) -> None:
        """Log a validation issue."""
        self.validation_log.append({
            "timestamp": datetime.now().isoformat(),
            "field": field,
            "value": value,
            "issue": issue,
        })

    def get_validation_log(self) -> List[Dict[str, Any]]:
        """Get the validation log."""
        return self.validation_log.copy()


# =============================================================================
# Feature Imputation
# =============================================================================

# Community age estimates (typical building ages for known communities)
COMMUNITY_AGE_ESTIMATES: Dict[str, int] = {
    # Add known communities with typical ages
}

# Building type typical room counts for imputation
BUILDING_TYPE_ROOM_ESTIMATES = {
    "電梯大樓": {"typical_rooms": 3, "typical_area_per_room": 12},
    "公寓": {"typical_rooms": 3, "typical_area_per_room": 10},
    "透天厝": {"typical_rooms": 4, "typical_area_per_room": 15},
    "華廈": {"typical_rooms": 3, "typical_area_per_room": 12},
    "套房": {"typical_rooms": 1, "typical_area_per_room": 15},
    "別墅": {"typical_rooms": 5, "typical_area_per_room": 20},
}


class FeatureImputer:
    """
    Imputes missing features using intelligent estimation.

    Uses context from available features and domain knowledge
    to estimate missing values.
    """

    def __init__(self):
        self.imputation_log: List[Dict[str, Any]] = []

    def impute_age_from_community(
        self,
        community: Optional[str]
    ) -> Tuple[Optional[int], str]:
        """
        Attempt to impute building age from community name.

        Uses known community database and name patterns.

        Args:
            community: Community name

        Returns:
            Tuple of (imputed_age, method)
        """
        if not community:
            return None, "no_community"

        # Check known communities
        if community in COMMUNITY_AGE_ESTIMATES:
            age = COMMUNITY_AGE_ESTIMATES[community]
            self._log_imputation("building_age", age, "known_community")
            return age, "known_community"

        # Pattern-based estimation
        if "新" in community and ("建案" in community or "預售" in community):
            self._log_imputation("building_age", 0, "pattern_new")
            return 0, "pattern_new_construction"

        if "第" in community and "期" in community:
            # Multi-phase development, estimate moderate age
            self._log_imputation("building_age", 10, "pattern_phased")
            return 10, "pattern_phased_development"

        return None, "no_match"

    def impute_floor_from_type(
        self,
        building_type: Optional[str]
    ) -> Tuple[Optional[int], str]:
        """
        Impute typical total_floors based on building type.

        Args:
            building_type: Building type string

        Returns:
            Tuple of (imputed_total_floors, method)
        """
        if not building_type:
            return None, "no_building_type"

        type_floor_map = {
            "電梯大樓": 15,
            "公寓": 5,
            "透天厝": 3,
            "華廈": 10,
            "套房": 10,
            "別墅": 3,
        }

        if building_type in type_floor_map:
            floors = type_floor_map[building_type]
            self._log_imputation("total_floors", floors, f"from_type_{building_type}")
            return floors, f"type_{building_type}"

        return None, "unknown_type"

    def impute_rooms_from_area(
        self,
        area_ping: Optional[float],
        building_type: Optional[str] = None
    ) -> Tuple[Optional[int], str]:
        """
        Impute number of rooms based on area.

        Uses typical area-per-room ratios for Taiwan properties.

        Args:
            area_ping: Building area in ping
            building_type: Optional building type for refinement

        Returns:
            Tuple of (imputed_rooms, method)
        """
        if area_ping is None or area_ping <= 0:
            return None, "no_area"

        # Get type-specific estimates if available
        if building_type and building_type in BUILDING_TYPE_ROOM_ESTIMATES:
            estimates = BUILDING_TYPE_ROOM_ESTIMATES[building_type]
            area_per_room = estimates["typical_area_per_room"]
        else:
            area_per_room = 12  # Default

        # Calculate rooms (minimum 1, maximum reasonable for size)
        rooms = max(1, int(area_ping / area_per_room))
        rooms = min(rooms, 10)  # Cap at 10 rooms

        self._log_imputation("rooms", rooms, f"from_area_{area_ping:.1f}")
        return rooms, f"area_based_{area_per_room}ping_per_room"

    def impute_building_type_from_features(
        self,
        total_floors: Optional[int] = None,
        area_ping: Optional[float] = None,
        rooms: Optional[int] = None
    ) -> Tuple[Optional[str], str]:
        """
        Impute building type from other features.

        Args:
            total_floors: Total floors in building
            area_ping: Building area in ping
            rooms: Number of rooms

        Returns:
            Tuple of (imputed_type, method)
        """
        # Decision tree based on features
        if rooms == 1 and area_ping and area_ping <= 20:
            result = "套房"
            method = "studio_by_rooms_area"
        elif total_floors and total_floors <= 5:
            if area_ping and area_ping > 50:
                result = "透天厝"
                method = "townhouse_by_floors_area"
            else:
                result = "公寓"
                method = "apartment_by_floors"
        elif total_floors and total_floors >= 8:
            result = "電梯大樓"
            method = "building_by_floors"
        elif total_floors and 5 < total_floors < 8:
            result = "華廈"
            method = "huasha_by_floors"
        else:
            return None, "insufficient_data"

        self._log_imputation("building_type", result, method)
        return result, method

    def impute_missing_features(
        self,
        features: Dict[str, Any]
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Impute all missing features in a feature dictionary.

        Args:
            features: Feature dictionary with potential None values

        Returns:
            Tuple of (imputed_features, imputation_log)
        """
        self.imputation_log.clear()
        imputed = dict(features)

        # Impute building age if missing
        if features.get("building_age") is None:
            age, method = self.impute_age_from_community(features.get("community"))
            if age is not None:
                imputed["building_age"] = age
                imputed["_building_age_imputed"] = method

        # Impute total_floors if missing
        if features.get("total_floors") is None:
            floors, method = self.impute_floor_from_type(features.get("building_type"))
            if floors is not None:
                imputed["total_floors"] = floors
                imputed["_total_floors_imputed"] = method

        # Impute rooms if missing
        if features.get("rooms") is None:
            rooms, method = self.impute_rooms_from_area(
                features.get("building_area_ping"),
                features.get("building_type")
            )
            if rooms is not None:
                imputed["rooms"] = rooms
                imputed["_rooms_imputed"] = method

        # Impute building type if missing
        if features.get("building_type") is None:
            btype, method = self.impute_building_type_from_features(
                imputed.get("total_floors"),
                features.get("building_area_ping"),
                imputed.get("rooms")
            )
            if btype is not None:
                imputed["building_type"] = btype
                imputed["_building_type_imputed"] = method

        return imputed, self.imputation_log.copy()

    def _log_imputation(self, field: str, value: Any, method: str) -> None:
        """Log an imputation action."""
        self.imputation_log.append({
            "timestamp": datetime.now().isoformat(),
            "field": field,
            "imputed_value": value,
            "method": method,
        })


# =============================================================================
# Enhanced Floor Feature Computation
# =============================================================================

def compute_floor_features_v2(
    floor: Optional[int],
    total_floors: Optional[int]
) -> Dict[str, Any]:
    """
    Enhanced floor features with edge case handling.

    Handles:
    - floor > total_floors (data error)
    - floor == 0 (ground floor ambiguity)
    - negative floors (basement)
    - None values gracefully

    Args:
        floor: Current floor
        total_floors: Total floors in building

    Returns:
        Dictionary of floor features
    """
    features = {
        "floor": floor,
        "total_floors": total_floors,
        "floor_ratio": None,
        "is_top_floor": None,
        "is_ground_floor": None,
        "is_high_floor": None,
        "is_basement": None,
        "floor_total_interaction": None,
        "_floor_data_issue": None,
    }

    # Handle None values
    if floor is None and total_floors is None:
        return features

    # Handle basement floors
    if floor is not None and floor < 0:
        features["is_basement"] = 1
        features["is_ground_floor"] = 0
        features["is_top_floor"] = 0
        features["is_high_floor"] = 0
        # For basement, use absolute floor for ratio
        if total_floors is not None and total_floors > 0:
            features["floor_ratio"] = 0  # Basement is below ground
        return features

    # Handle floor == 0 (treat as ground floor)
    if floor == 0:
        floor = 1  # Normalize to 1
        features["floor"] = 1
        features["_floor_data_issue"] = "zero_floor_normalized"

    # Handle floor > total_floors
    if floor is not None and total_floors is not None:
        if floor > total_floors:
            # Data error - use floor as total_floors
            features["_floor_data_issue"] = f"floor_exceeds_total_{floor}>{total_floors}"
            total_floors = floor
            features["total_floors"] = total_floors

        if total_floors > 0:
            floor_ratio = floor / total_floors
            features["floor_ratio"] = floor_ratio
            features["is_top_floor"] = 1 if floor == total_floors else 0
            features["is_ground_floor"] = 1 if floor == 1 else 0
            features["is_high_floor"] = 1 if floor >= 10 and total_floors >= 12 else 0
            features["is_basement"] = 0
            features["floor_total_interaction"] = floor_ratio * total_floors

    return features


# =============================================================================
# Feature Availability Report
# =============================================================================

def generate_feature_availability_report(
    feature_sets: List[FeatureSet]
) -> Dict[str, Any]:
    """
    Generate a report on feature availability across multiple properties.

    Args:
        feature_sets: List of FeatureSet instances

    Returns:
        Report dictionary with availability statistics
    """
    if not feature_sets:
        return {"total_properties": 0, "features": {}}

    total = len(feature_sets)

    # Count availability per feature
    feature_counts = {}
    for fs in feature_sets:
        for feat_name, feat_value in fs.features.items():
            if feat_name not in feature_counts:
                feature_counts[feat_name] = 0
            if feat_value is not None:
                feature_counts[feat_name] += 1

    # Calculate percentages
    feature_availability = {}
    for feat_name, count in feature_counts.items():
        feature_availability[feat_name] = {
            "count": count,
            "percentage": round((count / total) * 100, 1),
        }

    # Calculate average availability score
    avg_score = sum(fs.availability_score for fs in feature_sets) / total

    # ML readiness (at least 70% availability)
    ml_ready_count = sum(1 for fs in feature_sets if fs.availability_score >= 0.7)

    return {
        "total_properties": total,
        "average_availability_score": round(avg_score, 3),
        "ml_ready_count": ml_ready_count,
        "ml_ready_percentage": round((ml_ready_count / total) * 100, 1),
        "features": feature_availability,
    }
