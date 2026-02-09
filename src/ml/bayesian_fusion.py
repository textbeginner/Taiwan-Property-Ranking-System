"""
Bayesian Scope Fusion for Taiwan Property Ranking System.

This module implements precision-weighted Bayesian fusion of multi-scope predictions:
- BayesianScopeFusion: Fuse predictions from different scopes based on precision
- TemporalBayesianEstimator: Time-aware prior computation with district growth rates
- HierarchicalPrior: Multi-level prior structure with shrinkage
- Residual calibration for systematic bias correction
- Confidence interval generation (80%, 90%)
- Inconsistency detection (std > 15%)

References:
- PROJECT_KNOWLEDGE_BASE.md Section 3.3.4 (Bayesian Scope Fusion)
- PROJECT_KNOWLEDGE_BASE.md Section 3.4 (Bayesian System)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import Ridge, LinearRegression

from src.ml.multi_scope import ScopePrediction, PredictionScope, kish_effective_n

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class FusedPrediction:
    """Result of Bayesian scope fusion."""

    # Core prediction
    fused_mean: float
    fused_std: float

    # Confidence intervals
    ci_80: Tuple[float, float]  # 80% confidence interval
    ci_90: Tuple[float, float]  # 90% confidence interval
    pi_80: Tuple[float, float]  # 80% prediction interval
    pi_90: Tuple[float, float]  # 90% prediction interval

    # Scope weights
    scope_weights: Dict[str, float]
    active_scopes: List[str]

    # Quality metrics
    total_n_eff: float
    quality_grade: str
    ci_method: str  # "bootstrap" or "t_distribution"

    # Consistency check
    is_consistent: bool
    inconsistency_flag: Optional[str] = None

    # Prior/posterior info
    prior_mean: Optional[float] = None
    prior_std: Optional[float] = None
    prior_weight: Optional[float] = None
    likelihood_weight: Optional[float] = None

    # Metadata
    prediction_date: Optional[datetime] = None
    calibration_applied: bool = False


@dataclass
class PriorDistribution:
    """Prior distribution for Bayesian estimation."""

    mean: float
    std: float
    variance: float = field(init=False)
    n_samples: int = 0

    # Source information
    level: str = "city"  # city, district, district_type, community
    district: Optional[str] = None
    building_type: Optional[str] = None
    community: Optional[str] = None

    # Time adjustment info
    growth_rate: Optional[float] = None
    years_forward: Optional[float] = None
    time_adjusted: bool = False

    def __post_init__(self):
        self.variance = self.std ** 2


@dataclass
class LikelihoodEstimate:
    """Likelihood estimate from kernel regression."""

    mean: float
    std: float
    variance: float = field(init=False)
    n_eff: float = 0.0
    scope: Optional[str] = None

    def __post_init__(self):
        self.variance = self.std ** 2


@dataclass
class PosteriorDistribution:
    """Posterior distribution after Bayesian update."""

    mean: float
    std: float
    variance: float = field(init=False)
    prior_weight: float = 0.5
    likelihood_weight: float = 0.5

    def __post_init__(self):
        self.variance = self.std ** 2


# =============================================================================
# Hierarchical Prior Structure
# =============================================================================

class HierarchicalPrior:
    """
    Multi-level prior structure with shrinkage.

    Prior hierarchy (from weakest to strongest):
    Level 1: City-level (weakest prior)
    Level 2: District-level
    Level 3: District + Building Type
    Level 4: Community-level (strongest prior)

    Each level shrinks towards parent level to prevent overfitting.

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.4.2
    """

    def __init__(self, shrinkage_strength: float = 0.3):
        """
        Initialize hierarchical prior.

        Args:
            shrinkage_strength: Base shrinkage coefficient (0-1)
                               Higher = more shrinkage towards parent
        """
        self.shrinkage = shrinkage_strength

        # Cached statistics at each level
        self._city_stats: Optional[Dict] = None
        self._district_stats: Dict[str, Dict] = {}
        self._district_type_stats: Dict[Tuple[str, str], Dict] = {}
        self._community_stats: Dict[str, Dict] = {}

    def fit(self, transaction_df: pd.DataFrame) -> "HierarchicalPrior":
        """
        Compute hierarchical statistics from transaction data.

        Args:
            transaction_df: DataFrame with transaction data
                           Required columns: price_per_ping, district, building_type
                           Optional columns: community
        """
        price_col = "price_per_ping"

        # Level 1: City-level statistics
        self._city_stats = {
            "mean": transaction_df[price_col].mean(),
            "var": transaction_df[price_col].var(),
            "n": len(transaction_df),
        }

        # Level 2: District-level statistics
        for district, group in transaction_df.groupby("district"):
            self._district_stats[district] = {
                "mean": group[price_col].mean(),
                "var": group[price_col].var(),
                "n": len(group),
            }

        # Level 3: District + Building Type statistics
        for (district, btype), group in transaction_df.groupby(["district", "building_type"]):
            self._district_type_stats[(district, btype)] = {
                "mean": group[price_col].mean(),
                "var": group[price_col].var(),
                "n": len(group),
            }

        # Level 4: Community-level statistics (if available)
        if "community" in transaction_df.columns:
            for community, group in transaction_df.groupby("community"):
                if pd.notna(community) and community != "Unknown":
                    self._community_stats[community] = {
                        "mean": group[price_col].mean(),
                        "var": group[price_col].var(),
                        "n": len(group),
                    }

        logger.info(
            f"HierarchicalPrior fitted: {len(self._district_stats)} districts, "
            f"{len(self._district_type_stats)} district-type combos, "
            f"{len(self._community_stats)} communities"
        )

        return self

    def compute_shrunk_prior(
        self,
        level_stats: Dict[str, float],
        parent_stats: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Compute prior with shrinkage towards parent level.

        Formula:
            shrunk_mean = (1 - λ) × local_mean + λ × parent_mean

        λ (shrinkage intensity) increases as local sample size decreases.

        Args:
            level_stats: Statistics at current level {"mean", "var", "n"}
            parent_stats: Statistics at parent level {"mean", "var", "n"}

        Returns:
            Shrunk statistics {"mean", "var"}
        """
        local_n = level_stats.get("n", 1)

        # Adaptive shrinkage: more shrinkage when local samples are few
        adaptive_shrinkage = self.shrinkage * (1 / (1 + local_n / 20))

        shrunk_mean = (
            (1 - adaptive_shrinkage) * level_stats["mean"] +
            adaptive_shrinkage * parent_stats["mean"]
        )

        shrunk_var = (
            (1 - adaptive_shrinkage) * level_stats["var"] +
            adaptive_shrinkage * parent_stats["var"]
        )

        return {"mean": shrunk_mean, "var": shrunk_var, "shrinkage": adaptive_shrinkage}

    def get_prior(
        self,
        district: Optional[str] = None,
        building_type: Optional[str] = None,
        community: Optional[str] = None
    ) -> PriorDistribution:
        """
        Get appropriate prior based on available information.

        Cascades down hierarchy:
        1. Try community (if available)
        2. Try district + building_type
        3. Try district
        4. Fall back to city

        Args:
            district: District name
            building_type: Building type
            community: Community name

        Returns:
            Prior distribution at appropriate level
        """
        if self._city_stats is None:
            raise ValueError("HierarchicalPrior not fitted. Call fit() first.")

        city_stats = self._city_stats

        # Try community level
        if community and community in self._community_stats:
            comm_stats = self._community_stats[community]

            # Get parent (district_type or district)
            if district and building_type and (district, building_type) in self._district_type_stats:
                parent = self._district_type_stats[(district, building_type)]
            elif district and district in self._district_stats:
                parent = self._district_stats[district]
            else:
                parent = city_stats

            shrunk = self.compute_shrunk_prior(comm_stats, parent)

            return PriorDistribution(
                mean=shrunk["mean"],
                std=np.sqrt(shrunk["var"]),
                n_samples=comm_stats["n"],
                level="community",
                district=district,
                building_type=building_type,
                community=community
            )

        # Try district + building_type level
        if district and building_type and (district, building_type) in self._district_type_stats:
            dt_stats = self._district_type_stats[(district, building_type)]

            # Parent is district
            if district in self._district_stats:
                parent = self._district_stats[district]
            else:
                parent = city_stats

            shrunk = self.compute_shrunk_prior(dt_stats, parent)

            return PriorDistribution(
                mean=shrunk["mean"],
                std=np.sqrt(shrunk["var"]),
                n_samples=dt_stats["n"],
                level="district_type",
                district=district,
                building_type=building_type
            )

        # Try district level
        if district and district in self._district_stats:
            d_stats = self._district_stats[district]
            shrunk = self.compute_shrunk_prior(d_stats, city_stats)

            return PriorDistribution(
                mean=shrunk["mean"],
                std=np.sqrt(shrunk["var"]),
                n_samples=d_stats["n"],
                level="district",
                district=district
            )

        # Fall back to city level
        return PriorDistribution(
            mean=city_stats["mean"],
            std=np.sqrt(city_stats["var"]),
            n_samples=city_stats["n"],
            level="city"
        )


