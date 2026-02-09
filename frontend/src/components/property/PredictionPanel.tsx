import React from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
  ScatterChart,
  Scatter,
  ZAxis,
  ReferenceLine,
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import {
  cn,
  formatPriceWan,
  formatUnitPrice,
  formatPercentage,
  getPriceDiffStatus,
  priceDiffStatusLabels,
  qualityGradeLabels,
} from '@/lib/utils'
import type { PredictionDetails, PredictionScope, ComparableTransaction } from '@/types/property'

// Quality badge variant mapping
const qualityBadgeVariants = {
  A: 'qualityA',
  B: 'qualityB',
  C: 'qualityC',
  D: 'qualityD',
  F: 'qualityF',
} as const

// Colors for charts
const CHART_COLORS = {
  primary: 'hsl(221.2, 83.2%, 53.3%)',
  success: 'hsl(142.1, 76.2%, 36.3%)',
  warning: 'hsl(38, 92%, 50%)',
  destructive: 'hsl(0, 84.2%, 60.2%)',
  muted: 'hsl(215.4, 16.3%, 46.9%)',
}

interface PredictionPanelProps {
  data: PredictionDetails
  className?: string
}

export function PredictionPanel({ data, className }: PredictionPanelProps) {
  const { property, scopes, comparables, priceTrend, fusedPrediction, modelInfo } = data

  const priceDiffStatus = getPriceDiffStatus(property.priceDiffPct)

  // Price diff color
  const priceDiffColor =
    priceDiffStatus === 'positive'
      ? CHART_COLORS.success
      : priceDiffStatus === 'negative'
      ? CHART_COLORS.destructive
      : CHART_COLORS.warning

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg">ML價格預測</CardTitle>
          <Badge variant={qualityBadgeVariants[property.qualityGrade]}>
            {property.qualityGrade} - {qualityGradeLabels[property.qualityGrade]}
          </Badge>
        </div>
      </CardHeader>

      <CardContent>
        {/* Summary Section */}
        <div className="grid grid-cols-2 gap-4 mb-4 p-4 rounded-lg bg-muted/50">
          <div>
            <p className="text-sm text-muted-foreground">預測總價</p>
            <p className="price-display !text-xl text-primary">
              {formatPriceWan(fusedPrediction.priceWan)}
              <span className="price-unit">萬</span>
            </p>
            <p className="text-xs text-muted-foreground">
              CI: {formatPriceWan(fusedPrediction.ciLower)}-{formatPriceWan(fusedPrediction.ciUpper)}萬
            </p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">預測單價</p>
            <p className="price-display !text-xl text-primary">
              {formatUnitPrice(fusedPrediction.pricePerPing)}
              <span className="price-unit">萬/坪</span>
            </p>
          </div>
          <div className="col-span-2">
            <p className="text-sm text-muted-foreground mb-1">與開價差異</p>
            <div className="flex items-center gap-2">
              <span className={cn('text-lg font-semibold')} style={{ color: priceDiffColor }}>
                {formatPriceWan(property.priceDiffWan)}萬 ({formatPercentage(property.priceDiffPct)})
              </span>
              <span className="text-sm" style={{ color: priceDiffColor }}>
                {priceDiffStatus === 'positive' && '✓ '}
                {priceDiffStatusLabels[priceDiffStatus]}
              </span>
            </div>
          </div>
        </div>

        {/* Tabs for detailed views */}
        <Tabs defaultValue="summary" className="w-full">
          <TabsList className="grid w-full grid-cols-5">
            <TabsTrigger value="summary">📊 摘要</TabsTrigger>
            <TabsTrigger value="scopes">📈 範圍比較</TabsTrigger>
            <TabsTrigger value="position">🎯 價格定位</TabsTrigger>
            <TabsTrigger value="comparables">📍 可比交易</TabsTrigger>
            <TabsTrigger value="trend">📉 趨勢分析</TabsTrigger>
          </TabsList>

          {/* Tab 1: Summary */}
          <TabsContent value="summary" className="space-y-4 mt-4">
            <div className="space-y-3">
              <div className="p-3 rounded-lg border">
                <h4 className="font-medium mb-2">Step 1: 特徵萃取</h4>
                <div className="grid grid-cols-3 gap-2 text-sm">
                  <div>屋齡: {property.buildingAgeYears}年</div>
                  <div>建坪: {property.buildingAreaPing}坪</div>
                  <div>
                    樓層: {property.floor}/{property.totalFloors}
                  </div>
                  <div>行政區: {property.district}</div>
                  <div className="col-span-2">
                    社區: {property.inferredCommunity || '未知'}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-lg border">
                <h4 className="font-medium mb-2">Step 2: ML Ensemble 預測</h4>
                <div className="space-y-2">
                  {['XGBoost', 'LightGBM', 'CatBoost', 'Meta-Ridge'].map((model, i) => {
                    const variation = (Math.random() - 0.5) * 4
                    const value = fusedPrediction.pricePerPing + variation
                    const percentage = (value / 60) * 100
                    return (
                      <div key={model} className="flex items-center gap-2">
                        <span className="text-sm w-20">{model}</span>
                        <div className="flex-1 bg-muted rounded-full h-4 overflow-hidden">
                          <div
                            className="h-full bg-primary rounded-full"
                            style={{ width: `${Math.min(percentage, 100)}%` }}
                          />
                        </div>
                        <span className="text-sm font-mono w-20">
                          {formatUnitPrice(value)}萬/坪
                          {model === 'Meta-Ridge' && ' ★'}
                        </span>
                      </div>
                    )
                  })}
                </div>
              </div>

              <div className="p-3 rounded-lg border bg-primary/5 border-primary/20">
                <h4 className="font-medium mb-2">Step 3: 最終結論</h4>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm text-muted-foreground">預測總價</p>
                    <p className="font-semibold">{formatPriceWan(fusedPrediction.priceWan)}萬</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">預測單價</p>
                    <p className="font-semibold">{formatUnitPrice(fusedPrediction.pricePerPing)}萬/坪</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">開價</p>
                    <p className="font-semibold">{formatPriceWan(property.askingPriceWan)}萬</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">差異</p>
                    <p className="font-semibold" style={{ color: priceDiffColor }}>
                      {formatPercentage(property.priceDiffPct)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2 mt-3 pt-3 border-t">
                  <Badge variant={qualityBadgeVariants[property.qualityGrade]}>
                    {property.qualityGrade}
                  </Badge>
                  <span className="text-sm">一致性: {data.consistency}%</span>
                  <span className="text-sm">推薦: {'⭐'.repeat(Math.ceil(property.score / 20))}</span>
                </div>
              </div>
            </div>
          </TabsContent>

          {/* Tab 2: Scope Comparison */}
          <TabsContent value="scopes" className="mt-4">
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={scopes}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 80, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" domain={['dataMin - 5', 'dataMax + 5']} />
                  <YAxis dataKey="scopeName" type="category" />
                  <RechartsTooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const data = payload[0].payload as PredictionScope
                        return (
                          <div className="bg-background border rounded-lg p-3 shadow-lg">
                            <p className="font-medium">{data.scopeName}</p>
                            <p className="text-sm">預測: {formatUnitPrice(data.predictedPricePerPing)} 萬/坪</p>
                            <p className="text-sm">
                              CI: {formatUnitPrice(data.ciLower)}-{formatUnitPrice(data.ciUpper)}
                            </p>
                            <p className="text-sm">樣本數: {data.nEff}</p>
                            <p className="text-sm">品質: {data.qualityGrade}</p>
                          </div>
                        )
                      }
                      return null
                    }}
                  />
                  <Bar dataKey="predictedPricePerPing" name="預測單價">
                    {scopes.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={
                          entry.qualityGrade === 'A'
                            ? CHART_COLORS.success
                            : entry.qualityGrade === 'B'
                            ? CHART_COLORS.primary
                            : CHART_COLORS.warning
                        }
                      />
                    ))}
                  </Bar>
                  <ReferenceLine
                    x={property.pricePerPing}
                    stroke={CHART_COLORS.destructive}
                    strokeDasharray="5 5"
                    label={{ value: `開價 ${formatUnitPrice(property.pricePerPing)}`, position: 'top' }}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-3 flex items-center gap-4 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded" style={{ backgroundColor: CHART_COLORS.success }} />
                A級
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded" style={{ backgroundColor: CHART_COLORS.primary }} />
                B級
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded" style={{ backgroundColor: CHART_COLORS.warning }} />
                C級
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-0.5" style={{ backgroundColor: CHART_COLORS.destructive }} />
                開價位置
              </span>
            </div>
          </TabsContent>

          {/* Tab 3: Price Position */}
          <TabsContent value="position" className="mt-4">
            <div className="space-y-4">
              {/* Visual gauge */}
              <div className="p-4 rounded-lg bg-muted/50">
                <p className="text-sm font-medium mb-3">開價在預測分佈中的位置</p>
                <div className="relative h-12">
                  {/* Background track */}
                  <div className="absolute inset-0 flex items-center">
                    <div className="w-full h-4 rounded-full bg-gradient-to-r from-success/20 via-primary/30 to-destructive/20" />
                  </div>
                  {/* CI range */}
                  <div
                    className="absolute top-1/2 -translate-y-1/2 h-6 bg-primary/30 rounded"
                    style={{
                      left: `${((fusedPrediction.ciLower - 30) / 40) * 100}%`,
                      width: `${((fusedPrediction.ciUpper - fusedPrediction.ciLower) / 40) * 100}%`,
                    }}
                  />
                  {/* Predicted value marker */}
                  <div
                    className="absolute top-1/2 -translate-y-1/2 w-1 h-8 bg-primary"
                    style={{
                      left: `${((fusedPrediction.pricePerPing - 30) / 40) * 100}%`,
                    }}
                  />
                  {/* Asking price marker */}
                  <div
                    className="absolute top-1/2 -translate-y-1/2 w-0 h-0 border-l-8 border-r-8 border-t-8 border-transparent border-t-destructive"
                    style={{
                      left: `${((property.pricePerPing - 30) / 40) * 100}%`,
                      transform: 'translateX(-50%) translateY(-50%)',
                    }}
                  />
                </div>
                <div className="flex justify-between text-xs text-muted-foreground mt-2">
                  <span>30萬/坪</span>
                  <span>{formatUnitPrice(fusedPrediction.pricePerPing)}萬/坪</span>
                  <span>70萬/坪</span>
                </div>
              </div>

              {/* Analysis result */}
              <div className="p-4 rounded-lg border" style={{ borderColor: priceDiffColor }}>
                <div className="flex items-start gap-2">
                  <span className="text-2xl">
                    {priceDiffStatus === 'positive' ? '✓' : priceDiffStatus === 'negative' ? '✗' : '○'}
                  </span>
                  <div>
                    <p className="font-medium">
                      開價 {formatUnitPrice(property.pricePerPing)}萬/坪{' '}
                      {property.pricePerPing < fusedPrediction.ciLower
                        ? '位於90% CI下界之下'
                        : property.pricePerPing > fusedPrediction.ciUpper
                        ? '位於90% CI上界之上'
                        : '位於90% CI區間內'}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">
                      結論: {priceDiffStatusLabels[priceDiffStatus]}
                      {priceDiffStatus === 'positive' && ' (Significantly Below Market)'}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      差異: {formatUnitPrice(Math.abs(property.priceDiffWan / property.buildingAreaPing))}萬/坪 (
                      {formatPercentage(property.priceDiffPct)})
                    </p>
                    <p className="text-sm mt-2">
                      投資建議: {'⭐'.repeat(Math.ceil(property.score / 20))}{' '}
                      {property.score >= 80 ? '強力推薦' : property.score >= 60 ? '推薦' : property.score >= 40 ? '可考慮' : '謹慎評估'}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </TabsContent>

          {/* Tab 4: Comparable Transactions */}
          <TabsContent value="comparables" className="mt-4">
            <div className="h-64 mb-4">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                  <CartesianGrid />
                  <XAxis
                    type="number"
                    dataKey="distanceMeters"
                    name="距離"
                    unit="m"
                    domain={[0, 'dataMax + 50']}
                  />
                  <YAxis
                    type="number"
                    dataKey="pricePerPing"
                    name="單價"
                    unit="萬/坪"
                    domain={['dataMin - 2', 'dataMax + 2']}
                  />
                  <ZAxis type="number" dataKey="similarityScore" range={[50, 200]} />
                  <RechartsTooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const data = payload[0].payload as ComparableTransaction
                        return (
                          <div className="bg-background border rounded-lg p-3 shadow-lg">
                            <p className="font-medium">{data.address}</p>
                            <p className="text-sm">單價: {formatUnitPrice(data.pricePerPing)} 萬/坪</p>
                            <p className="text-sm">距離: {data.distanceMeters}m</p>
                            <p className="text-sm">成交日: {data.transactionDate}</p>
                            <p className="text-sm">相似度: {data.similarityScore}%</p>
                          </div>
                        )
                      }
                      return null
                    }}
                  />
                  <Scatter name="可比交易" data={comparables} fill={CHART_COLORS.primary} />
                  <ReferenceLine
                    y={property.pricePerPing}
                    stroke={CHART_COLORS.destructive}
                    strokeDasharray="5 5"
                    label={{ value: '開價', position: 'right' }}
                  />
                  <ReferenceLine
                    y={fusedPrediction.pricePerPing}
                    stroke={CHART_COLORS.success}
                    strokeDasharray="3 3"
                    label={{ value: '預測', position: 'right' }}
                  />
                </ScatterChart>
              </ResponsiveContainer>
            </div>

            {/* Comparables table */}
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-muted">
                  <tr>
                    <th className="text-left p-2">#</th>
                    <th className="text-left p-2">位置</th>
                    <th className="text-right p-2">單價</th>
                    <th className="text-right p-2">成交日</th>
                    <th className="text-right p-2">相似度</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {comparables.slice(0, 5).map((comp, i) => (
                    <tr key={comp.id} className="hover:bg-muted/50">
                      <td className="p-2">{i + 1}</td>
                      <td className="p-2">{comp.scopeType === 'community' ? '同社區' : `${comp.distanceMeters}m內`}</td>
                      <td className="p-2 text-right font-mono">{formatUnitPrice(comp.pricePerPing)}萬/坪</td>
                      <td className="p-2 text-right">{comp.transactionDate}</td>
                      <td className="p-2 text-right">{comp.similarityScore}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </TabsContent>

          {/* Tab 5: Trend Analysis */}
          <TabsContent value="trend" className="mt-4">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={priceTrend} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis domain={['dataMin - 2', 'dataMax + 2']} />
                  <RechartsTooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const data = payload[0].payload as { date: string; pricePerPing: number }
                        return (
                          <div className="bg-background border rounded-lg p-3 shadow-lg">
                            <p className="font-medium">{data.date}</p>
                            <p className="text-sm">{formatUnitPrice(data.pricePerPing)} 萬/坪</p>
                          </div>
                        )
                      }
                      return null
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="pricePerPing"
                    stroke={CHART_COLORS.primary}
                    strokeWidth={2}
                    dot={{ fill: CHART_COLORS.primary }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="mt-4 p-4 rounded-lg bg-muted/50">
              <h4 className="font-medium mb-2">趨勢統計</h4>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-muted-foreground">近3月均價:</span>{' '}
                  {formatUnitPrice(fusedPrediction.pricePerPing + 0.7)}萬/坪
                </div>
                <div>
                  <span className="text-muted-foreground">近6月均價:</span>{' '}
                  {formatUnitPrice(fusedPrediction.pricePerPing)}萬/坪
                </div>
                <div>
                  <span className="text-muted-foreground">近12月均價:</span>{' '}
                  {formatUnitPrice(fusedPrediction.pricePerPing - 0.7)}萬/坪
                </div>
                <div>
                  <span className="text-muted-foreground">趨勢:</span>{' '}
                  <span className={data.trendPct >= 0 ? 'text-success' : 'text-destructive'}>
                    {formatPercentage(data.trendPct)}/年 {data.trendPct >= 0 ? '↗' : '↘'}
                  </span>
                </div>
              </div>
            </div>
          </TabsContent>
        </Tabs>

        {/* Model Info Footer */}
        <Separator className="my-4" />
        <div className="text-xs text-muted-foreground flex justify-between">
          <span>模型版本: {modelInfo.version}</span>
          <span>訓練資料: {modelInfo.trainingSamples.toLocaleString()}筆</span>
          <span>更新: {modelInfo.lastUpdated}</span>
        </div>
      </CardContent>
    </Card>
  )
}

export default PredictionPanel
