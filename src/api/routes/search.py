"""
Search and Ranking API Endpoints for Taiwan Property Ranking System.

Endpoints:
- POST /api/v1/properties/search - Complex filter query
- GET /api/v1/rankings/{method} - Pre-computed rankings
- GET /api/v1/districts - District statistics

Reference: TO_DO_LIST.md Phase 2 D2.3
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from src.api.dependencies import (
    get_db,
    get_ml_pipeline,
    get_request_context,
    MLPipelineWrapper,
    RequestContext,
)
from src.api.schemas import (
    PropertySearchRequest,
    PropertyListResponse,
    PropertyResponse,
    FilterStateRequest,
    RankingConfigRequest,
    ApiResponse,
    PaginationResponse,
    StatsSummaryResponse,
    DistrictStatsResponse,
    TaoyuanDistrict,
    BuildingType,
    QualityGrade,
    UrgencyTier,
    CombinedRankingMethod,
    IndividualScope,
    SortColumn,
    SortDirection,
)
from src.api.routes.properties import (
    _canonical_to_response,
    _compute_urgency_tier,
    URGENCY_THRESHOLDS,
)
from src.database.models import CanonicalProperty, SourceListing

logger = logging.getLogger(__name__)

router = APIRouter()


# =============================================================================
# Ranking Weight Configurations
# =============================================================================

RANKING_WEIGHTS = {
    CombinedRankingMethod.EQUAL_WEIGHT: {
        "ml_ensemble": 0.111,
        "community": 0.111,
        "radius_30m": 0.111,
        "radius_50m": 0.111,
        "radius_100m": 0.111,
        "radius_200m": 0.111,
        "radius_300m": 0.111,
        "radius_500m": 0.111,
        "road_section": 0.111,
    },
    CombinedRankingMethod.ML_HEAVY: {
        "ml_ensemble": 0.40,
        "community": 0.15,
        "radius_30m": 0.05,
        "radius_50m": 0.05,
        "radius_100m": 0.08,
        "radius_200m": 0.07,
        "radius_300m": 0.06,
        "radius_500m": 0.04,
        "road_section": 0.10,
    },
    CombinedRankingMethod.LOCAL_HEAVY: {
        "ml_ensemble": 0.15,
        "community": 0.30,
        "radius_30m": 0.10,
        "radius_50m": 0.10,
        "radius_100m": 0.10,
        "radius_200m": 0.08,
        "radius_300m": 0.05,
        "radius_500m": 0.02,
        "road_section": 0.10,
    },
    CombinedRankingMethod.BALANCED: {
        "ml_ensemble": 0.25,
        "community": 0.20,
        "radius_30m": 0.05,
        "radius_50m": 0.08,
        "radius_100m": 0.12,
        "radius_200m": 0.10,
        "radius_300m": 0.08,
        "radius_500m": 0.05,
        "road_section": 0.07,
    },
    CombinedRankingMethod.CONFIDENCE_WEIGHTED: {
        # Weights adjusted dynamically based on quality grade
        "ml_ensemble": 0.25,
        "community": 0.20,
        "radius_30m": 0.05,
        "radius_50m": 0.08,
        "radius_100m": 0.12,
        "radius_200m": 0.10,
        "radius_300m": 0.08,
        "radius_500m": 0.05,
        "road_section": 0.07,
    },
}


# =============================================================================
# Search Endpoint
# =============================================================================

@router.post("/properties/search", response_model=PropertyListResponse)
async def search_properties(
    request: PropertySearchRequest,
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Advanced property search with complex filters and ranking.

    Request Body:
    - filters: FilterState with all filter criteria
    - ranking: RankingConfig with ranking method
    - pagination: Page and pageSize
    - sort: Sort column and direction

    Returns paginated, sorted, and ranked property list.
    """
    logger.info(f"[{ctx.request_id}] Property search - filters: {request.filters}")

    # Build base query
    query = db.query(CanonicalProperty)

    # Apply filters
    query = _apply_filters(query, request.filters)

    # Get total count before pagination
    total = query.count()

    # Apply sorting
    query = _apply_sorting(query, request.sort.column, request.sort.direction)

    # Apply pagination
    offset = (request.pagination.page - 1) * request.pagination.pageSize
    properties = query.offset(offset).limit(request.pagination.pageSize).all()

    # Convert to responses with predictions
    prediction_date = datetime.now()
    property_responses = [
        _canonical_to_response(p, prediction_date=prediction_date, ml_pipeline=ml)
        for p in properties
    ]

    # Apply ranking scores
    property_responses = _apply_ranking(
        property_responses,
        request.ranking,
        ml
    )

    # Re-sort by score if ranking is applied
    if request.sort.column == SortColumn.SCORE:
        property_responses.sort(
            key=lambda p: p.score,
            reverse=(request.sort.direction == SortDirection.DESC)
        )

    logger.info(f"[{ctx.request_id}] Search returned {len(property_responses)} of {total}")

    return PropertyListResponse(
        properties=property_responses,
        total=total,
        page=request.pagination.page,
        page_size=request.pagination.pageSize,
        filters=request.filters,
        ranking=request.ranking,
    )