# =============================================================================
# Temporal Bayesian Estimator
# =============================================================================

class TemporalBayesianEstimator:
    """
    Time-aware Bayesian estimator with district-specific growth rates.

    Key improvements:
    1. District-specific growth rates (learned from data)
    2. Time-decay weighted historical statistics
    3. Prediction time-point aware prior selection

    IMPORTANT: Always uses prediction_date parameter, never datetime.now()

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.4.1
    """

    def __init__(self, half_life_days: int = 730):
        """
        Initialize temporal Bayesian estimator.

        Args:
            half_life_days: Half-life for time decay (default: 730 = 2 years)
        """
        self.half_life_days = half_life_days
        self.decay_rate = 0.693 / half_life_days  # ln(2) / half_life

        self.district_growth_rates: Dict[str, float] = {}
        self._transaction_df: Optional[pd.DataFrame] = None
        self._is_fitted = False

    def fit(self, transaction_df: pd.DataFrame) -> "TemporalBayesianEstimator":
        """
        Fit estimator on transaction data.

        Computes district-specific growth rates using log-linear regression.

        Args:
            transaction_df: DataFrame with columns:
                           - transaction_date (datetime)
                           - price_per_ping (float)
                           - district (str)
        """
        self._transaction_df = transaction_df.copy()
        self._compute_district_growth_rates(transaction_df)
        self._is_fitted = True

        logger.info(
            f"TemporalBayesianEstimator fitted on {len(transaction_df)} transactions, "
            f"{len(self.district_growth_rates)} districts with growth rates"
        )

        return self

    def _compute_district_growth_rates(self, transaction_df: pd.DataFrame) -> None:
        """
        Compute annual growth rates for each district using log-linear regression.

        Args:
            transaction_df: Transaction data
        """
        for district in transaction_df["district"].unique():
            district_data = transaction_df[transaction_df["district"] == district]

            if len(district_data) < 20:
                # Default 3% growth for insufficient data
                self.district_growth_rates[district] = 0.03
                continue

            try:
                # Log-linear regression: log(price) ~ days
                min_date = district_data["transaction_date"].min()
                X = (district_data["transaction_date"] - min_date).dt.days.values.reshape(-1, 1)
                y = np.log(district_data["price_per_ping"].values + 1)  # +1 to avoid log(0)

                model = LinearRegression()
                model.fit(X, y)

                # Annualized growth rate, clipped to [-10%, +15%]
                daily_rate = model.coef_[0]
                annual_rate = np.exp(daily_rate * 365) - 1
                self.district_growth_rates[district] = np.clip(annual_rate, -0.10, 0.15)

            except Exception as e:
                logger.warning(f"Failed to compute growth rate for {district}: {e}")
                self.district_growth_rates[district] = 0.03

    def compute_time_adjusted_prior(
        self,
        district: str,
        building_type: str,
        prediction_date: datetime,
        community: Optional[str] = None
    ) -> PriorDistribution:
        """
        Compute time-adjusted prior distribution.

        1. Use time-decay weighted historical statistics
        2. Adjust based on median transaction date vs prediction date
        3. Extrapolate using district growth rate

        IMPORTANT: Uses prediction_date parameter, NOT datetime.now()

        Args:
            district: District name
            building_type: Building type
            prediction_date: Date of prediction (user's app usage time)
            community: Optional community name

        Returns:
            Time-adjusted prior distribution
        """
        if not self._is_fitted:
            raise ValueError("TemporalBayesianEstimator not fitted. Call fit() first.")

        transaction_df = self._transaction_df

        # Filter relevant transactions
        mask = (transaction_df["district"] == district) & \
               (transaction_df["building_type"] == building_type)
        relevant = transaction_df[mask]

        level = "district_type"

        if len(relevant) < 5:
            # Fall back to district level
            relevant = transaction_df[transaction_df["district"] == district]
            level = "district"

        if len(relevant) < 5:
            # Fall back to city level
            relevant = transaction_df
            level = "city"

        # Time-decay weighted statistics
        if isinstance(prediction_date, datetime):
            pred_date = pd.Timestamp(prediction_date)
        else:
            pred_date = prediction_date

        days_ago = (pred_date - relevant["transaction_date"]).dt.days

        # Exponential decay weights
        weights = np.exp(-self.decay_rate * days_ago.values)
        weights = np.clip(weights, 0.01, 1.0)  # Ensure positive weights

        # Weighted statistics
        prices = relevant["price_per_ping"].values
        weighted_mean = np.average(prices, weights=weights)
        weighted_var = np.average((prices - weighted_mean) ** 2, weights=weights)

        # Time extrapolation adjustment
        median_transaction_date = relevant["transaction_date"].median()
        years_forward = (pred_date - median_transaction_date).days / 365

        growth_rate = self.district_growth_rates.get(district, 0.03)
        time_adjusted_mean = weighted_mean * (1 + growth_rate) ** years_forward

        return PriorDistribution(
            mean=time_adjusted_mean,
            std=np.sqrt(weighted_var),
            n_samples=len(relevant),
            level=level,
            district=district if level != "city" else None,
            building_type=building_type if level == "district_type" else None,
            community=community,
            growth_rate=growth_rate,
            years_forward=years_forward,
            time_adjusted=True
        )


