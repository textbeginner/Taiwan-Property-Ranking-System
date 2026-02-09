"""
Pydantic schemas for API request/response validation.

These schemas are designed to match the frontend TypeScript interfaces
defined in frontend/src/types/property.ts.

Reference: TO_DO_LIST.md Phase 2 D2.1-D2.4
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, ConfigDict, computed_field


# =============================================================================
# Enums - Match frontend lib/utils.ts
# =============================================================================

class TaoyuanDistrict(str, Enum):
    """Taoyuan city districts."""
    TAOYUAN = "桃園區"
    ZHONGLI = "中壢區"
    DAYUAN = "大園區"
    DAXI = "大溪區"
    PINGZHEN = "平鎮區"
    YANGMEI = "楊梅區"
    LUZHU = "蘆竹區"
    GUISHAN = "龜山區"
    BADE = "八德區"
    XINWU = "新屋區"
    GUANYIN = "觀音區"
    LONGTAN = "龍潭區"
    FUXING = "復興區"


class BuildingType(str, Enum):
    """Building type classifications."""
    APARTMENT_BUILDING = "住宅大樓"
    APARTMENT = "公寓"
    TOWNHOUSE = "透天厝"
    VILLA = "別墅"
    STUDIO = "套房"
    HUASHA = "華廈"
    STORE = "店面"
    FACTORY = "廠房"
    OFFICE = "辦公室"
    LAND = "土地"
    OTHER = "其他"


class UrgencyTier(str, Enum):
    """Urgency tier based on days on market."""
    FRESH = "FRESH"      # 0-7 days
    NORMAL = "NORMAL"    # 8-30 days
    AGING = "AGING"      # 31-60 days
    STALE = "STALE"      # 61+ days


class QualityGrade(str, Enum):
    """Quality grade based on n_eff."""
    A = "A"  # n_eff >= 30
    B = "B"  # n_eff >= 15
    C = "C"  # n_eff >= 5
    D = "D"  # n_eff < 5


class PipelineStage(str, Enum):
    """CRM pipeline stages."""
    TRACKING = "追蹤中"
    CONTACTED = "已聯繫"
    NEGOTIATING = "議價中"
    PURCHASED = "已購買"
    ABANDONED = "已捨棄"


class ScopeType(str, Enum):
    """Comparable transaction scope types."""
    COMMUNITY = "community"
    RADIUS = "radius"
    ROAD_SECTION = "road_section"


# =============================================================================
# Core Response Schemas - Match frontend types/property.ts
# =============================================================================

class PropertyResponse(BaseModel):
    """
    Property response matching frontend Property interface.

    All field names use camelCase to match frontend conventions.
    """
    model_config = ConfigDict(populate_by_name=True)

    # Identification
    id: str = Field(description="Canonical property ID")
    sourceListingId: str = Field(alias="source_listing_id", description="Platform-specific listing ID")
    sourcePlatform: str = Field(alias="source_platform", description="Source platform name")

    # Display fields
    title: str = Field(description="Listing title")
    inferredAddress: str = Field(alias="inferred_address", description="Inferred/reconciled address")
    inferredCommunity: Optional[str] = Field(alias="inferred_community", default=None)
    rawAddress: str = Field(alias="raw_address", description="Original address from platform")
    district: TaoyuanDistrict

    # Price data (in WAN - 萬)
    askingPriceWan: float = Field(alias="asking_price_wan", ge=0)
    predictedPriceWan: float = Field(alias="predicted_price_wan", ge=0)
    pricePerPing: float = Field(alias="price_per_ping", ge=0)
    predictedPricePerPing: float = Field(alias="predicted_price_per_ping", ge=0)
    priceDiffWan: float = Field(alias="price_diff_wan")
    priceDiffPct: float = Field(alias="price_diff_pct", description="(asking-predicted)/predicted*100")

    # Confidence intervals (per ping)
    priceCiLower: float = Field(alias="price_ci_lower", ge=0)
    priceCiUpper: float = Field(alias="price_ci_upper", ge=0)

    # Property attributes
    buildingAreaPing: float = Field(alias="building_area_ping", ge=0)
    buildingAgeYears: int = Field(alias="building_age_years", ge=0)
    floor: int = Field(ge=-5, le=100)
    totalFloors: int = Field(alias="total_floors", ge=1, le=100)
    rooms: int = Field(ge=0, le=20)
    halls: int = Field(ge=0, le=10)
    bathrooms: int = Field(ge=0, le=10)
    buildingType: BuildingType = Field(alias="building_type")

    # Metadata
    listingUrl: str = Field(alias="listing_url")
    photosCount: int = Field(alias="photos_count", ge=0, default=0)
    hasFloorPlan: bool = Field(alias="has_floor_plan", default=False)
    agentName: Optional[str] = Field(alias="agent_name", default=None)
    agentVerified: bool = Field(alias="agent_verified", default=False)

    # Location
    lat: Optional[float] = Field(ge=21.5, le=26.0, default=None)
    lon: Optional[float] = Field(ge=119.0, le=122.5, default=None)

    # Derived metrics
    daysOnMarket: int = Field(alias="days_on_market", ge=0)
    urgencyTier: UrgencyTier = Field(alias="urgency_tier")
    qualityGrade: QualityGrade = Field(alias="quality_grade")
    score: float = Field(description="Combined ranking score", default=0.0)

    # Timestamps (ISO format strings)
    firstSeenAt: str = Field(alias="first_seen_at")
    lastSeenAt: str = Field(alias="last_seen_at")
    scrapedAt: str = Field(alias="scraped_at")


class PredictionScopeResponse(BaseModel):
    """Prediction scope data matching frontend PredictionScope interface."""
    model_config = ConfigDict(populate_by_name=True)

    scopeId: str = Field(alias="scope_id")
    scopeName: str = Field(alias="scope_name")
    predictedPriceWan: float = Field(alias="predicted_price_wan", ge=0)
    predictedPricePerPing: float = Field(alias="predicted_price_per_ping", ge=0)
    ciLower: float = Field(alias="ci_lower", ge=0)
    ciUpper: float = Field(alias="ci_upper", ge=0)
    nEff: float = Field(alias="n_eff", ge=0, description="Kish effective sample size")
    qualityGrade: QualityGrade = Field(alias="quality_grade")
    weight: float = Field(ge=0, le=1, description="Bayesian fusion weight")


class ComparableTransactionResponse(BaseModel):
    """Comparable transaction matching frontend ComparableTransaction interface."""
    model_config = ConfigDict(populate_by_name=True)

    id: str
    address: str
    transactionDate: str = Field(alias="transaction_date")
    pricePerPing: float = Field(alias="price_per_ping", ge=0)
    floor: int
    areaPing: float = Field(alias="area_ping", ge=0)
    distanceMeters: float = Field(alias="distance_meters", ge=0)
    similarityScore: float = Field(alias="similarity_score", ge=0, le=1)
    scopeType: ScopeType = Field(alias="scope_type")


class PriceTrendPointResponse(BaseModel):
    """Price trend data point matching frontend PriceTrendPoint interface."""
    model_config = ConfigDict(populate_by_name=True)

    date: str
    pricePerPing: float = Field(alias="price_per_ping", ge=0)


class FusedPredictionResponse(BaseModel):
    """Fused prediction result."""
    model_config = ConfigDict(populate_by_name=True)

    priceWan: float = Field(alias="price_wan", ge=0)
    pricePerPing: float = Field(alias="price_per_ping", ge=0)
    ciLower: float = Field(alias="ci_lower", ge=0)
    ciUpper: float = Field(alias="ci_upper", ge=0)


class ModelInfoResponse(BaseModel):
    """ML model information."""
    model_config = ConfigDict(populate_by_name=True)

    version: str
    trainingSamples: int = Field(alias="training_samples", ge=0)
    lastUpdated: str = Field(alias="last_updated")


class PredictionDetailsResponse(BaseModel):
    """Full prediction details matching frontend PredictionDetails interface."""
    model_config = ConfigDict(populate_by_name=True)

    property: PropertyResponse
    scopes: List[PredictionScopeResponse]
    comparables: List[ComparableTransactionResponse]
    priceTrend: List[PriceTrendPointResponse] = Field(alias="price_trend")
    trendPct: float = Field(alias="trend_pct")
    consistency: float = Field(ge=0, le=1)
    fusedPrediction: FusedPredictionResponse = Field(alias="fused_prediction")
    modelInfo: ModelInfoResponse = Field(alias="model_info")


# =============================================================================
# Filter Schemas - Match frontend FilterState
# =============================================================================

class PriceRangeFilter(BaseModel):
    """Price range filter."""
    min: Optional[float] = Field(None, ge=0)
    max: Optional[float] = Field(None, ge=0)


class AreaRangeFilter(BaseModel):
    """Area range filter (in ping)."""
    min: Optional[float] = Field(None, ge=0)
    max: Optional[float] = Field(None, ge=0)


class AgeRangeFilter(BaseModel):
    """Building age range filter (in years)."""
    min: Optional[int] = Field(None, ge=0)
    max: Optional[int] = Field(None, ge=0)


class RoomCountFilter(BaseModel):
    """Room count range filter."""
    min: Optional[int] = Field(None, ge=0)
    max: Optional[int] = Field(None, ge=0)


class FilterStateRequest(BaseModel):
    """
    Filter state for property search - matches frontend FilterState interface.
    """
    model_config = ConfigDict(populate_by_name=True)

    districts: List[TaoyuanDistrict] = Field(default_factory=list)
    priceRange: Optional[PriceRangeFilter] = Field(alias="price_range", default=None)
    areaRange: Optional[AreaRangeFilter] = Field(alias="area_range", default=None)
    ageRange: Optional[AgeRangeFilter] = Field(alias="age_range", default=None)
    buildingTypes: List[BuildingType] = Field(alias="building_types", default_factory=list)
    floorExcludeTop: bool = Field(alias="floor_exclude_top", default=False)
    floorExcludeGround: bool = Field(alias="floor_exclude_ground", default=False)
    mrtDistanceMax: Optional[float] = Field(alias="mrt_distance_max", default=None, ge=0)
    qualityGrades: List[QualityGrade] = Field(alias="quality_grades", default_factory=list)
    urgencyTiers: List[UrgencyTier] = Field(alias="urgency_tiers", default_factory=list)
    listingAgeRange: Optional[AgeRangeFilter] = Field(alias="listing_age_range", default=None)
    roomCount: Optional[RoomCountFilter] = Field(alias="room_count", default=None)
    unitPriceRange: Optional[PriceRangeFilter] = Field(alias="unit_price_range", default=None)
    priceDiffRange: Optional[PriceRangeFilter] = Field(alias="price_diff_range", default=None)


# =============================================================================
# Ranking Schemas - Match frontend RankingConfig
# =============================================================================

class RankingMode(str, Enum):
    """Ranking mode."""
    COMBINED = "combined"
    INDIVIDUAL = "individual"


class CombinedRankingMethod(str, Enum):
    """Combined ranking methods (5 predefined combinations)."""
    EQUAL_WEIGHT = "equal_weight"           # All scopes equal weight
    ML_HEAVY = "ml_heavy"                   # Emphasize ML ensemble
    LOCAL_HEAVY = "local_heavy"             # Emphasize local comparables
    BALANCED = "balanced"                   # Balanced default weights
    CONFIDENCE_WEIGHTED = "confidence_weighted"  # Weight by quality grade


class IndividualScope(str, Enum):
    """Individual prediction scopes."""
    ML_ENSEMBLE = "ml_ensemble"
    COMMUNITY = "community"
    RADIUS_30M = "radius_30m"
    RADIUS_50M = "radius_50m"
    RADIUS_100M = "radius_100m"
    RADIUS_200M = "radius_200m"
    RADIUS_300M = "radius_300m"
    RADIUS_500M = "radius_500m"
    ROAD_SECTION = "road_section"


class RankingConfigRequest(BaseModel):
    """Ranking configuration matching frontend RankingConfig interface."""
    model_config = ConfigDict(populate_by_name=True)

    mode: RankingMode = RankingMode.COMBINED
    combinedMethod: Optional[CombinedRankingMethod] = Field(
        alias="combined_method",
        default=CombinedRankingMethod.BALANCED
    )
    individualScope: Optional[IndividualScope] = Field(
        alias="individual_scope",
        default=None
    )


# =============================================================================
# Pagination & Sorting Schemas
# =============================================================================

class SortColumn(str, Enum):
    """Sortable columns."""
    PRICE_DIFF_PCT = "price_diff_pct"
    ASKING_PRICE = "asking_price_wan"
    PREDICTED_PRICE = "predicted_price_wan"
    PRICE_PER_PING = "price_per_ping"
    BUILDING_AREA = "building_area_ping"
    DAYS_ON_MARKET = "days_on_market"
    QUALITY_GRADE = "quality_grade"
    SCORE = "score"
    FIRST_SEEN = "first_seen_at"
    LAST_SEEN = "last_seen_at"


class SortDirection(str, Enum):
    """Sort direction."""
    ASC = "asc"
    DESC = "desc"


class PaginationRequest(BaseModel):
    """Pagination request parameters."""
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    pageSize: int = Field(alias="page_size", default=20, ge=1, le=100)


class PaginationResponse(BaseModel):
    """Pagination response matching frontend PaginationState interface."""
    model_config = ConfigDict(populate_by_name=True)

    page: int = Field(ge=1)
    pageSize: int = Field(alias="page_size", ge=1)
    total: int = Field(ge=0)


class SortRequest(BaseModel):
    """Sort request parameters."""
    column: SortColumn = SortColumn.PRICE_DIFF_PCT
    direction: SortDirection = SortDirection.ASC


# =============================================================================
# API Request Schemas
# =============================================================================

class PropertySearchRequest(BaseModel):
    """Complex property search request - POST /api/v1/properties/search."""
    model_config = ConfigDict(populate_by_name=True)

    filters: FilterStateRequest = Field(default_factory=FilterStateRequest)
    ranking: RankingConfigRequest = Field(default_factory=RankingConfigRequest)
    pagination: PaginationRequest = Field(default_factory=PaginationRequest)
    sort: SortRequest = Field(default_factory=SortRequest)


class BatchPredictionRequest(BaseModel):
    """Batch prediction request."""
    model_config = ConfigDict(populate_by_name=True)

    propertyIds: List[str] = Field(alias="property_ids", min_length=1, max_length=1000)
    predictionDate: Optional[str] = Field(
        alias="prediction_date",
        default=None,
        description="ISO format date. If omitted, uses current date."
    )


# =============================================================================
# API Response Schemas
# =============================================================================

class PropertyListResponse(BaseModel):
    """Property list response matching frontend PropertyListResponse interface."""
    model_config = ConfigDict(populate_by_name=True)

    properties: List[PropertyResponse]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    pageSize: int = Field(alias="page_size", ge=1)
    filters: FilterStateRequest
    ranking: RankingConfigRequest


class ApiResponse(BaseModel):
    """Generic API response wrapper matching frontend ApiResponse interface."""
    model_config = ConfigDict(populate_by_name=True)

    data: Any
    success: bool = True
    error: Optional[str] = None
    pagination: Optional[PaginationResponse] = None


class StatsSummaryResponse(BaseModel):
    """Statistics summary matching frontend StatsSummary interface."""
    model_config = ConfigDict(populate_by_name=True)

    totalProperties: int = Field(alias="total_properties", ge=0)
    avgPriceWan: float = Field(alias="avg_price_wan", ge=0)
    avgPricePerPing: float = Field(alias="avg_price_per_ping", ge=0)
    avgPriceDiffPct: float = Field(alias="avg_price_diff_pct")
    belowMarketCount: int = Field(alias="below_market_count", ge=0)
    freshListingsCount: int = Field(alias="fresh_listings_count", ge=0)
    districtsBreakdown: Dict[str, int] = Field(alias="districts_breakdown")


class DistrictStatsResponse(BaseModel):
    """District-level statistics."""
    model_config = ConfigDict(populate_by_name=True)

    district: TaoyuanDistrict
    propertyCount: int = Field(alias="property_count", ge=0)
    avgPriceWan: float = Field(alias="avg_price_wan", ge=0)
    avgPricePerPing: float = Field(alias="avg_price_per_ping", ge=0)
    avgPriceDiffPct: float = Field(alias="avg_price_diff_pct")
    medianPricePerPing: float = Field(alias="median_price_per_ping", ge=0)
    minPricePerPing: float = Field(alias="min_price_per_ping", ge=0)
    maxPricePerPing: float = Field(alias="max_price_per_ping", ge=0)


# =============================================================================
# Status & Health Schemas
# =============================================================================

class PlatformStatus(BaseModel):
    """Status of a scraping platform."""
    model_config = ConfigDict(populate_by_name=True)

    platform: str
    isActive: bool = Field(alias="is_active")
    lastScrapedAt: Optional[str] = Field(alias="last_scraped_at", default=None)
    listingsCount: int = Field(alias="listings_count", ge=0)
    errorRate: float = Field(alias="error_rate", ge=0, le=1)


class DataFreshnessResponse(BaseModel):
    """Data freshness status."""
    model_config = ConfigDict(populate_by_name=True)

    lastScrapeAt: Optional[str] = Field(alias="last_scrape_at")
    totalListings: int = Field(alias="total_listings", ge=0)
    activeListings: int = Field(alias="active_listings", ge=0)
    predictionsComputed: int = Field(alias="predictions_computed", ge=0)
    dataAgeMinutes: int = Field(alias="data_age_minutes", ge=0)
    isStale: bool = Field(alias="is_stale")
    platforms: List[PlatformStatus]


class HealthCheckResponse(BaseModel):
    """System health check response."""
    model_config = ConfigDict(populate_by_name=True)

    status: Literal["healthy", "degraded", "unhealthy"]
    timestamp: str
    version: str
    database: Literal["connected", "disconnected"]
    mlModel: Literal["loaded", "not_loaded", "error"] = Field(alias="ml_model")
    cacheStatus: Literal["connected", "disconnected"] = Field(alias="cache_status")
    uptime: str


class ModelInfoDetailResponse(BaseModel):
    """Detailed ML model information."""
    model_config = ConfigDict(populate_by_name=True)

    version: str
    trainedAt: str = Field(alias="trained_at")
    trainingSamples: int = Field(alias="training_samples", ge=0)
    featureVersion: str = Field(alias="feature_version")
    mape: Optional[float] = Field(ge=0, default=None, description="Mean Absolute Percentage Error")
    r2Score: Optional[float] = Field(alias="r2_score", default=None)
    components: Dict[str, str]  # e.g., {"xgboost": "1.0.0", "lightgbm": "1.0.0"}


# =============================================================================
# Error Response Schema
# =============================================================================

class ErrorDetail(BaseModel):
    """Error detail for validation errors."""
    loc: List[Union[str, int]]
    msg: str
    type: str


class ErrorResponse(BaseModel):
    """Standard error response."""
    model_config = ConfigDict(populate_by_name=True)

    success: bool = False
    error: str
    errorCode: Optional[str] = Field(alias="error_code", default=None)
    details: Optional[List[ErrorDetail]] = None
    requestId: Optional[str] = Field(alias="request_id", default=None)
