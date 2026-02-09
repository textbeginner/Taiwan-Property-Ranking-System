"""
Property API Endpoints for Taiwan Property Ranking System.

Endpoints:
- GET /api/v1/properties - List with filters, pagination, sorting
- GET /api/v1/properties/{id} - Property detail with predictions
- GET /api/v1/properties/{id}/predictions - All 9 scope predictions
- GET /api/v1/properties/{id}/comparables - Comparable transactions

Reference: TO_DO_LIST.md Phase 2 D2.2
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.dependencies import (
    get_db,
    get_ml_pipeline,
    get_request_context,
    MLPipelineWrapper,
    RequestContext,
)
from src.api.schemas import (
    PropertyResponse,
    PredictionDetailsResponse,
    PredictionScopeResponse,
    ComparableTransactionResponse,
    PriceTrendPointResponse,
    FusedPredictionResponse,
    ModelInfoResponse,
    ApiResponse,
    PaginationResponse,
    TaoyuanDistrict,
    BuildingType,
    QualityGrade,
    UrgencyTier,
    SortColumn,
    SortDirection,
)
from src.database.models import CanonicalProperty, SourceListing, PriceHistory

logger = logging.getLogger(__name__)

router = APIRouter()


# =============================================================================
# Constants
# =============================================================================

PING_TO_SQM = 3.30579
WAN = 10000

# Urgency tier thresholds (days)
URGENCY_THRESHOLDS = {
    "FRESH": 7,
    "NORMAL": 30,
    "AGING": 60,
    "STALE": 90,
}


# =============================================================================
# Helper Functions
# =============================================================================

def _compute_urgency_tier(days_on_market: int) -> UrgencyTier:
    """Compute urgency tier from days on market."""
    if days_on_market <= URGENCY_THRESHOLDS["FRESH"]:
        return UrgencyTier.FRESH
    elif days_on_market <= URGENCY_THRESHOLDS["NORMAL"]:
        return UrgencyTier.NORMAL
    elif days_on_market <= URGENCY_THRESHOLDS["AGING"]:
        return UrgencyTier.AGING
    else:
        return UrgencyTier.STALE


def _compute_price_diff(asking_price: float, predicted_price: float) -> tuple[float, float]:
    """
    Compute price differential.

    Returns:
        Tuple of (diff_wan, diff_pct)
    """
    if predicted_price <= 0:
        return 0.0, 0.0

    diff_wan = asking_price - predicted_price
    diff_pct = (diff_wan / predicted_price) * 100

    return diff_wan, diff_pct


def _canonical_to_response(
    canonical: CanonicalProperty,
    source: Optional[SourceListing] = None,
    prediction_date: Optional[datetime] = None,
    ml_pipeline: Optional[MLPipelineWrapper] = None,
) -> PropertyResponse:
    """
    Convert CanonicalProperty to PropertyResponse.

    Handles:
    - Field mapping to camelCase
    - Default value handling
    - Computed field derivation
    - ML prediction integration (if available)
    """
    # Get best source listing
    if source is None and canonical.source_listings:
        # Prefer active listings, then most recent
        source = max(
            canonical.source_listings,
            key=lambda s: (s.is_active, s.last_seen_at or datetime.min)
        )

    # Compute days on market
    if canonical.earliest_first_seen:
        days_on_market = (datetime.now() - canonical.earliest_first_seen).days
    elif canonical.true_listing_age_days:
        days_on_market = canonical.true_listing_age_days
    else:
        days_on_market = 0

    # Compute urgency tier
    urgency_tier = _compute_urgency_tier(days_on_market)

    # Get price per ping
    price_per_ping = 0.0
    if canonical.reconciled_price_wan and canonical.building_area_ping:
        price_per_ping = canonical.reconciled_price_wan / canonical.building_area_ping

    # Default predicted price (same as asking until ML prediction)
    predicted_price_wan = canonical.reconciled_price_wan or 0.0
    predicted_price_per_ping = price_per_ping
    price_ci_lower = price_per_ping * 0.9  # Default 10% CI
    price_ci_upper = price_per_ping * 1.1
    quality_grade = QualityGrade.D  # Default until computed

    # Try to get ML prediction if pipeline available
    if ml_pipeline and ml_pipeline.is_loaded and prediction_date:
        try:
            property_data = _canonical_to_ml_input(canonical, source)
            result = ml_pipeline.predict(property_data, prediction_date)

            if result:
                predicted_price_per_ping = result.predicted_price_per_ping
                predicted_price_wan = result.predicted_total_price
                price_ci_lower = result.ci_90_lower
                price_ci_upper = result.ci_90_upper
                quality_grade = QualityGrade(result.quality_grade)

        except Exception as e:
            logger.warning(f"ML prediction failed for {canonical.canonical_id}: {e}")

    # Compute price differential
    asking_price = canonical.reconciled_price_wan or 0.0
    diff_wan, diff_pct = _compute_price_diff(asking_price, predicted_price_wan)

    # Get district enum
    district = _parse_district(canonical.district)

    # Get building type enum
    building_type = _parse_building_type(canonical.building_type)

    return PropertyResponse(
        id=canonical.canonical_id,
        source_listing_id=source.source_listing_id if source else "",
        source_platform=source.source_platform if source else "unknown",
        title=source.listing_title if source and source.listing_title else f"Property in {district.value}",
        inferred_address=canonical.inferred_address or canonical.district or "",
        inferred_community=canonical.inferred_community,
        raw_address=source.raw_address if source else "",
        district=district,
        asking_price_wan=asking_price,
        predicted_price_wan=predicted_price_wan,
        price_per_ping=price_per_ping,
        predicted_price_per_ping=predicted_price_per_ping,
        price_diff_wan=diff_wan,
        price_diff_pct=diff_pct,
        price_ci_lower=price_ci_lower,
        price_ci_upper=price_ci_upper,
        building_area_ping=canonical.building_area_ping or 0.0,
        building_age_years=canonical.building_age_years or 0,
        floor=canonical.floor or 1,
        total_floors=canonical.total_floors or 1,
        rooms=canonical.rooms or 0,
        halls=canonical.halls or 0,
        bathrooms=canonical.bathrooms or 0,
        building_type=building_type,
        listing_url=canonical.best_listing_url or (source.listing_url if source else ""),
        photos_count=source.photo_count if source else 0,
        has_floor_plan=source.has_floor_plan if source else False,
        agent_name=source.agent_name if source else None,
        agent_verified=source.agent_verified if source else False,
        lat=canonical.lat,
        lon=canonical.lon,
        days_on_market=days_on_market,
        urgency_tier=urgency_tier,
        quality_grade=quality_grade,
        score=0.0,  # Computed by ranking
        first_seen_at=(
            canonical.earliest_first_seen.isoformat()
            if canonical.earliest_first_seen
            else datetime.now().isoformat()
        ),
        last_seen_at=(
            source.last_seen_at.isoformat()
            if source and source.last_seen_at
            else datetime.now().isoformat()
        ),
        scraped_at=(
            source.updated_at.isoformat()
            if source and source.updated_at
            else datetime.now().isoformat()
        ),
    )


def _parse_district(district_str: Optional[str]) -> TaoyuanDistrict:
    """Parse district string to enum."""
    if not district_str:
        return TaoyuanDistrict.TAOYUAN  # Default

    for district in TaoyuanDistrict:
        if district.value in district_str or district_str in district.value:
            return district

    return TaoyuanDistrict.TAOYUAN


def _parse_building_type(building_type_str: Optional[str]) -> BuildingType:
    """Parse building type string to enum."""
    if not building_type_str:
        return BuildingType.OTHER

    type_mapping = {
        "大樓": BuildingType.APARTMENT_BUILDING,
        "住宅大樓": BuildingType.APARTMENT_BUILDING,
        "公寓": BuildingType.APARTMENT,
        "透天": BuildingType.TOWNHOUSE,
        "別墅": BuildingType.VILLA,
        "套房": BuildingType.STUDIO,
        "華廈": BuildingType.HUASHA,
        "店面": BuildingType.STORE,
        "廠房": BuildingType.FACTORY,
        "辦公": BuildingType.OFFICE,
        "土地": BuildingType.LAND,
    }

    for key, value in type_mapping.items():
        if key in building_type_str:
            return value

    return BuildingType.OTHER


def _canonical_to_ml_input(
    canonical: CanonicalProperty,
    source: Optional[SourceListing] = None
) -> dict:
    """Convert CanonicalProperty to ML pipeline input format."""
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


# =============================================================================
# Property List Endpoint
# =============================================================================

@router.get("/properties", response_model=ApiResponse)
async def list_properties(
    # Pagination
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),

    # Filters
    districts: Optional[List[str]] = Query(None, description="Filter by districts"),
    building_types: Optional[List[str]] = Query(None, description="Filter by building types"),
    quality_grades: Optional[List[str]] = Query(None, description="Filter by quality grades"),
    urgency_tiers: Optional[List[str]] = Query(None, description="Filter by urgency tiers"),
    price_min: Optional[float] = Query(None, ge=0, description="Minimum price (萬)"),
    price_max: Optional[float] = Query(None, ge=0, description="Maximum price (萬)"),
    area_min: Optional[float] = Query(None, ge=0, description="Minimum area (坪)"),
    area_max: Optional[float] = Query(None, ge=0, description="Maximum area (坪)"),
    age_min: Optional[int] = Query(None, ge=0, description="Minimum building age"),
    age_max: Optional[int] = Query(None, ge=0, description="Maximum building age"),
    price_diff_min: Optional[float] = Query(None, description="Minimum price diff %"),
    price_diff_max: Optional[float] = Query(None, description="Maximum price diff %"),

    # Sorting
    sort_by: SortColumn = Query(SortColumn.PRICE_DIFF_PCT, description="Sort column"),
    sort_dir: SortDirection = Query(SortDirection.ASC, description="Sort direction"),

    # Dependencies
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    List properties with filtering, pagination, and sorting.

    Returns paginated list of properties with their current predictions.

    Filter Parameters:
    - districts: List of Taoyuan districts
    - building_types: List of building types
    - quality_grades: A, B, C, D quality grades
    - urgency_tiers: FRESH, NORMAL, AGING, STALE
    - price_min/max: Price range in 萬
    - area_min/max: Area range in 坪
    - age_min/max: Building age range
    - price_diff_min/max: Price differential percentage range
    """
    logger.info(f"[{ctx.request_id}] Listing properties - page {page}, size {page_size}")

    # Build query
    query = db.query(CanonicalProperty)

    # Apply filters
    if districts:
        district_values = [d for d in districts if d]
        if district_values:
            query = query.filter(CanonicalProperty.district.in_(district_values))

    if building_types:
        query = query.filter(CanonicalProperty.building_type.in_(building_types))

    if quality_grades:
        query = query.filter(CanonicalProperty.data_quality_grade.in_(quality_grades))

    if price_min is not None:
        query = query.filter(CanonicalProperty.reconciled_price_wan >= price_min)

    if price_max is not None:
        query = query.filter(CanonicalProperty.reconciled_price_wan <= price_max)

    if area_min is not None:
        query = query.filter(CanonicalProperty.building_area_ping >= area_min)

    if area_max is not None:
        query = query.filter(CanonicalProperty.building_area_ping <= area_max)

    if age_min is not None:
        query = query.filter(CanonicalProperty.building_age_years >= age_min)

    if age_max is not None:
        query = query.filter(CanonicalProperty.building_age_years <= age_max)

    # Get total count
    total = query.count()

    # Apply sorting
    sort_mapping = {
        SortColumn.ASKING_PRICE: CanonicalProperty.reconciled_price_wan,
        SortColumn.BUILDING_AREA: CanonicalProperty.building_area_ping,
        SortColumn.QUALITY_GRADE: CanonicalProperty.data_quality_grade,
        SortColumn.FIRST_SEEN: CanonicalProperty.earliest_first_seen,
    }

    sort_column = sort_mapping.get(sort_by, CanonicalProperty.reconciled_price_wan)
    if sort_dir == SortDirection.DESC:
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * page_size
    properties = query.offset(offset).limit(page_size).all()

    # Convert to response
    prediction_date = datetime.now()
    property_responses = [
        _canonical_to_response(p, prediction_date=prediction_date, ml_pipeline=ml)
        for p in properties
    ]

    logger.info(f"[{ctx.request_id}] Returning {len(property_responses)} properties (total: {total})")

    return ApiResponse(
        data={"properties": property_responses},
        success=True,
        pagination=PaginationResponse(
            page=page,
            page_size=page_size,
            total=total
        )
    )


