import type {
  UrgencyTier,
  QualityGrade,
  PipelineStage,
  TaoyuanDistrict,
  BuildingType
} from '@/lib/utils'

// Core property type - aligned with backend RawListing/CanonicalProperty
export interface Property {
  id: string
  sourceListingId: string
  sourcePlatform: string

  // Display fields
  title: string
  inferredAddress: string
  inferredCommunity: string | null
  rawAddress: string
  district: TaoyuanDistrict

  // Price data
  askingPriceWan: number
  predictedPriceWan: number
  pricePerPing: number
  predictedPricePerPing: number
  priceDiffWan: number
  priceDiffPct: number

  // Confidence intervals
  priceCiLower: number
  priceCiUpper: number

  // Property attributes
  buildingAreaPing: number
  buildingAgeYears: number
  floor: number
  totalFloors: number
  rooms: number
  halls: number
  bathrooms: number
  buildingType: BuildingType

  // Metadata
  listingUrl: string
  photosCount: number
  hasFloorPlan: boolean
  agentName: string | null
  agentVerified: boolean

  // Location
  lat: number | null
  lon: number | null

  // Derived
  daysOnMarket: number
  urgencyTier: UrgencyTier
  qualityGrade: QualityGrade
  score: number

  // Timestamps
  firstSeenAt: string
  lastSeenAt: string
  scrapedAt: string
}

// Property card display data
export interface PropertyCardData {
  property: Property
  isFavorite: boolean
  pipelineStage: PipelineStage | null
  isSelected: boolean
}

// Prediction scope data
export interface PredictionScope {
  scopeId: string
  scopeName: string
  predictedPriceWan: number
  predictedPricePerPing: number
  ciLower: number
  ciUpper: number
  nEff: number
  qualityGrade: QualityGrade
  weight: number // Bayesian fusion weight
}

// Comparable transaction
export interface ComparableTransaction {
  id: string
  address: string
  transactionDate: string
  pricePerPing: number
  floor: number
  areaPing: number
  distanceMeters: number
  similarityScore: number
  scopeType: 'community' | 'radius' | 'road_section'
}

// Price trend data point
export interface PriceTrendPoint {
  date: string
  pricePerPing: number
}

// Full prediction details
export interface PredictionDetails {
  property: Property
  scopes: PredictionScope[]
  comparables: ComparableTransaction[]
  priceTrend: PriceTrendPoint[]
  trendPct: number
  consistency: number
  fusedPrediction: {
    priceWan: number
    pricePerPing: number
    ciLower: number
    ciUpper: number
  }
  modelInfo: {
    version: string
    trainingSamples: number
    lastUpdated: string
  }
}

// Filter state
export interface FilterState {
  districts: TaoyuanDistrict[]
  priceRange: { min: number | null; max: number | null }
  areaRange: { min: number | null; max: number | null }
  ageRange: { min: number | null; max: number | null }
  buildingTypes: BuildingType[]
  floorExcludeTop: boolean
  floorExcludeGround: boolean
  mrtDistanceMax: number | null
  qualityGrades: QualityGrade[]
  urgencyTiers: UrgencyTier[]
  listingAgeRange: { min: number | null; max: number | null }
  roomCount: { min: number | null; max: number | null }
  unitPriceRange: { min: number | null; max: number | null }
  priceDiffRange: { min: number | null; max: number | null }
}

// Quick filter presets
export interface FilterPreset {
  id: string
  name: string
  icon: string
  filters: Partial<FilterState>
}

// Ranking configuration
export interface RankingConfig {
  mode: 'combined' | 'individual'
  combinedMethod: string | null
  individualScope: string | null
}

// Pipeline item (for CRM Kanban)
export interface PipelineItem {
  propertyId: string
  property: Property
  stage: PipelineStage
  notes: string
  rating: number | null
  contactHistory: ContactHistoryEntry[]
  followUpDate: string | null
  abandonReason: string | null
  createdAt: string
  updatedAt: string
}

export interface ContactHistoryEntry {
  id: string
  date: string
  type: 'call' | 'message' | 'visit' | 'email' | 'other'
  notes: string
}

// Map marker data
export interface MapMarker {
  id: string
  lat: number
  lon: number
  property: Property
  size: 'xs' | 's' | 'm' | 'l' | 'xl'
  color: string
  isPulsing: boolean
  zIndex: number
}

// Map layer configuration
export interface MapLayerConfig {
  markers: boolean
  clusters: boolean
  heatmap: boolean
  districts: boolean
  comparables: boolean
  mrtBuffers: boolean
  listingAgeLayer: boolean
}

// Table column configuration
export interface TableColumn {
  key: string
  label: string
  width: string
  sortable: boolean
  filterable: boolean
  align: 'left' | 'center' | 'right'
}

// Pagination state
export interface PaginationState {
  page: number
  pageSize: number
  total: number
}

// Sort state
export interface SortState {
  column: string
  direction: 'asc' | 'desc'
}

// API response wrapper
export interface ApiResponse<T> {
  data: T
  success: boolean
  error?: string
  pagination?: PaginationState
}

// Property list response
export interface PropertyListResponse {
  properties: Property[]
  total: number
  page: number
  pageSize: number
  filters: FilterState
  ranking: RankingConfig
}

// Statistics summary
export interface StatsSummary {
  totalProperties: number
  avgPriceWan: number
  avgPricePerPing: number
  avgPriceDiffPct: number
  belowMarketCount: number
  freshListingsCount: number
  districtsBreakdown: Record<TaoyuanDistrict, number>
}
