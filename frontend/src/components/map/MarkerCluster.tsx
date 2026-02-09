import { useMemo, useEffect } from 'react'
import { useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet.markercluster'
import 'leaflet.markercluster/dist/MarkerCluster.css'
import 'leaflet.markercluster/dist/MarkerCluster.Default.css'

import { createPropertyIcon, getMarkerColor } from './PropertyMarker'
import type { Property } from '@/types/property'
import { formatPriceWan, formatPercentage } from '@/lib/utils'

interface PropertyMarkerClusterProps {
  properties: (Property & { lat: number; lon: number })[]
  selectedPropertyId: string | null
  favorites: Set<string>
  enableClustering: boolean
  onPropertySelect: (property: Property) => void
  onPropertyHover?: (property: Property | null) => void
}

// Custom cluster icon creator
function createClusterIcon(cluster: L.MarkerCluster): L.DivIcon {
  const childCount = cluster.getChildCount()
  const markers = cluster.getAllChildMarkers()

  // Calculate average price diff of properties in cluster
  let totalDiff = 0
  markers.forEach((marker) => {
    const property = (marker as L.Marker & { propertyData?: Property }).propertyData
    if (property) {
      totalDiff += property.priceDiffPct
    }
  })
  const avgDiff = totalDiff / markers.length

  // Determine cluster color based on average diff
  const color = getMarkerColor(avgDiff)

  // Determine cluster size
  let size: 'small' | 'medium' | 'large'
  let dimension: number
  if (childCount < 10) {
    size = 'small'
    dimension = 40
  } else if (childCount < 50) {
    size = 'medium'
    dimension = 50
  } else {
    size = 'large'
    dimension = 60
  }

  const html = `
    <div style="
      width: ${dimension}px;
      height: ${dimension}px;
      background-color: ${color}20;
      border: 3px solid ${color};
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: ${size === 'large' ? 14 : size === 'medium' ? 13 : 12}px;
      font-weight: 700;
      color: ${color};
      box-shadow: 0 2px 8px rgba(0,0,0,0.15);
      cursor: pointer;
      transition: transform 0.15s ease-out;
    ">
      ${childCount}
    </div>
  `

  return L.divIcon({
    html,
    className: 'marker-cluster-custom',
    iconSize: L.point(dimension, dimension),
  })
}

// Cluster popup content
function createClusterPopupContent(cluster: L.MarkerCluster): string {
  const markers = cluster.getAllChildMarkers()
  const properties: Property[] = markers
    .map((marker) => (marker as L.Marker & { propertyData?: Property }).propertyData)
    .filter((p): p is Property => p !== undefined)
    .slice(0, 5) // Show top 5

  const avgDiff = properties.reduce((sum, p) => sum + p.priceDiffPct, 0) / properties.length
  const minPrice = Math.min(...properties.map(p => p.askingPriceWan))
  const maxPrice = Math.max(...properties.map(p => p.askingPriceWan))

  let html = `
    <div class="p-2">
      <div class="font-semibold text-sm mb-2">
        此區域共 ${markers.length} 筆物件
      </div>
      <div class="text-xs text-gray-500 mb-2">
        價格範圍: ${formatPriceWan(minPrice)}萬 - ${formatPriceWan(maxPrice)}萬
        <br/>
        平均價差: ${formatPercentage(avgDiff)}
      </div>
      <div class="text-xs font-medium mb-1">前5筆物件:</div>
      <div class="space-y-1">
  `

  properties.forEach((p, i) => {
    const diffColor = p.priceDiffPct < -5 ? '#16a34a' : p.priceDiffPct > 5 ? '#dc2626' : '#f59e0b'
    html += `
      <div class="flex items-center justify-between text-xs py-1 ${i < properties.length - 1 ? 'border-b border-gray-100' : ''}">
        <span class="truncate max-w-[120px]">${p.inferredCommunity || p.district}</span>
        <span style="color: ${diffColor}; font-weight: 600;">${formatPercentage(p.priceDiffPct)}</span>
      </div>
    `
  })

  html += `
      </div>
      <div class="text-xs text-blue-600 mt-2 cursor-pointer">
        點擊放大查看 →
      </div>
    </div>
  `

  return html
}

export function PropertyMarkerCluster({
  properties,
  selectedPropertyId,
  favorites,
  enableClustering,
  onPropertySelect,
  onPropertyHover,
}: PropertyMarkerClusterProps) {
  const map = useMap()

  // Sort properties by score to get ranks
  const rankedProperties = useMemo(() => {
    return [...properties]
      .sort((a, b) => b.score - a.score)
      .map((property, index) => ({
        property,
        rank: index + 1,
      }))
  }, [properties])

  useEffect(() => {
    if (!map) return

    // Create marker cluster group
    const clusterGroup = L.markerClusterGroup({
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      disableClusteringAtZoom: enableClustering ? 17 : 1, // Disable clustering when turned off
      maxClusterRadius: enableClustering ? 60 : 1,
      iconCreateFunction: createClusterIcon,
      animate: true,
      animateAddingMarkers: false,
      chunkedLoading: true,
      chunkProgress: () => {},
    })

    // Add markers to cluster group
    rankedProperties.forEach(({ property, rank }) => {
      const isSelected = property.id === selectedPropertyId
      const isFavorite = favorites.has(property.id)
      const isPulsing = rank <= 5

      const icon = createPropertyIcon(rank, property.priceDiffPct, isPulsing, isSelected, isFavorite)

      const marker = L.marker([property.lat, property.lon], {
        icon,
        zIndexOffset: isSelected ? 1000 : rank <= 5 ? 500 : 0,
      }) as L.Marker & { propertyData?: Property }

      // Attach property data to marker for cluster popup
      marker.propertyData = property

      // Bind tooltip
      marker.bindTooltip(
        `<div class="p-2 min-w-[180px]">
          <div class="font-medium text-sm truncate">${property.inferredCommunity || property.title}</div>
          <div class="text-xs text-gray-500 truncate">${property.inferredAddress}</div>
          <div class="flex items-center gap-2 mt-1">
            <span class="text-sm font-bold">${formatPriceWan(property.askingPriceWan)}萬</span>
            <span class="text-xs font-medium" style="color: ${getMarkerColor(property.priceDiffPct)}">
              ${formatPercentage(property.priceDiffPct)}
            </span>
          </div>
        </div>`,
        {
          direction: 'top',
          offset: [0, -10],
          className: 'property-tooltip',
        }
      )

      // Bind popup
      marker.bindPopup(
        `<div class="p-1">
          <div class="flex items-start justify-between gap-2 mb-2">
            <div class="flex-1">
              <h4 class="font-semibold text-sm leading-tight">${property.inferredCommunity || property.title}</h4>
              <p class="text-xs text-gray-500 truncate">${property.inferredAddress}</p>
            </div>
            <div class="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${
              rank <= 5 ? 'bg-green-100 text-green-700' :
              rank <= 20 ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-700'
            }">
              #${rank}
            </div>
          </div>
          <div class="bg-gray-50 rounded-lg p-2 mb-2">
            <div class="flex items-baseline justify-between">
              <span class="text-lg font-bold">${formatPriceWan(property.askingPriceWan)}萬</span>
              <span class="text-base font-semibold" style="color: ${getMarkerColor(property.priceDiffPct)}">
                ${formatPercentage(property.priceDiffPct)}
              </span>
            </div>
            <div class="flex items-center justify-between text-xs text-gray-500 mt-1">
              <span>預測: ${formatPriceWan(property.predictedPriceWan)}萬</span>
              <span>信心: ${property.qualityGrade}</span>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
            <div class="flex justify-between">
              <span class="text-gray-500">面積</span>
              <span class="font-medium">${property.buildingAreaPing.toFixed(1)}坪</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">屋齡</span>
              <span class="font-medium">${property.buildingAgeYears}年</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">樓層</span>
              <span class="font-medium">${property.floor}/${property.totalFloors}F</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">格局</span>
              <span class="font-medium">${property.rooms}房${property.halls}廳</span>
            </div>
          </div>
          <div class="mt-2 pt-2 border-t border-gray-100">
            <a href="${property.listingUrl}" target="_blank" rel="noopener noreferrer"
               class="text-xs text-blue-600 hover:underline">
              查看原始物件 →
            </a>
          </div>
        </div>`,
        { maxWidth: 280, minWidth: 250 }
      )

      // Event handlers
      marker.on('click', () => onPropertySelect(property))
      marker.on('mouseover', () => onPropertyHover?.(property))
      marker.on('mouseout', () => onPropertyHover?.(null))

      clusterGroup.addLayer(marker)
    })

    // Bind cluster popup
    clusterGroup.on('clustermouseover', (e) => {
      const cluster = e.propagatedFrom as L.MarkerCluster
      cluster.bindPopup(createClusterPopupContent(cluster), {
        maxWidth: 250,
        className: 'cluster-popup',
      }).openPopup()
    })

    // Add to map
    map.addLayer(clusterGroup)

    // Cleanup
    return () => {
      map.removeLayer(clusterGroup)
    }
  }, [map, rankedProperties, selectedPropertyId, favorites, enableClustering, onPropertySelect, onPropertyHover])

  return null
}

export default PropertyMarkerCluster