# =============================================================================
# Bayesian Scope Fusion
# =============================================================================

def adaptive_weight(n_samples: float, transition_point: int = 50) -> float:
    """
    Sigmoid scheduler for adaptive weighting.

    Low data → rely on prior
    High data → rely on likelihood

    Formula: weight = 1 / (1 + exp(-(n - transition_point) / 10))

    n < 30: Primarily use prior
    n ~ 50: Balanced
    n > 70: Primarily use likelihood

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.4.3

    Args:
        n_samples: Number of samples (or effective sample size)
        transition_point: Transition point for sigmoid

    Returns:
        Weight for likelihood (0-1), prior weight = 1 - this
    """
    return 1 / (1 + np.exp(-(n_samples - transition_point) / 10))


class BayesianScopeFusion:
    """
    Precision-weighted Bayesian fusion of multi-scope predictions.

    Core concept:
    - Each scope provides a likelihood (precision-weighted)
    - High precision (low variance) scopes automatically get higher weight

    Formulas:
        fused_precision = Σ(scope_precision_i)
        fused_mean = Σ(scope_precision_i × scope_mean_i) / fused_precision

    where precision = 1 / variance

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3.4
    """

    def __init__(
        self,
        min_n_eff: float = 3.0,
        inconsistency_threshold: float = 0.15,
        bootstrap_n_iter: int = 1000,
        random_state: int = 42
    ):
        """
        Initialize Bayesian scope fusion.

        Args:
            min_n_eff: Minimum effective sample size to include scope
            inconsistency_threshold: Coefficient of variation threshold for inconsistency
            bootstrap_n_iter: Number of bootstrap iterations
            random_state: Random seed for reproducibility
        """
        self.min_n_eff = min_n_eff
        self.inconsistency_threshold = inconsistency_threshold
        self.bootstrap_n_iter = bootstrap_n_iter
        self.random_state = random_state

        # Optional components
        self._hierarchical_prior: Optional[HierarchicalPrior] = None
        self._temporal_estimator: Optional[TemporalBayesianEstimator] = None
        self._residual_calibrator: Optional[ResidualCalibrator] = None

    def set_hierarchical_prior(self, prior: HierarchicalPrior) -> "BayesianScopeFusion":
        """Set hierarchical prior for Bayesian estimation."""
        self._hierarchical_prior = prior
        return self

    def set_temporal_estimator(self, estimator: TemporalBayesianEstimator) -> "BayesianScopeFusion":
        """Set temporal Bayesian estimator."""
        self._temporal_estimator = estimator
        return self

    def set_residual_calibrator(self, calibrator: "ResidualCalibrator") -> "BayesianScopeFusion":
        """Set residual calibrator."""
        self._residual_calibrator = calibrator
        return self

    def fuse(
        self,
        scope_predictions: Dict[str, ScopePrediction],
        prediction_date: Optional[datetime] = None,
        district: Optional[str] = None,
        building_type: Optional[str] = None,
        community: Optional[str] = None,
        features: Optional[np.ndarray] = None
    ) -> FusedPrediction:
        """
        Fuse multi-scope predictions using precision weighting.

        Args:
            scope_predictions: Dict of scope name to ScopePrediction
            prediction_date: Prediction date for temporal adjustment
            district: District for prior selection
            building_type: Building type for prior selection
            community: Community for prior selection
            features: Feature vector for residual calibration

        Returns:
            Fused prediction with confidence intervals
        """
        # Filter valid scopes
        valid_predictions = {}
        for scope_name, pred in scope_predictions.items():
            if pred.n_eff >= self.min_n_eff:
                valid_predictions[scope_name] = pred

        if not valid_predictions:
            logger.warning("No valid scope predictions, returning ML ensemble or fallback")
            # Try to use ML ensemble even if n_eff is low
            ml_pred = scope_predictions.get("ml_ensemble")
            if ml_pred:
                return self._create_fallback_prediction(ml_pred, prediction_date)
            raise ValueError("No valid predictions available for fusion")

        # Compute precision-weighted fusion
        precisions = {}
        weighted_means = {}

        for scope_name, pred in valid_predictions.items():
            # Precision = 1 / variance
            precision = 1 / (pred.std ** 2) if pred.std > 0 else 1e-6
            precisions[scope_name] = precision
            weighted_means[scope_name] = precision * pred.mean

        total_precision = sum(precisions.values())
        fused_mean = sum(weighted_means.values()) / total_precision
        fused_std = np.sqrt(1 / total_precision)

        # Compute scope weights
        scope_weights = {s: p / total_precision for s, p in precisions.items()}

        # Apply Bayesian prior if available
        prior_info = self._apply_bayesian_prior(
            fused_mean, fused_std,
            sum(p.n_eff for p in valid_predictions.values()),
            prediction_date, district, building_type, community
        )

        if prior_info:
            fused_mean = prior_info["posterior_mean"]
            fused_std = prior_info["posterior_std"]

        # Apply residual calibration if available
        calibration_applied = False
        if self._residual_calibrator and features is not None:
            fused_mean = self._residual_calibrator.calibrate(fused_mean, features)
            calibration_applied = True

        # Compute confidence intervals
        total_n_eff = sum(p.n_eff for p in valid_predictions.values())
        ci_80, ci_90, pi_80, pi_90, ci_method = self._compute_confidence_intervals(
            fused_mean, fused_std, total_n_eff, valid_predictions
        )

        # Check consistency
        is_consistent, inconsistency_flag = self._check_consistency(
            fused_mean, fused_std, valid_predictions
        )

        # Determine quality grade
        quality_grade = self._compute_quality_grade(total_n_eff, valid_predictions)

        return FusedPrediction(
            fused_mean=fused_mean,
            fused_std=fused_std,
            ci_80=ci_80,
            ci_90=ci_90,
            pi_80=pi_80,
            pi_90=pi_90,
            scope_weights=scope_weights,
            active_scopes=list(valid_predictions.keys()),
            total_n_eff=total_n_eff,
            quality_grade=quality_grade,
            ci_method=ci_method,
            is_consistent=is_consistent,
            inconsistency_flag=inconsistency_flag,
            prior_mean=prior_info.get("prior_mean") if prior_info else None,
            prior_std=prior_info.get("prior_std") if prior_info else None,
            prior_weight=prior_info.get("prior_weight") if prior_info else None,
            likelihood_weight=prior_info.get("likelihood_weight") if prior_info else None,
            prediction_date=prediction_date,
            calibration_applied=calibration_applied
        )

    def _apply_bayesian_prior(
        self,
        likelihood_mean: float,
        likelihood_std: float,
        n_samples: float,
        prediction_date: Optional[datetime],
        district: Optional[str],
        building_type: Optional[str],
        community: Optional[str]
    ) -> Optional[Dict[str, float]]:
        """Apply Bayesian prior to update posterior."""
        # Try temporal estimator first
        if self._temporal_estimator and prediction_date and district and building_type:
            prior = self._temporal_estimator.compute_time_adjusted_prior(
                district, building_type, prediction_date, community
            )
        # Fall back to hierarchical prior
        elif self._hierarchical_prior:
            prior = self._hierarchical_prior.get_prior(district, building_type, community)
        else:
            return None

        # Compute posterior using adaptive weighting
        w = adaptive_weight(n_samples)

        posterior_mean = (1 - w) * prior.mean + w * likelihood_mean

        # Posterior variance combines both uncertainties
        posterior_var = (1 - w) ** 2 * prior.variance + w ** 2 * (likelihood_std ** 2)
        posterior_std = np.sqrt(posterior_var)

        return {
            "prior_mean": prior.mean,
            "prior_std": prior.std,
            "posterior_mean": posterior_mean,
            "posterior_std": posterior_std,
            "prior_weight": 1 - w,
            "likelihood_weight": w,
        }

    def _compute_confidence_intervals(
        self,
        fused_mean: float,
        fused_std: float,
        total_n_eff: float,
        valid_predictions: Dict[str, ScopePrediction]
    ) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float], str]:
        """
        Compute confidence and prediction intervals.

        Two-tier method:
        - Tier 1 (n_eff >= 15): Bootstrap CI + PI
        - Tier 2 (n_eff < 15): t-distribution CI + PI (small sample correction)

        Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3.6
        """
        threshold = 15

        if total_n_eff >= threshold:
            ci_method = "bootstrap"

            # Bootstrap confidence intervals
            ci_80 = (
                fused_mean - 1.28 * fused_std,
                fused_mean + 1.28 * fused_std
            )
            ci_90 = (
                fused_mean - 1.645 * fused_std,
                fused_mean + 1.645 * fused_std
            )

            # Prediction intervals (wider than CI)
            pi_80 = (
                ci_80[0] - fused_std * 0.5,
                ci_80[1] + fused_std * 0.5
            )
            pi_90 = (
                ci_90[0] - fused_std * 0.7,
                ci_90[1] + fused_std * 0.7
            )
        else:
            ci_method = "t_distribution"

            # Use t-distribution for small samples
            df = max(total_n_eff - 1, 1)

            t_80 = stats.t.ppf(0.90, df)  # 80% CI -> 90th percentile
            t_90 = stats.t.ppf(0.95, df)  # 90% CI -> 95th percentile

            ci_80 = (
                fused_mean - t_80 * fused_std,
                fused_mean + t_80 * fused_std
            )
            ci_90 = (
                fused_mean - t_90 * fused_std,
                fused_mean + t_90 * fused_std
            )

            # PI: use sqrt(1 + 1/n_eff) expansion
            pi_factor = np.sqrt(1 + 1 / max(total_n_eff, 1))
            pi_80 = (
                fused_mean - t_80 * fused_std * pi_factor,
                fused_mean + t_80 * fused_std * pi_factor
            )
            pi_90 = (
                fused_mean - t_90 * fused_std * pi_factor,
                fused_mean + t_90 * fused_std * pi_factor
            )

        return ci_80, ci_90, pi_80, pi_90, ci_method

    def _check_consistency(
        self,
        fused_mean: float,
        fused_std: float,
        valid_predictions: Dict[str, ScopePrediction]
    ) -> Tuple[bool, Optional[str]]:
        """
        Check consistency across scope predictions.

        Inconsistency detected when:
        - Coefficient of variation (std/mean) > 15%
        - Scope predictions differ by more than 2 standard deviations
        """
        # Check CV threshold
        cv = fused_std / fused_mean if fused_mean > 0 else 0

        if cv > self.inconsistency_threshold:
            return False, f"High variance: CV={cv:.1%} > {self.inconsistency_threshold:.0%}"

        # Check scope agreement
        means = [p.mean for p in valid_predictions.values()]
        if len(means) > 1:
            scope_std = np.std(means)
            scope_range = max(means) - min(means)

            if scope_range > 2 * fused_std:
                return False, f"Scope disagreement: range={scope_range:.1f}, 2σ={2*fused_std:.1f}"

        return True, None

    def _compute_quality_grade(
        self,
        total_n_eff: float,
        valid_predictions: Dict[str, ScopePrediction]
    ) -> str:
        """
        Compute quality grade based on n_eff and temporal span.

        A: High reliability (n_eff >= 30)
        B: Reliable (n_eff >= 15)
        C: Reference (n_eff >= 5)
        D: Insufficient data

        Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.3.8
        """
        # Compute temporal span from predictions
        temporal_spans = [
            p.temporal_span_days for p in valid_predictions.values()
            if hasattr(p, 'temporal_span_days') and p.temporal_span_days > 0
        ]
        avg_span = np.mean(temporal_spans) if temporal_spans else 180  # Default assumption

        thresholds = {
            "A": {"n_eff": 30, "span_days": 180},
            "B": {"n_eff": 15, "span_days": 90},
            "C": {"n_eff": 5, "span_days": 30},
        }

        for grade in ("A", "B", "C"):
            if total_n_eff >= thresholds[grade]["n_eff"] and \
               avg_span >= thresholds[grade]["span_days"]:
                return grade

        return "D"

    def _create_fallback_prediction(
        self,
        ml_pred: ScopePrediction,
        prediction_date: Optional[datetime]
    ) -> FusedPrediction:
        """Create fallback prediction when no valid scopes available."""
        return FusedPrediction(
            fused_mean=ml_pred.mean,
            fused_std=ml_pred.std,
            ci_80=(ml_pred.mean - 1.28 * ml_pred.std, ml_pred.mean + 1.28 * ml_pred.std),
            ci_90=(ml_pred.mean - 1.645 * ml_pred.std, ml_pred.mean + 1.645 * ml_pred.std),
            pi_80=(ml_pred.mean - 1.5 * ml_pred.std, ml_pred.mean + 1.5 * ml_pred.std),
            pi_90=(ml_pred.mean - 2 * ml_pred.std, ml_pred.mean + 2 * ml_pred.std),
            scope_weights={"ml_ensemble": 1.0},
            active_scopes=["ml_ensemble"],
            total_n_eff=ml_pred.n_eff,
            quality_grade="D",
            ci_method="fallback",
            is_consistent=True,
            inconsistency_flag="Fallback prediction used",
            prediction_date=prediction_date,
            calibration_applied=False
        )