# =============================================================================
# Property Detail Endpoint
# =============================================================================

@router.get("/properties/{property_id}", response_model=ApiResponse)
async def get_property(
    property_id: str,
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get detailed property information with predictions.

    Returns complete property details including:
    - Property attributes
    - Current ML predictions
    - Confidence intervals
    - Quality metrics
    """
    logger.info(f"[{ctx.request_id}] Getting property {property_id}")

    # Query property
    canonical = db.query(CanonicalProperty).filter(
        CanonicalProperty.canonical_id == property_id
    ).first()

    if not canonical:
        raise HTTPException(status_code=404, detail=f"Property not found: {property_id}")

    # Convert to response with predictions
    prediction_date = datetime.now()
    property_response = _canonical_to_response(
        canonical,
        prediction_date=prediction_date,
        ml_pipeline=ml
    )

    return ApiResponse(
        data=property_response,
        success=True
    )


# =============================================================================
# Property Predictions Endpoint
# =============================================================================

@router.get("/properties/{property_id}/predictions", response_model=ApiResponse)
async def get_property_predictions(
    property_id: str,
    prediction_date: Optional[str] = Query(None, description="Prediction date (ISO format)"),
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get all 9 scope predictions for a property.

    Returns:
    - All prediction scopes with confidence intervals
    - Fused prediction with Bayesian weights
    - Quality metrics and consistency score
    - Model information
    """
    logger.info(f"[{ctx.request_id}] Getting predictions for {property_id}")

    # Parse prediction date
    pred_date = datetime.now()
    if prediction_date:
        try:
            pred_date = datetime.fromisoformat(prediction_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid prediction_date format")

    # Query property
    canonical = db.query(CanonicalProperty).filter(
        CanonicalProperty.canonical_id == property_id
    ).first()

    if not canonical:
        raise HTTPException(status_code=404, detail=f"Property not found: {property_id}")

    # Get property response
    property_response = _canonical_to_response(canonical, prediction_date=pred_date, ml_pipeline=ml)

    # Generate predictions if ML is available
    scopes: List[PredictionScopeResponse] = []
    fused_prediction = FusedPredictionResponse(
        price_wan=property_response.predictedPriceWan,
        price_per_ping=property_response.predictedPricePerPing,
        ci_lower=property_response.priceCiLower,
        ci_upper=property_response.priceCiUpper,
    )
    consistency = 1.0

    if ml.is_loaded:
        try:
            property_data = _canonical_to_ml_input(canonical)
            result = ml.predict(property_data, pred_date)

            if result and result.scope_predictions:
                # Convert scope predictions to response format
                for scope_id, scope_data in result.scope_predictions.items():
                    scope_response = PredictionScopeResponse(
                        scope_id=scope_id,
                        scope_name=_scope_id_to_name(scope_id),
                        predicted_price_wan=scope_data.get("predicted_total", 0.0),
                        predicted_price_per_ping=scope_data.get("mean", 0.0),
                        ci_lower=scope_data.get("ci_90_lower", 0.0),
                        ci_upper=scope_data.get("ci_90_upper", 0.0),
                        n_eff=scope_data.get("n_eff", 0.0),
                        quality_grade=QualityGrade(scope_data.get("quality_grade", "D")),
                        weight=result.scope_weights.get(scope_id, 0.0),
                    )
                    scopes.append(scope_response)

                # Update fused prediction
                fused_prediction = FusedPredictionResponse(
                    price_wan=result.predicted_total_price,
                    price_per_ping=result.predicted_price_per_ping,
                    ci_lower=result.ci_90_lower,
                    ci_upper=result.ci_90_upper,
                )

                consistency = 1.0 if result.is_consistent else 0.5

        except Exception as e:
            logger.warning(f"Failed to get predictions: {e}")

    # Default scopes if none computed
    if not scopes:
        scopes = _generate_default_scopes(property_response)

    # Get price trend
    price_trend = _get_price_trend(db, property_id, canonical)
    trend_pct = _compute_trend_pct(price_trend)

    # Build full response
    prediction_details = PredictionDetailsResponse(
        property=property_response,
        scopes=scopes,
        comparables=[],  # Populated by /comparables endpoint
        price_trend=price_trend,
        trend_pct=trend_pct,
        consistency=consistency,
        fused_prediction=fused_prediction,
        model_info=ModelInfoResponse(
            version="1.0.0",
            training_samples=0,
            last_updated=datetime.now().isoformat(),
        ),
    )

    return ApiResponse(
        data=prediction_details,
        success=True
    )


# =============================================================================
# Property Comparables Endpoint
# =============================================================================

@router.get("/properties/{property_id}/comparables", response_model=ApiResponse)
async def get_property_comparables(
    property_id: str,
    limit: int = Query(10, ge=1, le=50, description="Maximum comparables to return"),
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get comparable transactions for a property.

    Returns nearby transactions used in prediction scopes:
    - Community comparables
    - Radius-based comparables (30m-500m)
    - Road section comparables

    Each comparable includes distance, similarity score, and scope type.
    """
    logger.info(f"[{ctx.request_id}] Getting comparables for {property_id}")

    # Query property
    canonical = db.query(CanonicalProperty).filter(
        CanonicalProperty.canonical_id == property_id
    ).first()

    if not canonical:
        raise HTTPException(status_code=404, detail=f"Property not found: {property_id}")

    # Generate comparables (placeholder - would normally come from ML pipeline)
    comparables: List[ComparableTransactionResponse] = []

    # Try to get from ML pipeline if available
    if ml.is_loaded:
        try:
            # In a real implementation, this would query the multi-scope estimator
            # for actual comparable transactions used in each scope
            pass
        except Exception as e:
            logger.warning(f"Failed to get comparables from ML: {e}")

    # Fallback: Query nearby properties as pseudo-comparables
    if canonical.lat and canonical.lon:
        # Simple proximity query (within ~500m approximate)
        lat_range = 0.005  # ~500m
        lon_range = 0.005

        nearby = db.query(CanonicalProperty).filter(
            CanonicalProperty.canonical_id != property_id,
            CanonicalProperty.lat.isnot(None),
            CanonicalProperty.lon.isnot(None),
            CanonicalProperty.lat.between(canonical.lat - lat_range, canonical.lat + lat_range),
            CanonicalProperty.lon.between(canonical.lon - lon_range, canonical.lon + lon_range),
        ).limit(limit).all()

        for prop in nearby:
            if prop.lat and prop.lon:
                distance = _haversine_distance(
                    canonical.lat, canonical.lon,
                    prop.lat, prop.lon
                )

                # Compute similarity based on attributes
                similarity = _compute_similarity(canonical, prop)

                # Determine scope type based on distance
                if distance <= 100:
                    scope_type = "community"
                elif distance <= 500:
                    scope_type = "radius"
                else:
                    scope_type = "road_section"

                price_per_ping = 0.0
                if prop.reconciled_price_wan and prop.building_area_ping:
                    price_per_ping = prop.reconciled_price_wan / prop.building_area_ping

                comparable = ComparableTransactionResponse(
                    id=prop.canonical_id,
                    address=prop.inferred_address or prop.district or "",
                    transaction_date=(
                        prop.earliest_first_seen.isoformat()
                        if prop.earliest_first_seen
                        else datetime.now().isoformat()
                    ),
                    price_per_ping=price_per_ping,
                    floor=prop.floor or 1,
                    area_ping=prop.building_area_ping or 0.0,
                    distance_meters=distance,
                    similarity_score=similarity,
                    scope_type=scope_type,
                )
                comparables.append(comparable)

    return ApiResponse(
        data={"comparables": comparables, "total": len(comparables)},
        success=True
    )


# =============================================================================
# Helper Functions for Predictions
# =============================================================================

def _scope_id_to_name(scope_id: str) -> str:
    """Convert scope ID to display name."""
    names = {
        "ml_ensemble": "ML Ensemble",
        "community": "Community",
        "radius_30m": "30m Radius",
        "radius_50m": "50m Radius",
        "radius_100m": "100m Radius",
        "radius_200m": "200m Radius",
        "radius_300m": "300m Radius",
        "radius_500m": "500m Radius",
        "road_section": "Road Section",
    }
    return names.get(scope_id, scope_id)


def _generate_default_scopes(property_response: PropertyResponse) -> List[PredictionScopeResponse]:
    """Generate default scope predictions when ML is unavailable."""
    base_price = property_response.predictedPricePerPing
    scopes = []

    scope_configs = [
        ("ml_ensemble", "ML Ensemble", 0.25),
        ("community", "Community", 0.20),
        ("radius_100m", "100m Radius", 0.15),
        ("radius_200m", "200m Radius", 0.12),
        ("radius_300m", "300m Radius", 0.10),
        ("radius_500m", "500m Radius", 0.08),
        ("road_section", "Road Section", 0.10),
    ]

    for scope_id, scope_name, weight in scope_configs:
        scopes.append(PredictionScopeResponse(
            scope_id=scope_id,
            scope_name=scope_name,
            predicted_price_wan=property_response.predictedPriceWan,
            predicted_price_per_ping=base_price,
            ci_lower=base_price * 0.9,
            ci_upper=base_price * 1.1,
            n_eff=0.0,
            quality_grade=QualityGrade.D,
            weight=weight,
        ))

    return scopes


def _get_price_trend(
    db: Session,
    property_id: str,
    canonical: CanonicalProperty
) -> List[PriceTrendPointResponse]:
    """Get price trend for a property."""
    trend_points = []

    # Get source listings for this property
    if canonical.source_listings:
        for source in canonical.source_listings:
            # Get price history
            history = db.query(PriceHistory).filter(
                PriceHistory.source_listing_id == source.id
            ).order_by(PriceHistory.recorded_at.asc()).all()

            for record in history:
                price_per_ping = 0.0
                if record.recorded_price_wan and canonical.building_area_ping:
                    price_per_ping = record.recorded_price_wan / canonical.building_area_ping

                trend_points.append(PriceTrendPointResponse(
                    date=record.recorded_at.isoformat() if record.recorded_at else "",
                    price_per_ping=price_per_ping,
                ))

    # If no history, add current price
    if not trend_points:
        price_per_ping = 0.0
        if canonical.reconciled_price_wan and canonical.building_area_ping:
            price_per_ping = canonical.reconciled_price_wan / canonical.building_area_ping

        trend_points.append(PriceTrendPointResponse(
            date=datetime.now().isoformat(),
            price_per_ping=price_per_ping,
        ))

    return trend_points


def _compute_trend_pct(trend_points: List[PriceTrendPointResponse]) -> float:
    """Compute price trend percentage from trend points."""
    if len(trend_points) < 2:
        return 0.0

    first_price = trend_points[0].pricePerPing
    last_price = trend_points[-1].pricePerPing

    if first_price <= 0:
        return 0.0

    return ((last_price - first_price) / first_price) * 100


def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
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


def _compute_similarity(prop1: CanonicalProperty, prop2: CanonicalProperty) -> float:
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

    return min(1.0, max(0.0, score))
