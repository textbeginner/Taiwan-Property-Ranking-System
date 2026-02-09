"""
FastAPI API Layer for Taiwan Property Ranking System.

This module provides RESTful endpoints for:
- Property listing, search, and filtering
- ML predictions with 9 scopes
- Rankings and statistics
- System health and status

Reference: TO_DO_LIST.md Phase 2 (API Layer)
"""

from src.api.main import create_app, app

__all__ = ["create_app", "app"]
