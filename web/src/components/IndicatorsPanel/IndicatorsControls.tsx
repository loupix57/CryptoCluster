'use client'

import { useState } from 'react'
import { AVAILABLE_INDICATORS, RECOMMENDED_INDICATORS, INDICATOR_CONFIGS } from './indicatorConfigs'
import type { IndicatorAlert } from './types'

interface IndicatorsControlsProps {
  selectedIndicators: string[]
  onToggleIndicator: (indicator: string) => void
  onSelectAll: () => void
  onDeselectAll: () => void
  onSelectRecommended: () => void
  exchange: string
  symbol: string
  onExchangeChange: (exchange: string) => void
  onSymbolChange: (symbol: string) => void
  comparisonMode: boolean
  onToggleComparisonMode: () => void
  alerts: IndicatorAlert[]
  onAddAlert: (alert: Omit<IndicatorAlert, 'id' | 'triggered' | 'lastTriggered'>) => void
  onRemoveAlert: (alertId: string) => void
  onToggleAlert: (alertId: string) => void
}

const EXCHANGES = ['binance', 'coinbase', 'kraken', 'bybit', 'okx'] as const
const SYMBOLS = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 'ADA/USDT'] as const

/**
 * Contrôles interactifs intégrés pour le panneau d'indicateurs
 */
