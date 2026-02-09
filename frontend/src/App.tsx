import { useState, useEffect, useCallback } from 'react'
import { Grid, List, MapIcon, Settings, Menu, X, FlaskConical, RotateCcw, ChevronDown, Wifi, WifiOff, RefreshCw, AlertCircle } from 'lucide-react'
import { PropertyCard, PropertyCardSkeleton } from '@/components/property/PropertyCard'
import { FilterPanel } from '@/components/filters/FilterPanel'
import { RankingSelector } from '@/components/filters/RankingSelector'
import { PredictionPanel } from '@/components/property/PredictionPanel'
import { MapView } from '@/components/map'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Separator } from '@/components/ui/separator'
import { TooltipProvider, Tooltip, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip'
import { usePropertyStore } from '@/stores/propertyStore'
import {
  mockProperties,
  generateMockPredictionDetails,
  mockScenarios,
  scenarioMetadata,
} from '@/lib/mockData'
import { cn, formatPercentage } from '@/lib/utils'
import type { Property, PropertyCardData, PredictionDetails } from '@/types/property'
import {
  useSearchProperties,
  usePropertyPredictions,
  useHealth,
  useDataFreshness,
  type SearchRequest,
} from '@/api'
import { ApiError } from '@/api/client'
import './App.css'

// =============================================================================
// App Mode Configuration
// =============================================================================

type AppMode = 'api' | 'mock'

// =============================================================================
// Status Indicator Component
// =============================================================================

function StatusIndicator() {
  const { data: health, isLoading: healthLoading, error: healthError } = useHealth()
  const { data: freshness } = useDataFreshness()

  if (healthLoading) {
    return (
      <div className="flex items-center gap-1 text-muted-foreground">
        <RefreshCw className="h-3 w-3 animate-spin" />
        <span className="text-xs">連線中...</span>
      </div>
    )
  }

  if (healthError || !health) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>
          <div className="flex items-center gap-1 text-destructive cursor-help">
            <WifiOff className="h-3 w-3" />
            <span className="text-xs">離線</span>
          </div>
        </TooltipTrigger>
        <TooltipContent>
          <p>無法連接到伺服器</p>
          <p className="text-xs text-muted-foreground">請確認後端服務是否運行中</p>
        </TooltipContent>
      </Tooltip>
    )
  }

  const statusColor =
    health.status === 'healthy'
      ? 'text-success'
      : health.status === 'degraded'
      ? 'text-warning'
      : 'text-destructive'

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div className={cn('flex items-center gap-1 cursor-help', statusColor)}>
          <Wifi className="h-3 w-3" />
          <span className="text-xs">
            {health.status === 'healthy' ? '已連線' : health.status === 'degraded' ? '部分可用' : '異常'}
          </span>
          {freshness && !freshness.isStale && (
            <span className="text-xs text-muted-foreground">
              ({freshness.totalListings.toLocaleString()}筆)
            </span>
          )}
        </div>
      </TooltipTrigger>
      <TooltipContent>
        <div className="space-y-1">
          <p>系統狀態: {health.status}</p>
          <p className="text-xs">資料庫: {health.database}</p>
          <p className="text-xs">ML模型: {health.mlModel}</p>
          {freshness && (
            <>
              <p className="text-xs">資料更新: {freshness.dataAgeMinutes}分鐘前</p>
              <p className="text-xs">有效物件: {freshness.activeListings.toLocaleString()}</p>
            </>
          )}
        </div>
      </TooltipContent>
    </Tooltip>
  )
}

// =============================================================================
// Error Display Component
// =============================================================================

