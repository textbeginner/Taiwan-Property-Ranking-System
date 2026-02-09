"""
ML Pipeline Orchestration for Taiwan Property Ranking System.

This module provides the complete ML pipeline for property price prediction:
- MLPipeline: Main orchestration class
- BatchPredictionJob: Batch processing with progress tracking
- PredictionResult: Comprehensive prediction output
- Incremental update support
- SQLite-based prediction caching
- Quality grade assignment (A/B/C/D)
- Performance optimization for batch predictions

Target: < 5 minutes for 5,000 properties

Reference: PROJECT_KNOWLEDGE_BASE.md, TO_DO_LIST.md D1.5
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import joblib

from src.ml.features import FeatureEngineer, MLFeatureSet, compute_ml_features
from src.ml.ensemble import StackingEnsemble, EnsemblePrediction
from src.ml.multi_scope import (
    MultiScopeEstimator,
    PredictionScope,
    ScopePrediction,
    quality_grade,
)
from src.ml.bayesian_fusion import (
    BayesianScopeFusion,
    FusedPrediction,
    HierarchicalPrior,
    TemporalBayesianEstimator,
    ResidualCalibrator,
)

logger = logging.getLogger(__name__)

# Constants
PING_TO_SQM = 3.30579
WAN = 10000

# Quality grade thresholds
QUALITY_THRESHOLDS = {
    "A": {"n_eff": 30, "span_days": 180},
    "B": {"n_eff": 15, "span_days": 90},
    "C": {"n_eff": 5, "span_days": 30},
}


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class PredictionResult:
    """Comprehensive prediction result for a single property."""

    # Property identification
    property_id: str
    address: Optional[str] = None

    # Price predictions (per ping)
    predicted_price_per_ping: float = 0.0
    predicted_total_price: float = 0.0  # In WAN (萬)

    # Asking price comparison
    asking_price_per_ping: Optional[float] = None
    asking_total_price: Optional[float] = None
    price_differential_pct: Optional[float] = None

    # Confidence intervals
    ci_80_lower: float = 0.0
    ci_80_upper: float = 0.0
    ci_90_lower: float = 0.0
    ci_90_upper: float = 0.0

    # Prediction intervals
    pi_80_lower: float = 0.0
    pi_80_upper: float = 0.0
    pi_90_lower: float = 0.0
    pi_90_upper: float = 0.0

    # Quality metrics
    quality_grade: str = "D"
    total_n_eff: float = 0.0
    is_consistent: bool = True
    inconsistency_flag: Optional[str] = None

    # Scope information
    active_scopes: List[str] = field(default_factory=list)
    scope_weights: Dict[str, float] = field(default_factory=dict)
    primary_scope: Optional[str] = None

    # Individual scope predictions
    scope_predictions: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # ML ensemble specifics
    ml_prediction: Optional[float] = None
    ml_uncertainty: Optional[float] = None

    # Bayesian info
    prior_mean: Optional[float] = None
    prior_std: Optional[float] = None
    prior_weight: Optional[float] = None
    likelihood_weight: Optional[float] = None

    # Metadata
    prediction_date: Optional[datetime] = None
    computation_time_ms: float = 0.0
    feature_version: Optional[str] = None
    model_version: Optional[str] = None
    cached: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = asdict(self)
        if self.prediction_date:
            result["prediction_date"] = self.prediction_date.isoformat()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PredictionResult":
        """Create from dictionary."""
        if data.get("prediction_date"):
            data["prediction_date"] = datetime.fromisoformat(data["prediction_date"])
        return cls(**data)


@dataclass
class BatchPredictionJob:
    """Batch prediction job with progress tracking."""

    job_id: str
    total_properties: int
    completed_properties: int = 0
    failed_properties: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: str = "pending"  # pending, running, completed, failed
    error_message: Optional[str] = None
    results: List[PredictionResult] = field(default_factory=list)

    @property
    def progress_pct(self) -> float:
        """Progress percentage."""
        if self.total_properties == 0:
            return 0.0
        return (self.completed_properties / self.total_properties) * 100

    @property
    def elapsed_seconds(self) -> float:
        """Elapsed time in seconds."""
        if not self.start_time:
            return 0.0
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()

    @property
    def estimated_remaining_seconds(self) -> float:
        """Estimated remaining time."""
        if self.completed_properties == 0:
            return 0.0
        rate = self.completed_properties / max(self.elapsed_seconds, 0.001)
        remaining = self.total_properties - self.completed_properties
        return remaining / rate if rate > 0 else 0.0


# =============================================================================
# Prediction Cache
# =============================================================================

class PredictionCache:
    """SQLite-based prediction cache for performance optimization."""

    def __init__(self, cache_path: Union[str, Path] = "prediction_cache.db"):
        """
        Initialize prediction cache.

        Args:
            cache_path: Path to SQLite database file
        """
        self.cache_path = Path(cache_path)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with sqlite3.connect(self.cache_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    cache_key TEXT PRIMARY KEY,
                    property_id TEXT NOT NULL,
                    prediction_json TEXT NOT NULL,
                    feature_version TEXT,
                    model_version TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_property_id
                ON predictions(property_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_expires_at
                ON predictions(expires_at)
            """)
            conn.commit()

    def _compute_cache_key(
        self,
        property_id: str,
        prediction_date: datetime,
        feature_version: str,
        model_version: str
    ) -> str:
        """Compute unique cache key."""
        key_str = f"{property_id}|{prediction_date.date()}|{feature_version}|{model_version}"
        return hashlib.sha256(key_str.encode()).hexdigest()[:32]

    def get(
        self,
        property_id: str,
        prediction_date: datetime,
        feature_version: str,
        model_version: str
    ) -> Optional[PredictionResult]:
        """Get cached prediction if valid."""
        cache_key = self._compute_cache_key(
            property_id, prediction_date, feature_version, model_version
        )

        with sqlite3.connect(self.cache_path) as conn:
            cursor = conn.execute(
                """
                SELECT prediction_json FROM predictions
                WHERE cache_key = ? AND (expires_at IS NULL OR expires_at > ?)
                """,
                (cache_key, datetime.now().isoformat())
            )
            row = cursor.fetchone()

        if row:
            try:
                data = json.loads(row[0])
                result = PredictionResult.from_dict(data)
                result.cached = True
                return result
            except Exception as e:
                logger.warning(f"Failed to load cached prediction: {e}")

        return None

    def set(
        self,
        prediction: PredictionResult,
        feature_version: str,
        model_version: str,
        ttl_hours: int = 24
    ) -> None:
        """Cache a prediction result."""
        cache_key = self._compute_cache_key(
            prediction.property_id,
            prediction.prediction_date or datetime.now(),
            feature_version,
            model_version
        )

        expires_at = datetime.now() + timedelta(hours=ttl_hours)

        with sqlite3.connect(self.cache_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO predictions
                (cache_key, property_id, prediction_json, feature_version,
                 model_version, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cache_key,
                    prediction.property_id,
                    json.dumps(prediction.to_dict()),
                    feature_version,
                    model_version,
                    datetime.now().isoformat(),
                    expires_at.isoformat()
                )
            )
            conn.commit()

    def invalidate(self, property_id: str) -> int:
        """Invalidate cache entries for a property."""
        with sqlite3.connect(self.cache_path) as conn:
            cursor = conn.execute(
                "DELETE FROM predictions WHERE property_id = ?",
                (property_id,)
            )
            conn.commit()
            return cursor.rowcount

    def cleanup_expired(self) -> int:
        """Remove expired cache entries."""
        with sqlite3.connect(self.cache_path) as conn:
            cursor = conn.execute(
                "DELETE FROM predictions WHERE expires_at < ?",
                (datetime.now().isoformat(),)
            )
            conn.commit()
            return cursor.rowcount

    def clear(self) -> None:
        """Clear all cache entries."""
        with sqlite3.connect(self.cache_path) as conn:
            conn.execute("DELETE FROM predictions")
            conn.commit()


