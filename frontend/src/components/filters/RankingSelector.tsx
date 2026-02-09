import React from 'react'
import { Info } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { cn, RANKING_METHODS } from '@/lib/utils'
import type { RankingConfig } from '@/types/property'

interface RankingSelectorProps {
  config: RankingConfig
  onChange: (config: RankingConfig) => void
  className?: string
}

export function RankingSelector({
  config,
  onChange,
  className,
}: RankingSelectorProps) {
  return (
    <Card className={cn('w-full', className)}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            排名方式
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Info className="w-4 h-4 text-muted-foreground cursor-help" />
                </TooltipTrigger>
                <TooltipContent className="max-w-xs">
                  <p>選擇如何對物件進行排名。綜合預測結合多個數據來源，個別範圍使用特定區域的交易數據。</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </CardTitle>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Mode Selection */}
        <div className="flex gap-2">
          <button
            className={cn(
              'flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors',
              config.mode === 'combined'
                ? 'bg-primary text-primary-foreground'
                : 'bg-muted hover:bg-muted/80'
            )}
            onClick={() =>
              onChange({
                mode: 'combined',
                combinedMethod: config.combinedMethod || 'unified_investment',
                individualScope: null,
              })
            }
          >
            綜合預測
          </button>
          <button
            className={cn(
              'flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors',
              config.mode === 'individual'
                ? 'bg-primary text-primary-foreground'
                : 'bg-muted hover:bg-muted/80'
            )}
            onClick={() =>
              onChange({
                mode: 'individual',
                combinedMethod: null,
                individualScope: config.individualScope || 'ml_ensemble',
              })
            }
          >
            個別範圍
          </button>
        </div>

        {/* Combined Methods */}
        {config.mode === 'combined' && (
          <div className="space-y-3">
            <Label className="text-sm font-medium">綜合預測模式</Label>
            <div className="grid gap-2">
              {RANKING_METHODS.combined.map((method) => (
                <button
                  key={method.value}
                  className={cn(
                    'w-full p-3 rounded-lg border text-left transition-colors',
                    config.combinedMethod === method.value
                      ? 'border-primary bg-primary/5'
                      : 'border-border hover:border-primary/50 hover:bg-muted/50'
                  )}
                  onClick={() =>
                    onChange({
                      ...config,
                      combinedMethod: method.value,
                    })
                  }
                >
                  <div className="flex items-center gap-2">
                    <div
                      className={cn(
                        'w-4 h-4 rounded-full border-2 flex items-center justify-center',
                        config.combinedMethod === method.value
                          ? 'border-primary'
                          : 'border-muted-foreground'
                      )}
                    >
                      {config.combinedMethod === method.value && (
                        <div className="w-2 h-2 rounded-full bg-primary" />
                      )}
                    </div>
                    <span className="font-medium">
                      {method.label}
                      {method.value === 'unified_investment' && (
                        <span className="text-xs text-muted-foreground ml-2">(預設)</span>
                      )}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1 ml-6">
                    {method.description}
                  </p>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Individual Scopes */}
        {config.mode === 'individual' && (
          <div className="space-y-3">
            <Label className="text-sm font-medium">選擇預測範圍</Label>
            <Select
              value={config.individualScope || 'ml_ensemble'}
              onValueChange={(value) =>
                onChange({
                  ...config,
                  individualScope: value,
                })
              }
            >
              <SelectTrigger>
                <SelectValue placeholder="選擇範圍" />
              </SelectTrigger>
              <SelectContent>
                {RANKING_METHODS.individual.map((scope) => (
                  <SelectItem key={scope.value} value={scope.value}>
                    <div className="flex items-center justify-between w-full">
                      <span>{scope.label}</span>
                      {scope.minNeff && (
                        <span className="text-xs text-muted-foreground ml-2">
                          (最少 {scope.minNeff} 筆)
                        </span>
                      )}
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* Scope description */}
            <div className="p-3 rounded-lg bg-muted/50 text-sm">
              {config.individualScope === 'ml_ensemble' && (
                <p>使用 ML 模型 (XGBoost/LightGBM/CatBoost 集成) 進行價格預測。</p>
              )}
              {config.individualScope === 'community' && (
                <p>使用同社區內的近期成交紀錄作為參考基準。</p>
              )}
              {config.individualScope?.startsWith('radius_') && (
                <p>
                  使用物件周邊{' '}
                  {config.individualScope.replace('radius_', '').replace('m', '')} 公尺內的近期成交紀錄。
                </p>
              )}
              {config.individualScope === 'road_section' && (
                <p>使用同路段的近期成交紀錄作為參考基準。</p>
              )}
            </div>
          </div>
        )}

        {/* Method explanation */}
        <div className="pt-2 border-t">
          <details className="text-sm">
            <summary className="cursor-pointer text-muted-foreground hover:text-foreground">
              了解更多關於排名方法
            </summary>
            <div className="mt-3 space-y-3 text-muted-foreground">
              <div>
                <strong className="text-foreground">綜合預測</strong>
                <p>結合多個預測來源和指標，計算出綜合投資分數。適合一般投資決策。</p>
              </div>
              <div>
                <strong className="text-foreground">個別範圍</strong>
                <p>
                  使用特定範圍的數據進行預測。適合當您想專注於特定區域或方法時使用。
                </p>
              </div>
              <div>
                <strong className="text-foreground">品質等級</strong>
                <ul className="list-disc list-inside mt-1 space-y-1">
                  <li>
                    <strong>A級</strong>: 高信心 (30+ 筆樣本, 180+ 天跨度)
                  </li>
                  <li>
                    <strong>B級</strong>: 可信賴 (15+ 筆樣本, 90+ 天跨度)
                  </li>
                  <li>
                    <strong>C級</strong>: 僅供參考 (5+ 筆樣本, 30+ 天跨度)
                  </li>
                </ul>
              </div>
            </div>
          </details>
        </div>
      </CardContent>
    </Card>
  )
}

export default RankingSelector
