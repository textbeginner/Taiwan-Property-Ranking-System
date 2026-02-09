import React, { useState, useCallback } from 'react'
import { ChevronDown, ChevronUp, X, Search, RotateCcw } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Slider } from '@/components/ui/slider'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  cn,
  TAOYUAN_DISTRICTS,
  BUILDING_TYPES,
  urgencyTierLabels,
  qualityGradeLabels,
  type UrgencyTier,
  type QualityGrade,
} from '@/lib/utils'
import type { FilterState, FilterPreset } from '@/types/property'

// Default empty filter state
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

// Quick filter presets
const filterPresets: FilterPreset[] = [
  {
    id: 'first-buyer',
    name: '首購族推薦',
    icon: '🏠',
    filters: {
      priceRange: { min: 300, max: 800 },
      areaRange: { min: 20, max: 40 },
      ageRange: { min: null, max: 30 },
      qualityGrades: ['A', 'B'],
    },
  },
  {
    id: 'high-potential',
    name: '投資高潛力',
    icon: '📈',
    filters: {
      priceDiffRange: { min: null, max: -10 },
      urgencyTiers: ['aging', 'stale', 'veryStale'],
      qualityGrades: ['A', 'B'],
    },
  },
  {
    id: 'low-price',
    name: '低總價物件',
    icon: '💰',
    filters: {
      priceRange: { min: null, max: 500 },
    },
  },
  {
    id: 'new-house',
    name: '新屋首選',
    icon: '✨',
    filters: {
      ageRange: { min: null, max: 10 },
    },
  },
  {
    id: 'renovation',
    name: '中古翻新',
    icon: '🔧',
    filters: {
      ageRange: { min: 15, max: 40 },
      priceDiffRange: { min: null, max: -15 },
    },
  },
]

// Price range presets
const pricePresets = [
  { label: '300萬以下', min: null, max: 300 },
  { label: '300-500萬', min: 300, max: 500 },
  { label: '500-800萬', min: 500, max: 800 },
  { label: '800-1200萬', min: 800, max: 1200 },
  { label: '1200萬以上', min: 1200, max: null },
]

// Area range presets
const areaPresets = [
  { label: '10-20坪', min: 10, max: 20 },
  { label: '20-30坪', min: 20, max: 30 },
  { label: '30-40坪', min: 30, max: 40 },
  { label: '40-50坪', min: 40, max: 50 },
  { label: '50坪以上', min: 50, max: null },
]

// Age range presets
const agePresets = [
  { label: '0-10年 (新屋)', min: null, max: 10 },
  { label: '11-20年', min: 11, max: 20 },
  { label: '21-30年', min: 21, max: 30 },
  { label: '31-40年', min: 31, max: 40 },
  { label: '40年以上', min: 40, max: null },
]

interface FilterPanelProps {
  filters: FilterState
  onChange: (filters: FilterState) => void
  onReset: () => void
  onSearch: () => void
  className?: string
}

