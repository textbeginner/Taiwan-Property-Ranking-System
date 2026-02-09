"""
Multi-Scope Estimator for Taiwan Property Price Prediction.

Implements 9 prediction scopes using Nadaraya-Watson kernel regression:
1. ML_ENSEMBLE: Global ML model prediction
2. COMMUNITY: Same building/community comparables
3. RADIUS_30M: Within 30 meters
4. RADIUS_50M: Within 50 meters
5. RADIUS_100M: Within 100 meters
6. RADIUS_200M: Within 200 meters
7. RADIUS_300M: Within 300 meters
8. RADIUS_500M: Within 500 meters
9. ROAD_SECTION: Same road section

Key Features:
- Nadaraya-Watson kernel regression with adaptive bandwidth
- Temporally-aware kernel weights (newer transactions weighted more)
- Kish effective sample size for quality grading
- ML-enhanced local prediction (global ML + local residual correction)
- Quality grades: A (n_eff>=30), B (n_eff>=15), C (n_eff>=5), D (n_eff<5)

Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3
"""

import logging
import math
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum

import numpy as np

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

PING_TO_SQM = 3.30579
WAN = 10000
EARTH_RADIUS_KM = 6371.0

# Quality grade thresholds
QUALITY_THRESHOLDS = {
    "A": {"n_eff": 30, "span_days": 180},
    "B": {"n_eff": 15, "span_days": 90},
    "C": {"n_eff": 5, "span_days": 30},
}


# =============================================================================
# Enums and Data Classes
# =============================================================================

class PredictionScope(Enum):
    """Nine prediction scopes for multi-scope estimation."""
    ML_ENSEMBLE = "ml_ensemble"      # Global ML model
    COMMUNITY = "community"          # Same community
    RADIUS_30M = "radius_30m"        # 30m radius
    RADIUS_50M = "radius_50m"        # 50m radius
    RADIUS_100M = "radius_100m"      # 100m radius
    RADIUS_200M = "radius_200m"      # 200m radius
    RADIUS_300M = "radius_300m"      # 300m radius
    RADIUS_500M = "radius_500m"      # 500m radius
    ROAD_SECTION = "road_section"    # Same road section


# Scope configurations
SCOPE_CONFIGS = {
    PredictionScope.RADIUS_30M: {"radius_m": 30, "min_samples": 3},
    PredictionScope.RADIUS_50M: {"radius_m": 50, "min_samples": 3},
    PredictionScope.RADIUS_100M: {"radius_m": 100, "min_samples": 3},
    PredictionScope.RADIUS_200M: {"radius_m": 200, "min_samples": 5},
    PredictionScope.RADIUS_300M: {"radius_m": 300, "min_samples": 5},
    PredictionScope.RADIUS_500M: {"radius_m": 500, "min_samples": 5},
    PredictionScope.COMMUNITY: {"min_samples": 3},
    PredictionScope.ROAD_SECTION: {"min_samples": 3},
}


@dataclass
class ScopePrediction:
    """Container for a single scope's prediction."""
    scope: PredictionScope
    mean: float
    std: float
    ci_80: Tuple[float, float]
    ci_90: Tuple[float, float]
    n_samples: int
    n_eff: float
    quality_grade: str
    temporal_span_days: int
    method: str  # "kernel", "ml_ensemble", "ml_enhanced"
    comparable_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "scope": self.scope.value,
            "mean": self.mean,
            "std": self.std,
            "ci_80": list(self.ci_80),
            "ci_90": list(self.ci_90),
            "n_samples": self.n_samples,
            "n_eff": self.n_eff,
            "quality_grade": self.quality_grade,
            "temporal_span_days": self.temporal_span_days,
            "method": self.method,
            "comparable_count": self.comparable_count,
            "metadata": self.metadata,
        }


@dataclass
class ComparableTransaction:
    """A comparable transaction used in kernel estimation."""
    transaction_id: str
    price_per_ping: float
    distance_m: float
    days_ago: int
    weight: float
    similarity_score: float
    address: str = ""
    community: str = ""
    building_age: Optional[int] = None


