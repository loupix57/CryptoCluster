'use client'

import { PricePredictionChart } from './PricePredictionChart'
import { PricePredictionControls } from './PricePredictionControls'
import { usePricePrediction } from './usePricePrediction'
import type { PricePredictionProps } from './types'

/**
 * Composant Dashboard de Prédictions ML
 * 
 * Affiche les prédictions de prix avec graphiques, métriques et sélection de modèle
 */
export function PricePrediction({
  symbol = 'BTC/USDT',
  exchange = 'binance',
  height = '100%',
  onSymbolChange,
  onExchangeChange,
}: PricePredictionProps) {
  const {
    predictions,
    metrics,
    models,
    selectedModel,
    setSelectedModel,
    featureImportance,
    loading,
    error,
  } = usePricePrediction(symbol)

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="text-center">
          <div className="mb-4 inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-500 border-r-transparent"></div>
          <p className="text-sm text-slate-400">Chargement des prédictions...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-sm text-red-400">{error}</p>
      </div>
    )
  }

  return (
    <div className="relative h-full w-full overflow-hidden rounded-lg border border-slate-800 bg-slate-900/80">
      {/* Contrôles */}
      <PricePredictionControls
        symbol={symbol}
        exchange={exchange}
        selectedModel={selectedModel}
        models={models}
        onSymbolChange={onSymbolChange}
        onExchangeChange={onExchangeChange}
        onModelChange={setSelectedModel}
      />

      {/* Graphique principal */}
      <div className="mt-16 px-4">
        <PricePredictionChart predictions={predictions} height={height === '100%' ? '400px' : height} />
      </div>

      {/* Métriques */}
      {metrics && (
        <div className="absolute bottom-4 left-4 right-4">
          <div className="rounded-lg border border-slate-700 bg-slate-800/95 p-3 backdrop-blur-sm">
            <div className="grid grid-cols-3 gap-4">
              <div>
                <p className="text-xs text-slate-400">MAE</p>
                <p className="text-lg font-semibold text-white">{metrics.mae.toFixed(2)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">RMSE</p>
                <p className="text-lg font-semibold text-white">{metrics.rmse.toFixed(2)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">MAPE</p>
                <p className="text-lg font-semibold text-white">{metrics.mape.toFixed(2)}%</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Feature Importance (en bas à droite) */}
      <div className="absolute bottom-4 right-4 z-50 max-w-xs">
        <div className="rounded-lg border border-slate-700 bg-slate-800/95 p-3 backdrop-blur-sm">
          <p className="mb-2 text-xs font-semibold text-slate-400">Top Features</p>
          <div className="space-y-1">
            {featureImportance.slice(0, 5).map((feature, index) => (
              <div key={feature.name} className="flex items-center gap-2">
                <div className="w-16 text-xs text-slate-400">{feature.name}</div>
                <div className="flex-1">
                  <div className="h-2 overflow-hidden rounded-full bg-slate-700">
                    <div
                      className="h-full bg-blue-500 transition-all"
                      style={{ width: `${feature.importance}%` }}
                    />
                  </div>
                </div>
                <div className="w-12 text-right text-xs text-slate-400">
                  {feature.importance.toFixed(1)}%
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

