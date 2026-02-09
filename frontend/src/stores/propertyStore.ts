import { create } from 'zustand'
import type {
  Property,
  FilterState,
  RankingConfig,
  PipelineItem,
  PaginationState,
  SortState,
} from '@/types/property'

// Default filter state
const defaultFilterState: FilterState = {
  districts: [],
  priceRange: { min: null, max: null },
  areaRange: { min: null, max: null },
  ageRange: { min: null, max: null },
  buildingTypes: [],
  floorExcludeTop: false,
  floorExcludeGround: false,
  mrtDistanceMax: null,
  qualityGrades: [],
  urgencyTiers: [],
  listingAgeRange: { min: null, max: null },
  roomCount: { min: null, max: null },
  unitPriceRange: { min: null, max: null },
  priceDiffRange: { min: null, max: null },
}

// Default ranking config
const defaultRankingConfig: RankingConfig = {
  mode: 'combined',
  combinedMethod: 'unified_investment',
  individualScope: null,
}

interface PropertyStore {
  // Properties data
  properties: Property[]
  loading: boolean
  error: string | null

  // Selected property
  selectedPropertyId: string | null

  // Filters
  filters: FilterState

  // Ranking
  rankingConfig: RankingConfig

  // Pagination
  pagination: PaginationState

  // Sort
  sort: SortState

  // Favorites
  favorites: Set<string>

  // Pipeline items (CRM)
  pipelineItems: PipelineItem[]

  // View mode
  viewMode: 'grid' | 'list' | 'map'

  // Actions
  setProperties: (properties: Property[]) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  selectProperty: (id: string | null) => void
  setFilters: (filters: FilterState) => void
  resetFilters: () => void
  setRankingConfig: (config: RankingConfig) => void
  setPagination: (pagination: Partial<PaginationState>) => void
  setSort: (sort: SortState) => void
  toggleFavorite: (propertyId: string) => void
  isFavorite: (propertyId: string) => boolean
  addToPipeline: (item: PipelineItem) => void
  updatePipelineItem: (propertyId: string, updates: Partial<PipelineItem>) => void
  removePipelineItem: (propertyId: string) => void
  getPipelineItem: (propertyId: string) => PipelineItem | undefined
  setViewMode: (mode: 'grid' | 'list' | 'map') => void
}

export const usePropertyStore = create<PropertyStore>((set, get) => ({
  // Initial state
  properties: [],
  loading: false,
  error: null,
  selectedPropertyId: null,
  filters: defaultFilterState,
  rankingConfig: defaultRankingConfig,
  pagination: {
    page: 1,
    pageSize: 20,
    total: 0,
  },
  sort: {
    column: 'score',
    direction: 'desc',
  },
  favorites: new Set(),
  pipelineItems: [],
  viewMode: 'grid',

  // Actions
  setProperties: (properties) => set({ properties }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  selectProperty: (id) => set({ selectedPropertyId: id }),

  setFilters: (filters) => set({ filters }),
  resetFilters: () => set({ filters: defaultFilterState }),

  setRankingConfig: (config) => set({ rankingConfig: config }),

  setPagination: (pagination) =>
    set((state) => ({
      pagination: { ...state.pagination, ...pagination },
    })),

  setSort: (sort) => set({ sort }),

  toggleFavorite: (propertyId) =>
    set((state) => {
      const newFavorites = new Set(state.favorites)
      if (newFavorites.has(propertyId)) {
        newFavorites.delete(propertyId)
      } else {
        newFavorites.add(propertyId)
      }
      return { favorites: newFavorites }
    }),

  isFavorite: (propertyId) => get().favorites.has(propertyId),

  addToPipeline: (item) =>
    set((state) => ({
      pipelineItems: [...state.pipelineItems, item],
    })),

  updatePipelineItem: (propertyId, updates) =>
    set((state) => ({
      pipelineItems: state.pipelineItems.map((item) =>
        item.propertyId === propertyId ? { ...item, ...updates } : item
      ),
    })),

  removePipelineItem: (propertyId) =>
    set((state) => ({
      pipelineItems: state.pipelineItems.filter((item) => item.propertyId !== propertyId),
    })),

  getPipelineItem: (propertyId) =>
    get().pipelineItems.find((item) => item.propertyId === propertyId),

  setViewMode: (mode) => set({ viewMode: mode }),
}))

// Export default filter state for external use
export { defaultFilterState, defaultRankingConfig }
