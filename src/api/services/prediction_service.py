"""
Prediction Service for Taiwan Property Ranking System.

Provides business logic for ML predictions:
- Single property predictions
- Batch predictions
- Comparable transaction queries
- Prediction caching

Reference: TO_DO_LIST.md Phase 2
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.dependencies import MLPipelineWrapper
from src.database.models import CanonicalProperty, SourceListing

logger = logging.getLogger(__name__)

# Constants
PING_TO_SQM = 3.30579
WAN = 10000


class PredictionService:
    """Service for ML prediction operations."""

    def __init__(self, db: Session, ml: MLPipelineWrapper):
        """
        Initialize prediction service.

        Args:
            db: SQLAlchemy session
            ml: ML pipeline wrapper
        """
        self.db = db
        self.ml = ml

    def get_predictions(
        self,
        property_id: str,
        prediction_date: datetime,
    ) -> Optional[Dict[str, Any]]:
        """
        Get all 9 scope predictions for a property.

        Args:
            property_id: Canonical property ID
            prediction_date: Date for prediction (no future leakage)

        Returns:
            Dictionary with predictions or None if not found
        """
        # Get property
        canonical = self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id == property_id
        ).first()

        if not canonical:
            return None

        # Prepare ML input
        property_data = self._prepare_ml_input(canonical)

        # Get prediction if ML is available
        if self.ml.is_loaded:
            try:
                result = self.ml.predict(property_data, prediction_date)
                return self._format_prediction_result(result, canonical)
            except Exception as e:
                logger.warning(f"ML prediction failed for {property_id}: {e}")

        # Return default prediction
        return self._generate_default_prediction(canonical)

    def get_batch_predictions(
        self,
        property_ids: List[str],
        prediction_date: datetime,
        progress_callback: Optional[callable] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """
        Get predictions for multiple properties.

        Args:
            property_ids: List of canonical property IDs
            prediction_date: Date for prediction
            progress_callback: Optional callback(completed, total)

        Returns:
            Dictionary mapping property_id to prediction result
        """
        results = {}

        # Get all properties
        properties = self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id.in_(property_ids)
        ).all()

        total = len(properties)

        for i, canonical in enumerate(properties):
            try:
                prediction = self.get_predictions(canonical.canonical_id, prediction_date)
                results[canonical.canonical_id] = prediction

            except Exception as e:
                logger.warning(f"Batch prediction failed for {canonical.canonical_id}: {e}")
                results[canonical.canonical_id] = None

            if progress_callback:
                progress_callback(i + 1, total)

        return results

    def get_comparables(
        self,
        property_id: str,
        limit: int = 10,
        scope: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get comparable transactions for a property.

        Args:
            property_id: Canonical property ID
            limit: Maximum comparables to return
            scope: Optional scope filter (community, radius, road_section)

        Returns:
            List of comparable transaction dictionaries
        """
        # Get property
        canonical = self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id == property_id
        ).first()

        if not canonical:
            return []

        comparables = []

        # If ML is available, get comparables from multi-scope estimator
        if self.ml.is_loaded and hasattr(self.ml.pipeline, 'multi_scope'):
            try:
                # This would call the actual multi-scope comparable lookup
                pass
            except Exception as e:
                logger.warning(f"ML comparables lookup failed: {e}")

        # Fallback: Query nearby properties
        if canonical.lat and canonical.lon:
            comparables = self._find_nearby_comparables(canonical, limit, scope)

        return comparables

    def compute_price_differential(
        self,
        asking_price_per_ping: float,
        predicted_price_per_ping: float,
    ) -> Tuple[float, float]:
        """
        Compute price differential.

        Args:
            asking_price_per_ping: Asking price per ping (萬/坪)
            predicted_price_per_ping: Predicted price per ping (萬/坪)

        Returns:
            Tuple of (diff_wan, diff_pct)
            - Negative = below market (good deal)
            - Positive = above market (poor deal)
        """
        if predicted_price_per_ping <= 0:
            return 0.0, 0.0

        diff_per_ping = asking_price_per_ping - predicted_price_per_ping
        diff_pct = (diff_per_ping / predicted_price_per_ping) * 100

        return diff_per_ping, diff_pct

    def _prepare_ml_input(self, canonical: CanonicalProperty) -> Dict[str, Any]:
        """Prepare ML pipeline input from canonical property."""
        # Get best source listing
        source = None
        if canonical.source_listings:
            source = max(
                canonical.source_listings,
                key=lambda s: (s.is_active, s.last_seen_at or datetime.min)
            )

        return {
            "property_id": canonical.canonical_id,
            "address": canonical.inferred_address or "",
            "district": canonical.district or "",
            "community": canonical.inferred_community or "",
            "building_area": canonical.building_area_ping or 0.0,
            "asking_price_per_ping": (
                (canonical.reconciled_price_wan / canonical.building_area_ping)
                if canonical.reconciled_price_wan and canonical.building_area_ping
                else 0.0
            ),
            "asking_total_price": canonical.reconciled_price_wan or 0.0,
            "building_type": canonical.building_type or "其他",
            "lat": canonical.lat,
            "lon": canonical.lon,
            "floor": canonical.floor or 1,
            "total_floors": canonical.total_floors or 1,
            "rooms": canonical.rooms or 0,
            "halls": canonical.halls or 0,
            "bathrooms": canonical.bathrooms or 0,
            "building_age_years": canonical.building_age_years or 0,
            "has_parking": source.has_parking if source else False,
            "parking_type": source.parking_type if source else None,
        }

    def _format_prediction_result(
        self,
        result: Any,
        canonical: CanonicalProperty,
    ) -> Dict[str, Any]:
        """Format ML prediction result for API response."""
        asking_price = canonical.reconciled_price_wan or 0.0
        area = canonical.building_area_ping or 1.0

        return {
            "property_id": canonical.canonical_id,
            "predicted_price_per_ping": result.predicted_price_per_ping,
            "predicted_total_price": result.predicted_total_price,
            "asking_price_per_ping": asking_price / area if area > 0 else 0.0,
            "asking_total_price": asking_price,
            "price_differential_pct": result.price_differential_pct,
            "ci_80_lower": result.ci_80_lower,
            "ci_80_upper": result.ci_80_upper,
            "ci_90_lower": result.ci_90_lower,
            "ci_90_upper": result.ci_90_upper,
            "quality_grade": result.quality_grade,
            "total_n_eff": result.total_n_eff,
            "is_consistent": result.is_consistent,
            "active_scopes": result.active_scopes,
            "scope_weights": result.scope_weights,
            "scope_predictions": result.scope_predictions,
            "prediction_date": result.prediction_date.isoformat() if result.prediction_date else None,
            "model_version": result.model_version,
            "feature_version": result.feature_version,
            "cached": result.cached,
        }

    def _generate_default_prediction(self, canonical: CanonicalProperty) -> Dict[str, Any]:
        """Generate default prediction when ML is unavailable."""
        asking_price = canonical.reconciled_price_wan or 0.0
        area = canonical.building_area_ping or 1.0
        price_per_ping = asking_price / area if area > 0 else 0.0

        return {
            "property_id": canonical.canonical_id,
            "predicted_price_per_ping": price_per_ping,
            "predicted_total_price": asking_price,
            "asking_price_per_ping": price_per_ping,
            "asking_total_price": asking_price,
            "price_differential_pct": 0.0,
            "ci_80_lower": price_per_ping * 0.9,
            "ci_80_upper": price_per_ping * 1.1,
            "ci_90_lower": price_per_ping * 0.85,
            "ci_90_upper": price_per_ping * 1.15,
            "quality_grade": "D",
            "total_n_eff": 0.0,
            "is_consistent": True,
            "active_scopes": [],
            "scope_weights": {},
            "scope_predictions": {},
            "prediction_date": datetime.now().isoformat(),
            "model_version": "default",
            "feature_version": "default",
            "cached": False,
        }

    def _find_nearby_comparables(
        self,
        canonical: CanonicalProperty,
        limit: int,
        scope: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Find nearby properties as comparables."""
        comparables = []

        if not canonical.lat or not canonical.lon:
            return comparables

        # Determine search radius based on scope
        radius_degrees = 0.005  # ~500m default
        if scope == "community":
            radius_degrees = 0.001  # ~100m
        elif scope == "radius":
            radius_degrees = 0.003  # ~300m

        # Query nearby properties
        nearby = self.db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id != canonical.canonical_id,
            CanonicalProperty.lat.isnot(None),
            CanonicalProperty.lon.isnot(None),
            CanonicalProperty.lat.between(
                canonical.lat - radius_degrees,
                canonical.lat + radius_degrees
            ),
            CanonicalProperty.lon.between(
                canonical.lon - radius_degrees,
                canonical.lon + radius_degrees
            ),
        ).limit(limit).all()

        for prop in nearby:
            if prop.lat and prop.lon:
                distance = self._haversine_distance(
                    canonical.lat, canonical.lon,
                    prop.lat, prop.lon
                )

                similarity = self._compute_similarity(canonical, prop)

                # Determine scope type
                if distance <= 100:
                    scope_type = "community"
                elif distance <= 500:
                    scope_type = "radius"
                else:
                    scope_type = "road_section"

                price_per_ping = 0.0
                if prop.reconciled_price_wan and prop.building_area_ping:
                    price_per_ping = prop.reconciled_price_wan / prop.building_area_ping

                comparables.append({
                    "id": prop.canonical_id,
                    "address": prop.inferred_address or prop.district or "",
                    "transaction_date": (
                        prop.earliest_first_seen.isoformat()
                        if prop.earliest_first_seen
                        else datetime.now().isoformat()
                    ),
                    "price_per_ping": price_per_ping,
                    "floor": prop.floor or 1,
                    "area_ping": prop.building_area_ping or 0.0,
                    "distance_meters": distance,
                    "similarity_score": similarity,
                    "scope_type": scope_type,
                })

        # Sort by similarity (descending) and distance (ascending)
        comparables.sort(key=lambda x: (-x["similarity_score"], x["distance_meters"]))

        return comparables[:limit]

    def _haversine_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        """Calculate distance between two points in meters."""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371000  # Earth's radius in meters

        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)

        a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        return R * c

    def _compute_similarity(
        self,
        prop1: CanonicalProperty,
        prop2: CanonicalProperty,
    ) -> float:
        """Compute similarity score between two properties."""
        score = 1.0

        # Building type match
        if prop1.building_type != prop2.building_type:
            score *= 0.8

        # Area similarity
        if prop1.building_area_ping and prop2.building_area_ping:
            area_ratio = min(prop1.building_area_ping, prop2.building_area_ping) / \
                         max(prop1.building_area_ping, prop2.building_area_ping)
            score *= area_ratio

        # Age similarity
        if prop1.building_age_years is not None and prop2.building_age_years is not None:
            age_diff = abs(prop1.building_age_years - prop2.building_age_years)
            age_factor = max(0.5, 1.0 - (age_diff / 50))
            score *= age_factor

        # Floor similarity
        if prop1.floor and prop2.floor:
            floor_diff = abs(prop1.floor - prop2.floor)
            floor_factor = max(0.7, 1.0 - (floor_diff / 20))
            score *= floor_factor

        # District match
        if prop1.district != prop2.district:
            score *= 0.7

        return min(1.0, max(0.0, score))
