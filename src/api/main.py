"""
FastAPI Application for Taiwan Property Ranking System.

Main entry point for the API server providing:
- Property listing, search, and filtering
- ML predictions with 9 scopes
- Rankings and statistics
- System health and status

Reference: TO_DO_LIST.md Phase 2 (API Layer)

Usage:
    uvicorn src.api.main:app --reload --port 8000
    python -m src.api.main
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.api.middleware import setup_middleware
from src.api.dependencies import get_config, _init_db, _init_ml_pipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# API Version
API_VERSION = "1.0.0"
API_PREFIX = "/api/v1"


# =============================================================================
# Application Lifespan
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Initialize database connection
    - Load ML models
    - Cleanup on shutdown
    """
    # Startup
    logger.info("Starting Taiwan Property Ranking System API...")

    try:
        # Initialize database
        _init_db()
        logger.info("Database initialized")

        # Initialize ML pipeline (lazy load)
        _init_ml_pipeline()
        logger.info("ML pipeline initialized")

        logger.info(f"API ready at version {API_VERSION}")

    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down API...")
    logger.info("Cleanup complete")


# =============================================================================
# Create Application
# =============================================================================

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    config = get_config()

    app = FastAPI(
        title="Taiwan Property Ranking System API",
        description="""
        ML-powered real estate investment tool for Taiwan.

        ## Features

        - **Property Search**: Filter and sort properties across multiple platforms
        - **ML Predictions**: 9-scope price predictions with Bayesian fusion
        - **Rankings**: Combined and individual scope rankings
        - **Statistics**: District-level market analysis

        ## Authentication

        Currently no authentication required (local development).

        ## Rate Limiting

        - 100 requests per minute per IP
        - 429 response when limit exceeded
        """,
        version=API_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        debug=config.debug,
    )

    # Setup middleware
    setup_middleware(app)

    # Include routers
    _include_routers(app)

    return app


def _include_routers(app: FastAPI) -> None:
    """Include all API routers."""
    from src.api.routes import properties, search, status

    # Property endpoints
    app.include_router(
        properties.router,
        prefix=API_PREFIX,
        tags=["Properties"]
    )

    # Search and ranking endpoints
    app.include_router(
        search.router,
        prefix=API_PREFIX,
        tags=["Search & Rankings"]
    )

    # Status and health endpoints
    app.include_router(
        status.router,
        prefix=API_PREFIX,
        tags=["Status & Health"]
    )

    # Root health check (no prefix)
    @app.get("/health", tags=["Health"])
    async def root_health():
        """Root health check endpoint."""
        return {"status": "healthy", "version": API_VERSION}


# =============================================================================
# Application Instance
# =============================================================================

app = create_app()


# =============================================================================
# Exception Handlers
# =============================================================================

@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle ValueError exceptions."""
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": str(exc),
            "error_code": "VALIDATION_ERROR",
        }
    )


@app.exception_handler(KeyError)
async def key_error_handler(request, exc):
    """Handle KeyError exceptions."""
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": f"Resource not found: {str(exc)}",
            "error_code": "NOT_FOUND",
        }
    )


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn

    config = get_config()

    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=config.debug,
        log_level="info" if config.debug else "warning",
    )
