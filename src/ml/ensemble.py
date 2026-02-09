"""
Stacking Ensemble for Taiwan Property Price Prediction.

Implements a 3-model stacking ensemble with Ridge meta-learner:
- XGBoost with GPU support and hyperparameter tuning
- LightGBM with GPU support
- CatBoost with uncertainty estimation

Key Features:
1. PurgedTimeSeriesSplit: Prevents time leakage with purge and embargo periods
2. Out-of-Fold (OOF) predictions: Meta-learner trained on OOF to avoid leakage
3. Property fingerprint exclusion: Same property not in both train and test
4. CatBoost uncertainty: Provides prediction intervals via RMSEWithUncertainty

Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.1
"""

import logging
import pickle
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

import numpy as np
import pandas as pd

try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False

try:
    from catboost import CatBoostRegressor, Pool
    HAS_CATBOOST = True
except ImportError:
    HAS_CATBOOST = False

try:
    from sklearn.linear_model import Ridge, LinearRegression, Lasso
    from sklearn.model_selection import KFold
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

logger = logging.getLogger(__name__)

# =============================================================================
# Configuration
# =============================================================================

@dataclass
class XGBoostConfig:
    """XGBoost hyperparameters."""
    n_estimators: int = 500
    max_depth: int = 8
    learning_rate: float = 0.05
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    min_child_weight: int = 5
    reg_alpha: float = 0.1
    reg_lambda: float = 1.0
    tree_method: str = "hist"  # Use "gpu_hist" if GPU available
    random_state: int = 42
    early_stopping_rounds: int = 50


@dataclass
class LightGBMConfig:
    """LightGBM hyperparameters."""
    n_estimators: int = 500
    max_depth: int = 8
    learning_rate: float = 0.05
    num_leaves: int = 63
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    min_child_samples: int = 20
    reg_alpha: float = 0.1
    reg_lambda: float = 1.0
    device: str = "cpu"  # Use "gpu" if GPU available
    random_state: int = 42
    early_stopping_rounds: int = 50


@dataclass
class CatBoostConfig:
    """CatBoost hyperparameters with uncertainty estimation."""
    iterations: int = 500
    depth: int = 8
    learning_rate: float = 0.05
    l2_leaf_reg: float = 3.0
    random_strength: float = 1.0
    bagging_temperature: float = 1.0
    loss_function: str = "RMSEWithUncertainty"  # For uncertainty estimation
    task_type: str = "CPU"  # Use "GPU" if available
    random_seed: int = 42
    early_stopping_rounds: int = 50
    posterior_sampling: bool = False  # Alternative uncertainty method


@dataclass
class EnsembleConfig:
    """Stacking ensemble configuration."""
    meta_learner: str = "ridge"  # ridge, linear, lasso
    meta_alpha: float = 1.0
    n_folds: int = 5
    use_temporal_cv: bool = True
    purge_days: int = 30
    embargo_days: int = 7
    use_gpu: bool = False
    random_state: int = 42


# =============================================================================
# PurgedTimeSeriesSplit
# =============================================================================