# =============================================================================
# ML Pipeline
# =============================================================================

class MLPipeline:
    """
    Complete ML pipeline for property price prediction.

    Orchestrates:
    1. Feature engineering (51 features)
    2. Stacking ensemble prediction (XGBoost + LightGBM + CatBoost)
    3. Multi-scope kernel regression (9 scopes)
    4. Bayesian scope fusion
    5. Quality grade assignment
    6. Prediction caching

    Usage:
        pipeline = MLPipeline()
        pipeline.load_models("models/")

        # Single prediction
        result = pipeline.predict(property_data, prediction_date)

        # Batch prediction
        results = pipeline.predict_batch(properties_df, prediction_date)
    """

    def __init__(
        self,
        cache_path: Optional[Union[str, Path]] = None,
        enable_cache: bool = True,
        n_workers: int = 4
    ):
        """
        Initialize ML pipeline.

        Args:
            cache_path: Path for prediction cache database
            enable_cache: Whether to enable prediction caching
            n_workers: Number of parallel workers for batch prediction
        """
        # Components
        self.feature_engineer: Optional[FeatureEngineer] = None
        self.ensemble: Optional[StackingEnsemble] = None
        self.multi_scope: Optional[MultiScopeEstimator] = None
        self.bayesian_fusion: Optional[BayesianScopeFusion] = None
        self.hierarchical_prior: Optional[HierarchicalPrior] = None
        self.temporal_estimator: Optional[TemporalBayesianEstimator] = None
        self.residual_calibrator: Optional[ResidualCalibrator] = None

        # Cache
        self.enable_cache = enable_cache
        if enable_cache:
            self.cache = PredictionCache(cache_path or "prediction_cache.db")
        else:
            self.cache = None

        # Configuration
        self.n_workers = n_workers
        self.feature_version = "1.0.0"
        self.model_version = "1.0.0"

        # Training data reference (for multi-scope)
        self._training_data: Optional[pd.DataFrame] = None

        self._is_trained = False

    def train(
        self,
        training_data: pd.DataFrame,
        target_col: str = "price_per_ping",
        date_col: str = "transaction_date",
        property_id_col: str = "property_id"
    ) -> "MLPipeline":
        """
        Train all pipeline components.

        Args:
            training_data: Training DataFrame with features and target
            target_col: Target column name
            date_col: Date column for temporal splits
            property_id_col: Property ID column for grouping

        Returns:
            Self for method chaining
        """
        logger.info(f"Training MLPipeline on {len(training_data)} samples")
        start_time = time.time()

        # Store training data reference
        self._training_data = training_data.copy()

        # 1. Initialize and fit feature engineer
        logger.info("Step 1/6: Initializing feature engineer...")
        self.feature_engineer = FeatureEngineer()
        self.feature_engineer.fit(training_data)

        # 2. Compute features
        logger.info("Step 2/6: Computing features...")
        X, feature_names = self.feature_engineer.transform(training_data)
        y = training_data[target_col].values
        dates = pd.to_datetime(training_data[date_col])
        property_ids = training_data[property_id_col].values if property_id_col in training_data.columns else None

        # 3. Train stacking ensemble
        logger.info("Step 3/6: Training stacking ensemble...")
        self.ensemble = StackingEnsemble()
        self.ensemble.fit(X, y, dates=dates, property_ids=property_ids)

        # 4. Initialize multi-scope estimator
        logger.info("Step 4/6: Initializing multi-scope estimator...")
        self.multi_scope = MultiScopeEstimator()
        self.multi_scope.fit(training_data)

        # 5. Initialize Bayesian components
        logger.info("Step 5/6: Initializing Bayesian components...")

        # Hierarchical prior
        self.hierarchical_prior = HierarchicalPrior(shrinkage_strength=0.3)
        self.hierarchical_prior.fit(training_data)

        # Temporal estimator
        self.temporal_estimator = TemporalBayesianEstimator(half_life_days=730)
        self.temporal_estimator.fit(training_data)

        # Residual calibrator (train on ensemble predictions)
        logger.info("Step 6/6: Training residual calibrator...")
        ensemble_preds = self.ensemble.predict(X)
        self.residual_calibrator = ResidualCalibrator(alpha=1.0)
        self.residual_calibrator.fit(
            predictions=ensemble_preds.predictions,
            actuals=y,
            features=X
        )

        # Setup Bayesian fusion
        self.bayesian_fusion = BayesianScopeFusion(
            min_n_eff=3.0,
            inconsistency_threshold=0.15
        )
        self.bayesian_fusion.set_hierarchical_prior(self.hierarchical_prior)
        self.bayesian_fusion.set_temporal_estimator(self.temporal_estimator)
        self.bayesian_fusion.set_residual_calibrator(self.residual_calibrator)

        # Update versions
        self.feature_version = self.feature_engineer.get_version_hash()
        self.model_version = f"1.0.0_{int(time.time())}"

        self._is_trained = True

        elapsed = time.time() - start_time
        logger.info(f"MLPipeline training completed in {elapsed:.1f}s")

        return self

    def save_models(self, model_dir: Union[str, Path]) -> None:
        """
        Save all trained models.

        Args:
            model_dir: Directory to save models
        """
        model_dir = Path(model_dir)
        model_dir.mkdir(parents=True, exist_ok=True)

        # Save individual components
        if self.feature_engineer:
            joblib.dump(self.feature_engineer, model_dir / "feature_engineer.joblib")

        if self.ensemble:
            self.ensemble.save(model_dir / "ensemble")

        if self.hierarchical_prior:
            joblib.dump(self.hierarchical_prior, model_dir / "hierarchical_prior.joblib")

        if self.temporal_estimator:
            joblib.dump(self.temporal_estimator, model_dir / "temporal_estimator.joblib")

        if self.residual_calibrator:
            joblib.dump(self.residual_calibrator, model_dir / "residual_calibrator.joblib")

        if self._training_data is not None:
            self._training_data.to_parquet(model_dir / "training_data.parquet")

        # Save metadata
        metadata = {
            "feature_version": self.feature_version,
            "model_version": self.model_version,
            "created_at": datetime.now().isoformat(),
        }
        with open(model_dir / "metadata.json", "w") as f:
            json.dump(metadata, f)

        logger.info(f"Models saved to {model_dir}")

    def load_models(self, model_dir: Union[str, Path]) -> "MLPipeline":
        """
        Load trained models.

        Args:
            model_dir: Directory containing saved models

        Returns:
            Self for method chaining
        """
        model_dir = Path(model_dir)

        # Load components
        self.feature_engineer = joblib.load(model_dir / "feature_engineer.joblib")
        self.ensemble = StackingEnsemble.load(model_dir / "ensemble")
        self.hierarchical_prior = joblib.load(model_dir / "hierarchical_prior.joblib")
        self.temporal_estimator = joblib.load(model_dir / "temporal_estimator.joblib")
        self.residual_calibrator = joblib.load(model_dir / "residual_calibrator.joblib")

        # Load training data
        training_data_path = model_dir / "training_data.parquet"
        if training_data_path.exists():
            self._training_data = pd.read_parquet(training_data_path)
            self.multi_scope = MultiScopeEstimator()
            self.multi_scope.fit(self._training_data)

        # Setup Bayesian fusion
        self.bayesian_fusion = BayesianScopeFusion()
        self.bayesian_fusion.set_hierarchical_prior(self.hierarchical_prior)
        self.bayesian_fusion.set_temporal_estimator(self.temporal_estimator)
        self.bayesian_fusion.set_residual_calibrator(self.residual_calibrator)

        # Load metadata
        with open(model_dir / "metadata.json") as f:
            metadata = json.load(f)
        self.feature_version = metadata.get("feature_version", "1.0.0")
        self.model_version = metadata.get("model_version", "1.0.0")

        self._is_trained = True

        logger.info(f"Models loaded from {model_dir}")

        return self

    def predict(
        self,
        property_data: Dict[str, Any],
        prediction_date: datetime,
        use_cache: bool = True
    ) -> PredictionResult:
        """
        Generate prediction for a single property.

        IMPORTANT: Uses prediction_date parameter, NOT datetime.now()

        Args:
            property_data: Property data dictionary
            prediction_date: Date of prediction (user's app usage time)
            use_cache: Whether to use cached predictions

        Returns:
            Comprehensive prediction result
        """
        if not self._is_trained:
            raise ValueError("Pipeline not trained. Call train() or load_models() first.")

        start_time = time.time()
        property_id = property_data.get("property_id", "unknown")

        # Check cache
        if use_cache and self.cache:
            cached = self.cache.get(
                property_id, prediction_date,
                self.feature_version, self.model_version
            )
            if cached:
                logger.debug(f"Cache hit for property {property_id}")
                return cached

        # 1. Compute features
        features = self.feature_engineer.compute_single(property_data, prediction_date)
        X = features.to_array().reshape(1, -1)

        # 2. Get ML ensemble prediction
        ensemble_pred = self.ensemble.predict(X)
        ml_mean = ensemble_pred.predictions[0]
        ml_std = ensemble_pred.uncertainties[0] if ensemble_pred.uncertainties is not None else ml_mean * 0.1

        # 3. Get multi-scope predictions
        scope_predictions = self.multi_scope.predict(
            property_data=property_data,
            prediction_date=prediction_date,
            ml_prediction=ml_mean,
            ml_uncertainty=ml_std
        )

        # 4. Bayesian fusion
        district = property_data.get("district")
        building_type = property_data.get("building_type")
        community = property_data.get("community")

        fused = self.bayesian_fusion.fuse(
            scope_predictions=scope_predictions,
            prediction_date=prediction_date,
            district=district,
            building_type=building_type,
            community=community,
            features=X[0]
        )

        # 5. Calculate price differential
        asking_price = property_data.get("asking_price_per_ping")
        building_area = property_data.get("building_area", 0)

        diff_pct = None
        if asking_price and asking_price > 0:
            diff_pct = ((asking_price - fused.fused_mean) / fused.fused_mean) * 100

        # 6. Determine primary scope
        primary_scope = max(fused.scope_weights, key=fused.scope_weights.get) if fused.scope_weights else None

        # 7. Build result
        result = PredictionResult(
            property_id=property_id,
            address=property_data.get("address"),
            predicted_price_per_ping=fused.fused_mean,
            predicted_total_price=(fused.fused_mean * building_area / PING_TO_SQM) / WAN if building_area > 0 else 0,
            asking_price_per_ping=asking_price,
            asking_total_price=property_data.get("asking_total_price"),
            price_differential_pct=diff_pct,
            ci_80_lower=fused.ci_80[0],
            ci_80_upper=fused.ci_80[1],
            ci_90_lower=fused.ci_90[0],
            ci_90_upper=fused.ci_90[1],
            pi_80_lower=fused.pi_80[0],
            pi_80_upper=fused.pi_80[1],
            pi_90_lower=fused.pi_90[0],
            pi_90_upper=fused.pi_90[1],
            quality_grade=fused.quality_grade,
            total_n_eff=fused.total_n_eff,
            is_consistent=fused.is_consistent,
            inconsistency_flag=fused.inconsistency_flag,
            active_scopes=fused.active_scopes,
            scope_weights=fused.scope_weights,
            primary_scope=primary_scope,
            scope_predictions={
                name: {
                    "mean": pred.mean,
                    "std": pred.std,
                    "n_eff": pred.n_eff,
                    "quality_grade": pred.quality_grade,
                    "n_comparables": pred.n_comparables
                }
                for name, pred in scope_predictions.items()
            },
            ml_prediction=ml_mean,
            ml_uncertainty=ml_std,
            prior_mean=fused.prior_mean,
            prior_std=fused.prior_std,
            prior_weight=fused.prior_weight,
            likelihood_weight=fused.likelihood_weight,
            prediction_date=prediction_date,
            computation_time_ms=(time.time() - start_time) * 1000,
            feature_version=self.feature_version,
            model_version=self.model_version,
            cached=False
        )

        # Cache result
        if use_cache and self.cache:
            self.cache.set(result, self.feature_version, self.model_version)

        return result

    def predict_batch(
        self,
        properties_df: pd.DataFrame,
        prediction_date: datetime,
        use_cache: bool = True,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> BatchPredictionJob:
        """
        Generate predictions for multiple properties.

        Target performance: < 5 minutes for 5,000 properties

        Args:
            properties_df: DataFrame of properties to predict
            prediction_date: Date of prediction
            use_cache: Whether to use cached predictions
            progress_callback: Optional callback(completed, total)

        Returns:
            Batch prediction job with results
        """
        job_id = f"batch_{int(time.time())}"
        job = BatchPredictionJob(
            job_id=job_id,
            total_properties=len(properties_df),
            status="running",
            start_time=datetime.now()
        )

        logger.info(f"Starting batch prediction for {job.total_properties} properties")

        try:
            results = []

            # Process in batches for memory efficiency
            batch_size = 100
            n_batches = (len(properties_df) + batch_size - 1) // batch_size

            for batch_idx in range(n_batches):
                start_idx = batch_idx * batch_size
                end_idx = min((batch_idx + 1) * batch_size, len(properties_df))
                batch_df = properties_df.iloc[start_idx:end_idx]

                # Process batch
                for idx, row in batch_df.iterrows():
                    try:
                        property_data = row.to_dict()
                        result = self.predict(property_data, prediction_date, use_cache)
                        results.append(result)
                        job.completed_properties += 1
                    except Exception as e:
                        logger.warning(f"Failed to predict for property {idx}: {e}")
                        job.failed_properties += 1

                    if progress_callback:
                        progress_callback(job.completed_properties, job.total_properties)

                logger.info(
                    f"Batch {batch_idx + 1}/{n_batches} complete "
                    f"({job.completed_properties}/{job.total_properties})"
                )

            job.results = results
            job.status = "completed"
            job.end_time = datetime.now()

            logger.info(
                f"Batch prediction completed: {job.completed_properties} succeeded, "
                f"{job.failed_properties} failed in {job.elapsed_seconds:.1f}s"
            )

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.end_time = datetime.now()
            logger.error(f"Batch prediction failed: {e}")

        return job

    def predict_incremental(
        self,
        new_listings: pd.DataFrame,
        prediction_date: datetime,
        updated_since: Optional[datetime] = None
    ) -> List[PredictionResult]:
        """
        Incremental prediction for new or updated listings.

        Only predicts for listings that:
        - Are new (not in cache)
        - Have been updated since last prediction

        Args:
            new_listings: DataFrame of listings to check
            prediction_date: Date of prediction
            updated_since: Only predict if listing updated after this time

        Returns:
            List of new prediction results
        """
        results = []

        for idx, row in new_listings.iterrows():
            property_id = row.get("property_id", str(idx))
            property_data = row.to_dict()

            # Check if needs prediction
            if self.cache and self.enable_cache:
                cached = self.cache.get(
                    property_id, prediction_date,
                    self.feature_version, self.model_version
                )
                if cached:
                    # Check if listing was updated
                    listing_updated = row.get("updated_at")
                    if listing_updated and updated_since:
                        if listing_updated <= updated_since:
                            continue  # Skip, cache is still valid
                    else:
                        continue  # Use cached prediction

            # Generate new prediction
            try:
                result = self.predict(property_data, prediction_date)
                results.append(result)
            except Exception as e:
                logger.warning(f"Failed incremental prediction for {property_id}: {e}")

        logger.info(f"Incremental prediction: {len(results)} new predictions generated")
        return results


# =============================================================================
# Utility Functions
# =============================================================================

def compute_price_differential(
    asking_price: float,
    predicted_price: float
) -> float:
    """
    Compute price differential percentage.

    Formula: diff_pct = (asking_price - predicted_price) / predicted_price * 100

    Positive = overpriced
    Negative = underpriced

    Args:
        asking_price: Asking price per ping
        predicted_price: Predicted price per ping

    Returns:
        Price differential percentage
    """
    if predicted_price <= 0:
        return 0.0
    return ((asking_price - predicted_price) / predicted_price) * 100


def assign_quality_grade(
    n_eff: float,
    temporal_span_days: int = 180
) -> str:
    """
    Assign quality grade based on effective sample size and temporal span.

    Grades:
    - A: High reliability (n_eff >= 30, span >= 180 days)
    - B: Reliable (n_eff >= 15, span >= 90 days)
    - C: Reference (n_eff >= 5, span >= 30 days)
    - D: Insufficient data

    Args:
        n_eff: Effective sample size
        temporal_span_days: Temporal span of comparables in days

    Returns:
        Quality grade (A/B/C/D)
    """
    for grade in ("A", "B", "C"):
        threshold = QUALITY_THRESHOLDS[grade]
        if n_eff >= threshold["n_eff"] and temporal_span_days >= threshold["span_days"]:
            return grade
    return "D"


def format_prediction_summary(result: PredictionResult) -> str:
    """
    Format prediction result as human-readable summary.

    Args:
        result: Prediction result

    Returns:
        Formatted summary string
    """
    lines = [
        f"Property: {result.property_id}",
        f"Predicted Price: {result.predicted_price_per_ping:.1f} 萬/坪",
        f"Quality Grade: {result.quality_grade} (n_eff={result.total_n_eff:.1f})",
        f"90% CI: [{result.ci_90_lower:.1f}, {result.ci_90_upper:.1f}]",
    ]

    if result.price_differential_pct is not None:
        status = "overpriced" if result.price_differential_pct > 0 else "underpriced"
        lines.append(f"Price Diff: {result.price_differential_pct:+.1f}% ({status})")

    lines.append(f"Active Scopes: {', '.join(result.active_scopes)}")

    if not result.is_consistent:
        lines.append(f"⚠️ Warning: {result.inconsistency_flag}")

    return "\n".join(lines)