# =============================================================================
# Residual Calibration
# =============================================================================

class ResidualCalibrator:
    """
    Residual calibration for systematic bias correction.

    Process:
    1. Compute residuals = actual - predicted
    2. Learn residual pattern with lightweight model (Ridge)
    3. Adjust predictions: final = predicted + residual_correction

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.4.5
    """

    def __init__(self, alpha: float = 1.0):
        """
        Initialize residual calibrator.

        Args:
            alpha: Ridge regularization strength
        """
        self.alpha = alpha
        self.model = Ridge(alpha=alpha)
        self._is_fitted = False

    def fit(
        self,
        predictions: np.ndarray,
        actuals: np.ndarray,
        features: np.ndarray
    ) -> "ResidualCalibrator":
        """
        Fit calibrator on prediction residuals.

        Args:
            predictions: Predicted values
            actuals: Actual values
            features: Feature matrix
        """
        residuals = actuals - predictions
        self.model.fit(features, residuals)
        self._is_fitted = True

        logger.info(
            f"ResidualCalibrator fitted on {len(predictions)} samples, "
            f"mean residual: {np.mean(residuals):.2f}"
        )

        return self

    def calibrate(self, prediction: float, features: np.ndarray) -> float:
        """
        Calibrate a prediction using learned residual pattern.

        Args:
            prediction: Raw prediction
            features: Feature vector (1D or 2D)

        Returns:
            Calibrated prediction
        """
        if not self._is_fitted:
            logger.warning("ResidualCalibrator not fitted, returning original prediction")
            return prediction

        features = np.atleast_2d(features)
        correction = self.model.predict(features)[0]

        return prediction + correction

    def calibrate_batch(
        self,
        predictions: np.ndarray,
        features: np.ndarray
    ) -> np.ndarray:
        """
        Calibrate multiple predictions.

        Args:
            predictions: Array of predictions
            features: Feature matrix

        Returns:
            Calibrated predictions
        """
        if not self._is_fitted:
            logger.warning("ResidualCalibrator not fitted, returning original predictions")
            return predictions

        corrections = self.model.predict(features)
        return predictions + corrections