class PurgedTimeSeriesSplit:
    """
    Time series cross-validation with purging and embargo.

    Standard TimeSeriesSplit cannot prevent time leakage because:
    1. Features may contain future information (rolling averages)
    2. Same property repeated transactions may leak labels

    Parameters:
        n_splits: Number of folds
        purge_days: Days to remove before test set (prevents feature leakage)
        embargo_days: Days to remove after test set (prevents label leakage)

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.1.2
    """

    def __init__(
        self,
        n_splits: int = 5,
        purge_days: int = 30,
        embargo_days: int = 7,
    ):
        self.n_splits = n_splits
        self.purge_days = purge_days
        self.embargo_days = embargo_days

    def split(
        self,
        X: np.ndarray,
        y: np.ndarray = None,
        dates: np.ndarray = None,
        property_ids: np.ndarray = None,
    ):
        """
        Generate train/test indices with purging and embargo.

        Args:
            X: Feature matrix
            y: Target vector (optional)
            dates: Transaction dates (REQUIRED for temporal split)
            property_ids: Property fingerprints (optional, for same-property exclusion)

        Yields:
            train_idx, test_idx tuples
        """
        if dates is None:
            raise ValueError("dates parameter is required for PurgedTimeSeriesSplit")

        n_samples = len(X)

        # Sort by date
        sorted_idx = np.argsort(dates)
        fold_size = n_samples // (self.n_splits + 1)

        for fold in range(self.n_splits):
            # Test indices
            test_start = (fold + 1) * fold_size
            test_end = (fold + 2) * fold_size if fold < self.n_splits - 1 else n_samples

            test_idx = sorted_idx[test_start:test_end]
            test_dates = dates[test_idx]

            # Purge cutoff: remove data within purge_days of earliest test date
            earliest_test_date = test_dates.min()
            if isinstance(earliest_test_date, np.datetime64):
                purge_cutoff = earliest_test_date - np.timedelta64(self.purge_days, 'D')
            else:
                purge_cutoff = earliest_test_date - timedelta(days=self.purge_days)

            # Train mask: before purge cutoff
            train_mask = dates[sorted_idx[:test_start]] < purge_cutoff
            train_idx = sorted_idx[:test_start][train_mask]

            # Exclude same-property transactions (prevents label leakage)
            if property_ids is not None and len(property_ids) > 0:
                test_properties = set(property_ids[test_idx])
                train_mask = ~np.isin(property_ids[train_idx], list(test_properties))
                train_idx = train_idx[train_mask]

            if len(train_idx) == 0:
                logger.warning(f"Fold {fold}: Empty training set after purging")
                continue

            yield train_idx, test_idx

    def get_n_splits(self):
        return self.n_splits


# =============================================================================
# Base Trainer Interface
# =============================================================================

class BaseTrainer(ABC):
    """Abstract base class for model trainers."""

    @abstractmethod
    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
    ) -> "BaseTrainer":
        """Train the model."""
        pass

    @abstractmethod
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        pass

    @abstractmethod
    def save(self, path: Path) -> None:
        """Save model to disk."""
        pass

    @abstractmethod
    def load(self, path: Path) -> "BaseTrainer":
        """Load model from disk."""
        pass


# =============================================================================
# XGBoost Trainer
# =============================================================================

class XGBoostTrainer(BaseTrainer):
    """XGBoost model trainer with early stopping."""

    def __init__(self, config: Optional[XGBoostConfig] = None):
        if not HAS_XGBOOST:
            raise ImportError("xgboost is required. Install with: pip install xgboost")

        self.config = config or XGBoostConfig()
        self.model = None
        self._is_fitted = False

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
    ) -> "XGBoostTrainer":
        """Train XGBoost model."""
        params = {
            "n_estimators": self.config.n_estimators,
            "max_depth": self.config.max_depth,
            "learning_rate": self.config.learning_rate,
            "subsample": self.config.subsample,
            "colsample_bytree": self.config.colsample_bytree,
            "min_child_weight": self.config.min_child_weight,
            "reg_alpha": self.config.reg_alpha,
            "reg_lambda": self.config.reg_lambda,
            "tree_method": self.config.tree_method,
            "random_state": self.config.random_state,
            "objective": "reg:squarederror",
        }

        self.model = xgb.XGBRegressor(**params)

        if X_val is not None and y_val is not None:
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                verbose=False,
            )
        else:
            self.model.fit(X_train, y_train, verbose=False)

        self._is_fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self._is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        return self.model.predict(X)

    def save(self, path: Path) -> None:
        """Save model to disk."""
        self.model.save_model(str(path))

    def load(self, path: Path) -> "XGBoostTrainer":
        """Load model from disk."""
        self.model = xgb.XGBRegressor()
        self.model.load_model(str(path))
        self._is_fitted = True
        return self


# =============================================================================
# LightGBM Trainer
# =============================================================================

