import { useMemo } from 'react'
import { Marker, Popup, Tooltip } from 'react-leaflet'
import L from 'leaflet'
import type { Property } from '@/types/property'
import { formatPriceWan, formatAreaPing, formatPercentage, cn } from '@/lib/utils'

// Marker size configuration based on rank
type MarkerSize = 'xs' | 's' | 'm' | 'l' | 'xl'

interface MarkerSizeConfig {
  width: number
  height: number
  fontSize: number
}

const MARKER_SIZES: Record<MarkerSize, MarkerSizeConfig> = {
  xl: { width: 32, height: 32, fontSize: 12 },  // Top 5
  l: { width: 28, height: 28, fontSize: 11 },   // Top 6-20
  m: { width: 24, height: 24, fontSize: 10 },   // Top 21-50
  s: { width: 20, height: 20, fontSize: 9 },    // Top 51-100
  xs: { width: 16, height: 16, fontSize: 8 },   // Rest
}

// Get marker size based on rank
export function getMarkerSize(rank: number): MarkerSize {
  if (rank <= 5) return 'xl'
  if (rank <= 20) return 'l'
  if (rank <= 50) return 'm'
  if (rank <= 100) return 's'
  return 'xs'
}

// Get marker color based on price diff percentage
export function getMarkerColor(diffPct: number): string {
  if (diffPct <= -15) return '#16a34a'      // Deep green - great deal
  if (diffPct <= -10) return '#22c55e'      // Green - good deal
  if (diffPct <= -5) return '#84cc16'       // Lime - below market
  if (diffPct <= 5) return '#f59e0b'        // Amber - at market
  if (diffPct <= 10) return '#f97316'       // Orange - above market
  if (diffPct <= 15) return '#ef4444'       // Red - overpriced
  return '#dc2626'                           // Deep red - significantly overpriced
}

// Get marker background color (lighter version)
export function getMarkerBgColor(diffPct: number): string {
  if (diffPct <= -15) return '#dcfce7'
  if (diffPct <= -10) return '#dcfce7'
  if (diffPct <= -5) return '#ecfccb'
  if (diffPct <= 5) return '#fef3c7'
  if (diffPct <= 10) return '#ffedd5'
  if (diffPct <= 15) return '#fee2e2'
  return '#fecaca'
}

// Create custom divIcon for property marker
export function createPropertyIcon(
  rank: number,
  diffPct: number,
  isPulsing: boolean,
  isSelected: boolean,
  isFavorite: boolean
): L.DivIcon {
  const size = getMarkerSize(rank)
  const config = MARKER_SIZES[size]
  const color = getMarkerColor(diffPct)
  const bgColor = getMarkerBgColor(diffPct)
  const borderWidth = isSelected ? 3 : 2

  const pulseClass = isPulsing ? 'marker-pulse' : ''
  const selectedStyle = isSelected ? `box-shadow: 0 0 0 4px ${color}40;` : ''
  const favoriteIndicator = isFavorite ? '❤️' : ''

  const html = `
    <div class="${pulseClass}" style="
      width: ${config.width}px;
      height: ${config.height}px;
      background-color: ${bgColor};
      border: ${borderWidth}px solid ${color};
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: ${config.fontSize}px;
      font-weight: 600;
      color: ${color};
      ${selectedStyle}
      cursor: pointer;
      transition: transform 0.15s ease-out, box-shadow 0.15s ease-out;
      position: relative;
    ">
      ${rank <= 99 ? rank : ''}
      ${favoriteIndicator ? `<span style="position: absolute; top: -6px; right: -6px; font-size: 10px;">${favoriteIndicator}</span>` : ''}
    </div>
  `

  return L.divIcon({
    html,
    className: 'property-marker',
    iconSize: [config.width, config.height],
    iconAnchor: [config.width / 2, config.height / 2],
    popupAnchor: [0, -config.height / 2],
  })
}

interface PropertyMarkerProps {
  property: Property & { lat: number; lon: number }
  rank: number
  isSelected: boolean
  isFavorite: boolean
  onSelect: (property: Property) => void
  onHover?: (property: Property | null) => void
}