function ErrorDisplay({ error, onRetry }: { error: ApiError | Error; onRetry?: () => void }) {
  const isApiError = error instanceof ApiError

  return (
    <Card className="border-destructive/50 bg-destructive/5">
      <CardContent className="py-8 text-center">
        <AlertCircle className="h-10 w-10 mx-auto text-destructive mb-4" />
        <h3 className="font-semibold text-lg mb-2">載入失敗</h3>
        <p className="text-muted-foreground mb-4">
          {isApiError ? error.message : '發生未預期的錯誤'}
        </p>
        {isApiError && error.isNetworkError && (
          <p className="text-sm text-muted-foreground mb-4">
            請確認後端服務是否運行中 (http://localhost:8000)
          </p>
        )}
        {onRetry && (
          <Button onClick={onRetry} variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            重試
          </Button>
        )}
      </CardContent>
    </Card>
  )
}

// =============================================================================
// Main App Component
// =============================================================================

function App() {
  const {
    properties,
    setProperties,
    loading,
    setLoading,
    error,
    setError,
    filters,
    setFilters,
    resetFilters,
    rankingConfig,
    setRankingConfig,
    favorites,
    toggleFavorite,
    viewMode,
    setViewMode,
    selectedPropertyId,
    selectProperty,
    pagination,
    setPagination,
    sort,
  } = usePropertyStore()

  // App mode: 'api' for real data, 'mock' for development testing
  const [appMode, setAppMode] = useState<AppMode>('api')

  // UI State
  const [showFilters, setShowFilters] = useState(true)
  const [showPredictionModal, setShowPredictionModal] = useState(false)
  const [selectedPrediction, setSelectedPrediction] = useState<PredictionDetails | null>(null)
  const [selectedPropertyForPrediction, setSelectedPropertyForPrediction] = useState<string | null>(null)
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)

  // Developer toolbar state
  const [showDevToolbar, setShowDevToolbar] = useState(true)
  const [currentScenario, setCurrentScenario] = useState<string>('default')
  const [isScenarioDropdownOpen, setIsScenarioDropdownOpen] = useState(false)

  // Build search request from current filter/ranking/pagination state
  const searchRequest: SearchRequest | null = appMode === 'api' ? {
    filters: filters,
    ranking: rankingConfig,
    pagination: {
      page: pagination.page,
      pageSize: pagination.pageSize,
    },
    sort: {
      column: sort.column,
      direction: sort.direction,
    },
  } : null

  // API data fetching
  const {
    data: apiData,
    isLoading: apiLoading,
    error: apiError,
    refetch: refetchProperties,
  } = useSearchProperties(searchRequest, {
    enabled: appMode === 'api',
  })

  // Prediction details fetching
  const {
    data: predictionData,
    isLoading: predictionLoading,
  } = usePropertyPredictions(selectedPropertyForPrediction, {
    enabled: !!selectedPropertyForPrediction && appMode === 'api',
  })

  // Sync API data to store when in API mode
  useEffect(() => {
    if (appMode === 'api' && apiData) {
      setProperties(apiData.properties)
      setPagination({ total: apiData.total })
      setError(null)
    }
  }, [appMode, apiData, setProperties, setPagination, setError])

  // Sync API loading/error state
  useEffect(() => {
    if (appMode === 'api') {
      setLoading(apiLoading)
      if (apiError) {
        setError(apiError.message)
      }
    }
  }, [appMode, apiLoading, apiError, setLoading, setError])

  // Update prediction modal when data loads
  useEffect(() => {
    if (predictionData && !predictionLoading) {
      setSelectedPrediction(predictionData)
    }
  }, [predictionData, predictionLoading])

  // Load scenario data (mock mode)
  const loadScenario = useCallback((scenarioKey: string) => {
    setAppMode('mock')
    setLoading(true)
    setCurrentScenario(scenarioKey)
    setError(null)
    setTimeout(() => {
      if (scenarioKey === 'default') {
        setProperties(mockProperties)
      } else {
        const scenarioData = mockScenarios[scenarioKey as keyof typeof mockScenarios]
        if (scenarioData) {
          setProperties(scenarioData)
        }
      }
      setLoading(false)
    }, 300)
  }, [setLoading, setProperties, setError])

  // Switch to API mode
  const switchToApiMode = useCallback(() => {
    setAppMode('api')
    setCurrentScenario('')
    // Refetch will happen automatically due to enabled condition
  }, [])

  // Filter properties based on current filters (for mock mode only)
  const filteredProperties = appMode === 'mock'
    ? properties.filter((property) => {
        if (filters.districts.length > 0 && !filters.districts.includes(property.district)) {
          return false
        }
        if (filters.priceRange.min !== null && property.askingPriceWan < filters.priceRange.min) {
          return false
        }
        if (filters.priceRange.max !== null && property.askingPriceWan > filters.priceRange.max) {
          return false
        }
        if (filters.areaRange.min !== null && property.buildingAreaPing < filters.areaRange.min) {
          return false
        }
        if (filters.areaRange.max !== null && property.buildingAreaPing > filters.areaRange.max) {
          return false
        }
        if (filters.ageRange.min !== null && property.buildingAgeYears < filters.ageRange.min) {
          return false
        }
        if (filters.ageRange.max !== null && property.buildingAgeYears > filters.ageRange.max) {
          return false
        }
        if (filters.buildingTypes.length > 0 && !filters.buildingTypes.includes(property.buildingType)) {
          return false
        }
        if (filters.qualityGrades.length > 0 && !filters.qualityGrades.includes(property.qualityGrade)) {
          return false
        }
        if (filters.urgencyTiers.length > 0 && !filters.urgencyTiers.includes(property.urgencyTier)) {
          return false
        }
        if (filters.priceDiffRange.min !== null && property.priceDiffPct < filters.priceDiffRange.min) {
          return false
        }
        if (filters.priceDiffRange.max !== null && property.priceDiffPct > filters.priceDiffRange.max) {
          return false
        }
        return true
      })
    : properties

  // Sort properties (for mock mode only - API handles sorting)
  const sortedProperties = appMode === 'mock'
    ? [...filteredProperties].sort((a, b) => b.score - a.score)
    : filteredProperties

  // Handlers
  const handleViewDetails = (property: Property) => {
    if (appMode === 'api') {
      // Fetch real prediction data
      setSelectedPropertyForPrediction(property.id)
      setShowPredictionModal(true)
      // Show loading state with property info
      setSelectedPrediction({
        property,
        scopes: [],
        comparables: [],
        priceTrend: [],
        trendPct: 0,
        consistency: 0,
        fusedPrediction: {
          priceWan: property.predictedPriceWan,
          pricePerPing: property.predictedPricePerPing,
          ciLower: property.priceCiLower,
          ciUpper: property.priceCiUpper,
        },
        modelInfo: {
          version: 'Loading...',
          trainingSamples: 0,
          lastUpdated: '',
        },
      })
    } else {
      // Use mock data
      const prediction = generateMockPredictionDetails(property)
      setSelectedPrediction(prediction)
      setShowPredictionModal(true)
    }
  }

  const handleSearch = () => {
    if (appMode === 'api') {
      refetchProperties()
    }
  }

  // Stats
  const belowMarketCount = sortedProperties.filter((p) => p.priceDiffPct < -5).length
  const avgPriceDiff =
    sortedProperties.reduce((sum, p) => sum + p.priceDiffPct, 0) / sortedProperties.length || 0

  // Scenario categories for organized dropdown
  const scenarioCategories = {
    'Price Difference': ['belowMarket', 'atMarket', 'aboveMarket'],
    'Urgency Tiers': ['fresh', 'normal', 'aging', 'stale', 'veryStale'],
    'Score Ranges': ['excellent', 'good', 'moderate', 'poor', 'bad'],
    'Quality Grades': ['gradeA', 'gradeB', 'gradeC'],
    'Edge Cases': ['noAgent', 'noPhoto', 'noCommunity', 'longTitles'],
    'Extreme Values': ['extremeHighPrice', 'extremeLowPrice'],
    'Comprehensive': ['comprehensive'],
  }

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-background">
        {/* Developer Toolbar - UI Review Mode */}
        {showDevToolbar && (
          <div className="sticky top-0 z-[100] bg-amber-500 text-amber-950 border-b border-amber-600">
            <div className="container flex items-center gap-4 h-10 text-sm">
              <div className="flex items-center gap-2 font-medium">
                <FlaskConical className="h-4 w-4" />
                <span>開發者模式</span>
              </div>

              <div className="h-4 w-px bg-amber-600" />

              {/* Mode Switch */}
              <div className="flex items-center gap-2">
                <button
                  onClick={switchToApiMode}
                  className={cn(
                    'px-2 py-1 rounded text-xs transition-colors',
                    appMode === 'api'
                      ? 'bg-amber-700 text-amber-100'
                      : 'bg-amber-600 hover:bg-amber-700'
                  )}
                >
                  API模式
                </button>
                <button
                  onClick={() => loadScenario('default')}
                  className={cn(
                    'px-2 py-1 rounded text-xs transition-colors',
                    appMode === 'mock'
                      ? 'bg-amber-700 text-amber-100'
                      : 'bg-amber-600 hover:bg-amber-700'
                  )}
                >
                  Mock模式
                </button>
              </div>

              {/* Scenario Selector (only in mock mode) */}
              {appMode === 'mock' && (
                <>
                  <div className="h-4 w-px bg-amber-600" />
                  <div className="relative">
                    <button
                      onClick={() => setIsScenarioDropdownOpen(!isScenarioDropdownOpen)}
                      className="flex items-center gap-2 px-3 py-1 rounded bg-amber-600 hover:bg-amber-700 transition-colors"
                    >
                      <span>測試場景:</span>
                      <span className="font-semibold">
                        {currentScenario === 'default'
                          ? '預設 (50筆)'
                          : scenarioMetadata[currentScenario]?.labelZh || currentScenario}
                      </span>
                      <ChevronDown className={cn("h-4 w-4 transition-transform", isScenarioDropdownOpen && "rotate-180")} />
                    </button>

                    {/* Dropdown Menu */}
                    {isScenarioDropdownOpen && (
                      <>
                        <div
                          className="fixed inset-0 z-10"
                          onClick={() => setIsScenarioDropdownOpen(false)}
                        />
                        <div className="absolute top-full left-0 mt-1 z-20 bg-white rounded-lg shadow-xl border border-gray-200 py-2 min-w-[280px] max-h-[70vh] overflow-y-auto">
                          {/* Default option */}
                          <button
                            onClick={() => {
                              loadScenario('default')
                              setIsScenarioDropdownOpen(false)
                            }}
                            className={cn(
                              "w-full text-left px-4 py-2 hover:bg-gray-100 flex items-center justify-between",
                              currentScenario === 'default' && "bg-blue-50 text-blue-700"
                            )}
                          >
                            <div>
                              <div className="font-medium text-gray-900">預設 (隨機)</div>
                              <div className="text-xs text-gray-500">50 properties with random data</div>
                            </div>
                            <Badge variant="outline" className="text-xs">50</Badge>
                          </button>

                          {/* Categorized scenarios */}
                          {Object.entries(scenarioCategories).map(([category, keys]) => (
                            <div key={category}>
                              <div className="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider border-t border-gray-100 mt-1">
                                {category}
                              </div>
                              {keys.map((key) => {
                                const meta = scenarioMetadata[key]
                                if (!meta) return null
                                return (
                                  <button
                                    key={key}
                                    onClick={() => {
                                      loadScenario(key)
                                      setIsScenarioDropdownOpen(false)
                                    }}
                                    className={cn(
                                      "w-full text-left px-4 py-2 hover:bg-gray-100 flex items-center justify-between",
                                      currentScenario === key && "bg-blue-50 text-blue-700"
                                    )}
                                  >
                                    <div>
                                      <div className="font-medium text-gray-900">{meta.labelZh}</div>
                                      <div className="text-xs text-gray-500">{meta.description}</div>
                                    </div>
                                    <Badge variant="outline" className="text-xs">{meta.count}</Badge>
                                  </button>
                                )
                              })}
                            </div>
                          ))}
                        </div>
                      </>
                    )}
                  </div>

                  {/* Quick actions */}
                  <button
                    onClick={() => loadScenario('comprehensive')}
                    className="px-2 py-1 rounded bg-amber-600 hover:bg-amber-700 transition-colors text-xs"
                  >
                    綜合測試
                  </button>

                  <button
                    onClick={() => loadScenario('default')}
                    className="flex items-center gap-1 px-2 py-1 rounded bg-amber-600 hover:bg-amber-700 transition-colors text-xs"
                  >
                    <RotateCcw className="h-3 w-3" />
                    重置
                  </button>
                </>
              )}

              <div className="flex-1" />

              {/* Current stats */}
              <div className="text-xs opacity-75">
                {appMode === 'api' ? 'API' : 'Mock'} | 顯示 {sortedProperties.length} 筆物件
              </div>

              {/* Close button */}
              <button
                onClick={() => setShowDevToolbar(false)}
                className="p-1 rounded hover:bg-amber-600 transition-colors"
                title="隱藏開發者工具列"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}

        {/* Show dev toolbar toggle when hidden */}
        {!showDevToolbar && (
          <button
            onClick={() => setShowDevToolbar(true)}
            className="fixed top-2 right-2 z-[100] p-2 rounded-full bg-amber-500 text-amber-950 shadow-lg hover:bg-amber-600 transition-colors"
            title="顯示開發者工具列"
          >
            <FlaskConical className="h-4 w-4" />
          </button>
        )}

        {/* Header */}
        <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="container flex h-14 items-center">
            <div className="flex items-center gap-2 mr-4">
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <span className="text-primary-foreground font-bold text-sm">房</span>
              </div>
              <span className="font-semibold hidden md:inline">台灣房產投資分析系統</span>
            </div>

            {/* Mobile menu toggle */}
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden"
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            >
              {isMobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>

            {/* Desktop navigation */}
            <nav className="hidden md:flex items-center gap-6 ml-6">
              <a href="#" className="text-sm font-medium text-foreground">
                物件搜尋
              </a>
              <a href="#" className="text-sm font-medium text-muted-foreground hover:text-foreground">
                我的收藏
                <Badge variant="secondary" className="ml-1">
                  {favorites.size}
                </Badge>
              </a>
              <a href="#" className="text-sm font-medium text-muted-foreground hover:text-foreground">
                投資管道
              </a>
            </nav>

            <div className="flex-1" />

            {/* Status indicator */}
            <div className="hidden md:block mr-4">
              <StatusIndicator />
            </div>

            {/* View mode toggles */}
            <div className="hidden md:flex items-center gap-1 mr-4">
              <Button
                variant={viewMode === 'grid' ? 'default' : 'ghost'}
                size="icon"
                onClick={() => setViewMode('grid')}
              >
                <Grid className="h-4 w-4" />
              </Button>
              <Button
                variant={viewMode === 'list' ? 'default' : 'ghost'}
                size="icon"
                onClick={() => setViewMode('list')}
              >
                <List className="h-4 w-4" />
              </Button>
              <Button
                variant={viewMode === 'map' ? 'default' : 'ghost'}
                size="icon"
                onClick={() => setViewMode('map')}
              >
                <MapIcon className="h-4 w-4" />
              </Button>
            </div>

            <Button variant="outline" size="sm">
              <Settings className="h-4 w-4 mr-2" />
              設定
            </Button>
          </div>
        </header>

        {/* Main Content */}
        <div className="container py-6">
          <div className="flex gap-6">
            {/* Sidebar - Filters */}
            {showFilters && (
              <aside className="hidden lg:block w-80 shrink-0">
                <div className="sticky top-20 space-y-4">
                  <FilterPanel
                    filters={filters}
                    onChange={setFilters}
                    onReset={resetFilters}
                    onSearch={handleSearch}
                  />
                  <RankingSelector
                    config={rankingConfig}
                    onChange={setRankingConfig}
                  />
                </div>
              </aside>
            )}

            {/* Main content area */}
            <main className="flex-1 min-w-0">
              {/* Stats bar */}
              <Card className="mb-6">
                <CardContent className="py-4">
                  <div className="flex flex-wrap items-center gap-4 md:gap-8">
                    <div>
                      <p className="text-sm text-muted-foreground">搜尋結果</p>
                      <p className="text-2xl font-bold">{sortedProperties.length}</p>
                    </div>
                    <Separator orientation="vertical" className="h-10 hidden md:block" />
                    <div>
                      <p className="text-sm text-muted-foreground">低於行情</p>
                      <p className="text-2xl font-bold text-success">{belowMarketCount}</p>
                    </div>
                    <Separator orientation="vertical" className="h-10 hidden md:block" />
                    <div>
                      <p className="text-sm text-muted-foreground">平均價差</p>
                      <p
                        className={cn(
                          'text-2xl font-bold',
                          avgPriceDiff < -5 ? 'text-success' : avgPriceDiff > 5 ? 'text-destructive' : 'text-warning'
                        )}
                      >
                        {formatPercentage(avgPriceDiff)}
                      </p>
                    </div>
                    <div className="flex-1" />
                    {appMode === 'api' && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => refetchProperties()}
                        disabled={apiLoading}
                      >
                        <RefreshCw className={cn("h-4 w-4 mr-2", apiLoading && "animate-spin")} />
                        重新整理
                      </Button>
                    )}
                    <Button
                      variant="outline"
                      size="sm"
                      className="lg:hidden"
                      onClick={() => setShowFilters(!showFilters)}
                    >
                      篩選
                    </Button>
                  </div>
                </CardContent>
              </Card>

              {/* Error state */}
              {error && appMode === 'api' && apiError && (
                <div className="mb-6">
                  <ErrorDisplay error={apiError} onRetry={() => refetchProperties()} />
                </div>
              )}

              {/* Map View */}
              {viewMode === 'map' ? (
                <div className="h-[calc(100vh-200px)] min-h-[500px]">
                  {loading ? (
                    <Card className="h-full flex items-center justify-center">
                      <CardContent className="text-center">
                        <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
                        <p className="text-muted-foreground">載入地圖中...</p>
                      </CardContent>
                    </Card>
                  ) : (
                    <MapView
                      properties={sortedProperties}
                      selectedPropertyId={selectedPropertyId}
                      onPropertySelect={(property) => {
                        selectProperty(property.id)
                        handleViewDetails(property)
                      }}
                      onPropertyHover={(property) => {
                        if (property) {
                          selectProperty(property.id)
                        }
                      }}
                      className="rounded-lg border"
                    />
                  )}
                </div>
              ) : (
                /* Property grid/list */
                loading ? (
                  <div
                    className={cn(
                      'grid gap-4',
                      viewMode === 'grid' ? 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3' : 'grid-cols-1'
                    )}
                  >
                    {Array.from({ length: 6 }).map((_, i) => (
                      <PropertyCardSkeleton key={i} variant={viewMode === 'list' ? 'compact' : 'default'} />
                    ))}
                  </div>
                ) : sortedProperties.length === 0 ? (
                  <Card className="py-12">
                    <CardContent className="text-center">
                      <p className="text-muted-foreground">沒有符合條件的物件</p>
                      <Button variant="link" onClick={resetFilters}>
                        重置篩選條件
                      </Button>
                    </CardContent>
                  </Card>
                ) : (
                  <div
                    className={cn(
                      'grid gap-4',
                      viewMode === 'grid' ? 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3' : 'grid-cols-1'
                    )}
                  >
                    {sortedProperties.map((property) => {
                      const cardData: PropertyCardData = {
                        property,
                        isFavorite: favorites.has(property.id),
                        pipelineStage: null,
                        isSelected: selectedPropertyId === property.id,
                      }
                      return (
                        <PropertyCard
                          key={property.id}
                          data={cardData}
                          variant={viewMode === 'list' ? 'compact' : 'default'}
                          onFavoriteToggle={toggleFavorite}
                          onViewDetails={handleViewDetails}
                          onViewMap={(p) => {
                            setViewMode('map')
                            selectProperty(p.id)
                          }}
                          onContact={(p) => console.log('Contact:', p)}
                          onSelect={(p) => selectProperty(p.id)}
                        />
                      )
                    })}
                  </div>
                )
              )}
            </main>
          </div>
        </div>

        {/* Prediction Detail Modal */}
        <Dialog open={showPredictionModal} onOpenChange={(open) => {
          setShowPredictionModal(open)
          if (!open) {
            setSelectedPropertyForPrediction(null)
          }
        }}>
          <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>
                價格預測詳情
                {predictionLoading && appMode === 'api' && (
                  <span className="ml-2 text-sm font-normal text-muted-foreground">
                    (載入中...)
                  </span>
                )}
              </DialogTitle>
            </DialogHeader>
            {selectedPrediction && <PredictionPanel data={selectedPrediction} />}
          </DialogContent>
        </Dialog>

        {/* Mobile Filter Sheet */}
        {isMobileMenuOpen && (
          <div className="fixed inset-0 z-50 bg-background md:hidden">
            <div className="flex items-center justify-between p-4 border-b">
              <span className="font-semibold">篩選</span>
              <Button variant="ghost" size="icon" onClick={() => setIsMobileMenuOpen(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <div className="p-4 overflow-y-auto h-[calc(100vh-60px)]">
              <FilterPanel
                filters={filters}
                onChange={setFilters}
                onReset={resetFilters}
                onSearch={() => {
                  handleSearch()
                  setIsMobileMenuOpen(false)
                }}
              />
              <div className="mt-4">
                <RankingSelector config={rankingConfig} onChange={setRankingConfig} />
              </div>
            </div>
          </div>
        )}
      </div>
    </TooltipProvider>
  )
}

export default App