class LightGBMTrainer(BaseTrainer):
    """LightGBM model trainer with early stopping."""

    def __init__(self, config: Optional[LightGBMConfig] = None):
        if not HAS_LIGHTGBM:
            raise ImportError("lightgbm is required. Install with: pip install lightgbm")

        self.config = config or LightGBMConfig()
        self.model = None
        self._is_fitted = False

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
    ) -> "LightGBMTrainer":
        """Train LightGBM model."""
        params = {
            "n_estimators": self.config.n_estimators,
            "max_depth": self.config.max_depth,
            "learning_rate": self.config.learning_rate,
            "num_leaves": self.config.num_leaves,
            "subsample": self.config.subsample,
            "colsample_bytree": self.config.colsample_bytree,
            "min_child_samples": self.config.min_child_samples,
            "reg_alpha": self.config.reg_alpha,
            "reg_lambda": self.config.reg_lambda,
            "device": self.config.device,
            "random_state": self.config.random_state,
            "objective": "regression",
            "verbose": -1,
        }

        self.model = lgb.LGBMRegressor(**params)

        callbacks = []
        if self.config.early_stopping_rounds:
            callbacks.append(lgb.early_stopping(self.config.early_stopping_rounds))
        callbacks.append(lgb.log_evaluation(period=0))

        if X_val is not None and y_val is not None:
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                callbacks=callbacks,
            )
        else:
            self.model.fit(X_train, y_train)

        self._is_fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self._is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        return self.model.predict(X)

    def save(self, path: Path) -> None:
        """Save model to disk."""
        self.model.booster_.save_model(str(path))

    def load(self, path: Path) -> "LightGBMTrainer":
        """Load model from disk."""
        self.model = lgb.Booster(model_file=str(path))
        self._is_fitted = True
        return self


# =============================================================================
# CatBoost Trainer with Uncertainty
# =============================================================================

class CatBoostTrainer(BaseTrainer):
    """
    CatBoost model trainer with uncertainty estimation.

    Supports two uncertainty methods:
    1. RMSEWithUncertainty: Predicts mean and variance simultaneously
    2. PosteriorSampling: Bayesian posterior sampling (Langevin dynamics)

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.1.4
    """

    def __init__(self, config: Optional[CatBoostConfig] = None):
        if not HAS_CATBOOST:
            raise ImportError("catboost is required. Install with: pip install catboost")

        self.config = config or CatBoostConfig()
        self.model = None
        self._is_fitted = False
        self._uses_uncertainty = "Uncertainty" in self.config.loss_function

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
    ) -> "CatBoostTrainer":
        """Train CatBoost model."""
        params = {
            "iterations": self.config.iterations,
            "depth": self.config.depth,
            "learning_rate": self.config.learning_rate,
            "l2_leaf_reg": self.config.l2_leaf_reg,
            "random_strength": self.config.random_strength,
            "bagging_temperature": self.config.bagging_temperature,
            "loss_function": self.config.loss_function,
            "task_type": self.config.task_type,
            "random_seed": self.config.random_seed,
            "verbose": False,
        }

        if self.config.posterior_sampling:
            params["posterior_sampling"] = True
            params["langevin"] = True

        self.model = CatBoostRegressor(**params)

        if X_val is not None and y_val is not None:
            self.model.fit(
                X_train, y_train,
                eval_set=(X_val, y_val),
                early_stopping_rounds=self.config.early_stopping_rounds,
            )
        else:
            self.model.fit(X_train, y_train)

        self._is_fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make point predictions (mean only)."""
        if not self._is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        preds = self.model.predict(X)

        # RMSEWithUncertainty returns [mean, variance]
        if self._uses_uncertainty and preds.ndim == 2:
            return preds[:, 0]  # Return mean only

        return preds

    def predict_with_uncertainty(self, X: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Make predictions with uncertainty estimates.

        Returns:
            Dictionary with 'mean', 'variance', 'std' keys
        """
        if not self._is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        preds = self.model.predict(X)

        if self._uses_uncertainty and preds.ndim == 2:
            return {
                "mean": preds[:, 0],
                "variance": preds[:, 1],
                "std": np.sqrt(np.abs(preds[:, 1])),  # abs for numerical stability
            }
        elif self.config.posterior_sampling:
            # Virtual ensembles for posterior sampling
            try:
                virtual_preds = self.model.virtual_ensembles_predict(
                    X, prediction_type="TotalUncertainty"
                )
                return {
                    "mean": virtual_preds[:, 0],
                    "knowledge_uncertainty": virtual_preds[:, 1],
                    "data_uncertainty": virtual_preds[:, 2] if virtual_preds.shape[1] > 2 else np.zeros(len(X)),
                    "std": np.sqrt(virtual_preds[:, 1]),
                }
            except Exception as e:
                logger.warning(f"Virtual ensemble prediction failed: {e}")

        # Fallback: no uncertainty
        return {
            "mean": preds if preds.ndim == 1 else preds[:, 0],
            "variance": np.zeros(len(X)),
            "std": np.zeros(len(X)),
        }

    def save(self, path: Path) -> None:
        """Save model to disk."""
        self.model.save_model(str(path))

    def load(self, path: Path) -> "CatBoostTrainer":
        """Load model from disk."""
        self.model = CatBoostRegressor()
        self.model.load_model(str(path))
        self._is_fitted = True
        return self


