import { useEffect, useRef, useMemo, useCallback } from 'react'
import { MapContainer, TileLayer, ZoomControl, useMap, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import type { Map as LeafletMap } from 'leaflet'
import 'leaflet/dist/leaflet.css'

import { PropertyMarkerCluster } from './MarkerCluster'
import { DistrictLayer } from './DistrictLayer'
import { MapControls } from './MapControls'
import { MapLegend } from './MapLegend'
import type { Property, MapLayerConfig } from '@/types/property'
import { usePropertyStore } from '@/stores/propertyStore'
import { useMapStore } from '@/stores/mapStore'
import { cn } from '@/lib/utils'

// Taoyuan viewport bounds
const TAOYUAN_BOUNDS: L.LatLngBoundsExpression = [
  [24.75, 120.90], // Southwest
  [25.15, 121.50], // Northeast
]

const TAOYUAN_CENTER: L.LatLngExpression = [24.98, 121.30]
const DEFAULT_ZOOM = 12
const MIN_ZOOM = 10
const MAX_ZOOM = 18

// Tile layer configurations
const TILE_LAYERS = {
  // Taiwan NLSC (National Land Surveying and Mapping Center)
  nlsc: {
    url: 'https://wmts.nlsc.gov.tw/wmts/EMAP/default/GoogleMapsCompatible/{z}/{y}/{x}',
    attribution: '&copy; <a href="https://maps.nlsc.gov.tw/" target="_blank">國土測繪圖資服務雲</a>',
    maxZoom: 19,
  },
  // OpenStreetMap as fallback
  osm: {
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  },
  // CartoDB light theme (good for data overlay)
  cartodb: {
    url: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    maxZoom: 19,
  },
}

// Fix Leaflet default marker icon issue
delete (L.Icon.Default.prototype as { _getIconUrl?: () => string })._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
})

interface MapViewProps {
  properties: Property[]
  selectedPropertyId: string | null
  onPropertySelect: (property: Property) => void
  onPropertyHover?: (property: Property | null) => void
  className?: string
}

// Map event handler component
function MapEventHandler({
  onMapReady,
  selectedPropertyId,
  properties,
}: {
  onMapReady: (map: LeafletMap) => void
  selectedPropertyId: string | null
  properties: Property[]
}) {
  const map = useMap()

  useEffect(() => {
    onMapReady(map)
  }, [map, onMapReady])

  // Fly to selected property
  useEffect(() => {
    if (selectedPropertyId) {
      const property = properties.find(p => p.id === selectedPropertyId)
      if (property?.lat && property?.lon) {
        map.flyTo([property.lat, property.lon], 16, {
          duration: 0.5,
        })
      }
    }
  }, [selectedPropertyId, properties, map])

  // Track map events for analytics
  useMapEvents({
    zoomend: () => {
      // Could log zoom level for analytics
    },
    moveend: () => {
      // Could track viewport for lazy loading
    },
  })

  return null
}

// Bounds restrictor component
function BoundsRestrictor() {
  const map = useMap()

  useEffect(() => {
    map.setMaxBounds(TAOYUAN_BOUNDS)
  }, [map])

  return null
}