export function PropertyMarker({
  property,
  rank,
  isSelected,
  isFavorite,
  onSelect,
  onHover,
}: PropertyMarkerProps) {
  // Determine if marker should pulse (top 5)
  const isPulsing = rank <= 5

  // Create custom icon
  const icon = useMemo(() => {
    return createPropertyIcon(rank, property.priceDiffPct, isPulsing, isSelected, isFavorite)
  }, [rank, property.priceDiffPct, isPulsing, isSelected, isFavorite])

  // Event handlers
  const eventHandlers = useMemo(() => ({
    click: () => onSelect(property),
    mouseover: () => onHover?.(property),
    mouseout: () => onHover?.(null),
  }), [property, onSelect, onHover])

  return (
    <Marker
      position={[property.lat, property.lon]}
      icon={icon}
      eventHandlers={eventHandlers}
      zIndexOffset={isSelected ? 1000 : rank <= 5 ? 500 : 0}
    >
      {/* Hover Tooltip */}
      <Tooltip
        direction="top"
        offset={[0, -10]}
        opacity={1}
        className="property-tooltip"
      >
        <div className="p-2 min-w-[200px]">
          <div className="font-medium text-sm truncate max-w-[200px]">
            {property.inferredCommunity || property.title}
          </div>
          <div className="text-xs text-gray-500 truncate">
            {property.inferredAddress}
          </div>
          <div className="flex items-center gap-2 mt-2">
            <span className="text-base font-bold">
              {formatPriceWan(property.askingPriceWan)}萬
            </span>
            <span
              className={cn(
                'text-sm font-medium',
                property.priceDiffPct < -5 ? 'text-green-600' :
                property.priceDiffPct > 5 ? 'text-red-600' : 'text-amber-600'
              )}
            >
              {formatPercentage(property.priceDiffPct)}
            </span>
          </div>
          <div className="text-xs text-gray-500 mt-1">
            {formatAreaPing(property.buildingAreaPing)}坪 · {property.buildingType === 'apartment_building' ? '大樓' : property.buildingType}
          </div>
        </div>
      </Tooltip>

      {/* Click Popup */}
      <Popup
        className="property-popup"
        maxWidth={300}
        minWidth={250}
      >
        <PropertyPopupContent property={property} rank={rank} />
      </Popup>
    </Marker>
  )
}

// Popup content component
function PropertyPopupContent({ property, rank }: { property: Property; rank: number }) {
  return (
    <div className="p-1">
      {/* Header with rank */}
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex-1">
          <h4 className="font-semibold text-sm leading-tight">
            {property.inferredCommunity || property.title}
          </h4>
          <p className="text-xs text-gray-500 truncate">
            {property.inferredAddress}
          </p>
        </div>
        <div
          className={cn(
            'flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold',
            rank <= 5 ? 'bg-green-100 text-green-700' :
            rank <= 20 ? 'bg-blue-100 text-blue-700' :
            'bg-gray-100 text-gray-700'
          )}
        >
          #{rank}
        </div>
      </div>

      {/* Price Info */}
      <div className="bg-gray-50 rounded-lg p-2 mb-2">
        <div className="flex items-baseline justify-between">
          <span className="text-lg font-bold">
            {formatPriceWan(property.askingPriceWan)}萬
          </span>
          <span
            className={cn(
              'text-base font-semibold',
              property.priceDiffPct < -5 ? 'text-green-600' :
              property.priceDiffPct > 5 ? 'text-red-600' : 'text-amber-600'
            )}
          >
            {formatPercentage(property.priceDiffPct)}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs text-gray-500 mt-1">
          <span>預測: {formatPriceWan(property.predictedPriceWan)}萬</span>
          <span>信心等級: {property.qualityGrade}</span>
        </div>
      </div>

      {/* Property Details */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
        <div className="flex justify-between">
          <span className="text-gray-500">面積</span>
          <span className="font-medium">{formatAreaPing(property.buildingAreaPing)}坪</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-500">屋齡</span>
          <span className="font-medium">{property.buildingAgeYears}年</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-500">樓層</span>
          <span className="font-medium">{property.floor}/{property.totalFloors}F</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-500">格局</span>
          <span className="font-medium">{property.rooms}房{property.halls}廳{property.bathrooms}衛</span>
        </div>
      </div>

      {/* Action Link */}
      <div className="mt-3 pt-2 border-t border-gray-100">
        <a
          href={property.listingUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-blue-600 hover:underline"
        >
          查看原始物件 →
        </a>
      </div>
    </div>
  )
}

export default PropertyMarker
