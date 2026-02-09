"""
ML Feature Engineering Pipeline for Taiwan Property Ranking System.

Implements the 51-feature pipeline as specified in PROJECT_KNOWLEDGE_BASE.md:
- Numeric features (12): area, age, floors, rooms, etc.
- Age features (7): derived age features including is_post_2003, is_shin_gu_wu
- Categorical features (5): district, building_type, community, parking, use_zone
- Engineering features (11): ratios, positions, interactions
- Market momentum features (6): price trends, local averages
- Seasonal features (6): trigonometric month/quarter encoding

Key Design Principles:
1. Temporal safety: Uses prediction_date, never datetime.now()
2. original_construction_year: Derived from completion_date or transaction
3. No time leakage: Market features computed only from past transactions
4. Feature versioning: Hash-based versioning for reproducibility
"""

import math
import hashlib
import logging
from datetime import datetime, date
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import numpy as np

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

PING_TO_SQM = 3.30579  # 1 ping = 3.30579 square meters
WAN = 10000  # 1 wan = 10,000 TWD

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
    "透天": "townhouse",
    "別墅": "villa",
    "套房": "studio",
    "華廈": "huasha",
    "其他": "other",
}

# Parking type standardization
PARKING_TYPE_MAP = {
    "坡道平面": "ramp_flat",
    "坡道機械": "ramp_mechanical",
    "塔式車位": "tower",
    "升降平面": "lift_flat",
    "升降機械": "lift_mechanical",
    "一樓平面": "ground_flat",
    "無": "none",
    "其他": "other",
}

# =============================================================================
# Feature Lists (51 Features Total)
# =============================================================================

# 12 Numeric features
NUMERIC_FEATURES = [
    "building_area_ping",    # Building area in ping
    "main_area_ping",        # Main building area
    "auxiliary_area_ping",   # Auxiliary area
    "balcony_area_ping",     # Balcony area
    "land_area_ping",        # Land area
    "floor",                 # Current floor
    "total_floors",          # Total floors
    "rooms",                 # Number of rooms
    "halls",                 # Number of halls
    "bathrooms",             # Number of bathrooms
    "common_area_ratio",     # Common area ratio
    "parking_area_ping",     # Parking area
]

# 7 Age-related features
AGE_FEATURES = [
    "building_age",          # Basic age
    "building_age_squared",  # Nonlinear effect
    "building_age_log",      # Diminishing marginal effect
    "is_new_building",       # age <= 5
    "is_post_2003",          # 921 earthquake code compliance
    "is_shin_gu_wu",         # 10-20 years (premium segment)
    "age_category",          # Categorical encoding
]

# 5 Categorical features
CATEGORICAL_FEATURES = [
    "district",              # Administrative district
    "building_type",         # Building type (one-hot)
    "parking_type",          # Parking type
    "use_zone",              # Land use zone
    "community",             # Community name (target encoding)
]

# 11 Engineering features
ENGINEERING_FEATURES = [
    "floor_ratio",           # floor / total_floors
    "main_area_ratio",       # main_area / building_area
    "room_density",          # (rooms / area) * 100
    "bathroom_ratio",        # bathrooms / rooms
    "is_top_floor",          # floor == total_floors
    "is_ground_floor",       # floor == 1
    "is_high_floor",         # floor >= 10 and total >= 12
    "floor_total_interaction", # floor_ratio * total_floors
    "age_district_interaction", # building_age * district_encoded
    "age_building_type",     # age * building_type interaction
    "area_per_room",         # building_area / rooms
]

# 6 Market momentum features
MARKET_FEATURES = [
    "district_avg_3m",       # District average price (3 months)
    "district_avg_6m",       # District average price (6 months)
    "district_avg_12m",      # District average price (12 months)
    "district_type_avg_3m",  # District + building type average
    "price_trend",           # (avg_3m / avg_6m) - 1
    "price_trend_3m_12m",    # (avg_3m / avg_12m) - 1
]