export function IndicatorsControls({
  selectedIndicators,
  onToggleIndicator,
  onSelectAll,
  onDeselectAll,
  onSelectRecommended,
  exchange,
  symbol,
  onExchangeChange,
  onSymbolChange,
  comparisonMode,
  onToggleComparisonMode,
  alerts,
  onAddAlert,
  onRemoveAlert,
  onToggleAlert,
}: IndicatorsControlsProps) {
  const [isIndicatorsMenuOpen, setIsIndicatorsMenuOpen] = useState(false)
  const [isAlertsMenuOpen, setIsAlertsMenuOpen] = useState(false)
  const [isSettingsMenuOpen, setIsSettingsMenuOpen] = useState(false)
  const [alertFormOpen, setAlertFormOpen] = useState(false)
  const [selectedIndicator, setSelectedIndicator] = useState('RSI')
  const [condition, setCondition] = useState<'above' | 'below'>('above')
  const [threshold, setThreshold] = useState('70')

  const handleAddAlert = () => {
    const thresholdNum = parseFloat(threshold)
    if (isNaN(thresholdNum)) return

    const config = INDICATOR_CONFIGS[selectedIndicator]
    if (config && (thresholdNum < config.min || thresholdNum > config.max)) {
      alert(`Le seuil doit être entre ${config.min} et ${config.max}`)
      return
    }

    onAddAlert({
      indicator_name: selectedIndicator,
      symbol,
      exchange,
      condition,
      threshold: thresholdNum,
      active: true,
    })

    setThreshold(config?.defaultThreshold?.toString() || '0')
    setAlertFormOpen(false)
  }

  const activeAlertsCount = alerts.filter((a) => a.active && a.symbol === symbol).length
  const triggeredAlertsCount = alerts.filter((a) => a.triggered && a.symbol === symbol).length

  return (
    <>
      {/* Contrôles en haut à gauche */}
      <div className="absolute left-4 top-4 z-40 flex flex-wrap gap-2">
        {/* Boutons de symboles rapides */}
        {SYMBOLS.map((sym) => (
          <button
            key={sym}
            onClick={() => onSymbolChange(sym)}
            className={`
              rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200 border
              ${
                symbol === sym
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg shadow-blue-500/50 scale-105'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95 hover:border-slate-600 hover:scale-105'
              }
            `}
          >
            {sym.split('/')[0]}
          </button>
        ))}
      </div>

      {/* Contrôles en haut à droite */}
      <div className="absolute right-4 top-4 z-40 flex gap-2">
        {/* Menu des indicateurs */}
        <div className="relative">
          <button
            onClick={() => {
              setIsIndicatorsMenuOpen(!isIndicatorsMenuOpen)
              setIsAlertsMenuOpen(false)
              setIsSettingsMenuOpen(false)
            }}
            className={`
              rounded-lg px-3 py-2 text-xs font-semibold transition-all duration-200 border backdrop-blur-sm
              ${
                isIndicatorsMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            Indicateurs ({selectedIndicators.length})
          </button>

          {isIndicatorsMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-30"
                onClick={() => setIsIndicatorsMenuOpen(false)}
              />
              <div className="absolute right-0 top-12 z-40 w-72 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-3">
                  <div className="mb-3 flex items-center justify-between border-b border-slate-700 pb-2">
                    <h3 className="text-sm font-bold text-white">Indicateurs</h3>
                    <div className="flex gap-1">
                      <button
                        onClick={onSelectRecommended}
                        className="rounded px-2 py-1 text-xs text-slate-300 hover:bg-slate-700"
                      >
                        Recommandés
                      </button>
                      <button
                        onClick={onSelectAll}
                        className="rounded px-2 py-1 text-xs text-slate-300 hover:bg-slate-700"
                      >
                        Tous
                      </button>
                      <button
                        onClick={onDeselectAll}
                        className="rounded px-2 py-1 text-xs text-slate-300 hover:bg-slate-700"
                      >
                        Aucun
                      </button>
                    </div>
                  </div>
                  <div className="max-h-64 space-y-1 overflow-y-auto">
                    {AVAILABLE_INDICATORS.map((indicator) => {
                      const config = INDICATOR_CONFIGS[indicator]
                      const isSelected = selectedIndicators.includes(indicator)
                      return (
                        <button
                          key={indicator}
                          onClick={() => {
                            onToggleIndicator(indicator)
                          }}
                          className={`
                            w-full rounded-md px-3 py-2 text-left text-sm transition-colors
                            ${
                              isSelected
                                ? 'bg-blue-600/20 text-blue-400 border border-blue-500/50'
                                : 'text-slate-300 hover:bg-slate-700/80 hover:text-white'
                            }
                          `}
                        >
                          <div className="flex items-center gap-2">
                            <span className={isSelected ? 'text-blue-400' : 'text-slate-500'}>
                              {isSelected ? '✓' : '○'}
                            </span>
                            <span className="font-medium">{config.label}</span>
                          </div>
                          <p className="mt-0.5 text-xs text-slate-400">{config.description}</p>
                        </button>
                      )
                    })}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Menu des alertes */}
        <div className="relative">
          <button
            onClick={() => {
              setIsAlertsMenuOpen(!isAlertsMenuOpen)
              setIsIndicatorsMenuOpen(false)
              setIsSettingsMenuOpen(false)
            }}
            className={`
              rounded-lg px-3 py-2 text-xs font-semibold transition-all duration-200 border backdrop-blur-sm relative
              ${
                isAlertsMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            Alertes
            {activeAlertsCount > 0 && (
              <span className="ml-1.5 rounded-full bg-blue-500 px-1.5 py-0.5 text-[10px]">
                {activeAlertsCount}
              </span>
            )}
            {triggeredAlertsCount > 0 && (
              <span className="absolute -top-1 -right-1 h-3 w-3 animate-pulse rounded-full bg-red-500"></span>
            )}
          </button>

          {isAlertsMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-30"
                onClick={() => setIsAlertsMenuOpen(false)}
              />
              <div className="absolute right-0 top-12 z-40 w-80 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-3">
                  <div className="mb-3 flex items-center justify-between border-b border-slate-700 pb-2">
                    <h3 className="text-sm font-bold text-white">Alertes</h3>
                    <button
                      onClick={() => {
                        setAlertFormOpen(!alertFormOpen)
                      }}
                      className="rounded bg-blue-600 px-2 py-1 text-xs text-white hover:bg-blue-700"
                    >
                      + Nouvelle
                    </button>
                  </div>

                  {/* Formulaire d'alerte */}
                  {alertFormOpen && (
                    <div className="mb-3 space-y-2 rounded-lg border border-slate-700 bg-slate-900/50 p-3">
                      <select
                        value={selectedIndicator}
                        onChange={(e) => {
                          setSelectedIndicator(e.target.value)
                          const config = INDICATOR_CONFIGS[e.target.value]
                          setThreshold(config?.defaultThreshold?.toString() || '0')
                        }}
                        className="w-full rounded-md border border-slate-600 bg-slate-800 px-2 py-1.5 text-xs text-white"
                      >
                        {AVAILABLE_INDICATORS.map((ind) => (
                          <option key={ind} value={ind}>
                            {INDICATOR_CONFIGS[ind].label}
                          </option>
                        ))}
                      </select>
                      <div className="flex gap-1">
                        <button
                          onClick={() => setCondition('above')}
                          className={`
                            flex-1 rounded px-2 py-1 text-xs
                            ${
                              condition === 'above'
                                ? 'bg-red-600 text-white'
                                : 'bg-slate-700 text-slate-300'
                            }
                          `}
                        >
                          Au-dessus
                        </button>
                        <button
                          onClick={() => setCondition('below')}
                          className={`
                            flex-1 rounded px-2 py-1 text-xs
                            ${
                              condition === 'below'
                                ? 'bg-green-600 text-white'
                                : 'bg-slate-700 text-slate-300'
                            }
                          `}
                        >
                          En-dessous
                        </button>
                      </div>
                      <div className="flex gap-1">
                        <input
                          type="number"
                          value={threshold}
                          onChange={(e) => setThreshold(e.target.value)}
                          className="flex-1 rounded border border-slate-600 bg-slate-800 px-2 py-1.5 text-xs text-white"
                          placeholder="Seuil"
                        />
                        <button
                          onClick={handleAddAlert}
                          className="rounded bg-blue-600 px-3 py-1.5 text-xs text-white hover:bg-blue-700"
                        >
                          Ajouter
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Liste des alertes */}
                  <div className="max-h-64 space-y-1 overflow-y-auto">
                    {alerts.filter((a) => a.symbol === symbol).length === 0 ? (
                      <p className="py-4 text-center text-xs text-slate-400">Aucune alerte</p>
                    ) : (
                      alerts
                        .filter((a) => a.symbol === symbol)
                        .map((alert) => {
                          const config = INDICATOR_CONFIGS[alert.indicator_name]
                          return (
                            <div
                              key={alert.id}
                              className={`
                                rounded-md border p-2
                                ${
                                  alert.triggered
                                    ? 'border-red-500/50 bg-red-500/10'
                                    : 'border-slate-700 bg-slate-900/50'
                                }
                              `}
                            >
                              <div className="flex items-start justify-between">
                                <div className="flex-1">
                                  <div className="flex items-center gap-2">
                                    <span className="text-xs font-semibold text-white">
                                      {config?.label || alert.indicator_name}
                                    </span>
                                    <span
                                      className={`
                                        rounded px-1.5 py-0.5 text-[10px]
                                        ${
                                          alert.active
                                            ? 'bg-green-500/20 text-green-400'
                                            : 'bg-slate-700 text-slate-400'
                                        }
                                      `}
                                    >
                                      {alert.active ? 'ON' : 'OFF'}
                                    </span>
                                    {alert.triggered && (
                                      <span className="rounded bg-red-500/20 px-1.5 py-0.5 text-[10px] text-red-400">
                                        ! Déclenchée
                                      </span>
                                    )}
                                  </div>
                                  <p className="mt-0.5 text-[10px] text-slate-400">
                                    {alert.condition === 'above' ? '>' : '<'} {alert.threshold}
                                  </p>
                                </div>
                                <div className="flex gap-1">
                                  <button
                                    onClick={() => onToggleAlert(alert.id)}
                                    className="rounded px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
                                  >
                                    {alert.active ? 'OFF' : 'ON'}
                                  </button>
                                  <button
                                    onClick={() => onRemoveAlert(alert.id)}
                                    className="rounded px-1.5 py-0.5 text-[10px] text-red-400 hover:text-red-300"
                                  >
                                    ×
                                  </button>
                                </div>
                              </div>
                            </div>
                          )
                        })
                    )}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Menu des paramètres */}
        <div className="relative">
          <button
            onClick={() => {
              setIsSettingsMenuOpen(!isSettingsMenuOpen)
              setIsIndicatorsMenuOpen(false)
              setIsAlertsMenuOpen(false)
            }}
            className={`
              rounded-lg p-2 transition-all duration-200 border backdrop-blur-sm
              ${
                isSettingsMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"
              />
            </svg>
          </button>

          {isSettingsMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-30"
                onClick={() => setIsSettingsMenuOpen(false)}
              />
              <div className="absolute right-0 top-12 z-40 w-56 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-2">
                  <div className="mb-2 border-b border-slate-700 pb-2">
                    <h3 className="text-xs font-bold text-white">Paramètres</h3>
                  </div>

                  <div className="mb-2">
                    <label className="mb-1 block text-xs font-semibold text-slate-300">
                      Exchange
                    </label>
                    <select
                      value={exchange}
                      onChange={(e) => onExchangeChange(e.target.value)}
                      className="w-full rounded-md border border-slate-600 bg-slate-900 px-2 py-1.5 text-xs text-white"
                    >
                      {EXCHANGES.map((ex) => (
                        <option key={ex} value={ex}>
                          {ex.charAt(0).toUpperCase() + ex.slice(1)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="my-2 border-t border-slate-700" />

                  <button
                    onClick={() => {
                      onToggleComparisonMode()
                      setIsSettingsMenuOpen(false)
                    }}
                    className={`
                      w-full rounded-md px-3 py-2 text-left text-xs transition-colors
                      ${
                        comparisonMode
                          ? 'bg-blue-600/20 text-blue-400'
                          : 'text-slate-300 hover:bg-slate-700'
                      }
                    `}
                  >
                    <span className="flex items-center gap-2">
                      <span>{comparisonMode ? '✓' : '○'}</span>
                      <span>Mode comparaison</span>
                    </span>
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Bouton mode comparaison en bas */}
      <div className="absolute bottom-6 left-1/2 z-40 -translate-x-1/2 transform">
        <button
          onClick={onToggleComparisonMode}
          className={`
            rounded-lg px-4 py-2.5 text-sm font-semibold transition-all duration-200 border backdrop-blur-sm shadow-xl
            ${
              comparisonMode
                ? 'bg-blue-600 text-white border-blue-500 shadow-lg shadow-blue-500/50 scale-105'
                : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95 hover:scale-105'
            }
          `}
        >
          {comparisonMode ? 'Vue individuelle' : 'Mode comparaison'}
        </button>
      </div>
    </>
  )
}

