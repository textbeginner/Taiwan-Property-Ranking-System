/**
 * React Query Hooks - Data fetching with caching and automatic updates.
 *
 * These hooks provide:
 * - Automatic caching and cache invalidation
 * - Loading and error states
 * - Background refetching
 * - Optimistic updates
 *
 * Reference: TO_DO_LIST.md Phase 3 D3.1
 */

import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
  type UseMutationOptions,
} from '@tanstack/react-query'
import {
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
  type PropertyListParams,
  type SearchRequest,
  type HealthResponse,
  type DataFreshnessResponse,
  type ModelInfoResponse,
  type DistrictStats,
} from './endpoints'
import type {
  Property,
  PropertyListResponse,
  PredictionDetails,
  StatsSummary,
  ComparableTransaction,
} from '@/types/property'
import { ApiError } from './client'

// =============================================================================
// Query Keys Factory
// =============================================================================

/**
 * Query key factory for consistent cache key management.
 */
export const queryKeys = {
  // Properties
  properties: {
    all: ['properties'] as const,
    lists: () => [...queryKeys.properties.all, 'list'] as const,
    list: (params: PropertyListParams) => [...queryKeys.properties.lists(), params] as const,
    details: () => [...queryKeys.properties.all, 'detail'] as const,
    detail: (id: string) => [...queryKeys.properties.details(), id] as const,
  },

  // Predictions
  predictions: {
    all: ['predictions'] as const,
    detail: (propertyId: string) => [...queryKeys.predictions.all, propertyId] as const,
    comparables: (propertyId: string) =>
      [...queryKeys.predictions.all, propertyId, 'comparables'] as const,
  },

  // Search
  search: {
    all: ['search'] as const,
    results: (request: SearchRequest) => [...queryKeys.search.all, request] as const,
  },

  // Rankings
  rankings: {
    all: ['rankings'] as const,
    byMethod: (method: string) => [...queryKeys.rankings.all, 'method', method] as const,
    byScope: (scope: string) => [...queryKeys.rankings.all, 'scope', scope] as const,
  },

  // Statistics
  statistics: {
    all: ['statistics'] as const,
    summary: () => [...queryKeys.statistics.all, 'summary'] as const,
    districts: () => [...queryKeys.statistics.all, 'districts'] as const,
  },

  // Status
  status: {
    all: ['status'] as const,
    health: () => [...queryKeys.status.all, 'health'] as const,
    freshness: () => [...queryKeys.status.all, 'freshness'] as const,
    modelInfo: () => [...queryKeys.status.all, 'model-info'] as const,
  },
} as const

// =============================================================================
// Property Hooks
// =============================================================================

/**
 * Fetch paginated property list.
 */
export function useProperties(
  params: PropertyListParams = {},
  options?: Omit<UseQueryOptions<PropertyListResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<PropertyListResponse, ApiError>({
    queryKey: queryKeys.properties.list(params),
    queryFn: () => fetchProperties(params),
    staleTime: 1000 * 60 * 2, // 2 minutes
    gcTime: 1000 * 60 * 10, // 10 minutes (garbage collection time, formerly cacheTime)
    ...options,
  })
}

/**
 * Fetch single property by ID.
 */
export function useProperty(
  id: string | null,
  options?: Omit<UseQueryOptions<Property, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<Property, ApiError>({
    queryKey: queryKeys.properties.detail(id || ''),
    queryFn: () => fetchProperty(id!),
    enabled: !!id,
    staleTime: 1000 * 60 * 5, // 5 minutes
    ...options,
  })
}

/**
 * Fetch prediction details for a property.
 */
export function usePropertyPredictions(
  propertyId: string | null,
  options?: Omit<UseQueryOptions<PredictionDetails, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<PredictionDetails, ApiError>({
    queryKey: queryKeys.predictions.detail(propertyId || ''),
    queryFn: () => fetchPropertyPredictions(propertyId!),
    enabled: !!propertyId,
    staleTime: 1000 * 60 * 5, // 5 minutes
    ...options,
  })
}

/**
 * Fetch comparable transactions for a property.
 */
export function usePropertyComparables(
  propertyId: string | null,
  options?: Omit<UseQueryOptions<ComparableTransaction[], ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<ComparableTransaction[], ApiError>({
    queryKey: queryKeys.predictions.comparables(propertyId || ''),
    queryFn: () => fetchPropertyComparables(propertyId!),
    enabled: !!propertyId,
    staleTime: 1000 * 60 * 10, // 10 minutes
    ...options,
  })
}

// =============================================================================
// Search Hooks
// =============================================================================

/**
 * Search properties with filters.
 */
export function useSearchProperties(
  request: SearchRequest | null,
  options?: Omit<UseQueryOptions<PropertyListResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<PropertyListResponse, ApiError>({
    queryKey: queryKeys.search.results(request || ({} as SearchRequest)),
    queryFn: () => searchProperties(request!),
    enabled: !!request,
    staleTime: 1000 * 60 * 2, // 2 minutes
    ...options,
  })
}

/**
 * Search properties mutation (for explicit search triggers).
 */
export function useSearchPropertiesMutation(
  options?: UseMutationOptions<PropertyListResponse, ApiError, SearchRequest>
) {
  const queryClient = useQueryClient()

  return useMutation<PropertyListResponse, ApiError, SearchRequest>({
    mutationFn: searchProperties,
    onSuccess: (data, variables) => {
      // Update cache with search results
      queryClient.setQueryData(queryKeys.search.results(variables), data)
    },
    ...options,
  })
}

