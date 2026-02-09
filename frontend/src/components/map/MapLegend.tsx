import { useState } from 'react'
import { Info, ChevronDown, ChevronUp } from 'lucide-react'
import { cn } from '@/lib/utils'

// Legend color configuration
const PRICE_DIFF_LEGEND = [
  { min: -100, max: -15, color: '#16a34a', label: '< -15%', description: '極佳機會' },
  { min: -15, max: -10, color: '#22c55e', label: '-15% ~ -10%', description: '好機會' },
  { min: -10, max: -5, color: '#84cc16', label: '-10% ~ -5%', description: '低於行情' },
  { min: -5, max: 5, color: '#f59e0b', label: '-5% ~ +5%', description: '符合行情' },
  { min: 5, max: 10, color: '#f97316', label: '+5% ~ +10%', description: '略高' },
  { min: 10, max: 15, color: '#ef4444', label: '+10% ~ +15%', description: '偏高' },
  { min: 15, max: 100, color: '#dc2626', label: '> +15%', description: '過高' },
]

const MARKER_SIZE_LEGEND = [
  { size: 'xl', rank: '1-5', pixels: 32, description: 'Top 5 投資標的' },
  { size: 'l', rank: '6-20', pixels: 28, description: '優質機會' },
  { size: 'm', rank: '21-50', pixels: 24, description: '值得關注' },
  { size: 's', rank: '51-100', pixels: 20, description: '一般標的' },
  { size: 'xs', rank: '100+', pixels: 16, description: '其他' },
]

export function MapLegend() {
  const [isExpanded, setIsExpanded] = useState(false)

  return (
    <div className="absolute bottom-20 right-4 z-[1000]">
      <div className="glass-card w-48">
        {/* Header */}
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className={cn(
            'flex items-center gap-2 px-3 py-2 w-full',
            'hover:bg-muted/50 transition-colors',
            'rounded-lg'
          )}
        >
          <Info className="h-4 w-4" />
          <span className="text-sm font-medium">圖例說明</span>
          {isExpanded ? (
            <ChevronDown className="h-4 w-4 ml-auto" />
          ) : (
            <ChevronUp className="h-4 w-4 ml-auto" />
          )}
        </button>

        {/* Legend Content */}
        {isExpanded && (
          <div className="px-3 pb-3 space-y-3">
            {/* Price Diff Colors */}
            <div>
              <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">
                價差顏色
              </p>
              <div className="space-y-1">
                {PRICE_DIFF_LEGEND.map((item, index) => (
                  <div key={index} className="flex items-center gap-2">
                    <div
                      className="w-4 h-4 rounded-full border border-white shadow-sm"
                      style={{ backgroundColor: item.color }}
                    />
                    <span className="text-xs">{item.label}</span>
                    <span className="text-xs text-muted-foreground ml-auto">
                      {item.description}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Marker Sizes */}
            <div>
              <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">
                標記大小
              </p>
              <div className="space-y-1">
                {MARKER_SIZE_LEGEND.map((item, index) => (
                  <div key={index} className="flex items-center gap-2">
                    <div
                      className="rounded-full border-2 border-gray-400 flex items-center justify-center"
                      style={{
                        width: `${item.pixels * 0.7}px`,
                        height: `${item.pixels * 0.7}px`,
                        fontSize: '8px',
                      }}
                    >
                      {index + 1}
                    </div>
                    <span className="text-xs">#{item.rank}</span>
                    <span className="text-xs text-muted-foreground ml-auto">
                      {item.description}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Special Indicators */}
            <div>
              <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">
                特殊標記
              </p>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-green-200 border-2 border-green-500 marker-pulse" />
                  <span className="text-xs">閃爍</span>
                  <span className="text-xs text-muted-foreground ml-auto">Top 5</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-gray-200 border-2 border-gray-500 relative">
                    <span className="absolute -top-1 -right-1 text-[8px]">❤️</span>
                  </div>
                  <span className="text-xs">愛心</span>
                  <span className="text-xs text-muted-foreground ml-auto">已收藏</span>
                </div>
                <div className="flex items-center gap-2">
                  <div
                    className="w-4 h-4 rounded-full bg-blue-200 border-2 border-blue-500"
                    style={{ boxShadow: '0 0 0 3px rgba(59, 130, 246, 0.3)' }}
                  />
                  <span className="text-xs">光暈</span>
                  <span className="text-xs text-muted-foreground ml-auto">已選取</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default MapLegend
