"""
Status and Health API Endpoints for Taiwan Property Ranking System.

Endpoints:
- GET /api/v1/status - Data freshness, scrape status
- GET /api/v1/health - System health check
- GET /api/v1/model-info - ML model version, training date

Reference: TO_DO_LIST.md Phase 2 D2.4
"""

from __future__ import annotations

import logging
import os
import platform
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.dependencies import (
    get_db,
    get_ml_pipeline,
    get_request_context,
    get_config,
    MLPipelineWrapper,
    RequestContext,
)
from src.api.schemas import (
    ApiResponse,
    HealthCheckResponse,
    DataFreshnessResponse,
    PlatformStatus,
    ModelInfoDetailResponse,
)
from src.database.models import CanonicalProperty, SourceListing, ScrapingSession

logger = logging.getLogger(__name__)

router = APIRouter()

# Track server start time for uptime calculation
_SERVER_START_TIME = time.time()

# API Version
API_VERSION = "1.0.0"

# Staleness threshold (in minutes)
DATA_STALE_THRESHOLD_MINUTES = 120  # 2 hours


# =============================================================================
# Health Check Endpoint
# =============================================================================

@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    System health check endpoint.

    Returns:
    - Overall status: healthy, degraded, or unhealthy
    - Database connection status
    - ML model loading status
    - Cache status
    - Server uptime

    Use this for load balancer health checks.
    """
    logger.info(f"[{ctx.request_id}] Health check")

    # Check database
    db_status = "connected"
    try:
        db.execute("SELECT 1")
    except Exception as e:
        db_status = "disconnected"
        logger.error(f"Database health check failed: {e}")

    # Check ML model
    ml_status = "not_loaded"
    if ml.is_loaded:
        ml_status = "loaded"
    elif ml.error:
        ml_status = "error"

    # Check cache (simplified - always connected for SQLite)
    cache_status = "connected"

    # Determine overall status
    if db_status == "connected" and ml_status == "loaded":
        overall_status = "healthy"
    elif db_status == "disconnected":
        overall_status = "unhealthy"
    else:
        overall_status = "degraded"

    # Calculate uptime
    uptime_seconds = time.time() - _SERVER_START_TIME
    uptime_str = _format_uptime(uptime_seconds)

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.now().isoformat(),
        version=API_VERSION,
        database=db_status,
        ml_model=ml_status,
        cache_status=cache_status,
        uptime=uptime_str,
    )


# =============================================================================
# Data Status Endpoint
# =============================================================================

@router.get("/status", response_model=ApiResponse)
async def get_data_status(
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get data freshness and scraping status.

    Returns:
    - Last scrape timestamp
    - Total and active listing counts
    - Predictions computed count
    - Data age in minutes
    - Staleness indicator
    - Per-platform status breakdown
    """
    logger.info(f"[{ctx.request_id}] Getting data status")

    # Get overall listing counts
    total_listings = db.query(func.count(SourceListing.id)).scalar() or 0
    active_listings = db.query(func.count(SourceListing.id)).filter(
        SourceListing.is_active == True
    ).scalar() or 0

    # Get canonical property count (predictions)
    predictions_computed = db.query(func.count(CanonicalProperty.canonical_id)).scalar() or 0

    # Get last scrape time
    last_scrape = db.query(func.max(SourceListing.last_seen_at)).scalar()
    last_scrape_str = last_scrape.isoformat() if last_scrape else None

    # Calculate data age
    data_age_minutes = 0
    is_stale = True
    if last_scrape:
        age = datetime.now() - last_scrape
        data_age_minutes = int(age.total_seconds() / 60)
        is_stale = data_age_minutes > DATA_STALE_THRESHOLD_MINUTES

    # Get per-platform status
    platform_stats = db.query(
        SourceListing.source_platform,
        func.count(SourceListing.id).label("total"),
        func.sum(SourceListing.is_active.cast(db.bind.dialect.BOOLEAN) if hasattr(db.bind.dialect, 'BOOLEAN') else SourceListing.is_active).label("active"),
        func.max(SourceListing.last_seen_at).label("last_seen"),
    ).group_by(
        SourceListing.source_platform
    ).all()

    platforms: List[PlatformStatus] = []
    for stat in platform_stats:
        last_seen = stat.last_seen
        platform_age_minutes = 0
        if last_seen:
            age = datetime.now() - last_seen
            platform_age_minutes = int(age.total_seconds() / 60)

        platforms.append(PlatformStatus(
            platform=stat.source_platform,
            is_active=platform_age_minutes < DATA_STALE_THRESHOLD_MINUTES,
            last_scraped_at=last_seen.isoformat() if last_seen else None,
            listings_count=stat.total or 0,
            error_rate=0.0,  # Would need error tracking
        ))

    # Get scraping session info if available
    latest_session = db.query(ScrapingSession).order_by(
        ScrapingSession.started_at.desc()
    ).first()

    response = DataFreshnessResponse(
        last_scrape_at=last_scrape_str,
        total_listings=total_listings,
        active_listings=active_listings,
        predictions_computed=predictions_computed,
        data_age_minutes=data_age_minutes,
        is_stale=is_stale,
        platforms=platforms,
    )

    return ApiResponse(
        data=response,
        success=True
    )


