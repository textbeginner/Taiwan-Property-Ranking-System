import React from 'react'
import { Heart, MapPin, BarChart3, Phone, Home, Building2 } from 'lucide-react'
import { Card, CardContent, CardHeader, CardFooter } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  cn,
  formatPriceWan,
  formatAreaPing,
  formatUnitPrice,
  formatPercentage,
  getUrgencyTier,
  urgencyTierLabels,
  urgencyTierIcons,
  getScoreTier,
  getPriceDiffStatus,
  priceDiffStatusLabels,
  truncateChinese,
  qualityGradeLabels,
} from '@/lib/utils'
import type { Property, PropertyCardData } from '@/types/property'

// Urgency badge variant mapping
const urgencyBadgeVariants = {
  fresh: 'urgencyFresh',
  normal: 'urgencyNormal',
  aging: 'urgencyAging',
  stale: 'urgencyStale',
  veryStale: 'urgencyVeryStale',
} as const

// Quality badge variant mapping
const qualityBadgeVariants = {
  A: 'qualityA',
  B: 'qualityB',
  C: 'qualityC',
  D: 'qualityD',
  F: 'qualityF',
} as const

interface PropertyCardProps {
  data: PropertyCardData
  variant?: 'default' | 'compact' | 'expanded'
  onFavoriteToggle?: (propertyId: string) => void
  onViewMap?: (property: Property) => void
  onViewDetails?: (property: Property) => void
  onContact?: (property: Property) => void
  onSelect?: (property: Property) => void
}

export function PropertyCard({
  data,
  variant = 'default',
  onFavoriteToggle,
  onViewMap,
  onViewDetails,
  onContact,
  onSelect,
}: PropertyCardProps) {
  const { property, isFavorite, isSelected } = data

  const urgencyTier = getUrgencyTier(property.daysOnMarket)
  const scoreTier = getScoreTier(property.score)
  const priceDiffStatus = getPriceDiffStatus(property.priceDiffPct)

  // Score color classes
  const scoreColorClasses = {
    excellent: 'bg-rank-excellent text-white',
    good: 'bg-rank-good text-white',
    moderate: 'bg-rank-moderate text-white',
    poor: 'bg-rank-poor text-white',
    bad: 'bg-rank-bad/20 text-rank-bad border border-rank-bad',
  }

  // Price diff color classes
  const priceDiffColorClasses = {
    positive: 'text-success',
    negative: 'text-destructive',
    neutral: 'text-warning',
  }

  if (variant === 'compact') {
    return (
      <Card
        className={cn(
          'property-card cursor-pointer',
          isSelected && 'ring-2 ring-primary bg-primary/5'
        )}
        onClick={() => onSelect?.(property)}
      >
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <Badge variant={urgencyBadgeVariants[urgencyTier]} className="text-xs">
                  {urgencyTierIcons[urgencyTier]} {property.daysOnMarket}天
                </Badge>
                <span
                  className={cn(
                    'score-indicator !w-8 !h-8 text-xs',
                    scoreColorClasses[scoreTier]
                  )}
                >
                  {property.score}
                </span>
              </div>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <p className="text-sm font-medium truncate-chinese">
                      {truncateChinese(property.title, 20)}
                    </p>
                  </TooltipTrigger>
                  <TooltipContent>
                    <p>{property.title}</p>
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
              <p className="text-xs text-muted-foreground mt-1">
                {property.district} · {formatAreaPing(property.buildingAreaPing)}坪
              </p>
            </div>
            <div className="text-right">
              <p className="price-display !text-lg">
                {formatPriceWan(property.askingPriceWan)}
                <span className="price-unit">萬</span>
              </p>
              <p className={cn('text-sm font-medium', priceDiffColorClasses[priceDiffStatus])}>
                {formatPercentage(property.priceDiffPct)} {priceDiffStatus === 'positive' && '✓'}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card
      className={cn(
        'property-card overflow-hidden',
        isSelected && 'ring-2 ring-primary bg-primary/5'
      )}
    >
      {/* Image Placeholder */}
      <div className="relative aspect-[16/10] bg-muted">
        {property.photosCount > 0 ? (
          <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-muted to-muted-foreground/10">
            <Building2 className="w-12 h-12 text-muted-foreground/40" />
            <span className="absolute bottom-2 right-2 text-xs bg-black/60 text-white px-2 py-0.5 rounded">
              {property.photosCount} 張照片
            </span>
          </div>
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <Home className="w-12 h-12 text-muted-foreground/40" />
          </div>
        )}
        {/* Favorite button */}
        <Button
          variant="ghost"
          size="icon"
          className={cn(
            'absolute top-2 right-2 bg-white/80 hover:bg-white',
            isFavorite && 'text-destructive'
          )}
          onClick={(e) => {
            e.stopPropagation()
            onFavoriteToggle?.(property.id)
          }}
        >
          <Heart className={cn('w-5 h-5', isFavorite && 'fill-current')} />
        </Button>
      </div>

      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <Badge variant={urgencyBadgeVariants[urgencyTier]}>
                {urgencyTierIcons[urgencyTier]} {property.daysOnMarket}天
              </Badge>
              <Badge variant="outline">{property.district}</Badge>
            </div>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <h3 className="font-semibold text-base leading-tight truncate-chinese cursor-help">
                    {truncateChinese(property.title)}
                  </h3>
                </TooltipTrigger>
                <TooltipContent className="max-w-xs">
                  <p>{property.title}</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>
          <span
            className={cn('score-indicator shrink-0', scoreColorClasses[scoreTier])}
          >
            {property.score}
          </span>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Address info */}
        <div className="space-y-1 text-sm">
          <div className="flex items-start gap-2">
            <Home className="w-4 h-4 text-muted-foreground shrink-0 mt-0.5" />
            <span>推論地址: {property.inferredAddress}</span>
          </div>
          {property.inferredCommunity && (
            <div className="flex items-start gap-2">
              <Building2 className="w-4 h-4 text-muted-foreground shrink-0 mt-0.5" />
              <span>推論社區: {property.inferredCommunity}</span>
            </div>
          )}
        </div>

        {/* Property specs */}
        <div className="flex flex-wrap gap-2 text-sm text-muted-foreground">
          <span className="area-display">{formatAreaPing(property.buildingAreaPing)}坪</span>
          <span>·</span>
          <span>{property.buildingAgeYears}年屋齡</span>
          <span>·</span>
          <span>
            {property.floor}F/{property.totalFloors}F
          </span>
          <span>·</span>
          <span>
            {property.rooms}房{property.halls}廳{property.bathrooms}衛
          </span>
        </div>

        {/* Price comparison */}
        <div className="grid grid-cols-2 gap-4 pt-2 border-t">
          <div>
            <p className="text-xs text-muted-foreground mb-1">開價</p>
            <p className="price-display !text-lg">
              {formatPriceWan(property.askingPriceWan)}
              <span className="price-unit">萬</span>
            </p>
            <p className="unit-price text-muted-foreground">
              {formatUnitPrice(property.pricePerPing)} 萬/坪
            </p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground mb-1">ML預測</p>
            <p className="price-display !text-lg text-primary">
              {formatPriceWan(property.predictedPriceWan)}
              <span className="price-unit">萬</span>
            </p>
            <p className="unit-price text-muted-foreground">
              {formatUnitPrice(property.predictedPricePerPing)} 萬/坪
            </p>
          </div>
        </div>

        {/* Price diff summary */}
        <div className="flex items-center justify-between p-3 rounded-lg bg-muted/50">
          <div>
            <p className={cn('font-medium', priceDiffColorClasses[priceDiffStatus])}>
              差價: {property.priceDiffWan > 0 ? '+' : ''}
              {formatPriceWan(property.priceDiffWan)}萬 (
              {formatPercentage(property.priceDiffPct)})
            </p>
            <p className="text-sm text-muted-foreground">
              {priceDiffStatus === 'positive' && '✓ '}
              {priceDiffStatusLabels[priceDiffStatus]}
            </p>
          </div>
          <div className="text-right">
            <Badge variant={qualityBadgeVariants[property.qualityGrade]} className="mb-1">
              {property.qualityGrade}
            </Badge>
            <p className="text-xs text-muted-foreground">
              {qualityGradeLabels[property.qualityGrade]}
            </p>
          </div>
        </div>
      </CardContent>

      <CardFooter className="gap-2">
        <Button
          variant="outline"
          size="sm"
          className="flex-1"
          onClick={() => onFavoriteToggle?.(property.id)}
        >
          <Heart className={cn('w-4 h-4', isFavorite && 'fill-current text-destructive')} />
          收藏
        </Button>
        <Button variant="outline" size="sm" className="flex-1" onClick={() => onViewMap?.(property)}>
          <MapPin className="w-4 h-4" />
          地圖
        </Button>
        <Button variant="outline" size="sm" className="flex-1" onClick={() => onViewDetails?.(property)}>
          <BarChart3 className="w-4 h-4" />
          詳情
        </Button>
        <Button variant="default" size="sm" className="flex-1" onClick={() => onContact?.(property)}>
          <Phone className="w-4 h-4" />
          聯繫
        </Button>
      </CardFooter>
    </Card>
  )
}