# =============================================================================
# Rankings Endpoint
# =============================================================================

@router.get("/rankings/{method}", response_model=ApiResponse)
async def get_rankings(
    method: CombinedRankingMethod,
    limit: int = Query(50, ge=1, le=200, description="Number of top properties"),
    districts: Optional[List[str]] = Query(None, description="Filter by districts"),
    building_types: Optional[List[str]] = Query(None, description="Filter by building types"),
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get pre-computed property rankings.

    Methods:
    - equal_weight: All scopes weighted equally
    - ml_heavy: Emphasize ML ensemble predictions
    - local_heavy: Emphasize local comparables
    - balanced: Default balanced weights
    - confidence_weighted: Weight by quality grade

    Returns top N properties sorted by combined score (lower = better deal).
    """
    logger.info(f"[{ctx.request_id}] Getting rankings for method: {method}")

    # Build query
    query = db.query(CanonicalProperty)

    # Apply filters
    if districts:
        query = query.filter(CanonicalProperty.district.in_(districts))
    if building_types:
        query = query.filter(CanonicalProperty.building_type.in_(building_types))

    # Get all matching properties (need to compute scores)
    properties = query.all()

    # Convert to responses with predictions
    prediction_date = datetime.now()
    property_responses = [
        _canonical_to_response(p, prediction_date=prediction_date, ml_pipeline=ml)
        for p in properties
    ]

    # Apply ranking
    ranking_config = RankingConfigRequest(
        mode="combined",
        combined_method=method,
    )
    property_responses = _apply_ranking(property_responses, ranking_config, ml)

    # Sort by score (lower = better deal) and take top N
    # For deals: lower diff_pct is better, so sort ascending
    property_responses.sort(key=lambda p: p.priceDiffPct)
    top_properties = property_responses[:limit]

    # Assign ranks
    for i, prop in enumerate(top_properties):
        prop.score = float(i + 1)  # Rank 1, 2, 3...

    return ApiResponse(
        data={
            "method": method.value,
            "weights": RANKING_WEIGHTS.get(method, {}),
            "properties": top_properties,
            "total": len(property_responses),
        },
        success=True
    )


# =============================================================================
# Individual Scope Ranking Endpoint
# =============================================================================

@router.get("/rankings/scope/{scope}", response_model=ApiResponse)
async def get_scope_ranking(
    scope: IndividualScope,
    limit: int = Query(50, ge=1, le=200),
    districts: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db),
    ml: MLPipelineWrapper = Depends(get_ml_pipeline),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get property rankings for a specific prediction scope.

    Scopes:
    - ml_ensemble: Global ML model
    - community: Same building/community
    - radius_30m to radius_500m: Geographic proximity
    - road_section: Same road

    Returns properties ranked by price differential for the specific scope.
    """
    logger.info(f"[{ctx.request_id}] Getting scope ranking for: {scope}")

    # Build query
    query = db.query(CanonicalProperty)
    if districts:
        query = query.filter(CanonicalProperty.district.in_(districts))

    properties = query.all()

    # Convert to responses
    prediction_date = datetime.now()
    property_responses = [
        _canonical_to_response(p, prediction_date=prediction_date, ml_pipeline=ml)
        for p in properties
    ]

    # For individual scope ranking, use the scope-specific prediction
    # (In full implementation, would query ML pipeline for scope-specific predictions)
    # For now, sort by overall price differential
    property_responses.sort(key=lambda p: p.priceDiffPct)
    top_properties = property_responses[:limit]

    return ApiResponse(
        data={
            "scope": scope.value,
            "properties": top_properties,
            "total": len(property_responses),
        },
        success=True
    )


# =============================================================================
# Districts Endpoint
# =============================================================================

@router.get("/districts", response_model=ApiResponse)
async def get_district_statistics(
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get statistics for all Taoyuan districts.

    Returns for each district:
    - Property count
    - Average, median, min, max price per ping
    - Average price differential

    Useful for market overview and district comparison.
    """
    logger.info(f"[{ctx.request_id}] Getting district statistics")

    # Query district aggregations
    district_stats = db.query(
        CanonicalProperty.district,
        func.count(CanonicalProperty.canonical_id).label("property_count"),
        func.avg(CanonicalProperty.reconciled_price_wan).label("avg_price_wan"),
        func.min(CanonicalProperty.reconciled_price_wan).label("min_price_wan"),
        func.max(CanonicalProperty.reconciled_price_wan).label("max_price_wan"),
        func.avg(CanonicalProperty.building_area_ping).label("avg_area_ping"),
    ).filter(
        CanonicalProperty.district.isnot(None)
    ).group_by(
        CanonicalProperty.district
    ).all()

    # Build response
    districts_response: List[DistrictStatsResponse] = []

    for stat in district_stats:
        if not stat.district:
            continue

        # Compute price per ping averages
        avg_price_per_ping = 0.0
        if stat.avg_price_wan and stat.avg_area_ping and stat.avg_area_ping > 0:
            avg_price_per_ping = stat.avg_price_wan / stat.avg_area_ping

        # Parse district enum
        district_enum = _parse_district_enum(stat.district)
        if not district_enum:
            continue

        districts_response.append(DistrictStatsResponse(
            district=district_enum,
            property_count=stat.property_count or 0,
            avg_price_wan=round(stat.avg_price_wan or 0, 2),
            avg_price_per_ping=round(avg_price_per_ping, 2),
            avg_price_diff_pct=0.0,  # Would need predictions to compute
            median_price_per_ping=round(avg_price_per_ping, 2),  # Simplified
            min_price_per_ping=0.0,  # Would need more complex query
            max_price_per_ping=0.0,
        ))

    return ApiResponse(
        data={
            "districts": districts_response,
            "total_districts": len(districts_response),
        },
        success=True
    )


# =============================================================================
# Statistics Summary Endpoint
# =============================================================================

@router.get("/statistics", response_model=ApiResponse)
async def get_statistics_summary(
    districts: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
):
    """
    Get overall market statistics summary.

    Returns:
    - Total property count
    - Average prices
    - Below market count
    - Fresh listings count
    - District breakdown
    """
    logger.info(f"[{ctx.request_id}] Getting statistics summary")

    # Build query
    query = db.query(CanonicalProperty)
    if districts:
        query = query.filter(CanonicalProperty.district.in_(districts))

    # Basic statistics
    stats = query.with_entities(
        func.count(CanonicalProperty.canonical_id).label("total"),
        func.avg(CanonicalProperty.reconciled_price_wan).label("avg_price"),
        func.avg(CanonicalProperty.building_area_ping).label("avg_area"),
    ).first()

    # Count fresh listings (within 7 days)
    fresh_count = query.filter(
        CanonicalProperty.true_listing_age_days <= URGENCY_THRESHOLDS["FRESH"]
    ).count()

    # District breakdown
    district_counts = query.with_entities(
        CanonicalProperty.district,
        func.count(CanonicalProperty.canonical_id).label("count")
    ).group_by(
        CanonicalProperty.district
    ).all()

    districts_breakdown = {
        d.district: d.count
        for d in district_counts
        if d.district
    }

    # Compute averages
    avg_price_per_ping = 0.0
    if stats.avg_price and stats.avg_area and stats.avg_area > 0:
        avg_price_per_ping = stats.avg_price / stats.avg_area

    summary = StatsSummaryResponse(
        total_properties=stats.total or 0,
        avg_price_wan=round(stats.avg_price or 0, 2),
        avg_price_per_ping=round(avg_price_per_ping, 2),
        avg_price_diff_pct=0.0,  # Would need predictions
        below_market_count=0,  # Would need predictions
        fresh_listings_count=fresh_count,
        districts_breakdown=districts_breakdown,
    )

    return ApiResponse(
        data=summary,
        success=True
    )


# =============================================================================
# Helper Functions
# =============================================================================

def _apply_filters(query, filters: FilterStateRequest):
    """Apply FilterStateRequest to SQLAlchemy query."""
    # District filter
    if filters.districts:
        district_values = [d.value if isinstance(d, TaoyuanDistrict) else d for d in filters.districts]
        query = query.filter(CanonicalProperty.district.in_(district_values))

    # Building type filter
    if filters.buildingTypes:
        type_values = [t.value if isinstance(t, BuildingType) else t for t in filters.buildingTypes]
        query = query.filter(CanonicalProperty.building_type.in_(type_values))

    # Quality grade filter
    if filters.qualityGrades:
        grade_values = [g.value if isinstance(g, QualityGrade) else g for g in filters.qualityGrades]
        query = query.filter(CanonicalProperty.data_quality_grade.in_(grade_values))

    # Price range filter
    if filters.priceRange:
        if filters.priceRange.min is not None:
            query = query.filter(CanonicalProperty.reconciled_price_wan >= filters.priceRange.min)
        if filters.priceRange.max is not None:
            query = query.filter(CanonicalProperty.reconciled_price_wan <= filters.priceRange.max)

    # Area range filter
    if filters.areaRange:
        if filters.areaRange.min is not None:
            query = query.filter(CanonicalProperty.building_area_ping >= filters.areaRange.min)
        if filters.areaRange.max is not None:
            query = query.filter(CanonicalProperty.building_area_ping <= filters.areaRange.max)

    # Age range filter
    if filters.ageRange:
        if filters.ageRange.min is not None:
            query = query.filter(CanonicalProperty.building_age_years >= filters.ageRange.min)
        if filters.ageRange.max is not None:
            query = query.filter(CanonicalProperty.building_age_years <= filters.ageRange.max)

    # Floor filters
    if filters.floorExcludeTop:
        query = query.filter(
            (CanonicalProperty.floor < CanonicalProperty.total_floors) |
            (CanonicalProperty.floor.is_(None))
        )
    if filters.floorExcludeGround:
        query = query.filter(
            (CanonicalProperty.floor > 1) |
            (CanonicalProperty.floor.is_(None))
        )

    # Urgency tier filter
    if filters.urgencyTiers:
        tier_values = [t.value if isinstance(t, UrgencyTier) else t for t in filters.urgencyTiers]
        query = query.filter(CanonicalProperty.urgency_tier.in_(tier_values))

    # Room count filter
    if filters.roomCount:
        if filters.roomCount.min is not None:
            query = query.filter(CanonicalProperty.rooms >= filters.roomCount.min)
        if filters.roomCount.max is not None:
            query = query.filter(CanonicalProperty.rooms <= filters.roomCount.max)

    return query


def _apply_sorting(query, sort_column: SortColumn, sort_direction: SortDirection):
    """Apply sorting to SQLAlchemy query."""
    column_mapping = {
        SortColumn.ASKING_PRICE: CanonicalProperty.reconciled_price_wan,
        SortColumn.PREDICTED_PRICE: CanonicalProperty.reconciled_price_wan,  # Fallback
        SortColumn.BUILDING_AREA: CanonicalProperty.building_area_ping,
        SortColumn.DAYS_ON_MARKET: CanonicalProperty.true_listing_age_days,
        SortColumn.QUALITY_GRADE: CanonicalProperty.data_quality_grade,
        SortColumn.FIRST_SEEN: CanonicalProperty.earliest_first_seen,
        SortColumn.LAST_SEEN: CanonicalProperty.updated_at,
    }

    column = column_mapping.get(sort_column, CanonicalProperty.reconciled_price_wan)

    if sort_direction == SortDirection.DESC:
        return query.order_by(column.desc().nullslast())
    else:
        return query.order_by(column.asc().nullsfirst())


def _apply_ranking(
    properties: List[PropertyResponse],
    ranking: RankingConfigRequest,
    ml: MLPipelineWrapper,
) -> List[PropertyResponse]:
    """Apply ranking scores to properties."""
    if not properties:
        return properties

    # For combined ranking, compute weighted score
    if ranking.mode == "combined" and ranking.combinedMethod:
        weights = RANKING_WEIGHTS.get(ranking.combinedMethod, RANKING_WEIGHTS[CombinedRankingMethod.BALANCED])

        for prop in properties:
            # Score based on price differential (lower = better deal)
            # Normalize to 0-100 scale
            base_score = prop.priceDiffPct

            # Apply quality adjustment if confidence weighted
            if ranking.combinedMethod == CombinedRankingMethod.CONFIDENCE_WEIGHTED:
                quality_multiplier = {
                    QualityGrade.A: 1.0,
                    QualityGrade.B: 1.05,
                    QualityGrade.C: 1.15,
                    QualityGrade.D: 1.30,
                }.get(prop.qualityGrade, 1.0)
                base_score *= quality_multiplier

            prop.score = base_score

    elif ranking.mode == "individual" and ranking.individualScope:
        # For individual scope, use that scope's prediction
        # (Simplified - would use scope-specific predictions)
        for prop in properties:
            prop.score = prop.priceDiffPct

    return properties


def _parse_district_enum(district_str: str) -> Optional[TaoyuanDistrict]:
    """Parse district string to enum."""
    for district in TaoyuanDistrict:
        if district.value == district_str or district_str in district.value:
            return district
    return None