# =============================================================================
# Model Info Endpoint
# =============================================================================

@router.get("/model-info", response_model=ApiResponse)
async def get_model_info(
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get ML model information.

    Returns:
    - Model version
    - Training date
    - Training sample count
    - Feature version
    - Performance metrics (MAPE, R2)
    - Component versions
    """
    logger.info(f"[{ctx.request_id}] Getting model info")

    # Default values
    model_info = ModelInfoDetailResponse(
        version="1.0.0",
        trained_at=datetime.now().isoformat(),
        training_samples=0,
        feature_version="v1",
        mape=None,
        r2_score=None,
        components={
            "xgboost": "not_loaded",
            "lightgbm": "not_loaded",
            "catboost": "not_loaded",
            "ridge_meta": "not_loaded",
        },
    )

    if ml.is_loaded and ml.pipeline:
        try:
            # Get pipeline metadata
            pipeline = ml.pipeline

            # Check for feature engineer
            if hasattr(pipeline, 'feature_engineer') and pipeline.feature_engineer:
                fe = pipeline.feature_engineer
                model_info.feature_version = getattr(fe, 'feature_version', 'v1')

            # Check for ensemble
            if hasattr(pipeline, 'ensemble') and pipeline.ensemble:
                ensemble = pipeline.ensemble
                model_info.training_samples = getattr(ensemble, 'n_samples_', 0)

                # Get component status
                components = {}
                if hasattr(ensemble, 'xgb_model') and ensemble.xgb_model:
                    components["xgboost"] = "loaded"
                if hasattr(ensemble, 'lgb_model') and ensemble.lgb_model:
                    components["lightgbm"] = "loaded"
                if hasattr(ensemble, 'cat_model') and ensemble.cat_model:
                    components["catboost"] = "loaded"
                if hasattr(ensemble, 'meta_model') and ensemble.meta_model:
                    components["ridge_meta"] = "loaded"

                model_info.components = components

            # Get training metrics if available
            if hasattr(pipeline, 'training_metrics'):
                metrics = pipeline.training_metrics
                model_info.mape = metrics.get('mape')
                model_info.r2_score = metrics.get('r2')

            # Get model version
            if hasattr(pipeline, 'model_version'):
                model_info.version = pipeline.model_version

            # Get training date
            if hasattr(pipeline, 'trained_at'):
                trained_at = pipeline.trained_at
                if isinstance(trained_at, datetime):
                    model_info.trained_at = trained_at.isoformat()
                else:
                    model_info.trained_at = str(trained_at)

        except Exception as e:
            logger.warning(f"Failed to extract model info: {e}")

    # Add error info if ML failed to load
    additional_info = {}
    if ml.error:
        additional_info["load_error"] = ml.error

    return ApiResponse(
        data={
            "model": model_info,
            "ml_loaded": ml.is_loaded,
            **additional_info,
        },
        success=True
    )


# =============================================================================
# System Info Endpoint
# =============================================================================

@router.get("/system", response_model=ApiResponse)
async def get_system_info(
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get system information.

    Returns environment and system details for debugging.
    """
    logger.info(f"[{ctx.request_id}] Getting system info")

    config = get_config()

    system_info = {
        "version": API_VERSION,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "hostname": platform.node(),
        "cpu_count": os.cpu_count(),
        "uptime": _format_uptime(time.time() - _SERVER_START_TIME),
        "config": {
            "database_path": config.database_path,
            "model_dir": config.model_dir,
            "rate_limit": f"{config.rate_limit_requests}/{config.rate_limit_window_seconds}s",
            "max_page_size": config.max_page_size,
            "debug": config.debug,
        },
    }

    return ApiResponse(
        data=system_info,
        success=True
    )


# =============================================================================
# Scraping Status Endpoint
# =============================================================================

@router.get("/scraping", response_model=ApiResponse)
async def get_scraping_status(
    limit: int = 10,
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get recent scraping session history.

    Returns:
    - Recent scraping sessions
    - Success/failure counts
    - Error details if any
    """
    logger.info(f"[{ctx.request_id}] Getting scraping status")

    # Get recent sessions
    sessions = db.query(ScrapingSession).order_by(
        ScrapingSession.started_at.desc()
    ).limit(limit).all()

    session_data = []
    for session in sessions:
        session_data.append({
            "id": session.id,
            "platform": session.platform,
            "region": session.region,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "status": session.status,
            "listings_scraped": session.listings_scraped,
            "listings_new": session.listings_new,
            "listings_updated": session.listings_updated,
            "errors_count": session.errors_count,
        })

    # Summary statistics
    total_sessions = db.query(func.count(ScrapingSession.id)).scalar() or 0
    successful_sessions = db.query(func.count(ScrapingSession.id)).filter(
        ScrapingSession.status == "completed"
    ).scalar() or 0

    return ApiResponse(
        data={
            "recent_sessions": session_data,
            "total_sessions": total_sessions,
            "successful_sessions": successful_sessions,
            "success_rate": (successful_sessions / total_sessions * 100) if total_sessions > 0 else 0,
        },
        success=True
    )


# =============================================================================
# Helper Functions
# =============================================================================

def _format_uptime(seconds: float) -> str:
    """Format uptime seconds to human-readable string."""
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")

    return " ".join(parts)