# =============================================================================
# Utility Functions
# =============================================================================

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two points in meters using Haversine formula.

    Args:
        lat1, lon1: First point coordinates
        lat2, lon2: Second point coordinates

    Returns:
        Distance in meters
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c * 1000  # Convert to meters


def kish_effective_n(weights: np.ndarray) -> float:
    """
    Calculate Kish effective sample size.

    n_eff = (sum(w))^2 / sum(w^2)

    For equal weights, n_eff = n.
    For unequal weights, n_eff < n.

    Args:
        weights: Weight array

    Returns:
        Effective sample size
    """
    if len(weights) == 0:
        return 0.0

    w_sum = np.sum(weights)
    w_sq_sum = np.sum(weights ** 2)

    if w_sq_sum == 0:
        return 0.0

    return (w_sum ** 2) / w_sq_sum


def quality_grade(n_eff: float, temporal_span_days: int) -> str:
    """
    Assign quality grade based on n_eff and temporal span.

    Grades:
        A: High reliability (n_eff >= 30, span >= 180 days)
        B: Reliable (n_eff >= 15, span >= 90 days)
        C: Reference (n_eff >= 5, span >= 30 days)
        D: Insufficient data

    Args:
        n_eff: Kish effective sample size
        temporal_span_days: Days between oldest and newest transaction

    Returns:
        Quality grade letter
    """
    for grade in ("A", "B", "C"):
        thresholds = QUALITY_THRESHOLDS[grade]
        if n_eff >= thresholds["n_eff"] and temporal_span_days >= thresholds["span_days"]:
            return grade
    return "D"


# =============================================================================
# Temporally-Aware Kernel
# =============================================================================

class TemporallyAwareKernel:
    """
    Kernel weight calculator with temporal awareness.

    Combines multiple kernels:
    1. Spatial kernel: Distance-based weight decay
    2. Temporal kernel: More recent transactions weighted higher
    3. Age kernel: Buildings of similar age weighted higher
    4. Type kernel: Same building type bonus

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3.5
    """

    def __init__(
        self,
        spatial_bandwidth: float = 200.0,  # meters
        temporal_half_life_days: int = 365,  # 1 year half-life
        age_bandwidth: float = 10.0,  # years
        type_weight: float = 1.5,  # Bonus for same building type
    ):
        """
        Initialize kernel.

        Args:
            spatial_bandwidth: Distance bandwidth in meters
            temporal_half_life_days: Half-life for temporal decay
            age_bandwidth: Building age bandwidth in years
            type_weight: Weight multiplier for same building type
        """
        self.spatial_bandwidth = spatial_bandwidth
        self.temporal_half_life_days = temporal_half_life_days
        self.age_bandwidth = age_bandwidth
        self.type_weight = type_weight

    def compute_weight(
        self,
        distance_m: float,
        days_ago: int,
        target_age: Optional[int],
        comp_age: Optional[int],
        same_type: bool,
        prediction_date: datetime,
    ) -> float:
        """
        Compute combined kernel weight.

        Args:
            distance_m: Distance in meters
            days_ago: Days since transaction
            target_age: Target property age at prediction_date
            comp_age: Comparable property age at transaction time
            same_type: Whether building types match
            prediction_date: Date of prediction (for temporal reference)

        Returns:
            Combined kernel weight
        """
        # 1. Spatial kernel (Gaussian)
        spatial_weight = math.exp(-0.5 * (distance_m / self.spatial_bandwidth) ** 2)

        # 2. Temporal kernel (Exponential decay)
        decay_rate = 0.693 / self.temporal_half_life_days  # ln(2) / half_life
        temporal_weight = math.exp(-decay_rate * days_ago)

        # 3. Age kernel (Gaussian, if ages available)
        age_weight = 1.0
        if target_age is not None and comp_age is not None:
            age_diff = abs(target_age - comp_age)
            age_weight = math.exp(-0.5 * (age_diff / self.age_bandwidth) ** 2)

        # 4. Building type bonus
        type_multiplier = self.type_weight if same_type else 1.0

        # Combined weight
        return spatial_weight * temporal_weight * age_weight * type_multiplier

    def compute_weights(
        self,
        distances: np.ndarray,
        days_ago: np.ndarray,
        target_age: Optional[int],
        comp_ages: np.ndarray,
        same_types: np.ndarray,
        prediction_date: datetime,
    ) -> np.ndarray:
        """
        Compute weights for multiple comparables.

        Args:
            distances: Distance array in meters
            days_ago: Days since each transaction
            target_age: Target property age
            comp_ages: Comparable property ages
            same_types: Boolean array for type match
            prediction_date: Date of prediction

        Returns:
            Weight array
        """
        n = len(distances)
        weights = np.zeros(n)

        for i in range(n):
            weights[i] = self.compute_weight(
                distance_m=distances[i],
                days_ago=int(days_ago[i]),
                target_age=target_age,
                comp_age=int(comp_ages[i]) if comp_ages[i] is not None else None,
                same_type=bool(same_types[i]),
                prediction_date=prediction_date,
            )

        return weights


