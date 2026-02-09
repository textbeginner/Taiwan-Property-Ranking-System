"""
API Routes for Taiwan Property Ranking System.

This package contains all API endpoint definitions:
- properties: Property listing, detail, predictions
- search: Search and ranking endpoints
- status: Health and status endpoints
"""

from src.api.routes import properties, search, status

__all__ = ["properties", "search", "status"]