export function MapView({
  properties,
  selectedPropertyId,
  onPropertySelect,
  onPropertyHover,
  className,
}: MapViewProps) {
  const mapRef = useRef<LeafletMap | null>(null)
  const { favorites } = usePropertyStore()
  const { layerConfig, toggleLayer, setHoveredPropertyId, setMapReady } = useMapStore()

  // Filter properties with valid coordinates
  const propertiesWithCoords = useMemo(() => {
    return properties.filter(
      (p): p is Property & { lat: number; lon: number } =>
        p.lat !== null && p.lon !== null &&
        !isNaN(p.lat) && !isNaN(p.lon)
    )
  }, [properties])

  // Calculate district statistics for choropleth
  const districtStats = useMemo(() => {
    const stats: Record<string, { count: number; avgDiff: number; properties: Property[] }> = {}

    propertiesWithCoords.forEach(property => {
      if (!stats[property.district]) {
        stats[property.district] = { count: 0, avgDiff: 0, properties: [] }
      }
      stats[property.district].properties.push(property)
      stats[property.district].count++
    })

    // Calculate average diff for each district
    Object.keys(stats).forEach(district => {
      const diffs = stats[district].properties.map(p => p.priceDiffPct)
      stats[district].avgDiff = diffs.reduce((a, b) => a + b, 0) / diffs.length
    })

    return stats
  }, [propertiesWithCoords])

  const handleMapReady = useCallback((map: LeafletMap) => {
    mapRef.current = map
    setMapReady(true)
  }, [setMapReady])

  const handleLayerConfigChange = useCallback((key: keyof MapLayerConfig, _value: boolean) => {
    toggleLayer(key)
  }, [toggleLayer])

  // Handle property hover and sync with store
  const handlePropertyHover = useCallback((property: Property | null) => {
    setHoveredPropertyId(property?.id ?? null)
    onPropertyHover?.(property)
  }, [setHoveredPropertyId, onPropertyHover])

  const handleZoomToFit = useCallback(() => {
    if (mapRef.current && propertiesWithCoords.length > 0) {
      const bounds = L.latLngBounds(
        propertiesWithCoords.map(p => [p.lat, p.lon] as L.LatLngExpression)
      )
      mapRef.current.fitBounds(bounds, { padding: [50, 50] })
    }
  }, [propertiesWithCoords])

  const handleResetView = useCallback(() => {
    if (mapRef.current) {
      mapRef.current.flyTo(TAOYUAN_CENTER, DEFAULT_ZOOM, { duration: 0.5 })
    }
  }, [])

  return (
    <div className={cn('relative w-full h-full min-h-[400px]', className)}>
      <MapContainer
        center={TAOYUAN_CENTER}
        zoom={DEFAULT_ZOOM}
        minZoom={MIN_ZOOM}
        maxZoom={MAX_ZOOM}
        zoomControl={false}
        className="w-full h-full rounded-lg"
        style={{ background: '#f8f8f8' }}
      >
        {/* Tile Layer */}
        <TileLayer
          url={TILE_LAYERS.cartodb.url}
          attribution={TILE_LAYERS.cartodb.attribution}
          maxZoom={TILE_LAYERS.cartodb.maxZoom}
        />

        {/* Zoom Control (positioned right) */}
        <ZoomControl position="topright" />

        {/* Bounds Restrictor */}
        <BoundsRestrictor />

        {/* Map Event Handler */}
        <MapEventHandler
          onMapReady={handleMapReady}
          selectedPropertyId={selectedPropertyId}
          properties={propertiesWithCoords}
        />

        {/* District Choropleth Layer */}
        {layerConfig.districts && (
          <DistrictLayer
            districtStats={districtStats}
            onDistrictClick={(district) => console.log('District clicked:', district)}
          />
        )}

        {/* Property Markers with Clustering */}
        {layerConfig.markers && (
          <PropertyMarkerCluster
            properties={propertiesWithCoords}
            selectedPropertyId={selectedPropertyId}
            favorites={favorites}
            enableClustering={layerConfig.clusters}
            onPropertySelect={onPropertySelect}
            onPropertyHover={handlePropertyHover}
          />
        )}
      </MapContainer>

      {/* Map Controls Overlay */}
      <MapControls
        layerConfig={layerConfig}
        onLayerConfigChange={handleLayerConfigChange}
        onZoomToFit={handleZoomToFit}
        onResetView={handleResetView}
        propertyCount={propertiesWithCoords.length}
        totalCount={properties.length}
      />

      {/* Map Legend */}
      <MapLegend />

      {/* No coordinates warning */}
      {properties.length > 0 && propertiesWithCoords.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center bg-background/80 rounded-lg">
          <div className="text-center p-6">
            <p className="text-lg font-medium text-muted-foreground">
              目前物件沒有座標資料
            </p>
            <p className="text-sm text-muted-foreground mt-2">
              無法在地圖上顯示物件位置
            </p>
          </div>
        </div>
      )}
    </div>
  )
}

export default MapView
