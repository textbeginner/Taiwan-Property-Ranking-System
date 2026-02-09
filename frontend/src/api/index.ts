/**
 * API Module - Central export for all API-related functionality.
 *
 * Reference: TO_DO_LIST.md Phase 3 D3.1
 */

// Client
export { apiClient, API_CONFIG, ApiError, apiGet, apiPost, apiPut, apiDelete, apiPatch } from './client'
export type { ApiErrorResponse } from './client'

// Endpoints
export {
  ENDPOINTS,
  fetchProperties,
  fetchProperty,
  fetchPropertyPredictions,
  fetchPropertyComparables,
  searchProperties,
  fetchRankings,
  fetchScopeRankings,
  fetchDistrictStats,
  fetchStatistics,
  fetchHealth,
  fetchDataFreshness,
  fetchModelInfo,
} from './endpoints'
export type {
  PropertyListParams,
  SearchRequest,
  HealthResponse,
  DataFreshnessResponse,
  ModelInfoResponse,
  PlatformStatus,
  DistrictStats,
} from './endpoints'

// React Query Hooks
export {
  queryKeys,
  // Property hooks
  useProperties,
  useProperty,
  usePropertyPredictions,
  usePropertyComparables,
  // Search hooks
  useSearchProperties,
  useSearchPropertiesMutation,
  // Rankings hooks
  useRankings,
  useScopeRankings,
  // Statistics hooks
  useStatistics,
  useDistrictStats,
  // Status hooks
  useHealth,
  useDataFreshness,
  useModelInfo,
  // Cache invalidation
  useInvalidateProperties,
  useInvalidateSearch,
  useInvalidateAllData,
  // Prefetch
  usePrefetchProperty,
  usePrefetchPredictions,
} from './hooks'