export function FilterPanel({
  filters,
  onChange,
  onReset,
  onSearch,
  className,
}: FilterPanelProps) {
  const [showAdvanced, setShowAdvanced] = useState(false)

  // Count active filters
  const activeFilterCount = countActiveFilters(filters)

  // Update a single filter field
  const updateFilter = useCallback(
    <K extends keyof FilterState>(key: K, value: FilterState[K]) => {
      onChange({ ...filters, [key]: value })
    },
    [filters, onChange]
  )

  // Apply a preset
  const applyPreset = useCallback(
    (preset: FilterPreset) => {
      onChange({ ...defaultFilterState, ...preset.filters })
    },
    [onChange]
  )

  // Toggle multi-select items
  const toggleArrayItem = useCallback(
    <T extends string>(key: keyof FilterState, item: T) => {
      const currentArray = filters[key] as T[]
      const newArray = currentArray.includes(item)
        ? currentArray.filter((i) => i !== item)
        : [...currentArray, item]
      updateFilter(key, newArray as FilterState[typeof key])
    },
    [filters, updateFilter]
  )

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <Search className="w-5 h-5" />
            篩選條件
            {activeFilterCount > 0 && (
              <Badge variant="secondary" className="ml-2">
                {activeFilterCount} 項
              </Badge>
            )}
          </CardTitle>
          <Button variant="ghost" size="sm" onClick={onReset}>
            <RotateCcw className="w-4 h-4 mr-1" />
            重置
          </Button>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Quick Presets */}
        <div>
          <Label className="text-sm font-medium mb-2 block">快速篩選</Label>
          <div className="flex flex-wrap gap-2">
            {filterPresets.map((preset) => (
              <button
                key={preset.id}
                className="filter-chip"
                onClick={() => applyPreset(preset)}
              >
                {preset.icon} {preset.name}
              </button>
            ))}
          </div>
        </div>

        <Separator />

        {/* District Multi-select */}
        <div>
          <Label className="text-sm font-medium mb-2 block">行政區</Label>
          <div className="flex flex-wrap gap-2">
            {TAOYUAN_DISTRICTS.map((district) => (
              <button
                key={district}
                className={cn(
                  'filter-chip',
                  filters.districts.includes(district) && 'active'
                )}
                onClick={() => toggleArrayItem('districts', district)}
              >
                {district}
                {filters.districts.includes(district) && (
                  <X className="w-3 h-3 ml-1" />
                )}
              </button>
            ))}
          </div>
        </div>

        <Separator />

        {/* Price Range */}
        <div>
          <Label className="text-sm font-medium mb-2 block">總價 (萬)</Label>
          <div className="flex flex-wrap gap-2 mb-3">
            {pricePresets.map((preset, i) => (
              <button
                key={i}
                className={cn(
                  'filter-chip',
                  filters.priceRange.min === preset.min &&
                    filters.priceRange.max === preset.max &&
                    'active'
                )}
                onClick={() => updateFilter('priceRange', preset)}
              >
                {preset.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <Input
              type="number"
              placeholder="最低"
              value={filters.priceRange.min ?? ''}
              onChange={(e) =>
                updateFilter('priceRange', {
                  ...filters.priceRange,
                  min: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-muted-foreground">至</span>
            <Input
              type="number"
              placeholder="最高"
              value={filters.priceRange.max ?? ''}
              onChange={(e) =>
                updateFilter('priceRange', {
                  ...filters.priceRange,
                  max: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-sm text-muted-foreground">萬</span>
          </div>
        </div>

        <Separator />

        {/* Area Range */}
        <div>
          <Label className="text-sm font-medium mb-2 block">建坪 (坪)</Label>
          <div className="flex flex-wrap gap-2 mb-3">
            {areaPresets.map((preset, i) => (
              <button
                key={i}
                className={cn(
                  'filter-chip',
                  filters.areaRange.min === preset.min &&
                    filters.areaRange.max === preset.max &&
                    'active'
                )}
                onClick={() => updateFilter('areaRange', preset)}
              >
                {preset.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <Input
              type="number"
              placeholder="最低"
              value={filters.areaRange.min ?? ''}
              onChange={(e) =>
                updateFilter('areaRange', {
                  ...filters.areaRange,
                  min: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-muted-foreground">至</span>
            <Input
              type="number"
              placeholder="最高"
              value={filters.areaRange.max ?? ''}
              onChange={(e) =>
                updateFilter('areaRange', {
                  ...filters.areaRange,
                  max: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-sm text-muted-foreground">坪</span>
          </div>
        </div>

        <Separator />

        {/* Building Type */}
        <div>
          <Label className="text-sm font-medium mb-2 block">建物類型</Label>
          <div className="flex flex-wrap gap-2">
            {BUILDING_TYPES.map((type) => (
              <button
                key={type.value}
                className={cn(
                  'filter-chip',
                  filters.buildingTypes.includes(type.value) && 'active'
                )}
                onClick={() => toggleArrayItem('buildingTypes', type.value)}
              >
                {type.label}
              </button>
            ))}
          </div>
        </div>

        <Separator />

        {/* Building Age */}
        <div>
          <Label className="text-sm font-medium mb-2 block">屋齡 (年)</Label>
          <div className="flex flex-wrap gap-2 mb-3">
            {agePresets.map((preset, i) => (
              <button
                key={i}
                className={cn(
                  'filter-chip',
                  filters.ageRange.min === preset.min &&
                    filters.ageRange.max === preset.max &&
                    'active'
                )}
                onClick={() => updateFilter('ageRange', preset)}
              >
                {preset.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <Input
              type="number"
              placeholder="最低"
              value={filters.ageRange.min ?? ''}
              onChange={(e) =>
                updateFilter('ageRange', {
                  ...filters.ageRange,
                  min: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-muted-foreground">至</span>
            <Input
              type="number"
              placeholder="最高"
              value={filters.ageRange.max ?? ''}
              onChange={(e) =>
                updateFilter('ageRange', {
                  ...filters.ageRange,
                  max: e.target.value ? Number(e.target.value) : null,
                })
              }
              className="w-24"
            />
            <span className="text-sm text-muted-foreground">年</span>
          </div>
        </div>

        {/* Advanced Filters Toggle */}
        <Button
          variant="ghost"
          className="w-full justify-between"
          onClick={() => setShowAdvanced(!showAdvanced)}
        >
          進階篩選
          {showAdvanced ? (
            <ChevronUp className="w-4 h-4" />
          ) : (
            <ChevronDown className="w-4 h-4" />
          )}
        </Button>

        {/* Advanced Filters */}
        {showAdvanced && (
          <div className="space-y-4 pt-2">
            {/* Quality Grade */}
            <div>
              <Label className="text-sm font-medium mb-2 block">預測品質</Label>
              <div className="flex flex-wrap gap-2">
                {(['A', 'B', 'C'] as QualityGrade[]).map((grade) => (
                  <button
                    key={grade}
                    className={cn(
                      'filter-chip',
                      filters.qualityGrades.includes(grade) && 'active'
                    )}
                    onClick={() => toggleArrayItem('qualityGrades', grade)}
                  >
                    {grade} - {qualityGradeLabels[grade]}
                  </button>
                ))}
              </div>
            </div>

            <Separator />

            {/* Urgency Tier */}
            <div>
              <Label className="text-sm font-medium mb-2 block">上架天數</Label>
              <div className="flex flex-wrap gap-2">
                {(['fresh', 'normal', 'aging', 'stale', 'veryStale'] as UrgencyTier[]).map(
                  (tier) => (
                    <button
                      key={tier}
                      className={cn(
                        'filter-chip',
                        filters.urgencyTiers.includes(tier) && 'active'
                      )}
                      onClick={() => toggleArrayItem('urgencyTiers', tier)}
                    >
                      {urgencyTierLabels[tier]}
                    </button>
                  )
                )}
              </div>
            </div>

            <Separator />

            {/* Floor Exclusions */}
            <div>
              <Label className="text-sm font-medium mb-2 block">樓層排除</Label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2 cursor-pointer">
                  <Checkbox
                    checked={filters.floorExcludeTop}
                    onCheckedChange={(checked) =>
                      updateFilter('floorExcludeTop', checked as boolean)
                    }
                  />
                  <span className="text-sm">排除頂樓</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <Checkbox
                    checked={filters.floorExcludeGround}
                    onCheckedChange={(checked) =>
                      updateFilter('floorExcludeGround', checked as boolean)
                    }
                  />
                  <span className="text-sm">排除一樓</span>
                </label>
              </div>
            </div>

            <Separator />

            {/* Room Count */}
            <div>
              <Label className="text-sm font-medium mb-2 block">房數</Label>
              <div className="flex items-center gap-2">
                <Input
                  type="number"
                  placeholder="最少"
                  value={filters.roomCount.min ?? ''}
                  onChange={(e) =>
                    updateFilter('roomCount', {
                      ...filters.roomCount,
                      min: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-20"
                  min={0}
                  max={20}
                />
                <span className="text-muted-foreground">至</span>
                <Input
                  type="number"
                  placeholder="最多"
                  value={filters.roomCount.max ?? ''}
                  onChange={(e) =>
                    updateFilter('roomCount', {
                      ...filters.roomCount,
                      max: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-20"
                  min={0}
                  max={20}
                />
                <span className="text-sm text-muted-foreground">房</span>
              </div>
            </div>

            <Separator />

            {/* Unit Price Range */}
            <div>
              <Label className="text-sm font-medium mb-2 block">單價 (萬/坪)</Label>
              <div className="flex items-center gap-2">
                <Input
                  type="number"
                  placeholder="最低"
                  value={filters.unitPriceRange.min ?? ''}
                  onChange={(e) =>
                    updateFilter('unitPriceRange', {
                      ...filters.unitPriceRange,
                      min: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-24"
                />
                <span className="text-muted-foreground">至</span>
                <Input
                  type="number"
                  placeholder="最高"
                  value={filters.unitPriceRange.max ?? ''}
                  onChange={(e) =>
                    updateFilter('unitPriceRange', {
                      ...filters.unitPriceRange,
                      max: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-24"
                />
                <span className="text-sm text-muted-foreground">萬/坪</span>
              </div>
            </div>

            <Separator />

            {/* Price Diff Range */}
            <div>
              <Label className="text-sm font-medium mb-2 block">價差百分比 (%)</Label>
              <div className="flex items-center gap-2">
                <Input
                  type="number"
                  placeholder="最低"
                  value={filters.priceDiffRange.min ?? ''}
                  onChange={(e) =>
                    updateFilter('priceDiffRange', {
                      ...filters.priceDiffRange,
                      min: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-24"
                />
                <span className="text-muted-foreground">至</span>
                <Input
                  type="number"
                  placeholder="最高"
                  value={filters.priceDiffRange.max ?? ''}
                  onChange={(e) =>
                    updateFilter('priceDiffRange', {
                      ...filters.priceDiffRange,
                      max: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                  className="w-24"
                />
                <span className="text-sm text-muted-foreground">%</span>
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                負數代表低於預測價格 (好deal)
              </p>
            </div>

            <Separator />

            {/* MRT Distance */}
            <div>
              <Label className="text-sm font-medium mb-2 block">
                捷運站距離: {filters.mrtDistanceMax ?? '不限'}
                {filters.mrtDistanceMax && 'm 以內'}
              </Label>
              <Slider
                value={[filters.mrtDistanceMax ?? 1000]}
                onValueChange={([value]) =>
                  updateFilter('mrtDistanceMax', value === 1000 ? null : value)
                }
                min={100}
                max={1000}
                step={100}
              />
              <div className="flex justify-between text-xs text-muted-foreground mt-1">
                <span>100m</span>
                <span>500m</span>
                <span>不限</span>
              </div>
            </div>
          </div>
        )}

        {/* Search Button */}
        <Button className="w-full" onClick={onSearch}>
          <Search className="w-4 h-4 mr-2" />
          搜尋 {activeFilterCount > 0 && `(${activeFilterCount} 項條件)`}
        </Button>
      </CardContent>
    </Card>
  )
}

// Helper function to count active filters
function countActiveFilters(filters: FilterState): number {
  let count = 0
  if (filters.districts.length > 0) count++
  if (filters.priceRange.min !== null || filters.priceRange.max !== null) count++
  if (filters.areaRange.min !== null || filters.areaRange.max !== null) count++
  if (filters.ageRange.min !== null || filters.ageRange.max !== null) count++
  if (filters.buildingTypes.length > 0) count++
  if (filters.floorExcludeTop || filters.floorExcludeGround) count++
  if (filters.mrtDistanceMax !== null) count++
  if (filters.qualityGrades.length > 0) count++
  if (filters.urgencyTiers.length > 0) count++
  if (filters.listingAgeRange.min !== null || filters.listingAgeRange.max !== null) count++
  if (filters.roomCount.min !== null || filters.roomCount.max !== null) count++
  if (filters.unitPriceRange.min !== null || filters.unitPriceRange.max !== null) count++
  if (filters.priceDiffRange.min !== null || filters.priceDiffRange.max !== null) count++
  return count
}

export { defaultFilterState }
export default FilterPanel
