/**
 * StatusDashboard - System status monitoring component.
 *
 * Displays:
 * - Data freshness indicators
 * - Platform scraping status
 * - ML model information
 * - System health metrics
 *
 * Reference: TO_DO_LIST.md Phase 3 D3.4
 */

import { RefreshCw, Database, Cpu, Clock, AlertTriangle, CheckCircle, XCircle, Activity } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useHealth, useDataFreshness, useModelInfo, useInvalidateAllData } from '@/api'

// =============================================================================
// Helper Components
// =============================================================================

function StatusBadge({ status }: { status: 'healthy' | 'degraded' | 'unhealthy' | string }) {
  const config = {
    healthy: { label: '正常', variant: 'qualityA' as const, icon: CheckCircle },
    degraded: { label: '部分異常', variant: 'qualityC' as const, icon: AlertTriangle },
    unhealthy: { label: '異常', variant: 'qualityD' as const, icon: XCircle },
    connected: { label: '已連線', variant: 'qualityA' as const, icon: CheckCircle },
    disconnected: { label: '未連線', variant: 'qualityD' as const, icon: XCircle },
    loaded: { label: '已載入', variant: 'qualityA' as const, icon: CheckCircle },
    not_loaded: { label: '未載入', variant: 'qualityC' as const, icon: AlertTriangle },
    error: { label: '錯誤', variant: 'qualityD' as const, icon: XCircle },
  }

  const conf = config[status as keyof typeof config] || { label: status, variant: 'outline' as const, icon: Activity }
  const Icon = conf.icon

  return (
    <Badge variant={conf.variant} className="flex items-center gap-1">
      <Icon className="h-3 w-3" />
      {conf.label}
    </Badge>
  )
}

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
}: {
  title: string
  value: string | number
  subtitle?: string
  icon: React.ElementType
  trend?: 'up' | 'down' | 'stable'
}) {
  return (
    <div className="flex items-center gap-4 p-4 rounded-lg border bg-card">
      <div className="p-2 rounded-lg bg-primary/10 text-primary">
        <Icon className="h-5 w-5" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-muted-foreground">{title}</p>
        <p className="text-lg font-semibold truncate">{value}</p>
        {subtitle && <p className="text-xs text-muted-foreground">{subtitle}</p>}
      </div>
      {trend && (
        <div
          className={cn(
            'text-xs font-medium',
            trend === 'up' && 'text-success',
            trend === 'down' && 'text-destructive',
            trend === 'stable' && 'text-muted-foreground'
          )}
        >
          {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'}
        </div>
      )}
    </div>
  )
}

function PlatformStatusRow({
  platform,
  isActive,
  lastScraped,
  listings,
  errorRate,
}: {
  platform: string
  isActive: boolean
  lastScraped: string | null
  listings: number
  errorRate: number
}) {
  const formatTime = (isoString: string | null) => {
    if (!isoString) return '從未'
    const date = new Date(isoString)
    return date.toLocaleString('zh-TW', {
      month: 'numeric',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <div className="flex items-center gap-4 py-3 border-b last:border-0">
      <div className="flex items-center gap-2 min-w-0 flex-1">
        <div
          className={cn(
            'w-2 h-2 rounded-full',
            isActive ? 'bg-success animate-pulse' : 'bg-muted-foreground'
          )}
        />
        <span className="font-medium">{platform}</span>
      </div>
      <div className="text-sm text-muted-foreground text-right w-32">
        {formatTime(lastScraped)}
      </div>
      <div className="text-sm text-right w-20">
        {listings.toLocaleString()}筆
      </div>
      <div className={cn('text-sm text-right w-16', errorRate > 0.1 ? 'text-destructive' : 'text-success')}>
        {(errorRate * 100).toFixed(1)}%
      </div>
    </div>
  )
}

// =============================================================================
// Main Component
// =============================================================================

export function StatusDashboard({ className }: { className?: string }) {
  const { data: health, isLoading: healthLoading, error: healthError, refetch: refetchHealth } = useHealth()
  const { data: freshness, isLoading: freshnessLoading, refetch: refetchFreshness } = useDataFreshness()
  const { data: modelInfo, isLoading: modelLoading, refetch: refetchModel } = useModelInfo()
  const invalidateAll = useInvalidateAllData()

  const isLoading = healthLoading || freshnessLoading || modelLoading

  const handleRefreshAll = () => {
    refetchHealth()
    refetchFreshness()
    refetchModel()
    invalidateAll()
  }

  // Connection error state
  if (healthError) {
    return (
      <Card className={cn('border-destructive/50', className)}>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-destructive">
            <XCircle className="h-5 w-5" />
            無法連接到伺服器
          </CardTitle>
          <CardDescription>
            請確認後端服務是否正在運行 (http://localhost:8000)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => refetchHealth()} variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            重試連線
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className={cn('space-y-6', className)}>
      {/* Header with refresh button */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">系統狀態儀表板</h2>
          <p className="text-sm text-muted-foreground">
            監控資料新鮮度、平台狀態與模型資訊
          </p>
        </div>
        <Button
          onClick={handleRefreshAll}
          variant="outline"
          size="sm"
          disabled={isLoading}
        >
          <RefreshCw className={cn('h-4 w-4 mr-2', isLoading && 'animate-spin')} />
          重新整理
        </Button>
      </div>

      {/* System Health Overview */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">系統健康狀態</CardTitle>
            {health && <StatusBadge status={health.status} />}
          </div>
        </CardHeader>
        <CardContent>
          {health ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">資料庫</p>
                <StatusBadge status={health.database} />
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">ML模型</p>
                <StatusBadge status={health.mlModel} />
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">快取</p>
                <StatusBadge status={health.cacheStatus} />
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">運行時間</p>
                <p className="text-sm font-medium">{health.uptime}</p>
              </div>
            </div>
          ) : (
            <div className="h-20 flex items-center justify-center">
              <RefreshCw className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          )}
        </CardContent>
      </Card>

      {/* Data Freshness Metrics */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">資料新鮮度</CardTitle>
            {freshness && (
              <Badge variant={freshness.isStale ? 'qualityD' : 'qualityA'}>
                {freshness.isStale ? '資料過期' : '資料新鮮'}
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {freshness ? (
            <>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                <MetricCard
                  title="總物件數"
                  value={freshness.totalListings.toLocaleString()}
                  icon={Database}
                />
                <MetricCard
                  title="有效物件"
                  value={freshness.activeListings.toLocaleString()}
                  icon={Activity}
                />
                <MetricCard
                  title="已計算預測"
                  value={freshness.predictionsComputed.toLocaleString()}
                  icon={Cpu}
                />
                <MetricCard
                  title="資料年齡"
                  value={`${freshness.dataAgeMinutes} 分鐘`}
                  subtitle={freshness.lastScrapeAt ? `上次更新: ${new Date(freshness.lastScrapeAt).toLocaleTimeString('zh-TW')}` : '無資料'}
                  icon={Clock}
                  trend={freshness.dataAgeMinutes > 60 ? 'down' : freshness.dataAgeMinutes > 30 ? 'stable' : 'up'}
                />
              </div>

              <Separator className="my-4" />

              {/* Platform breakdown */}
              <div>
                <h4 className="font-medium mb-3">平台爬取狀態</h4>
                <div className="border rounded-lg">
                  <div className="flex items-center gap-4 py-2 px-4 bg-muted/50 text-sm font-medium text-muted-foreground border-b">
                    <div className="flex-1">平台</div>
                    <div className="w-32 text-right">最後爬取</div>
                    <div className="w-20 text-right">物件數</div>
                    <div className="w-16 text-right">錯誤率</div>
                  </div>
                  <div className="px-4">
                    {freshness.platforms.map((platform) => (
                      <PlatformStatusRow
                        key={platform.platform}
                        platform={platform.platform}
                        isActive={platform.isActive}
                        lastScraped={platform.lastScrapedAt}
                        listings={platform.listingsCount}
                        errorRate={platform.errorRate}
                      />
                    ))}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="h-40 flex items-center justify-center">
              <RefreshCw className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          )}
        </CardContent>
      </Card>

      {/* ML Model Information */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">ML模型資訊</CardTitle>
        </CardHeader>
        <CardContent>
          {modelInfo ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">模型版本</p>
                  <p className="font-mono font-medium">{modelInfo.version}</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">訓練樣本數</p>
                  <p className="font-medium">{modelInfo.trainingSamples.toLocaleString()}</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">訓練日期</p>
                  <p className="font-medium">{new Date(modelInfo.trainedAt).toLocaleDateString('zh-TW')}</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">特徵版本</p>
                  <p className="font-mono text-sm">{modelInfo.featureVersion}</p>
                </div>
                {modelInfo.mape !== null && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">MAPE</p>
                    <p className={cn('font-medium', modelInfo.mape > 0.15 ? 'text-destructive' : 'text-success')}>
                      {(modelInfo.mape * 100).toFixed(2)}%
                    </p>
                  </div>
                )}
                {modelInfo.r2Score !== null && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">R² Score</p>
                    <p className={cn('font-medium', modelInfo.r2Score < 0.8 ? 'text-warning' : 'text-success')}>
                      {modelInfo.r2Score.toFixed(4)}
                    </p>
                  </div>
                )}
              </div>

              {/* Model components */}
              {Object.keys(modelInfo.components).length > 0 && (
                <>
                  <Separator />
                  <div>
                    <h4 className="text-sm font-medium mb-2">模型組件</h4>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(modelInfo.components).map(([name, version]) => (
                        <Badge key={name} variant="outline" className="font-mono text-xs">
                          {name}: {version}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          ) : (
            <div className="h-32 flex items-center justify-center">
              <RefreshCw className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default StatusDashboard