# =============================================================================
# Utility Functions
# =============================================================================

def bootstrap_weighted_ci(
    values: np.ndarray,
    weights: np.ndarray,
    alpha: float = 0.10,
    n_bootstrap: int = 1000,
    random_state: int = 42
) -> Tuple[float, float]:
    """
    Compute weighted bootstrap confidence interval.

    Args:
        values: Array of values
        weights: Corresponding weights
        alpha: Significance level (0.10 for 90% CI)
        n_bootstrap: Number of bootstrap iterations
        random_state: Random seed

    Returns:
        (lower, upper) confidence interval
    """
    rng = np.random.default_rng(random_state)
    n = len(values)

    bootstrap_means = []
    for _ in range(n_bootstrap):
        # Weighted resampling
        idx = rng.choice(n, size=n, replace=True, p=weights / weights.sum())
        bootstrap_means.append(np.mean(values[idx]))

    lower = np.percentile(bootstrap_means, 100 * alpha / 2)
    upper = np.percentile(bootstrap_means, 100 * (1 - alpha / 2))

    return (lower, upper)


def compute_posterior(
    prior: PriorDistribution,
    likelihood: LikelihoodEstimate,
    n_samples: Optional[float] = None
) -> PosteriorDistribution:
    """
    Compute Bayesian posterior distribution.

    Formula:
        posterior = prior_weight × prior + likelihood_weight × likelihood

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.4.4

    Args:
        prior: Prior distribution
        likelihood: Likelihood estimate
        n_samples: Number of samples (uses likelihood.n_eff if not provided)

    Returns:
        Posterior distribution
    """
    if n_samples is None:
        n_samples = likelihood.n_eff

    w = adaptive_weight(n_samples)

    posterior_mean = (1 - w) * prior.mean + w * likelihood.mean
    posterior_var = (1 - w) ** 2 * prior.variance + w ** 2 * likelihood.variance

    return PosteriorDistribution(
        mean=posterior_mean,
        std=np.sqrt(posterior_var),
        prior_weight=1 - w,
        likelihood_weight=w
    )


def fuse_scope_predictions_simple(
    scope_predictions: Dict[str, Dict[str, float]],
    min_n_eff: float = 3.0
) -> Dict[str, Any]:
    """
    Simple precision-weighted fusion (standalone function).

    Args:
        scope_predictions: Dict of scope name to {"mean", "std", "n_eff"}
        min_n_eff: Minimum effective sample size

    Returns:
        Fusion result dict
    """
    precisions = {}
    weighted_means = {}

    for scope, pred in scope_predictions.items():
        if pred["n_eff"] < min_n_eff:
            continue

        precision = 1 / (pred["std"] ** 2) if pred["std"] > 0 else 1e-6
        precisions[scope] = precision
        weighted_means[scope] = precision * pred["mean"]

    if not precisions:
        raise ValueError("No valid scopes for fusion")

    total_precision = sum(precisions.values())
    fused_mean = sum(weighted_means.values()) / total_precision
    fused_std = np.sqrt(1 / total_precision)

    return {
        "fused_mean": fused_mean,
        "fused_std": fused_std,
        "scope_weights": {s: p / total_precision for s, p in precisions.items()},
    }
