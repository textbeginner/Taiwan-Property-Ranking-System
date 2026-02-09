/**
 * API Endpoints - Type-safe API functions for backend communication.
 *
 * All functions return properly typed responses that match frontend interfaces.
 * Backend snake_case fields are automatically transformed to camelCase by
 * Pydantic's alias configuration.
 *
 * Reference: TO_DO_LIST.md Phase 3 D3.1
 */

import { apiGet, apiPost } from './client'
import type {
  Property,
  PropertyListResponse,
  PredictionDetails,
  FilterState,
  RankingConfig,
  StatsSummary,
} from '@/types/property'

// =============================================================================
// API Endpoints Configuration
// =============================================================================

const API_V1 = '/api/v1'

export const ENDPOINTS = {
  // Properties
  PROPERTIES: `${API_V1}/properties`,
  PROPERTY_DETAIL: (id: string) => `${API_V1}/properties/${id}`,
  PROPERTY_PREDICTIONS: (id: string) => `${API_V1}/properties/${id}/predictions`,
  PROPERTY_COMPARABLES: (id: string) => `${API_V1}/properties/${id}/comparables`,

  // Search
  SEARCH: `${API_V1}/properties/search`,
  RANKINGS: (method: string) => `${API_V1}/rankings/${method}`,
  SCOPE_RANKINGS: (scope: string) => `${API_V1}/rankings/scope/${scope}`,

  // Statistics
  DISTRICTS: `${API_V1}/districts`,
  STATISTICS: `${API_V1}/statistics`,

  // Status
  STATUS: `${API_V1}/status`,
  HEALTH: `${API_V1}/health`,
  MODEL_INFO: `${API_V1}/model-info`,
  SYSTEM: `${API_V1}/system`,
  SCRAPING: `${API_V1}/scraping`,
} as const

// =============================================================================
// Request/Response Types
// =============================================================================

/**
 * Property list query parameters.
 */
export interface PropertyListParams {
  page?: number
  pageSize?: number
  sortColumn?: string
  sortDirection?: 'asc' | 'desc'
  district?: string[]
  minPrice?: number
  maxPrice?: number
  minArea?: number
  maxArea?: number
  minAge?: number
  maxAge?: number
  buildingTypes?: string[]
  qualityGrades?: string[]
  urgencyTiers?: string[]
  minPriceDiff?: number
  maxPriceDiff?: number
}

/**
 * Search request body.
 */
export interface SearchRequest {
  filters: Partial<FilterState>
  ranking: RankingConfig
  pagination: {
    page: number
    pageSize: number
  }
  sort: {
    column: string
    direction: 'asc' | 'desc'
  }
}

/**
 * Health check response.
 */
export interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy'
  timestamp: string
  version: string
  database: 'connected' | 'disconnected'
  mlModel: 'loaded' | 'not_loaded' | 'error'
  cacheStatus: 'connected' | 'disconnected'
  uptime: string
}

/**
 * Model information response.
 */
export interface ModelInfoResponse {
  version: string
  trainedAt: string
  trainingSamples: number
  featureVersion: string
  mape: number | null
  r2Score: number | null
  components: Record<string, string>
}

/**
 * Platform status in data freshness.
 */
export interface PlatformStatus {
  platform: string
  isActive: boolean
  lastScrapedAt: string | null
  listingsCount: number
  errorRate: number
}

/**
 * Data freshness response.
 */
export interface DataFreshnessResponse {
  lastScrapeAt: string | null
  totalListings: number
  activeListings: number
  predictionsComputed: number
  dataAgeMinutes: number
  isStale: boolean
  platforms: PlatformStatus[]
}

/**
 * District statistics.
 */
export interface DistrictStats {
  district: string
  propertyCount: number
  avgPriceWan: number
  avgPricePerPing: number
  avgPriceDiffPct: number
  medianPricePerPing: number
  minPricePerPing: number
  maxPricePerPing: number
}

// =============================================================================
// Property Endpoints
// =============================================================================

/**
 * Fetch paginated property list.
 */