# =============================================================================
# Multi-Scope Estimator
# =============================================================================

class MultiScopeEstimator:
    """
    Multi-scope price estimator using Nadaraya-Watson kernel regression.

    Computes predictions for all 9 scopes with confidence intervals
    and quality grades.

    Example:
        estimator = MultiScopeEstimator(transaction_df)
        predictions = estimator.predict(
            lat=24.9833,
            lon=121.3167,
            community="Example Community",
            building_type="電梯大樓",
            building_age=10,
            prediction_date=datetime.now(),
        )

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3
    """

    def __init__(
        self,
        transaction_df,
        ml_ensemble=None,
        kernel: Optional[TemporallyAwareKernel] = None,
    ):
        """
        Initialize multi-scope estimator.

        Args:
            transaction_df: DataFrame with historical transactions
                Required columns: lat, lon, price_per_ping, transaction_date
                Optional: community, building_type, building_age, road_section
            ml_ensemble: Optional ML ensemble model for ML_ENSEMBLE scope
            kernel: Optional custom kernel (uses default if not provided)
        """
        self.transaction_df = transaction_df
        self.ml_ensemble = ml_ensemble
        self.kernel = kernel or TemporallyAwareKernel()

        # Pre-compute transaction locations for efficiency
        self._lat = transaction_df['lat'].values
        self._lon = transaction_df['lon'].values
        self._prices = transaction_df['price_per_ping'].values
        self._dates = transaction_df['transaction_date'].values

        # Optional columns
        self._communities = transaction_df.get('community', pd.Series([None] * len(transaction_df))).values if 'community' in transaction_df.columns else np.array([None] * len(transaction_df))
        self._types = transaction_df.get('building_type', pd.Series([None] * len(transaction_df))).values if 'building_type' in transaction_df.columns else np.array([None] * len(transaction_df))
        self._ages = transaction_df.get('building_age', pd.Series([None] * len(transaction_df))).values if 'building_age' in transaction_df.columns else np.array([None] * len(transaction_df))
        self._roads = transaction_df.get('road_section', pd.Series([None] * len(transaction_df))).values if 'road_section' in transaction_df.columns else np.array([None] * len(transaction_df))

    def predict(
        self,
        lat: float,
        lon: float,
        prediction_date: datetime,
        community: Optional[str] = None,
        building_type: Optional[str] = None,
        building_age: Optional[int] = None,
        road_section: Optional[str] = None,
        ml_features: Optional[np.ndarray] = None,
        scopes: Optional[List[PredictionScope]] = None,
    ) -> Dict[PredictionScope, ScopePrediction]:
        """
        Generate predictions for all requested scopes.

        Args:
            lat: Target latitude
            lon: Target longitude
            prediction_date: Date for prediction (IMPORTANT: use this, not datetime.now())
            community: Target community name (optional)
            building_type: Target building type (optional)
            building_age: Target building age at prediction_date (optional)
            road_section: Target road section (optional)
            ml_features: Features for ML ensemble prediction (optional)
            scopes: List of scopes to predict (default: all)

        Returns:
            Dictionary mapping PredictionScope to ScopePrediction
        """
        if scopes is None:
            scopes = list(PredictionScope)

        predictions = {}

        for scope in scopes:
            try:
                if scope == PredictionScope.ML_ENSEMBLE:
                    pred = self._predict_ml_ensemble(ml_features, prediction_date)
                elif scope == PredictionScope.COMMUNITY:
                    pred = self._predict_community(
                        lat, lon, community, building_type, building_age, prediction_date
                    )
                elif scope == PredictionScope.ROAD_SECTION:
                    pred = self._predict_road_section(
                        lat, lon, road_section, building_type, building_age, prediction_date
                    )
                elif scope in SCOPE_CONFIGS:
                    pred = self._predict_radius(
                        lat, lon, building_type, building_age, prediction_date, scope
                    )
                else:
                    logger.warning(f"Unknown scope: {scope}")
                    continue

                predictions[scope] = pred

            except Exception as e:
                logger.warning(f"Failed to predict scope {scope}: {e}")
                predictions[scope] = self._create_empty_prediction(scope)

        return predictions

    def _predict_ml_ensemble(
        self,
        features: Optional[np.ndarray],
        prediction_date: datetime,
    ) -> ScopePrediction:
        """Predict using ML ensemble."""
        if self.ml_ensemble is None or features is None:
            return self._create_empty_prediction(PredictionScope.ML_ENSEMBLE)

        try:
            # Get prediction with uncertainty if available
            if hasattr(self.ml_ensemble, 'predict_with_details'):
                result = self.ml_ensemble.predict_with_details(features.reshape(1, -1))
                mean = float(result.ensemble[0])

                # Use CatBoost uncertainty if available
                if result.catboost_uncertainty:
                    std = float(result.catboost_uncertainty['std'][0])
                else:
                    # Estimate from model disagreement
                    preds = [result.xgboost[0], result.lightgbm[0], result.catboost[0]]
                    preds = [p for p in preds if not np.isnan(p)]
                    std = np.std(preds) if len(preds) > 1 else mean * 0.1
            else:
                mean = float(self.ml_ensemble.predict(features.reshape(1, -1))[0])
                std = mean * 0.1  # Fallback: 10% std

            # Confidence intervals
            ci_80 = (mean - 1.28 * std, mean + 1.28 * std)
            ci_90 = (mean - 1.645 * std, mean + 1.645 * std)

            return ScopePrediction(
                scope=PredictionScope.ML_ENSEMBLE,
                mean=mean,
                std=std,
                ci_80=ci_80,
                ci_90=ci_90,
                n_samples=len(self.transaction_df),
                n_eff=float('inf'),  # ML ensemble uses all data
                quality_grade="A",  # ML ensemble is always grade A
                temporal_span_days=365,
                method="ml_ensemble",
                comparable_count=0,
            )

        except Exception as e:
            logger.error(f"ML ensemble prediction failed: {e}")
            return self._create_empty_prediction(PredictionScope.ML_ENSEMBLE)

    def _predict_radius(
        self,
        lat: float,
        lon: float,
        building_type: Optional[str],
        building_age: Optional[int],
        prediction_date: datetime,
        scope: PredictionScope,
    ) -> ScopePrediction:
        """Predict using radius-based kernel regression."""
        config = SCOPE_CONFIGS[scope]
        radius_m = config["radius_m"]
        min_samples = config["min_samples"]

        # Calculate distances to all transactions
        distances = np.array([
            haversine_distance(lat, lon, self._lat[i], self._lon[i])
            for i in range(len(self._lat))
        ])

        # Filter to within radius
        mask = distances <= radius_m
        if np.sum(mask) < min_samples:
            return self._create_empty_prediction(scope)

        # Get filtered data
        filtered_prices = self._prices[mask]
        filtered_distances = distances[mask]
        filtered_dates = self._dates[mask]
        filtered_types = self._types[mask]
        filtered_ages = self._ages[mask]

        # Calculate days ago
        days_ago = np.array([
            (prediction_date - pd.Timestamp(d)).days if pd.notna(d) else 365
            for d in filtered_dates
        ])

        # Type matching
        same_types = np.array([
            bt == building_type if bt is not None and building_type is not None else False
            for bt in filtered_types
        ])

        # Compute kernel weights
        weights = self.kernel.compute_weights(
            distances=filtered_distances,
            days_ago=days_ago,
            target_age=building_age,
            comp_ages=filtered_ages,
            same_types=same_types,
            prediction_date=prediction_date,
        )

        # Nadaraya-Watson estimator
        return self._nadaraya_watson_estimate(
            prices=filtered_prices,
            weights=weights,
            dates=filtered_dates,
            scope=scope,
            prediction_date=prediction_date,
        )

    def _predict_community(
        self,
        lat: float,
        lon: float,
        community: Optional[str],
        building_type: Optional[str],
        building_age: Optional[int],
        prediction_date: datetime,
    ) -> ScopePrediction:
        """Predict using same-community transactions."""
        if community is None:
            return self._create_empty_prediction(PredictionScope.COMMUNITY)

        # Filter to same community
        mask = self._communities == community
        if np.sum(mask) < 3:
            return self._create_empty_prediction(PredictionScope.COMMUNITY)

        filtered_prices = self._prices[mask]
        filtered_dates = self._dates[mask]
        filtered_types = self._types[mask]
        filtered_ages = self._ages[mask]
        filtered_lat = self._lat[mask]
        filtered_lon = self._lon[mask]

        # Calculate distances (within community)
        distances = np.array([
            haversine_distance(lat, lon, filtered_lat[i], filtered_lon[i])
            for i in range(len(filtered_lat))
        ])

        # Calculate days ago
        days_ago = np.array([
            (prediction_date - pd.Timestamp(d)).days if pd.notna(d) else 365
            for d in filtered_dates
        ])

        # Type matching
        same_types = np.array([
            bt == building_type if bt is not None and building_type is not None else False
            for bt in filtered_types
        ])

        # Compute kernel weights (use smaller bandwidth for community)
        community_kernel = TemporallyAwareKernel(
            spatial_bandwidth=100.0,  # Tighter bandwidth within community
            temporal_half_life_days=self.kernel.temporal_half_life_days,
            age_bandwidth=self.kernel.age_bandwidth,
            type_weight=self.kernel.type_weight,
        )

        weights = community_kernel.compute_weights(
            distances=distances,
            days_ago=days_ago,
            target_age=building_age,
            comp_ages=filtered_ages,
            same_types=same_types,
            prediction_date=prediction_date,
        )

        return self._nadaraya_watson_estimate(
            prices=filtered_prices,
            weights=weights,
            dates=filtered_dates,
            scope=PredictionScope.COMMUNITY,
            prediction_date=prediction_date,
        )

    def _predict_road_section(
        self,
        lat: float,
        lon: float,
        road_section: Optional[str],
        building_type: Optional[str],
        building_age: Optional[int],
        prediction_date: datetime,
    ) -> ScopePrediction:
        """Predict using same road section transactions."""
        if road_section is None:
            return self._create_empty_prediction(PredictionScope.ROAD_SECTION)

        # Filter to same road section
        mask = self._roads == road_section
        if np.sum(mask) < 3:
            return self._create_empty_prediction(PredictionScope.ROAD_SECTION)

        filtered_prices = self._prices[mask]
        filtered_dates = self._dates[mask]
        filtered_types = self._types[mask]
        filtered_ages = self._ages[mask]
        filtered_lat = self._lat[mask]
        filtered_lon = self._lon[mask]

        # Calculate distances
        distances = np.array([
            haversine_distance(lat, lon, filtered_lat[i], filtered_lon[i])
            for i in range(len(filtered_lat))
        ])

        # Calculate days ago
        days_ago = np.array([
            (prediction_date - pd.Timestamp(d)).days if pd.notna(d) else 365
            for d in filtered_dates
        ])

        # Type matching
        same_types = np.array([
            bt == building_type if bt is not None and building_type is not None else False
            for bt in filtered_types
        ])

        # Compute weights
        weights = self.kernel.compute_weights(
            distances=distances,
            days_ago=days_ago,
            target_age=building_age,
            comp_ages=filtered_ages,
            same_types=same_types,
            prediction_date=prediction_date,
        )

        return self._nadaraya_watson_estimate(
            prices=filtered_prices,
            weights=weights,
            dates=filtered_dates,
            scope=PredictionScope.ROAD_SECTION,
            prediction_date=prediction_date,
        )

    def _nadaraya_watson_estimate(
        self,
        prices: np.ndarray,
        weights: np.ndarray,
        dates: np.ndarray,
        scope: PredictionScope,
        prediction_date: datetime,
    ) -> ScopePrediction:
        """
        Compute Nadaraya-Watson kernel estimate with confidence intervals.

        Point estimate: weighted average
        CI: Bootstrap for n_eff >= 15, t-distribution for smaller samples
        """
        if len(prices) == 0 or np.sum(weights) == 0:
            return self._create_empty_prediction(scope)

        # Point estimate
        mean = float(np.average(prices, weights=weights))

        # Weighted standard deviation
        weighted_var = np.average((prices - mean) ** 2, weights=weights)
        std = float(np.sqrt(weighted_var))

        # Kish effective sample size
        n_eff = kish_effective_n(weights)

        # Temporal span
        valid_dates = [d for d in dates if pd.notna(d)]
        if len(valid_dates) >= 2:
            date_range = (max(valid_dates) - min(valid_dates))
            if hasattr(date_range, 'days'):
                temporal_span = date_range.days
            else:
                temporal_span = int(date_range / np.timedelta64(1, 'D'))
        else:
            temporal_span = 0

        # Confidence intervals
        if n_eff >= 15:
            # Bootstrap CI for larger samples
            ci_80, ci_90 = self._bootstrap_ci(prices, weights)
            method = "kernel_bootstrap"
        else:
            # t-distribution CI for smaller samples
            ci_80, ci_90 = self._t_distribution_ci(mean, std, n_eff)
            method = "kernel_t"

        # Quality grade
        grade = quality_grade(n_eff, temporal_span)

        return ScopePrediction(
            scope=scope,
            mean=mean,
            std=std,
            ci_80=ci_80,
            ci_90=ci_90,
            n_samples=len(prices),
            n_eff=n_eff,
            quality_grade=grade,
            temporal_span_days=temporal_span,
            method=method,
            comparable_count=len(prices),
        )

    def _bootstrap_ci(
        self,
        prices: np.ndarray,
        weights: np.ndarray,
        n_bootstrap: int = 1000,
    ) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """Compute bootstrap confidence intervals."""
        n = len(prices)
        bootstrap_means = []

        # Normalize weights to probabilities
        probs = weights / np.sum(weights)

        for _ in range(n_bootstrap):
            # Weighted resampling
            indices = np.random.choice(n, size=n, replace=True, p=probs)
            bootstrap_mean = np.average(prices[indices], weights=weights[indices])
            bootstrap_means.append(bootstrap_mean)

        bootstrap_means = np.array(bootstrap_means)

        ci_80 = (float(np.percentile(bootstrap_means, 10)), float(np.percentile(bootstrap_means, 90)))
        ci_90 = (float(np.percentile(bootstrap_means, 5)), float(np.percentile(bootstrap_means, 95)))

        return ci_80, ci_90

    def _t_distribution_ci(
        self,
        mean: float,
        std: float,
        n_eff: float,
    ) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """Compute t-distribution confidence intervals for small samples."""
        if n_eff < 2:
            # Fallback for very small samples
            ci_80 = (mean - 2 * std, mean + 2 * std)
            ci_90 = (mean - 3 * std, mean + 3 * std)
            return ci_80, ci_90

        try:
            from scipy import stats
            df = max(1, n_eff - 1)

            t_80 = stats.t.ppf(0.90, df)
            t_90 = stats.t.ppf(0.95, df)

            se = std / math.sqrt(n_eff)

            ci_80 = (mean - t_80 * se, mean + t_80 * se)
            ci_90 = (mean - t_90 * se, mean + t_90 * se)
        except ImportError:
            # Fallback without scipy
            ci_80 = (mean - 1.28 * std, mean + 1.28 * std)
            ci_90 = (mean - 1.645 * std, mean + 1.645 * std)

        return ci_80, ci_90

    def _create_empty_prediction(self, scope: PredictionScope) -> ScopePrediction:
        """Create empty prediction for insufficient data."""
        return ScopePrediction(
            scope=scope,
            mean=float('nan'),
            std=float('nan'),
            ci_80=(float('nan'), float('nan')),
            ci_90=(float('nan'), float('nan')),
            n_samples=0,
            n_eff=0,
            quality_grade="D",
            temporal_span_days=0,
            method="none",
            comparable_count=0,
        )

    def get_comparables(
        self,
        lat: float,
        lon: float,
        prediction_date: datetime,
        scope: PredictionScope,
        limit: int = 10,
    ) -> List[ComparableTransaction]:
        """
        Get comparable transactions for a scope.

        Args:
            lat: Target latitude
            lon: Target longitude
            prediction_date: Prediction date
            scope: Prediction scope
            limit: Maximum comparables to return

        Returns:
            List of ComparableTransaction sorted by weight
        """
        # Get scope config
        if scope not in SCOPE_CONFIGS:
            return []

        config = SCOPE_CONFIGS[scope]
        radius_m = config.get("radius_m", 500)

        # Calculate distances
        distances = np.array([
            haversine_distance(lat, lon, self._lat[i], self._lon[i])
            for i in range(len(self._lat))
        ])

        # Filter by radius
        mask = distances <= radius_m
        indices = np.where(mask)[0]

        if len(indices) == 0:
            return []

        # Calculate weights
        filtered_distances = distances[indices]
        days_ago = np.array([
            (prediction_date - pd.Timestamp(self._dates[i])).days if pd.notna(self._dates[i]) else 365
            for i in indices
        ])

        weights = self.kernel.compute_weights(
            distances=filtered_distances,
            days_ago=days_ago,
            target_age=None,
            comp_ages=self._ages[indices],
            same_types=np.zeros(len(indices), dtype=bool),
            prediction_date=prediction_date,
        )

        # Create comparables
        comparables = []
        for i, idx in enumerate(indices):
            comparables.append(ComparableTransaction(
                transaction_id=str(idx),
                price_per_ping=float(self._prices[idx]),
                distance_m=float(filtered_distances[i]),
                days_ago=int(days_ago[i]),
                weight=float(weights[i]),
                similarity_score=float(weights[i] / max(weights)) if max(weights) > 0 else 0,
                community=str(self._communities[idx]) if self._communities[idx] else "",
                building_age=int(self._ages[idx]) if self._ages[idx] else None,
            ))

        # Sort by weight descending
        comparables.sort(key=lambda x: x.weight, reverse=True)

        return comparables[:limit]


# Import pandas here to avoid circular import issues
try:
    import pandas as pd
except ImportError:
    pd = None
    logger.warning("pandas not available, some features may not work")
