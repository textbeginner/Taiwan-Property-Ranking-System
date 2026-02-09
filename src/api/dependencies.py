"""
FastAPI Dependency Injection for Taiwan Property Ranking System.

This module provides dependency injection for:
- Database sessions
- ML pipeline access
- Prediction cache
- Request context (request_id, timing)

Reference: TO_DO_LIST.md Phase 2 D2.1
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Generator, Optional

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from src.database.models import create_db_engine, get_session, init_database

logger = logging.getLogger(__name__)

# =============================================================================
# Configuration
# =============================================================================

@dataclass
class APIConfig:
    """API configuration settings."""
    database_path: str = "data/test_listings_multi.db"
    cache_path: str = "data/prediction_cache.db"
    model_dir: str = "models"
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60
    cache_ttl_seconds: int = 3600
    max_page_size: int = 100
    default_page_size: int = 20
    request_timeout_seconds: float = 30.0
    debug: bool = False


@lru_cache()
def get_config() -> APIConfig:
    """Get API configuration (cached singleton)."""
    return APIConfig()


# =============================================================================
# Database Dependencies
# =============================================================================

_engine = None
_SessionLocal = None


def _init_db():
    """Initialize database connection."""
    global _engine, _SessionLocal
    if _engine is None:
        from sqlalchemy.orm import sessionmaker
        config = get_config()

        # Ensure data directory exists
        db_path = Path(config.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)

        _engine = create_db_engine(str(db_path))
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)

        # Initialize tables if needed
        init_database(str(db_path))

        logger.info(f"Database initialized at {db_path}")


def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency.

    Yields a SQLAlchemy session and ensures proper cleanup.

    Usage:
        @app.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    _init_db()
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session() -> Generator[Session, None, None]:
    """Context manager for database sessions (non-FastAPI usage)."""
    _init_db()
    db = _SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# =============================================================================
# ML Pipeline Dependencies
# =============================================================================

_ml_pipeline = None
_ml_pipeline_loaded = False
_ml_pipeline_error: Optional[str] = None


def _init_ml_pipeline():
    """Initialize ML pipeline (lazy loading)."""
    global _ml_pipeline, _ml_pipeline_loaded, _ml_pipeline_error

    if _ml_pipeline_loaded:
        return

    try:
        from src.ml.pipeline import MLPipeline
        config = get_config()
        model_dir = Path(config.model_dir)

        if model_dir.exists() and (model_dir / "pipeline_metadata.json").exists():
            _ml_pipeline = MLPipeline()
            _ml_pipeline.load_models(model_dir)
            logger.info(f"ML pipeline loaded from {model_dir}")
        else:
            # Create empty pipeline for inference-only mode
            _ml_pipeline = MLPipeline()
            logger.warning(f"No trained models found at {model_dir}, using untrained pipeline")

        _ml_pipeline_loaded = True
        _ml_pipeline_error = None

    except Exception as e:
        _ml_pipeline_error = str(e)
        logger.error(f"Failed to load ML pipeline: {e}")
        _ml_pipeline_loaded = True  # Mark as attempted


class MLPipelineWrapper:
    """Wrapper for ML pipeline with status tracking."""

    @property
    def is_loaded(self) -> bool:
        _init_ml_pipeline()
        return _ml_pipeline is not None

    @property
    def error(self) -> Optional[str]:
        _init_ml_pipeline()
        return _ml_pipeline_error

    @property
    def pipeline(self):
        _init_ml_pipeline()
        return _ml_pipeline

    def predict(self, property_data: dict, prediction_date: datetime):
        """Generate prediction for a single property."""
        if not self.is_loaded:
            raise RuntimeError(f"ML pipeline not available: {self.error}")
        return self.pipeline.predict(property_data, prediction_date)

    def predict_batch(self, properties_df, prediction_date: datetime, **kwargs):
        """Generate predictions for multiple properties."""
        if not self.is_loaded:
            raise RuntimeError(f"ML pipeline not available: {self.error}")
        return self.pipeline.predict_batch(properties_df, prediction_date, **kwargs)


def get_ml_pipeline() -> MLPipelineWrapper:
    """
    ML pipeline dependency.

    Usage:
        @app.get("/endpoint")
        def endpoint(ml: MLPipelineWrapper = Depends(get_ml_pipeline)):
            ...
    """
    return MLPipelineWrapper()


# =============================================================================
# Prediction Cache Dependencies
# =============================================================================

_prediction_cache = None


def _init_prediction_cache():
    """Initialize prediction cache."""
    global _prediction_cache

    if _prediction_cache is not None:
        return

    try:
        from src.ml.pipeline import PredictionCache
        config = get_config()
        cache_path = Path(config.cache_path)
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        _prediction_cache = PredictionCache(cache_path)
        logger.info(f"Prediction cache initialized at {cache_path}")

    except Exception as e:
        logger.error(f"Failed to initialize prediction cache: {e}")


def get_prediction_cache():
    """
    Prediction cache dependency.

    Usage:
        @app.get("/endpoint")
        def endpoint(cache = Depends(get_prediction_cache)):
            ...
    """
    _init_prediction_cache()
    return _prediction_cache


# =============================================================================
# Request Context Dependencies
# =============================================================================

@dataclass
class RequestContext:
    """Request context with tracing and timing."""
    request_id: str
    start_time: float
    client_ip: Optional[str]
    user_agent: Optional[str]

    @property
    def elapsed_ms(self) -> float:
        """Elapsed time in milliseconds."""
        return (time.time() - self.start_time) * 1000

    def log_request(self, endpoint: str, status_code: int):
        """Log request completion."""
        logger.info(
            f"[{self.request_id}] {endpoint} - {status_code} - {self.elapsed_ms:.2f}ms"
        )


async def get_request_context(request: Request) -> RequestContext:
    """
    Request context dependency with automatic request_id generation.

    Usage:
        @app.get("/endpoint")
        async def endpoint(ctx: RequestContext = Depends(get_request_context)):
            ...
    """
    # Get or generate request ID
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]

    # Get client info
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")

    # Store in request state for middleware access
    request.state.request_id = request_id
    request.state.start_time = time.time()

    return RequestContext(
        request_id=request_id,
        start_time=time.time(),
        client_ip=client_ip,
        user_agent=user_agent
    )


# =============================================================================
# Service Layer Dependencies
# =============================================================================

class PropertyService:
    """Service layer for property operations."""

    def __init__(self, db: Session, ml: MLPipelineWrapper):
        self.db = db
        self.ml = ml

    def get_properties(
        self,
        filters: dict,
        pagination: dict,
        sort: dict,
        ranking: dict
    ):
        """Get properties with filters, pagination, and sorting."""
        from src.api.services.property_service import PropertyQueryService
        service = PropertyQueryService(self.db, self.ml)
        return service.query_properties(filters, pagination, sort, ranking)

    def get_property_by_id(self, property_id: str):
        """Get single property by ID."""
        from src.api.services.property_service import PropertyQueryService
        service = PropertyQueryService(self.db, self.ml)
        return service.get_by_id(property_id)

    def get_predictions(self, property_id: str, prediction_date: datetime):
        """Get all 9 scope predictions for a property."""
        from src.api.services.prediction_service import PredictionService
        service = PredictionService(self.db, self.ml)
        return service.get_predictions(property_id, prediction_date)

    def get_comparables(self, property_id: str, limit: int = 10):
        """Get comparable transactions for a property."""
        from src.api.services.prediction_service import PredictionService
        service = PredictionService(self.db, self.ml)
        return service.get_comparables(property_id, limit)


def get_property_service(
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline)
) -> PropertyService:
    """
    Property service dependency.

    Usage:
        @app.get("/endpoint")
        def endpoint(service: PropertyService = Depends(get_property_service)):
            ...
    """
    return PropertyService(db, ml)


# =============================================================================
# Rate Limiting Dependencies
# =============================================================================

class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self):
        self._requests: dict[str, list[float]] = {}
        self._config = get_config()

    def is_allowed(self, client_id: str) -> tuple[bool, int]:
        """
        Check if request is allowed.

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        now = time.time()
        window_start = now - self._config.rate_limit_window_seconds

        # Get existing requests for client
        if client_id not in self._requests:
            self._requests[client_id] = []

        # Remove old requests outside window
        self._requests[client_id] = [
            t for t in self._requests[client_id]
            if t > window_start
        ]

        # Check limit
        current_count = len(self._requests[client_id])
        remaining = self._config.rate_limit_requests - current_count

        if current_count >= self._config.rate_limit_requests:
            return False, 0

        # Record this request
        self._requests[client_id].append(now)

        return True, remaining - 1


_rate_limiter = RateLimiter()


def get_rate_limiter() -> RateLimiter:
    """Rate limiter dependency."""
    return _rate_limiter