export async function fetchProperties(
  params: PropertyListParams = {}
): Promise<PropertyListResponse> {
  const queryParams: Record<string, string | number | string[]> = {}

  // Pagination
  if (params.page !== undefined) queryParams.page = params.page
  if (params.pageSize !== undefined) queryParams.page_size = params.pageSize

  // Sorting
  if (params.sortColumn) queryParams.sort_column = params.sortColumn
  if (params.sortDirection) queryParams.sort_direction = params.sortDirection

  // Filters - convert arrays to comma-separated strings
  if (params.district?.length) queryParams.district = params.district.join(',')
  if (params.minPrice !== undefined) queryParams.min_price = params.minPrice
  if (params.maxPrice !== undefined) queryParams.max_price = params.maxPrice
  if (params.minArea !== undefined) queryParams.min_area = params.minArea
  if (params.maxArea !== undefined) queryParams.max_area = params.maxArea
  if (params.minAge !== undefined) queryParams.min_age = params.minAge
  if (params.maxAge !== undefined) queryParams.max_age = params.maxAge
  if (params.buildingTypes?.length) queryParams.building_types = params.buildingTypes.join(',')
  if (params.qualityGrades?.length) queryParams.quality_grades = params.qualityGrades.join(',')
  if (params.urgencyTiers?.length) queryParams.urgency_tiers = params.urgencyTiers.join(',')
  if (params.minPriceDiff !== undefined) queryParams.min_price_diff = params.minPriceDiff
  if (params.maxPriceDiff !== undefined) queryParams.max_price_diff = params.maxPriceDiff

  return apiGet<PropertyListResponse>(ENDPOINTS.PROPERTIES, queryParams)
}

/**
 * Fetch single property by ID.
 */
export async function fetchProperty(id: string): Promise<Property> {
  return apiGet<Property>(ENDPOINTS.PROPERTY_DETAIL(id))
}

/**
 * Fetch prediction details for a property.
 */
export async function fetchPropertyPredictions(id: string): Promise<PredictionDetails> {
  return apiGet<PredictionDetails>(ENDPOINTS.PROPERTY_PREDICTIONS(id))
}

/**
 * Fetch comparable transactions for a property.
 */
export async function fetchPropertyComparables(
  id: string
): Promise<PredictionDetails['comparables']> {
  return apiGet<PredictionDetails['comparables']>(ENDPOINTS.PROPERTY_COMPARABLES(id))
}

// =============================================================================
// Search Endpoints
// =============================================================================

/**
 * Search properties with filters, ranking, pagination, and sorting.
 */
export async function searchProperties(request: SearchRequest): Promise<PropertyListResponse> {
  // Transform frontend FilterState to API format
  const apiRequest = {
    filters: transformFiltersToApi(request.filters),
    ranking: transformRankingToApi(request.ranking),
    pagination: {
      page: request.pagination.page,
      page_size: request.pagination.pageSize,
    },
    sort: {
      column: transformSortColumn(request.sort.column),
      direction: request.sort.direction,
    },
  }

  return apiPost<PropertyListResponse>(ENDPOINTS.SEARCH, apiRequest)
}

/**
 * Fetch pre-computed rankings by method.
 */
export async function fetchRankings(
  method: string,
  params: { page?: number; pageSize?: number } = {}
): Promise<PropertyListResponse> {
  const queryParams: Record<string, number> = {}
  if (params.page !== undefined) queryParams.page = params.page
  if (params.pageSize !== undefined) queryParams.page_size = params.pageSize

  return apiGet<PropertyListResponse>(ENDPOINTS.RANKINGS(method), queryParams)
}

/**
 * Fetch individual scope rankings.
 */
export async function fetchScopeRankings(
  scope: string,
  params: { page?: number; pageSize?: number } = {}
): Promise<PropertyListResponse> {
  const queryParams: Record<string, number> = {}
  if (params.page !== undefined) queryParams.page = params.page
  if (params.pageSize !== undefined) queryParams.page_size = params.pageSize

  return apiGet<PropertyListResponse>(ENDPOINTS.SCOPE_RANKINGS(scope), queryParams)
}