// Property card skeleton for loading state
export function PropertyCardSkeleton({ variant = 'default' }: { variant?: 'default' | 'compact' }) {
  if (variant === 'compact') {
    return (
      <Card className="animate-pulse">
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                <div className="h-5 w-16 bg-muted rounded-full" />
                <div className="h-8 w-8 bg-muted rounded-full" />
              </div>
              <div className="h-4 w-3/4 bg-muted rounded" />
              <div className="h-3 w-1/2 bg-muted rounded mt-2" />
            </div>
            <div className="text-right">
              <div className="h-6 w-20 bg-muted rounded" />
              <div className="h-4 w-12 bg-muted rounded mt-1" />
            </div>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="animate-pulse overflow-hidden">
      <div className="aspect-[16/10] bg-muted" />
      <CardHeader className="pb-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="h-5 w-16 bg-muted rounded-full" />
          <div className="h-5 w-16 bg-muted rounded-full" />
        </div>
        <div className="h-5 w-full bg-muted rounded" />
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-2">
          <div className="h-4 w-full bg-muted rounded" />
          <div className="h-4 w-3/4 bg-muted rounded" />
        </div>
        <div className="h-4 w-2/3 bg-muted rounded" />
        <div className="grid grid-cols-2 gap-4 pt-2">
          <div className="space-y-2">
            <div className="h-3 w-8 bg-muted rounded" />
            <div className="h-6 w-20 bg-muted rounded" />
          </div>
          <div className="space-y-2">
            <div className="h-3 w-12 bg-muted rounded" />
            <div className="h-6 w-20 bg-muted rounded" />
          </div>
        </div>
        <div className="h-16 bg-muted rounded-lg" />
      </CardContent>
      <CardFooter className="gap-2">
        <div className="h-9 flex-1 bg-muted rounded" />
        <div className="h-9 flex-1 bg-muted rounded" />
        <div className="h-9 flex-1 bg-muted rounded" />
        <div className="h-9 flex-1 bg-muted rounded" />
      </CardFooter>
    </Card>
  )
}

export default PropertyCard
