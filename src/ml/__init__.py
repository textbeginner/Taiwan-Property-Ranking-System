"""
Machine Learning Module for Taiwan Property Ranking System.

This module provides the complete ML pipeline for property price prediction:

Components:
- features: 51-feature engineering pipeline with temporal safety
- ensemble: Stacking ensemble (XGBoost + LightGBM + CatBoost + Ridge meta-learner)
- multi_scope: 9 prediction scopes using Nadaraya-Watson kernel regression
- bayesian_fusion: Bayesian scope fusion with precision weighting
- pipeline: Complete ML pipeline orchestration

Key Features:
- Temporal-safe cross-validation (PurgedTimeSeriesSplit)
- CatBoost uncertainty estimation
- Multi-scope kernel regression with ML enhancement
- Bayesian precision-weighted fusion
- Quality grade assignment (A/B/C/D)

Usage:
    from src.ml import MLPipeline, PredictionScope

    pipeline = MLPipeline()
    pipeline.train(training_data)
    predictions = pipeline.predict(listings)
"""

from src.ml.features import (
    FeatureEngineer,
    MLFeatureSet,
    compute_ml_features,
    NUMERIC_FEATURES,
    AGE_FEATURES,
    CATEGORICAL_FEATURES,
    MARKET_FEATURES,
    SEASONAL_FEATURES,
)

from src.ml.ensemble import (
    StackingEnsemble,
    XGBoostTrainer,
    LightGBMTrainer,
    CatBoostTrainer,
    PurgedTimeSeriesSplit,
)

from src.ml.multi_scope import (
    MultiScopeEstimator,
    PredictionScope,
    ScopePrediction,
    TemporallyAwareKernel,
    kish_effective_n,
)

from src.ml.bayesian_fusion import (
    BayesianScopeFusion,
    FusedPrediction,
    HierarchicalPrior,
    TemporalBayesianEstimator,
    ResidualCalibrator,
    PriorDistribution,
    adaptive_weight,
    compute_posterior,
)

from src.ml.pipeline import (
    MLPipeline,
    PredictionResult,
    BatchPredictionJob,
    PredictionCache,
    compute_price_differential,
    assign_quality_grade,
)

__all__ = [
    # Features
    "FeatureEngineer",
    "MLFeatureSet",
    "compute_ml_features",
    "NUMERIC_FEATURES",
    "AGE_FEATURES",
    "CATEGORICAL_FEATURES",
    "MARKET_FEATURES",
    "SEASONAL_FEATURES",
    # Ensemble
    "StackingEnsemble",
    "XGBoostTrainer",
    "LightGBMTrainer",
    "CatBoostTrainer",
    "PurgedTimeSeriesSplit",
    # Multi-scope
    "MultiScopeEstimator",
    "PredictionScope",
    "ScopePrediction",
    "TemporallyAwareKernel",
    "kish_effective_n",
    # Bayesian fusion
    "BayesianScopeFusion",
    "FusedPrediction",
    "HierarchicalPrior",
    "TemporalBayesianEstimator",
    "ResidualCalibrator",
    "PriorDistribution",
    "adaptive_weight",
    "compute_posterior",
    # Pipeline
    "MLPipeline",
    "PredictionResult",
    "BatchPredictionJob",
    "PredictionCache",
    "compute_price_differential",
    "assign_quality_grade",
]

__version__ = "1.0.0"
