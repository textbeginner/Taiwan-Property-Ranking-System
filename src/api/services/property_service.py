"""
Property Query Service for Taiwan Property Ranking System.

Provides business logic for property queries:
- Complex filtering
- Pagination
- Sorting
- Response transformation

Reference: TO_DO_LIST.md Phase 2
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session

from src.api.dependencies import MLPipelineWrapper
from src.database.models import CanonicalProperty, SourceListing

logger = logging.getLogger(__name__)


class PropertyQueryService:
    """Service for querying and transforming property data."""

    def __init__(self, db: Session, ml: MLPipelineWrapper):
        """
        Initialize property query service.

        Args:
            db: SQLAlchemy session
            ml: ML pipeline wrapper for predictions
        """
        self.db = db
        self.ml = ml

    def query_properties(
        self,
        filters: Dict[str, Any],
        pagination: Dict[str, Any],
        sort: Dict[str, Any],
        ranking: Dict[str, Any],
    ) -> Tuple[List[CanonicalProperty], int]:
        """
        Query properties with filters, pagination, and sorting.

        Args:
            filters: Filter criteria
            pagination: Page and page_size
            sort: Sort column and direction
            ranking: Ranking configuration

        Returns:
            Tuple of (properties list, total count)
        """
        query = self.db.query(CanonicalProperty)

        # Apply filters
        query = self._apply_filters(query, filters)

        # Get total count before pagination
        total = query.count()

        # Apply sorting
        query = self._apply_sorting(query, sort)

        # Apply pagination
        page = pagination.get("page", 1)
        page_size = pagination.get("page_size", 20)
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        properties = query.all()

        return properties, total

    def get_by_id(self, property_id: str) -> Optional[CanonicalProperty]:
        """
        Get a single property by ID.

        Args:
            property_id: Canonical property ID

        Returns:
            CanonicalProperty or None if not found
        """
        return self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id == property_id
        ).first()

    def get_by_ids(self, property_ids: List[str]) -> List[CanonicalProperty]:
        """
        Get multiple properties by IDs.

        Args:
            property_ids: List of canonical property IDs

        Returns:
            List of CanonicalProperty
        """
        return self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id.in_(property_ids)
        ).all()

    def get_by_district(
        self,
        district: str,
        limit: int = 100,
    ) -> List[CanonicalProperty]:
        """
        Get properties in a specific district.

        Args:
            district: District name
            limit: Maximum results

        Returns:
            List of CanonicalProperty
        """
        return self.db.query(CanonicalProperty).filter(
            CanonicalProperty.district == district
        ).limit(limit).all()

    def get_nearby(
        self,
        lat: float,
        lon: float,
        radius_degrees: float = 0.005,  # ~500m
        limit: int = 50,
        exclude_id: Optional[str] = None,
    ) -> List[CanonicalProperty]:
        """
        Get properties near a location.

        Args:
            lat: Latitude
            lon: Longitude
            radius_degrees: Search radius in degrees
            limit: Maximum results
            exclude_id: Property ID to exclude

        Returns:
            List of nearby CanonicalProperty
        """
        query = self.db.query(CanonicalProperty).filter(
            CanonicalProperty.lat.isnot(None),
            CanonicalProperty.lon.isnot(None),
            CanonicalProperty.lat.between(lat - radius_degrees, lat + radius_degrees),
            CanonicalProperty.lon.between(lon - radius_degrees, lon + radius_degrees),
        )

        if exclude_id:
            query = query.filter(CanonicalProperty.canonical_id != exclude_id)

        return query.limit(limit).all()

    def search_by_address(
        self,
        address_query: str,
        limit: int = 20,
    ) -> List[CanonicalProperty]:
        """
        Search properties by address text.

        Args:
            address_query: Address search string
            limit: Maximum results

        Returns:
            List of matching CanonicalProperty
        """
        return self.db.query(CanonicalProperty).filter(
            or_(
                CanonicalProperty.inferred_address.contains(address_query),
                CanonicalProperty.inferred_community.contains(address_query),
            )
        ).limit(limit).all()

    def get_statistics(self, district: Optional[str] = None) -> Dict[str, Any]:
        """
        Get aggregate statistics.

        Args:
            district: Optional district filter

        Returns:
            Dictionary of statistics
        """
        query = self.db.query(
            func.count(CanonicalProperty.canonical_id).label("total"),
            func.avg(CanonicalProperty.reconciled_price_wan).label("avg_price"),
            func.min(CanonicalProperty.reconciled_price_wan).label("min_price"),
            func.max(CanonicalProperty.reconciled_price_wan).label("max_price"),
            func.avg(CanonicalProperty.building_area_ping).label("avg_area"),
        )

        if district:
            query = query.filter(CanonicalProperty.district == district)

        result = query.first()

        return {
            "total_count": result.total or 0,
            "avg_price_wan": round(result.avg_price or 0, 2),
            "min_price_wan": round(result.min_price or 0, 2),
            "max_price_wan": round(result.max_price or 0, 2),
            "avg_area_ping": round(result.avg_area or 0, 2),
        }

    def _apply_filters(self, query, filters: Dict[str, Any]):
        """Apply filter criteria to query."""
        # District filter
        if "districts" in filters and filters["districts"]:
            query = query.filter(CanonicalProperty.district.in_(filters["districts"]))

        # Building type filter
        if "building_types" in filters and filters["building_types"]:
            query = query.filter(
                CanonicalProperty.building_type.in_(filters["building_types"])
            )

        # Quality grade filter
        if "quality_grades" in filters and filters["quality_grades"]:
            query = query.filter(
                CanonicalProperty.data_quality_grade.in_(filters["quality_grades"])
            )

        # Price range
        if "price_min" in filters and filters["price_min"] is not None:
            query = query.filter(
                CanonicalProperty.reconciled_price_wan >= filters["price_min"]
            )
        if "price_max" in filters and filters["price_max"] is not None:
            query = query.filter(
                CanonicalProperty.reconciled_price_wan <= filters["price_max"]
            )

        # Area range
        if "area_min" in filters and filters["area_min"] is not None:
            query = query.filter(
                CanonicalProperty.building_area_ping >= filters["area_min"]
            )
        if "area_max" in filters and filters["area_max"] is not None:
            query = query.filter(
                CanonicalProperty.building_area_ping <= filters["area_max"]
            )

        # Age range
        if "age_min" in filters and filters["age_min"] is not None:
            query = query.filter(
                CanonicalProperty.building_age_years >= filters["age_min"]
            )
        if "age_max" in filters and filters["age_max"] is not None:
            query = query.filter(
                CanonicalProperty.building_age_years <= filters["age_max"]
            )

        # Floor exclusions
        if filters.get("exclude_ground_floor"):
            query = query.filter(
                or_(CanonicalProperty.floor > 1, CanonicalProperty.floor.is_(None))
            )
        if filters.get("exclude_top_floor"):
            query = query.filter(
                or_(
                    CanonicalProperty.floor < CanonicalProperty.total_floors,
                    CanonicalProperty.floor.is_(None),
                )
            )

        # Room count
        if "rooms_min" in filters and filters["rooms_min"] is not None:
            query = query.filter(CanonicalProperty.rooms >= filters["rooms_min"])
        if "rooms_max" in filters and filters["rooms_max"] is not None:
            query = query.filter(CanonicalProperty.rooms <= filters["rooms_max"])

        return query

    def _apply_sorting(self, query, sort: Dict[str, Any]):
        """Apply sorting to query."""
        column_name = sort.get("column", "reconciled_price_wan")
        direction = sort.get("direction", "asc")

        column_mapping = {
            "price": CanonicalProperty.reconciled_price_wan,
            "asking_price_wan": CanonicalProperty.reconciled_price_wan,
            "predicted_price_wan": CanonicalProperty.reconciled_price_wan,
            "area": CanonicalProperty.building_area_ping,
            "building_area_ping": CanonicalProperty.building_area_ping,
            "age": CanonicalProperty.building_age_years,
            "days_on_market": CanonicalProperty.true_listing_age_days,
            "quality_grade": CanonicalProperty.data_quality_grade,
            "first_seen": CanonicalProperty.earliest_first_seen,
        }

        column = column_mapping.get(column_name, CanonicalProperty.reconciled_price_wan)

        if direction == "desc":
            return query.order_by(column.desc().nullslast())
        else:
            return query.order_by(column.asc().nullsfirst())