// =============================================================================
// Statistics Endpoints
// =============================================================================

/**
 * Fetch district statistics.
 */
export async function fetchDistrictStats(): Promise<DistrictStats[]> {
  return apiGet<DistrictStats[]>(ENDPOINTS.DISTRICTS)
}

/**
 * Fetch market statistics summary.
 */
export async function fetchStatistics(): Promise<StatsSummary> {
  return apiGet<StatsSummary>(ENDPOINTS.STATISTICS)
}

// =============================================================================
// Status Endpoints
// =============================================================================

/**
 * Fetch system health status.
 */
export async function fetchHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>(ENDPOINTS.HEALTH)
}

/**
 * Fetch data freshness status.
 */
export async function fetchDataFreshness(): Promise<DataFreshnessResponse> {
  return apiGet<DataFreshnessResponse>(ENDPOINTS.STATUS)
}

/**
 * Fetch ML model information.
 */
export async function fetchModelInfo(): Promise<ModelInfoResponse> {
  return apiGet<ModelInfoResponse>(ENDPOINTS.MODEL_INFO)
}

// =============================================================================
// Transform Helpers
// =============================================================================

/**
 * Transform frontend filter state to API format.
 */
function transformFiltersToApi(filters: Partial<FilterState>): Record<string, unknown> {
  return {
    districts: filters.districts || [],
    price_range: filters.priceRange
      ? { min: filters.priceRange.min, max: filters.priceRange.max }
      : null,
    area_range: filters.areaRange
      ? { min: filters.areaRange.min, max: filters.areaRange.max }
      : null,
    age_range: filters.ageRange
      ? { min: filters.ageRange.min, max: filters.ageRange.max }
      : null,
    building_types: filters.buildingTypes || [],
    floor_exclude_top: filters.floorExcludeTop ?? false,
    floor_exclude_ground: filters.floorExcludeGround ?? false,
    mrt_distance_max: filters.mrtDistanceMax ?? null,
    quality_grades: filters.qualityGrades || [],
    urgency_tiers: transformUrgencyTiers(filters.urgencyTiers || []),
    listing_age_range: filters.listingAgeRange
      ? { min: filters.listingAgeRange.min, max: filters.listingAgeRange.max }
      : null,
    room_count: filters.roomCount
      ? { min: filters.roomCount.min, max: filters.roomCount.max }
      : null,
    unit_price_range: filters.unitPriceRange
      ? { min: filters.unitPriceRange.min, max: filters.unitPriceRange.max }
      : null,
    price_diff_range: filters.priceDiffRange
      ? { min: filters.priceDiffRange.min, max: filters.priceDiffRange.max }
      : null,
  }
}

/**
 * Transform frontend ranking config to API format.
 */
function transformRankingToApi(ranking: RankingConfig): Record<string, unknown> {
  return {
    mode: ranking.mode,
    combined_method: ranking.combinedMethod,
    individual_scope: ranking.individualScope,
  }
}

/**
 * Transform frontend urgency tiers to API format.
 */
function transformUrgencyTiers(tiers: string[]): string[] {
  const mapping: Record<string, string> = {
    fresh: 'FRESH',
    normal: 'NORMAL',
    aging: 'AGING',
    stale: 'STALE',
    veryStale: 'STALE', // Map veryStale to STALE for API
  }
  return tiers.map((tier) => mapping[tier] || tier.toUpperCase())
}

/**
 * Transform frontend sort column to API format.
 */
function transformSortColumn(column: string): string {
  const mapping: Record<string, string> = {
    score: 'score',
    priceDiffPct: 'price_diff_pct',
    askingPriceWan: 'asking_price_wan',
    predictedPriceWan: 'predicted_price_wan',
    pricePerPing: 'price_per_ping',
    buildingAreaPing: 'building_area_ping',
    daysOnMarket: 'days_on_market',
    qualityGrade: 'quality_grade',
    firstSeenAt: 'first_seen_at',
    lastSeenAt: 'last_seen_at',
  }
  return mapping[column] || column
}