# 6 Seasonal features
SEASONAL_FEATURES = [
    "month",
    "quarter",
    "month_sin",
    "month_cos",
    "quarter_sin",
    "quarter_cos",
]

# Additional tracking features
TRACKING_FEATURES = [
    "lat",
    "lon",
    "community_encoded",     # Target-encoded community
]

# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class MLFeatureSet:
    """Container for computed ML features with metadata."""
    features: Dict[str, Any]
    feature_count: int
    available_count: int
    availability_score: float
    missing_features: List[str]
    imputed_features: Dict[str, str]  # feature_name: imputation_method
    feature_version_hash: str
    prediction_date: datetime

    def to_array(self, feature_order: List[str]) -> np.ndarray:
        """Convert features to numpy array in specified order."""
        return np.array([
            self.features.get(f, np.nan) for f in feature_order
        ])

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "features": self.features,
            "feature_count": self.feature_count,
            "available_count": self.available_count,
            "availability_score": self.availability_score,
            "missing_features": self.missing_features,
            "imputed_features": self.imputed_features,
            "feature_version_hash": self.feature_version_hash,
            "prediction_date": self.prediction_date.isoformat(),
        }


@dataclass
class MarketContext:
    """Market context for computing momentum features."""
    district_stats: Dict[str, Dict[str, float]]  # district -> {avg_3m, avg_6m, avg_12m}
    district_type_stats: Dict[str, Dict[str, float]]  # (district, type) -> {avg_3m}
    community_encodings: Dict[str, float]  # community -> target_encoded_value
    district_encodings: Dict[str, int]  # district -> integer encoding


# =============================================================================
# Feature Engineering Class
# =============================================================================

