import { useMemo } from 'react'
import { GeoJSON } from 'react-leaflet'
import type { Feature, FeatureCollection, Geometry } from 'geojson'
import L from 'leaflet'
import type { Property } from '@/types/property'
import { formatPercentage } from '@/lib/utils'

// Taoyuan district GeoJSON data (simplified boundaries)
// In production, this would be loaded from a separate file or API
const TAOYUAN_DISTRICTS_GEOJSON: FeatureCollection = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: '桃園區', code: 'taoyuan' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.28, 25.00], [121.35, 25.00], [121.35, 25.05], [121.28, 25.05], [121.28, 25.00]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '中壢區', code: 'zhongli' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.18, 24.93], [121.28, 24.93], [121.28, 25.00], [121.18, 25.00], [121.18, 24.93]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '平鎮區', code: 'pingzhen' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.18, 24.88], [121.25, 24.88], [121.25, 24.93], [121.18, 24.93], [121.18, 24.88]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '八德區', code: 'bade' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.25, 24.93], [121.35, 24.93], [121.35, 25.00], [121.25, 25.00], [121.25, 24.93]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '楊梅區', code: 'yangmei' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.08, 24.88], [121.18, 24.88], [121.18, 24.95], [121.08, 24.95], [121.08, 24.88]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '龜山區', code: 'guishan' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.30, 25.00], [121.40, 25.00], [121.40, 25.08], [121.30, 25.08], [121.30, 25.00]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '蘆竹區', code: 'luzhu' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.23, 25.03], [121.30, 25.03], [121.30, 25.10], [121.23, 25.10], [121.23, 25.03]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '龍潭區', code: 'longtan' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.18, 24.82], [121.28, 24.82], [121.28, 24.88], [121.18, 24.88], [121.18, 24.82]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '大溪區', code: 'daxi' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.25, 24.82], [121.35, 24.82], [121.35, 24.90], [121.25, 24.90], [121.25, 24.82]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '大園區', code: 'dayuan' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.15, 25.03], [121.23, 25.03], [121.23, 25.10], [121.15, 25.10], [121.15, 25.03]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '觀音區', code: 'guanyin' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.03, 25.00], [121.15, 25.00], [121.15, 25.08], [121.03, 25.08], [121.03, 25.00]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '新屋區', code: 'xinwu' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.03, 24.93], [121.15, 24.93], [121.15, 25.00], [121.03, 25.00], [121.03, 24.93]]],
      },
    },
    {
      type: 'Feature',
      properties: { name: '復興區', code: 'fuxing' },
      geometry: {
        type: 'Polygon',
        coordinates: [[[121.30, 24.70], [121.50, 24.70], [121.50, 24.85], [121.30, 24.85], [121.30, 24.70]]],
      },
    },
  ],
}

interface DistrictStats {
  count: number
  avgDiff: number
  properties: Property[]
}

interface DistrictLayerProps {
  districtStats: Record<string, DistrictStats>
  onDistrictClick?: (districtName: string) => void
}

// Get fill color based on average price diff
function getDistrictFillColor(avgDiff: number | undefined): string {
  if (avgDiff === undefined) return '#e5e7eb' // gray-200
  if (avgDiff <= -15) return '#16a34a'  // green-600
  if (avgDiff <= -10) return '#22c55e'  // green-500
  if (avgDiff <= -5) return '#86efac'   // green-300
  if (avgDiff <= 5) return '#fef08a'    // yellow-200
  if (avgDiff <= 10) return '#fdba74'   // orange-300
  if (avgDiff <= 15) return '#f87171'   // red-400
  return '#dc2626'                       // red-600
}

export function DistrictLayer({ districtStats, onDistrictClick }: DistrictLayerProps) {
  // Create GeoJSON with enriched properties
  const enrichedGeoJSON = useMemo(() => {
    return {
      ...TAOYUAN_DISTRICTS_GEOJSON,
      features: TAOYUAN_DISTRICTS_GEOJSON.features.map((feature) => {
        const districtName = feature.properties?.name as string
        const stats = districtStats[districtName]
        return {
          ...feature,
          properties: {
            ...feature.properties,
            count: stats?.count ?? 0,
            avgDiff: stats?.avgDiff,
          },
        }
      }),
    }
  }, [districtStats])

  // Style function for each feature
  const style = (feature: Feature<Geometry, { name: string; avgDiff?: number }> | undefined) => {
    const avgDiff = feature?.properties?.avgDiff
    return {
      fillColor: getDistrictFillColor(avgDiff),
      weight: 2,
      opacity: 1,
      color: 'white',
      dashArray: '3',
      fillOpacity: 0.5,
    }
  }

  // Event handlers for each feature
  const onEachFeature = (
    feature: Feature<Geometry, { name: string; count: number; avgDiff?: number }>,
    layer: L.Layer
  ) => {
    const { name, count, avgDiff } = feature.properties

    // Bind tooltip
    layer.bindTooltip(
      `<div class="p-2">
        <div class="font-semibold">${name}</div>
        <div class="text-xs text-gray-500 mt-1">
          物件數: ${count}筆
          ${avgDiff !== undefined ? `<br/>平均價差: ${formatPercentage(avgDiff)}` : ''}
        </div>
      </div>`,
      { sticky: true }
    )

    // Hover effects
    layer.on({
      mouseover: (e) => {
        const target = e.target as L.Path
        target.setStyle({
          weight: 3,
          color: '#3b82f6',
          dashArray: '',
          fillOpacity: 0.7,
        })
        target.bringToFront()
      },
      mouseout: (e) => {
        const target = e.target as L.Path
        target.setStyle({
          weight: 2,
          color: 'white',
          dashArray: '3',
          fillOpacity: 0.5,
        })
      },
      click: () => {
        onDistrictClick?.(name)
      },
    })
  }

  return (
    <GeoJSON
      data={enrichedGeoJSON}
      style={style}
      onEachFeature={onEachFeature}
    />
  )
}

export default DistrictLayer
