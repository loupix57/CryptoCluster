'use client'

import { useState, useEffect } from 'react'
import { useIndicators } from './useIndicators'
import { IndicatorChart } from './IndicatorChart'
import { ComparisonChart } from './ComparisonChart'
import { IndicatorsControls } from './IndicatorsControls'
import { AVAILABLE_INDICATORS, RECOMMENDED_INDICATORS, INDICATOR_CONFIGS } from './indicatorConfigs'
import type { IndicatorsPanelProps } from './types'

/**
 * Composant principal du panneau d'indicateurs techniques
 * 
 * Fonctionnalités :
 * - Affichage des indicateurs avec graphiques
 * - Gestion des alertes
 * - Comparaison de plusieurs indicateurs
 * - Mise à jour automatique
 */
export function IndicatorsPanel({
  exchange = 'binance',
  symbol = 'BTC/USDT',
  height = '600px',
  className = '',
  showControls = true,
  onExchangeChange: externalOnExchangeChange,
  onSymbolChange: externalOnSymbolChange,
}: IndicatorsPanelProps) {
  const { indicators, loading, error, alerts, loadIndicators, addAlert, removeAlert, toggleAlert } =
    useIndicators(exchange, symbol)
  const [selectedIndicators, setSelectedIndicators] = useState<string[]>(RECOMMENDED_INDICATORS)
  const [comparisonMode, setComparisonMode] = useState(false)

  // Charger les indicateurs au montage et quand la sélection change
  useEffect(() => {
    if (selectedIndicators.length > 0) {
      loadIndicators(selectedIndicators)
    }
  }, [selectedIndicators, exchange, symbol, loadIndicators])

  const handleToggleIndicator = (indicatorName: string) => {
    setSelectedIndicators((prev) =>
      prev.includes(indicatorName)
        ? prev.filter((name) => name !== indicatorName)
        : [...prev, indicatorName]
    )
  }

  // Trouver l'alerte pour un indicateur
  const getAlertForIndicator = (indicatorName: string) => {
    return alerts.find((a) => a.indicator_name === indicatorName && a.symbol === symbol)
  }

  // Handlers pour les changements d'exchange et symbol
  const handleExchangeChange = (newExchange: string) => {
    externalOnExchangeChange?.(newExchange)
  }

  const handleSymbolChange = (newSymbol: string) => {
    externalOnSymbolChange?.(newSymbol)
  }

  return (
    <div className={`relative w-full space-y-6 rounded-lg border border-slate-800 bg-slate-950 p-6 ${className}`} style={{ height }}>
      {/* Contrôles interactifs intégrés */}
      {showControls && (
        <IndicatorsControls
          selectedIndicators={selectedIndicators}
          onToggleIndicator={handleToggleIndicator}
          onSelectAll={() => setSelectedIndicators(AVAILABLE_INDICATORS)}
          onDeselectAll={() => setSelectedIndicators([])}
          onSelectRecommended={() => setSelectedIndicators(RECOMMENDED_INDICATORS)}
          exchange={exchange}
          symbol={symbol}
          onExchangeChange={handleExchangeChange}
          onSymbolChange={handleSymbolChange}
          comparisonMode={comparisonMode}
          onToggleComparisonMode={() => setComparisonMode(!comparisonMode)}
          alerts={alerts}
          onAddAlert={addAlert}
          onRemoveAlert={removeAlert}
          onToggleAlert={toggleAlert}
        />
      )}

      {/* En-tête */}
      <div className={`space-y-2 ${showControls ? 'pt-16' : 'pt-4'}`}>
        <div>
          <h2 className="text-2xl font-bold text-white">Indicateurs Techniques</h2>
          <p className="text-sm text-slate-400">
            {symbol} sur {exchange}
          </p>
        </div>
      </div>

      {/* Graphiques des indicateurs */}
      {loading && selectedIndicators.length > 0 && (
        <div className="flex items-center justify-center py-12">
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-500 border-t-transparent"></div>
            <span className="text-sm text-slate-400">Chargement des indicateurs...</span>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-500/50 bg-red-500/10 p-4">
          <p className="text-sm text-red-400">Erreur: {error}</p>
        </div>
      )}

      {!loading && !error && selectedIndicators.length === 0 && (
        <div className="flex items-center justify-center py-12">
          <p className="text-slate-400">Sélectionnez au moins un indicateur pour l'afficher</p>
        </div>
      )}

      {!loading && !error && selectedIndicators.length > 0 && (
        <>
          {comparisonMode ? (
            <ComparisonChart
              indicators={selectedIndicators
                .map((name) => indicators[name])
                .filter((ind): ind is typeof indicators[string] => ind !== undefined)}
              height={500}
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {selectedIndicators.map((indicatorName) => {
                const indicator = indicators[indicatorName]
                const alert = getAlertForIndicator(indicatorName)

                if (!indicator) {
                  return (
                    <div
                      key={indicatorName}
                      className="flex items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80 p-8"
                    >
                      <p className="text-sm text-slate-400">
                        Chargement de {INDICATOR_CONFIGS[indicatorName]?.label || indicatorName}...
                      </p>
                    </div>
                  )
                }

                return (
                  <IndicatorChart
                    key={indicatorName}
                    indicator={indicator}
                    height={300}
                    showThreshold={!!alert}
                    threshold={alert?.threshold}
                    thresholdCondition={alert?.condition}
                  />
                )
              })}
            </div>
          )}
        </>
      )}
    </div>
  )
}