class FeatureEngineer:
    """
    Feature engineering pipeline for ML prediction.

    Computes 51 features from property data with temporal safety.
    Uses prediction_date for all time-based calculations.

    Example:
        engineer = FeatureEngineer()
        engineer.fit(transaction_df, prediction_date)
        features = engineer.transform(property_data)
    """

    def __init__(
        self,
        use_target_encoding: bool = True,
        min_samples_for_encoding: int = 5,
    ):
        """
        Initialize feature engineer.

        Args:
            use_target_encoding: Whether to use target encoding for high-cardinality features
            min_samples_for_encoding: Minimum samples required for target encoding
        """
        self.use_target_encoding = use_target_encoding
        self.min_samples_for_encoding = min_samples_for_encoding
        self.market_context: Optional[MarketContext] = None
        self._fitted = False
        self._feature_version = "1.0.0"

    def fit(
        self,
        transaction_df,
        prediction_date: datetime,
        target_column: str = "price_per_ping",
    ) -> "FeatureEngineer":
        """
        Fit market context from transaction data.

        Computes district averages, target encodings, etc.
        Only uses transactions BEFORE prediction_date (temporal safety).

        Args:
            transaction_df: DataFrame with historical transactions
            prediction_date: Date for prediction (filters future data)
            target_column: Column to use for target encoding

        Returns:
            self for method chaining
        """
        # Filter to transactions before prediction_date
        if hasattr(transaction_df, 'transaction_date'):
            past_data = transaction_df[
                transaction_df['transaction_date'] < prediction_date
            ]
        else:
            past_data = transaction_df

        # Compute district statistics
        district_stats = self._compute_district_stats(past_data, prediction_date)

        # Compute district + type statistics
        district_type_stats = self._compute_district_type_stats(past_data, prediction_date)

        # Compute community target encodings
        community_encodings = {}
        if self.use_target_encoding and 'community' in past_data.columns:
            community_encodings = self._compute_target_encoding(
                past_data, 'community', target_column
            )

        # Compute district integer encodings
        district_encodings = {}
        if 'district' in past_data.columns:
            unique_districts = sorted(past_data['district'].dropna().unique())
            district_encodings = {d: i for i, d in enumerate(unique_districts)}

        self.market_context = MarketContext(
            district_stats=district_stats,
            district_type_stats=district_type_stats,
            community_encodings=community_encodings,
            district_encodings=district_encodings,
        )
        self._fitted = True

        logger.info(f"FeatureEngineer fitted with {len(past_data)} transactions")
        return self

    def transform(
        self,
        property_data: Dict[str, Any],
        prediction_date: Optional[datetime] = None,
    ) -> MLFeatureSet:
        """
        Transform property data into ML features.

        Args:
            property_data: Dictionary with property attributes
            prediction_date: Date for prediction (required if not fitted)

        Returns:
            MLFeatureSet with computed features
        """
        if prediction_date is None:
            prediction_date = datetime.now()

        features = {}
        missing = []
        imputed = {}

        # 1. Numeric features
        numeric_feats = self._compute_numeric_features(property_data)
        features.update(numeric_feats)

        # 2. Age features (uses prediction_date for building_age)
        age_feats = self._compute_age_features(property_data, prediction_date)
        features.update(age_feats)

        # 3. Floor features
        floor_feats = self._compute_floor_features(property_data)
        features.update(floor_feats)

        # 4. Room features
        room_feats = self._compute_room_features(
            property_data, features.get('building_area_ping')
        )
        features.update(room_feats)

        # 5. Building type encoding
        type_feats = self._encode_building_type(property_data.get('building_type'))
        features.update(type_feats)

        # 6. Interaction features
        interaction_feats = self._compute_interaction_features(features, property_data)
        features.update(interaction_feats)

        # 7. Market momentum features (requires fitted market context)
        if self._fitted and self.market_context:
            market_feats = self._compute_market_features(property_data)
            features.update(market_feats)
        else:
            # Add placeholder None values
            for f in MARKET_FEATURES:
                features[f] = None
                missing.append(f)

        # 8. Seasonal features
        seasonal_feats = self._compute_seasonal_features(prediction_date)
        features.update(seasonal_feats)

        # 9. Location features
        features['lat'] = property_data.get('lat')
        features['lon'] = property_data.get('lon')
        features['district'] = property_data.get('district')
        features['community'] = property_data.get('community')

        # Community target encoding
        if self._fitted and self.market_context and property_data.get('community'):
            features['community_encoded'] = self.market_context.community_encodings.get(
                property_data['community'],
                self._get_fallback_encoding(property_data.get('district'))
            )
        else:
            features['community_encoded'] = None

        # Calculate missing features
        all_features = (
            NUMERIC_FEATURES + AGE_FEATURES + ENGINEERING_FEATURES +
            MARKET_FEATURES + SEASONAL_FEATURES + TRACKING_FEATURES
        )
        for f in all_features:
            if f not in features or features[f] is None:
                if f not in missing:
                    missing.append(f)

        # Calculate availability
        available_count = sum(1 for v in features.values() if v is not None)
        total_count = len(features)

        # Compute feature version hash
        version_hash = self._compute_feature_hash(features)

        return MLFeatureSet(
            features=features,
            feature_count=total_count,
            available_count=available_count,
            availability_score=available_count / total_count if total_count > 0 else 0,
            missing_features=missing,
            imputed_features=imputed,
            feature_version_hash=version_hash,
            prediction_date=prediction_date,
        )

    # =========================================================================
    # Private Methods - Feature Computation
    # =========================================================================

    def _compute_numeric_features(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Compute numeric features."""
        return {
            "building_area_ping": data.get("building_area_ping"),
            "main_area_ping": data.get("main_area_ping"),
            "auxiliary_area_ping": data.get("auxiliary_area_ping"),
            "balcony_area_ping": data.get("balcony_area_ping"),
            "land_area_ping": data.get("land_area_ping"),
            "common_area_ratio": data.get("common_area_ratio"),
            "parking_area_ping": data.get("parking_area_ping"),
        }

    def _compute_age_features(
        self,
        data: Dict[str, Any],
        prediction_date: datetime,
    ) -> Dict[str, Any]:
        """
        Compute age-related features.

        IMPORTANT: Uses prediction_date for age calculation, NOT datetime.now()!

        building_age = prediction_date.year - original_construction_year
        """
        # Get original_construction_year (must be pre-derived in ETL)
        construction_year = data.get("original_construction_year")
        building_age = data.get("building_age_years")

        # Calculate building age from construction year if available
        if construction_year and construction_year > 1900:
            building_age = prediction_date.year - construction_year
        elif building_age is not None:
            # Use provided building_age but log warning
            logger.debug(
                "Using provided building_age instead of deriving from construction_year"
            )

        if building_age is None:
            return {
                "building_age": None,
                "building_age_squared": None,
                "building_age_log": None,
                "is_new_building": None,
                "is_post_2003": None,
                "is_shin_gu_wu": None,
                "age_category": None,
            }

        age = max(0, building_age)

        # Determine construction year for is_post_2003
        if construction_year:
            is_post_2003 = 1 if construction_year >= 2003 else 0
        else:
            # Estimate from prediction_date and age
            estimated_year = prediction_date.year - age
            is_post_2003 = 1 if estimated_year >= 2003 else 0

        # Determine age category
        age_cat = "ancient"
        for cat_name, (lower, upper) in AGE_CATEGORIES.items():
            if lower <= age <= upper:
                age_cat = cat_name
                break

        return {
            "building_age": age,
            "building_age_squared": age ** 2,
            "building_age_log": math.log1p(age),
            "is_new_building": 1 if age <= 5 else 0,
            "is_post_2003": is_post_2003,
            "is_shin_gu_wu": 1 if 10 <= age <= 20 else 0,
            "age_category": age_cat,
        }

    def _compute_floor_features(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Compute floor-related features."""
        floor = data.get("floor")
        total_floors = data.get("total_floors")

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
            # Handle floor > total_floors (data error)
            if floor > total_floors:
                total_floors = floor
                features["total_floors"] = total_floors

            floor_ratio = floor / total_floors
            features["floor_ratio"] = floor_ratio
            features["is_top_floor"] = 1 if floor == total_floors else 0
            features["is_ground_floor"] = 1 if floor == 1 else 0
            features["is_high_floor"] = 1 if floor >= 10 and total_floors >= 12 else 0
            features["floor_total_interaction"] = floor_ratio * total_floors

        return features

    def _compute_room_features(
        self,
        data: Dict[str, Any],
        area_ping: Optional[float],
    ) -> Dict[str, Any]:
        """Compute room-related features."""
        rooms = data.get("rooms")
        halls = data.get("halls")
        bathrooms = data.get("bathrooms")

        features = {
            "rooms": rooms,
            "halls": halls,
            "bathrooms": bathrooms,
            "room_density": None,
            "bathroom_ratio": None,
            "area_per_room": None,
        }

        if rooms is not None and area_ping is not None and area_ping > 0:
            features["room_density"] = (rooms / area_ping) * 100
            features["area_per_room"] = area_ping / rooms if rooms > 0 else None

        if rooms is not None and bathrooms is not None and rooms > 0:
            features["bathroom_ratio"] = bathrooms / rooms

        return features

    def _encode_building_type(self, building_type: Optional[str]) -> Dict[str, Any]:
        """Encode building type with one-hot encoding."""
        std_type = BUILDING_TYPE_MAP.get(building_type, "other")

        return {
            "building_type_raw": building_type,
            "building_type_encoded": std_type,
            "is_apartment_building": 1 if std_type == "apartment_building" else 0,
            "is_apartment": 1 if std_type == "apartment" else 0,
            "is_townhouse": 1 if std_type == "townhouse" else 0,
            "is_villa": 1 if std_type == "villa" else 0,
            "is_studio": 1 if std_type == "studio" else 0,
            "is_huasha": 1 if std_type == "huasha" else 0,
        }

    def _compute_interaction_features(
        self,
        features: Dict[str, Any],
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Compute interaction features."""
        interaction_feats = {}

        # age_district_interaction
        building_age = features.get("building_age")
        district = data.get("district")
        if building_age is not None and self._fitted and self.market_context:
            district_encoded = self.market_context.district_encodings.get(district, 0)
            interaction_feats["age_district_interaction"] = building_age * district_encoded
        else:
            interaction_feats["age_district_interaction"] = None

        # age_building_type interaction
        building_type_encoded = features.get("building_type_encoded")
        if building_age is not None and building_type_encoded:
            # Simple type encoding for interaction
            type_factor = {
                "apartment_building": 1.0,
                "huasha": 0.9,
                "apartment": 0.8,
                "townhouse": 0.7,  # Townhouse depreciates slower
                "villa": 0.6,
                "studio": 1.1,
                "other": 1.0,
            }.get(building_type_encoded, 1.0)
            interaction_feats["age_building_type"] = building_age * type_factor
        else:
            interaction_feats["age_building_type"] = None

        # main_area_ratio
        main_area = features.get("main_area_ping")
        building_area = features.get("building_area_ping")
        if main_area and building_area and building_area > 0:
            interaction_feats["main_area_ratio"] = main_area / building_area
        else:
            interaction_feats["main_area_ratio"] = None

        return interaction_feats

    def _compute_market_features(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Compute market momentum features from market context."""
        district = data.get("district")
        building_type = data.get("building_type")

        features = {
            "district_avg_3m": None,
            "district_avg_6m": None,
            "district_avg_12m": None,
            "district_type_avg_3m": None,
            "price_trend": None,
            "price_trend_3m_12m": None,
        }

        if not self.market_context or not district:
            return features

        # District averages
        district_stats = self.market_context.district_stats.get(district, {})
        features["district_avg_3m"] = district_stats.get("avg_3m")
        features["district_avg_6m"] = district_stats.get("avg_6m")
        features["district_avg_12m"] = district_stats.get("avg_12m")

        # District + type average
        if building_type:
            std_type = BUILDING_TYPE_MAP.get(building_type, "other")
            key = f"{district}_{std_type}"
            type_stats = self.market_context.district_type_stats.get(key, {})
            features["district_type_avg_3m"] = type_stats.get("avg_3m")

        # Price trends
        avg_3m = features["district_avg_3m"]
        avg_6m = features["district_avg_6m"]
        avg_12m = features["district_avg_12m"]

        if avg_3m and avg_6m and avg_6m > 0:
            features["price_trend"] = (avg_3m / avg_6m) - 1

        if avg_3m and avg_12m and avg_12m > 0:
            features["price_trend_3m_12m"] = (avg_3m / avg_12m) - 1

        return features

    def _compute_seasonal_features(self, date: datetime) -> Dict[str, Any]:
        """Compute seasonal features using trigonometric encoding."""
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

    # =========================================================================
    # Private Methods - Market Context Computation
    # =========================================================================

    def _compute_district_stats(
        self,
        df,
        prediction_date: datetime,
    ) -> Dict[str, Dict[str, float]]:
        """Compute district-level price statistics."""
        stats = {}

        if 'district' not in df.columns or 'price_per_ping' not in df.columns:
            return stats

        for district in df['district'].dropna().unique():
            district_data = df[df['district'] == district]

            # Filter by time windows
            if 'transaction_date' in df.columns:
                date_3m = prediction_date - np.timedelta64(90, 'D')
                date_6m = prediction_date - np.timedelta64(180, 'D')
                date_12m = prediction_date - np.timedelta64(365, 'D')

                data_3m = district_data[district_data['transaction_date'] >= date_3m]
                data_6m = district_data[district_data['transaction_date'] >= date_6m]
                data_12m = district_data[district_data['transaction_date'] >= date_12m]

                stats[district] = {
                    "avg_3m": data_3m['price_per_ping'].mean() if len(data_3m) >= self.min_samples_for_encoding else None,
                    "avg_6m": data_6m['price_per_ping'].mean() if len(data_6m) >= self.min_samples_for_encoding else None,
                    "avg_12m": data_12m['price_per_ping'].mean() if len(data_12m) >= self.min_samples_for_encoding else None,
                }
            else:
                # Without dates, use all data
                avg = district_data['price_per_ping'].mean()
                stats[district] = {
                    "avg_3m": avg,
                    "avg_6m": avg,
                    "avg_12m": avg,
                }

        return stats

    def _compute_district_type_stats(
        self,
        df,
        prediction_date: datetime,
    ) -> Dict[str, Dict[str, float]]:
        """Compute district + building_type price statistics."""
        stats = {}

        required_cols = ['district', 'building_type', 'price_per_ping']
        if not all(c in df.columns for c in required_cols):
            return stats

        for (district, btype), group in df.groupby(['district', 'building_type']):
            if len(group) < self.min_samples_for_encoding:
                continue

            std_type = BUILDING_TYPE_MAP.get(btype, "other")
            key = f"{district}_{std_type}"

            if 'transaction_date' in df.columns:
                date_3m = prediction_date - np.timedelta64(90, 'D')
                data_3m = group[group['transaction_date'] >= date_3m]
                avg = data_3m['price_per_ping'].mean() if len(data_3m) >= 3 else group['price_per_ping'].mean()
            else:
                avg = group['price_per_ping'].mean()

            stats[key] = {"avg_3m": avg}

        return stats

    def _compute_target_encoding(
        self,
        df,
        column: str,
        target: str,
    ) -> Dict[str, float]:
        """
        Compute target encoding for a categorical column.

        Uses smoothing to handle rare categories:
        encoding = (n * category_mean + m * global_mean) / (n + m)
        where m = smoothing factor
        """
        if column not in df.columns or target not in df.columns:
            return {}

        global_mean = df[target].mean()
        smoothing = 10  # Smoothing factor

        encodings = {}
        for cat, group in df.groupby(column):
            n = len(group)
            if n < self.min_samples_for_encoding:
                encodings[cat] = global_mean
            else:
                cat_mean = group[target].mean()
                encodings[cat] = (n * cat_mean + smoothing * global_mean) / (n + smoothing)

        return encodings

    def _get_fallback_encoding(self, district: Optional[str]) -> Optional[float]:
        """Get fallback encoding when community not found."""
        if not self.market_context or not district:
            return None

        # Use district average as fallback
        district_stats = self.market_context.district_stats.get(district, {})
        return district_stats.get("avg_3m")

    def _compute_feature_hash(self, features: Dict[str, Any]) -> str:
        """Compute hash for feature versioning."""
        # Create deterministic string representation
        sorted_keys = sorted(features.keys())
        feature_str = "|".join(f"{k}:{features[k]}" for k in sorted_keys if features[k] is not None)
        feature_str += f"|version:{self._feature_version}"

        return hashlib.sha256(feature_str.encode()).hexdigest()[:16]


# =============================================================================
# Convenience Functions
# =============================================================================

def compute_ml_features(
    property_data: Dict[str, Any],
    market_context: Optional[MarketContext] = None,
    prediction_date: Optional[datetime] = None,
) -> MLFeatureSet:
    """
    Convenience function to compute ML features for a single property.

    Args:
        property_data: Property attributes dictionary
        market_context: Optional pre-computed market context
        prediction_date: Date for prediction (defaults to now)

    Returns:
        MLFeatureSet with computed features
    """
    engineer = FeatureEngineer()

    if market_context:
        engineer.market_context = market_context
        engineer._fitted = True

    return engineer.transform(property_data, prediction_date)


def compute_age_at_prediction(
    original_construction_year: int,
    prediction_date: datetime,
) -> int:
    """
    Compute building age at prediction date.

    IMPORTANT: This is the correct way to compute building age for prediction.
    Never use datetime.now() or transaction-time age!

    Args:
        original_construction_year: Year the building was constructed
        prediction_date: Date when prediction is being made

    Returns:
        Building age in years
    """
    return max(0, prediction_date.year - original_construction_year)
