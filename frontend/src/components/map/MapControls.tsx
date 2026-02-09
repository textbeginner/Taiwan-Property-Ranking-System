import { useState } from 'react'
import {
  Layers,
  Maximize,
  RotateCcw,
  MapPin,
  Grid3X3,
  Map,
  ChevronUp,
  ChevronDown,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import type { MapLayerConfig } from '@/types/property'

interface MapControlsProps {
  layerConfig: MapLayerConfig
  onLayerConfigChange: (key: keyof MapLayerConfig, value: boolean) => void
  onZoomToFit: () => void
  onResetView: () => void
  propertyCount: number
  totalCount: number
}

export function MapControls({
  layerConfig,
  onLayerConfigChange,
  onZoomToFit,
  onResetView,
  propertyCount,
  totalCount,
}: MapControlsProps) {
  const [isLayerPanelOpen, setIsLayerPanelOpen] = useState(false)

  return (
    <>
      {/* Top Left - Property Count Badge */}
      <div className="absolute top-4 left-4 z-[1000]">
        <div className="glass-card px-3 py-2 flex items-center gap-2">
          <MapPin className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">
            {propertyCount} 筆
            {propertyCount !== totalCount && (
              <span className="text-muted-foreground"> / {totalCount}</span>
            )}
          </span>
        </div>
      </div>

      {/* Top Right - Quick Actions */}
      <div className="absolute top-4 right-14 z-[1000] flex flex-col gap-1">
        <Button
          variant="outline"
          size="icon"
          className="h-8 w-8 bg-background/95 backdrop-blur shadow-sm"
          onClick={onZoomToFit}
          title="縮放至全部物件"
        >
          <Maximize className="h-4 w-4" />
        </Button>
        <Button
          variant="outline"
          size="icon"
          className="h-8 w-8 bg-background/95 backdrop-blur shadow-sm"
          onClick={onResetView}
          title="重置視圖"
        >
          <RotateCcw className="h-4 w-4" />
        </Button>
      </div>

      {/* Bottom Left - Layer Controls */}
      <div className="absolute bottom-4 left-4 z-[1000]">
        <div className="glass-card">
          {/* Layer Toggle Button */}
          <button
            onClick={() => setIsLayerPanelOpen(!isLayerPanelOpen)}
            className={cn(
              'flex items-center gap-2 px-3 py-2 w-full',
              'hover:bg-muted/50 transition-colors',
              'rounded-lg'
            )}
          >
            <Layers className="h-4 w-4" />
            <span className="text-sm font-medium">圖層</span>
            {isLayerPanelOpen ? (
              <ChevronDown className="h-4 w-4 ml-auto" />
            ) : (
              <ChevronUp className="h-4 w-4 ml-auto" />
            )}
          </button>

          {/* Layer Panel */}
          {isLayerPanelOpen && (
            <div className="px-3 pb-3 space-y-3">
              <Separator />

              {/* Marker Options */}
              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground uppercase tracking-wider">
                  標記選項
                </Label>

                <div className="flex items-center gap-2">
                  <Checkbox
                    id="layer-markers"
                    checked={layerConfig.markers}
                    onCheckedChange={(checked) =>
                      onLayerConfigChange('markers', checked as boolean)
                    }
                  />
                  <Label htmlFor="layer-markers" className="text-sm cursor-pointer">
                    顯示標記
                  </Label>
                </div>

                <div className="flex items-center gap-2">
                  <Checkbox
                    id="layer-clusters"
                    checked={layerConfig.clusters}
                    onCheckedChange={(checked) =>
                      onLayerConfigChange('clusters', checked as boolean)
                    }
                    disabled={!layerConfig.markers}
                  />
                  <Label
                    htmlFor="layer-clusters"
                    className={cn(
                      'text-sm cursor-pointer',
                      !layerConfig.markers && 'text-muted-foreground'
                    )}
                  >
                    群集模式
                  </Label>
                </div>
              </div>

              {/* Overlay Options */}
              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground uppercase tracking-wider">
                  疊加圖層
                </Label>

                <div className="flex items-center gap-2">
                  <Checkbox
                    id="layer-districts"
                    checked={layerConfig.districts}
                    onCheckedChange={(checked) =>
                      onLayerConfigChange('districts', checked as boolean)
                    }
                  />
                  <Label htmlFor="layer-districts" className="text-sm cursor-pointer">
                    行政區
                  </Label>
                </div>

                <div className="flex items-center gap-2">
                  <Checkbox
                    id="layer-heatmap"
                    checked={layerConfig.heatmap}
                    onCheckedChange={(checked) =>
                      onLayerConfigChange('heatmap', checked as boolean)
                    }
                  />
                  <Label htmlFor="layer-heatmap" className="text-sm cursor-pointer">
                    熱力圖
                  </Label>
                </div>

                <div className="flex items-center gap-2">
                  <Checkbox
                    id="layer-mrt"
                    checked={layerConfig.mrtBuffers}
                    onCheckedChange={(checked) =>
                      onLayerConfigChange('mrtBuffers', checked as boolean)
                    }
                  />
                  <Label htmlFor="layer-mrt" className="text-sm cursor-pointer">
                    捷運站範圍
                  </Label>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Bottom Right - View Mode Quick Toggle */}
      <div className="absolute bottom-4 right-4 z-[1000]">
        <div className="glass-card flex gap-1 p-1">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            title="地圖模式"
          >
            <Map className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            title="分割視圖"
          >
            <Grid3X3 className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </>
  )
}

export default MapControls
