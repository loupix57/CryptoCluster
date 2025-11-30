'use client'

import { CandlestickChart } from '@/components/CandlestickChart'
import { IndicatorsPanel } from '@/components/IndicatorsPanel'
import { StrategiesManager } from '@/components/StrategiesManager'
import type { DashboardWidget } from './types'

interface WidgetRendererProps {
  widget: DashboardWidget
  onConfigChange?: (widgetId: string, config: Record<string, any>) => void
}

/**
 * Composant pour rendre les différents widgets du dashboard
 */
export function WidgetRenderer({ widget, onConfigChange }: WidgetRendererProps) {
  const renderWidget = () => {
    switch (widget.type) {
      case 'candlestick-chart':
        return (
          <CandlestickChart
            fullScreen={false}
            height="100%"
            symbol={widget.config?.symbol || 'BTC/USDT'}
            exchange={widget.config?.exchange || 'binance'}
            timeframe={widget.config?.timeframe || '1m'}
            showInfo={widget.config?.showInfo !== false}
            showTooltip={widget.config?.showTooltip !== false}
          />
        )

      case 'indicators-panel':
        return (
          <IndicatorsPanel
            height="100%"
            exchange={widget.config?.exchange || 'binance'}
            symbol={widget.config?.symbol || 'BTC/USDT'}
            onExchangeChange={(ex) => onConfigChange?.(widget.id, { ...widget.config, exchange: ex })}
            onSymbolChange={(sym) => onConfigChange?.(widget.id, { ...widget.config, symbol: sym })}
          />
        )

      case 'strategies-manager':
        return <StrategiesManager height="100%" />

      case 'price-prediction':
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <div className="text-center">
              <p className="text-2xl mb-2">🔮</p>
              <p className="text-sm text-slate-400">Prédiction de Prix</p>
              <p className="text-xs text-slate-500 mt-1">À venir...</p>
            </div>
          </div>
        )

      case 'anomaly-detection':
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <div className="text-center">
              <p className="text-2xl mb-2">⚠️</p>
              <p className="text-sm text-slate-400">Détection d'Anomalies</p>
              <p className="text-xs text-slate-500 mt-1">À venir...</p>
            </div>
          </div>
        )

      case 'sentiment-analysis':
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <div className="text-center">
              <p className="text-2xl mb-2">💬</p>
              <p className="text-sm text-slate-400">Analyse de Sentiment</p>
              <p className="text-xs text-slate-500 mt-1">À venir...</p>
            </div>
          </div>
        )

      case 'rl-agent':
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <div className="text-center">
              <p className="text-2xl mb-2">🤖</p>
              <p className="text-sm text-slate-400">Agent RL</p>
              <p className="text-xs text-slate-500 mt-1">À venir...</p>
            </div>
          </div>
        )

      case 'model-manager':
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <div className="text-center">
              <p className="text-2xl mb-2">🧠</p>
              <p className="text-sm text-slate-400">Gestionnaire de Modèles</p>
              <p className="text-xs text-slate-500 mt-1">À venir...</p>
            </div>
          </div>
        )

      default:
        return (
          <div className="flex h-full items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80">
            <p className="text-slate-400">Widget non reconnu</p>
          </div>
        )
    }
  }

  return <div className="h-full w-full">{renderWidget()}</div>
}

