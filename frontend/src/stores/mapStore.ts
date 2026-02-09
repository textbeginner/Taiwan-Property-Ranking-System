import { create } from 'zustand'
import type { MapLayerConfig } from '@/types/property'

// Default map layer configuration
const defaultLayerConfig: MapLayerConfig = {
  markers: true,
  clusters: true,
  heatmap: false,
  districts: false,
  comparables: false,
  mrtBuffers: false,
  listingAgeLayer: false,
}

// Default map viewport for Taoyuan
const TAOYUAN_CENTER = { lat: 24.98, lon: 121.30 }
const DEFAULT_ZOOM = 12

interface MapViewport {
  center: { lat: number; lon: number }
  zoom: number
  bounds?: {
    north: number
    south: number
    east: number
    west: number
  }
}

interface MapStore {
  // Viewport state
  viewport: MapViewport

  // Layer configuration
  layerConfig: MapLayerConfig

  // Hovered property (for highlighting across components)
  hoveredPropertyId: string | null

  // Map ready state
  isMapReady: boolean

  // Actions
  setViewport: (viewport: Partial<MapViewport>) => void
  setLayerConfig: (config: Partial<MapLayerConfig>) => void
  toggleLayer: (layer: keyof MapLayerConfig) => void
  setHoveredPropertyId: (id: string | null) => void
  setMapReady: (ready: boolean) => void
  resetViewport: () => void
  resetLayerConfig: () => void

  // Computed/derived
  getActiveLayerCount: () => number
}

export const useMapStore = create<MapStore>((set, get) => ({
  // Initial state
  viewport: {
    center: TAOYUAN_CENTER,
    zoom: DEFAULT_ZOOM,
  },
  layerConfig: defaultLayerConfig,
  hoveredPropertyId: null,
  isMapReady: false,

  // Actions
  setViewport: (viewport) =>
    set((state) => ({
      viewport: { ...state.viewport, ...viewport },
    })),

  setLayerConfig: (config) =>
    set((state) => ({
      layerConfig: { ...state.layerConfig, ...config },
    })),

  toggleLayer: (layer) =>
    set((state) => ({
      layerConfig: {
        ...state.layerConfig,
        [layer]: !state.layerConfig[layer],
      },
    })),

  setHoveredPropertyId: (id) => set({ hoveredPropertyId: id }),

  setMapReady: (ready) => set({ isMapReady: ready }),

  resetViewport: () =>
    set({
      viewport: {
        center: TAOYUAN_CENTER,
        zoom: DEFAULT_ZOOM,
      },
    }),

  resetLayerConfig: () =>
    set({
      layerConfig: defaultLayerConfig,
    }),

  // Computed
  getActiveLayerCount: () => {
    const config = get().layerConfig
    return Object.values(config).filter(Boolean).length
  },
}))

// Export default configuration for external use
export { defaultLayerConfig, TAOYUAN_CENTER, DEFAULT_ZOOM }
