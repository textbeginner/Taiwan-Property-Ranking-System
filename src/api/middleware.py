"""
FastAPI Middleware for Taiwan Property Ranking System.

This module provides middleware for:
- Request logging with request_id
- Error handling with structured responses
- Rate limiting
- CORS configuration
- Response timing

Reference: TO_DO_LIST.md Phase 2 D2.1
"""

from __future__ import annotations

import logging
import time
import traceback
import uuid
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.api.dependencies import get_rate_limiter, get_config

logger = logging.getLogger(__name__)


# =============================================================================
# Request Logging Middleware
# =============================================================================

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for request/response logging with request_id tracking.

    Adds:
    - X-Request-ID header (generates if not present)
    - X-Response-Time header
    - Structured logging for all requests
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate or extract request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]

        # Store in request state
        request.state.request_id = request_id
        request.state.start_time = time.time()

        # Log request
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} - Started"
        )

        try:
            # Process request
            response = await call_next(request)

            # Calculate response time
            elapsed_ms = (time.time() - request.state.start_time) * 1000

            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{elapsed_ms:.2f}ms"

            # Log completion
            logger.info(
                f"[{request_id}] {request.method} {request.url.path} - "
                f"{response.status_code} - {elapsed_ms:.2f}ms"
            )

            return response

        except Exception as e:
            # Log error
            elapsed_ms = (time.time() - request.state.start_time) * 1000
            logger.error(
                f"[{request_id}] {request.method} {request.url.path} - "
                f"ERROR - {elapsed_ms:.2f}ms - {str(e)}"
            )
            raise


# =============================================================================
# Error Handling Middleware
# =============================================================================

class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """
    Global error handling middleware.

    Catches all unhandled exceptions and returns structured error responses.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)

        except Exception as e:
            # Get request ID if available
            request_id = getattr(request.state, "request_id", "unknown")

            # Log full traceback
            logger.exception(
                f"[{request_id}] Unhandled exception: {str(e)}\n"
                f"{traceback.format_exc()}"
            )

            # Determine error response
            config = get_config()

            error_response = {
                "success": False,
                "error": str(e) if config.debug else "Internal server error",
                "error_code": "INTERNAL_ERROR",
                "request_id": request_id,
            }

            if config.debug:
                error_response["traceback"] = traceback.format_exc()

            return JSONResponse(
                status_code=500,
                content=error_response,
                headers={"X-Request-ID": request_id}
            )


# =============================================================================
# Rate Limiting Middleware
# =============================================================================

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware.

    Limits requests per client based on IP address.
    Returns 429 Too Many Requests when limit exceeded.
    """

    # Paths excluded from rate limiting
    EXCLUDED_PATHS = {"/health", "/api/v1/health", "/docs", "/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for excluded paths
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        # Get client identifier (IP address)
        client_ip = request.client.host if request.client else "unknown"

        # Check rate limit
        rate_limiter = get_rate_limiter()
        is_allowed, remaining = rate_limiter.is_allowed(client_ip)

        if not is_allowed:
            request_id = getattr(request.state, "request_id", "unknown")
            config = get_config()

            logger.warning(
                f"[{request_id}] Rate limit exceeded for {client_ip}"
            )

            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error": "Rate limit exceeded. Please try again later.",
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "request_id": request_id,
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-RateLimit-Limit": str(config.rate_limit_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(config.rate_limit_window_seconds),
                    "Retry-After": str(config.rate_limit_window_seconds),
                }
            )

        # Process request and add rate limit headers
        response = await call_next(request)

        config = get_config()
        response.headers["X-RateLimit-Limit"] = str(config.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(config.rate_limit_window_seconds)

        return response


# =============================================================================
# CORS Configuration
# =============================================================================

def configure_cors(app: FastAPI) -> None:
    """
    Configure CORS for the FastAPI application.

    Allows:
    - All origins in development (configurable)
    - Specific frontend origins in production
    - Standard CORS headers and methods
    """
    config = get_config()

    # Define allowed origins
    if config.debug:
        # Allow all in development
        origins = ["*"]
    else:
        # Restrict in production
        origins = [
            "http://localhost:5173",      # Vite dev server
            "http://localhost:3000",      # Alternative dev port
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            # Add production domains here
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Request-ID",
            "X-Requested-With",
            "Accept",
            "Origin",
        ],
        expose_headers=[
            "X-Request-ID",
            "X-Response-Time",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
        ],
        max_age=3600,  # Cache preflight for 1 hour
    )


# =============================================================================
# Apply All Middleware
# =============================================================================

def setup_middleware(app: FastAPI) -> None:
    """
    Apply all middleware to the FastAPI application.

    Middleware is applied in reverse order (last added = first executed):
    1. CORS (outermost)
    2. Request Logging
    3. Error Handling
    4. Rate Limiting (innermost)
    """
    # Note: Middleware is executed in reverse order of addition

    # Rate limiting (innermost - executes last on request, first on response)
    app.add_middleware(RateLimitMiddleware)

    # Error handling
    app.add_middleware(ErrorHandlingMiddleware)

    # Request logging
    app.add_middleware(RequestLoggingMiddleware)

    # CORS (outermost - executes first on request, last on response)
    configure_cors(app)

    logger.info("All middleware configured successfully")