// =============================================================================
// Rankings Hooks
// =============================================================================

/**
 * Fetch rankings by combined method.
 */
export function useRankings(
  method: string,
  params: { page?: number; pageSize?: number } = {},
  options?: Omit<UseQueryOptions<PropertyListResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<PropertyListResponse, ApiError>({
    queryKey: queryKeys.rankings.byMethod(method),
    queryFn: () => fetchRankings(method, params),
    staleTime: 1000 * 60 * 5, // 5 minutes
    ...options,
  })
}

/**
 * Fetch rankings by individual scope.
 */
export function useScopeRankings(
  scope: string,
  params: { page?: number; pageSize?: number } = {},
  options?: Omit<UseQueryOptions<PropertyListResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<PropertyListResponse, ApiError>({
    queryKey: queryKeys.rankings.byScope(scope),
    queryFn: () => fetchScopeRankings(scope, params),
    staleTime: 1000 * 60 * 5, // 5 minutes
    ...options,
  })
}

// =============================================================================
// Statistics Hooks
// =============================================================================

/**
 * Fetch market statistics summary.
 */
export function useStatistics(
  options?: Omit<UseQueryOptions<StatsSummary, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<StatsSummary, ApiError>({
    queryKey: queryKeys.statistics.summary(),
    queryFn: fetchStatistics,
    staleTime: 1000 * 60 * 5, // 5 minutes
    ...options,
  })
}

/**
 * Fetch district statistics.
 */
export function useDistrictStats(
  options?: Omit<UseQueryOptions<DistrictStats[], ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<DistrictStats[], ApiError>({
    queryKey: queryKeys.statistics.districts(),
    queryFn: fetchDistrictStats,
    staleTime: 1000 * 60 * 10, // 10 minutes
    ...options,
  })
}

// =============================================================================
// Status Hooks
// =============================================================================

/**
 * Fetch system health status.
 */
export function useHealth(
  options?: Omit<UseQueryOptions<HealthResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<HealthResponse, ApiError>({
    queryKey: queryKeys.status.health(),
    queryFn: fetchHealth,
    staleTime: 1000 * 30, // 30 seconds
    refetchInterval: 1000 * 60, // Refetch every minute
    ...options,
  })
}

/**
 * Fetch data freshness status.
 */
export function useDataFreshness(
  options?: Omit<UseQueryOptions<DataFreshnessResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<DataFreshnessResponse, ApiError>({
    queryKey: queryKeys.status.freshness(),
    queryFn: fetchDataFreshness,
    staleTime: 1000 * 30, // 30 seconds
    refetchInterval: 1000 * 60 * 2, // Refetch every 2 minutes
    ...options,
  })
}

/**
 * Fetch ML model information.
 */
export function useModelInfo(
  options?: Omit<UseQueryOptions<ModelInfoResponse, ApiError>, 'queryKey' | 'queryFn'>
) {
  return useQuery<ModelInfoResponse, ApiError>({
    queryKey: queryKeys.status.modelInfo(),
    queryFn: fetchModelInfo,
    staleTime: 1000 * 60 * 30, // 30 minutes
    ...options,
  })
}

// =============================================================================
// Cache Invalidation Hooks
// =============================================================================

/**
 * Hook for invalidating property-related caches.
 */
export function useInvalidateProperties() {
  const queryClient = useQueryClient()

  return {
    invalidateAll: () => queryClient.invalidateQueries({ queryKey: queryKeys.properties.all }),
    invalidateList: () => queryClient.invalidateQueries({ queryKey: queryKeys.properties.lists() }),
    invalidateDetail: (id: string) =>
      queryClient.invalidateQueries({ queryKey: queryKeys.properties.detail(id) }),
  }
}

/**
 * Hook for invalidating search-related caches.
 */
export function useInvalidateSearch() {
  const queryClient = useQueryClient()

  return {
    invalidateAll: () => queryClient.invalidateQueries({ queryKey: queryKeys.search.all }),
  }
}

/**
 * Hook for invalidating all data (after scrape completion).
 */
export function useInvalidateAllData() {
  const queryClient = useQueryClient()

  return () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.properties.all })
    queryClient.invalidateQueries({ queryKey: queryKeys.predictions.all })
    queryClient.invalidateQueries({ queryKey: queryKeys.search.all })
    queryClient.invalidateQueries({ queryKey: queryKeys.rankings.all })
    queryClient.invalidateQueries({ queryKey: queryKeys.statistics.all })
    queryClient.invalidateQueries({ queryKey: queryKeys.status.all })
  }
}

// =============================================================================
// Prefetch Hooks
// =============================================================================

/**
 * Prefetch property details (for hover/preview).
 */
export function usePrefetchProperty() {
  const queryClient = useQueryClient()

  return (id: string) => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.properties.detail(id),
      queryFn: () => fetchProperty(id),
      staleTime: 1000 * 60 * 5,
    })
  }
}

/**
 * Prefetch prediction details.
 */
export function usePrefetchPredictions() {
  const queryClient = useQueryClient()

  return (propertyId: string) => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.predictions.detail(propertyId),
      queryFn: () => fetchPropertyPredictions(propertyId),
      staleTime: 1000 * 60 * 5,
    })
  }
}

// =============================================================================
// Exports
// =============================================================================

export type { PropertyListParams, SearchRequest }