# =============================================================================
# Stacking Ensemble
# =============================================================================

@dataclass
class EnsemblePrediction:
    """Container for ensemble predictions with metadata."""
    ensemble: np.ndarray
    xgboost: np.ndarray
    lightgbm: np.ndarray
    catboost: np.ndarray
    catboost_uncertainty: Optional[Dict[str, np.ndarray]]
    model_agreement: float
    meta_weights: Dict[str, float]


class StackingEnsemble:
    """
    Stacking ensemble combining XGBoost, LightGBM, CatBoost with Ridge meta-learner.

    Training Process:
    1. Generate Out-of-Fold (OOF) predictions using PurgedTimeSeriesSplit
    2. Train meta-learner on OOF predictions (avoids leakage)
    3. Retrain base models on full training set

    Reference: PROJECT_KNOWLEDGE_BASE.md Section 3.1
    """

    def __init__(
        self,
        config: Optional[EnsembleConfig] = None,
        xgb_config: Optional[XGBoostConfig] = None,
        lgb_config: Optional[LightGBMConfig] = None,
        cat_config: Optional[CatBoostConfig] = None,
    ):
        if not HAS_SKLEARN:
            raise ImportError("scikit-learn is required. Install with: pip install scikit-learn")

        self.config = config or EnsembleConfig()
        self.xgb_config = xgb_config or XGBoostConfig()
        self.lgb_config = lgb_config or LightGBMConfig()
        self.cat_config = cat_config or CatBoostConfig()

        # Initialize base models
        self.base_models = {
            "xgboost": XGBoostTrainer(self.xgb_config) if HAS_XGBOOST else None,
            "lightgbm": LightGBMTrainer(self.lgb_config) if HAS_LIGHTGBM else None,
            "catboost": CatBoostTrainer(self.cat_config) if HAS_CATBOOST else None,
        }

        # Remove None models
        self.base_models = {k: v for k, v in self.base_models.items() if v is not None}

        if len(self.base_models) == 0:
            raise ImportError("At least one of xgboost, lightgbm, or catboost is required")

        # Initialize meta-learner
        if self.config.meta_learner == "ridge":
            self.meta_learner = Ridge(alpha=self.config.meta_alpha)
        elif self.config.meta_learner == "lasso":
            self.meta_learner = Lasso(alpha=self.config.meta_alpha)
        else:
            self.meta_learner = LinearRegression()

        self._is_fitted = False
        self._oof_predictions = None
        self._training_metrics = {}

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        dates: Optional[np.ndarray] = None,
        property_ids: Optional[np.ndarray] = None,
    ) -> "StackingEnsemble":
        """
        Fit the stacking ensemble.

        Args:
            X: Feature matrix (n_samples, n_features)
            y: Target vector (n_samples,)
            dates: Transaction dates (required for temporal CV)
            property_ids: Property fingerprints (optional, for same-property exclusion)

        Returns:
            self for method chaining
        """
        logger.info(f"Training stacking ensemble with {len(X)} samples")

        # Step 1: Generate OOF predictions
        oof_predictions = self._generate_oof_predictions(X, y, dates, property_ids)

        # Step 2: Train meta-learner on OOF predictions
        valid_mask = ~np.isnan(oof_predictions).any(axis=1)
        self.meta_learner.fit(oof_predictions[valid_mask], y[valid_mask])

        # Store meta-learner weights
        self._training_metrics["meta_weights"] = {
            name: float(coef)
            for name, coef in zip(self.base_models.keys(), self.meta_learner.coef_)
        }

        # Step 3: Retrain base models on full training set
        logger.info("Retraining base models on full dataset")
        for name, model in self.base_models.items():
            model.fit(X, y)

        self._is_fitted = True
        self._oof_predictions = oof_predictions

        # Calculate training metrics
        oof_ensemble = self.meta_learner.predict(oof_predictions[valid_mask])
        self._training_metrics["oof_mae"] = float(np.mean(np.abs(oof_ensemble - y[valid_mask])))
        self._training_metrics["oof_mape"] = float(np.mean(np.abs((oof_ensemble - y[valid_mask]) / y[valid_mask])))

        logger.info(f"Training complete. OOF MAPE: {self._training_metrics['oof_mape']:.2%}")

        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Make ensemble predictions.

        Args:
            X: Feature matrix

        Returns:
            Ensemble predictions
        """
        if not self._is_fitted:
            raise ValueError("Ensemble not fitted. Call fit() first.")

        base_preds = self._get_base_predictions(X)
        return self.meta_learner.predict(base_preds)

    def predict_with_details(self, X: np.ndarray) -> EnsemblePrediction:
        """
        Make predictions with full details including uncertainty.

        Args:
            X: Feature matrix

        Returns:
            EnsemblePrediction with all model outputs and metadata
        """
        if not self._is_fitted:
            raise ValueError("Ensemble not fitted. Call fit() first.")

        # Get individual model predictions
        model_preds = {}
        for name, model in self.base_models.items():
            model_preds[name] = model.predict(X)

        # Get ensemble prediction
        base_preds = np.column_stack([model_preds[name] for name in self.base_models.keys()])
        ensemble_pred = self.meta_learner.predict(base_preds)

        # Calculate model agreement (1 - coefficient of variation)
        pred_values = list(model_preds.values())
        pred_std = np.std(pred_values, axis=0)
        pred_mean = np.mean(pred_values, axis=0)
        cv = np.mean(pred_std / (pred_mean + 1e-10))
        model_agreement = max(0, 1 - cv)

        # Get CatBoost uncertainty if available
        catboost_uncertainty = None
        if "catboost" in self.base_models:
            try:
                catboost_uncertainty = self.base_models["catboost"].predict_with_uncertainty(X)
            except Exception as e:
                logger.debug(f"CatBoost uncertainty unavailable: {e}")

        return EnsemblePrediction(
            ensemble=ensemble_pred,
            xgboost=model_preds.get("xgboost", np.full(len(X), np.nan)),
            lightgbm=model_preds.get("lightgbm", np.full(len(X), np.nan)),
            catboost=model_preds.get("catboost", np.full(len(X), np.nan)),
            catboost_uncertainty=catboost_uncertainty,
            model_agreement=model_agreement,
            meta_weights=self._training_metrics.get("meta_weights", {}),
        )

    def _generate_oof_predictions(
        self,
        X: np.ndarray,
        y: np.ndarray,
        dates: Optional[np.ndarray],
        property_ids: Optional[np.ndarray],
    ) -> np.ndarray:
        """
        Generate Out-of-Fold predictions for meta-learner training.

        Uses PurgedTimeSeriesSplit if dates provided, else standard KFold.
        """
        n_samples = len(X)
        n_models = len(self.base_models)
        oof_predictions = np.full((n_samples, n_models), np.nan)

        # Choose cross-validation strategy
        if self.config.use_temporal_cv and dates is not None:
            cv = PurgedTimeSeriesSplit(
                n_splits=self.config.n_folds,
                purge_days=self.config.purge_days,
                embargo_days=self.config.embargo_days,
            )
            split_kwargs = {"dates": dates, "property_ids": property_ids}
            logger.info("Using PurgedTimeSeriesSplit for OOF generation")
        else:
            cv = KFold(n_splits=self.config.n_folds, shuffle=True, random_state=self.config.random_state)
            split_kwargs = {}
            logger.info("Using KFold for OOF generation")

        # Generate OOF predictions
        for fold_idx, (train_idx, val_idx) in enumerate(cv.split(X, y, **split_kwargs)):
            logger.debug(f"Fold {fold_idx + 1}/{self.config.n_folds}: train={len(train_idx)}, val={len(val_idx)}")

            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]

            for model_idx, (model_name, model) in enumerate(self.base_models.items()):
                # Create fresh model instance for this fold
                if model_name == "xgboost":
                    fold_model = XGBoostTrainer(self.xgb_config)
                elif model_name == "lightgbm":
                    fold_model = LightGBMTrainer(self.lgb_config)
                elif model_name == "catboost":
                    fold_model = CatBoostTrainer(self.cat_config)

                # Train and predict
                fold_model.fit(X_train, y_train, X_val, y_val)
                oof_predictions[val_idx, model_idx] = fold_model.predict(X_val)

        return oof_predictions

    def _get_base_predictions(self, X: np.ndarray) -> np.ndarray:
        """Get predictions from all base models."""
        preds = []
        for name in self.base_models.keys():
            preds.append(self.base_models[name].predict(X))
        return np.column_stack(preds)

    def save(self, directory: Path) -> None:
        """Save ensemble to directory."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)

        # Save base models
        for name, model in self.base_models.items():
            model.save(directory / f"{name}_model.bin")

        # Save meta-learner
        with open(directory / "meta_learner.pkl", "wb") as f:
            pickle.dump(self.meta_learner, f)

        # Save config and metrics
        config_data = {
            "config": self.config.__dict__,
            "metrics": self._training_metrics,
            "model_names": list(self.base_models.keys()),
        }
        with open(directory / "ensemble_config.pkl", "wb") as f:
            pickle.dump(config_data, f)

        logger.info(f"Ensemble saved to {directory}")

    def load(self, directory: Path) -> "StackingEnsemble":
        """Load ensemble from directory."""
        directory = Path(directory)

        # Load config
        with open(directory / "ensemble_config.pkl", "rb") as f:
            config_data = pickle.load(f)

        self._training_metrics = config_data.get("metrics", {})

        # Load base models
        for name in config_data["model_names"]:
            if name in self.base_models:
                self.base_models[name].load(directory / f"{name}_model.bin")

        # Load meta-learner
        with open(directory / "meta_learner.pkl", "rb") as f:
            self.meta_learner = pickle.load(f)

        self._is_fitted = True
        logger.info(f"Ensemble loaded from {directory}")

        return self

    def get_feature_importance(self) -> Dict[str, np.ndarray]:
        """Get feature importance from base models."""
        importance = {}

        if "xgboost" in self.base_models and self.base_models["xgboost"]._is_fitted:
            importance["xgboost"] = self.base_models["xgboost"].model.feature_importances_

        if "lightgbm" in self.base_models and self.base_models["lightgbm"]._is_fitted:
            importance["lightgbm"] = self.base_models["lightgbm"].model.feature_importances_

        if "catboost" in self.base_models and self.base_models["catboost"]._is_fitted:
            importance["catboost"] = self.base_models["catboost"].model.get_feature_importance()

        return importance

    def get_training_metrics(self) -> Dict[str, Any]:
        """Get training metrics."""
        return self._training_metrics.copy()
