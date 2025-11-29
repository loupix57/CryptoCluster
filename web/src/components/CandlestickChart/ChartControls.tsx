'use client'

import { useState, useEffect } from 'react'

// Types pour les contrôles
interface ChartControlsProps {
  symbol: string
  exchange: string
  timeframe: string
  onSymbolChange: (symbol: string) => void
  onExchangeChange: (exchange: string) => void
  onTimeframeChange: (timeframe: string) => void
  onToggleInfo: () => void
  onResetZoom: () => void
  onToggleFullscreen: () => void
  showInfo: boolean
  isFullscreen: boolean
}

// Symboles populaires avec leurs prix de départ
export const SYMBOLS = [
  { value: 'BTC/USDT', label: 'BTC', price: 42000 },
  { value: 'ETH/USDT', label: 'ETH', price: 2800 },
  { value: 'BNB/USDT', label: 'BNB', price: 650 },
  { value: 'SOL/USDT', label: 'SOL', price: 150 },
  { value: 'XRP/USDT', label: 'XRP', price: 0.6 },
  { value: 'ADA/USDT', label: 'ADA', price: 0.5 },
] as const

export const EXCHANGES = ['Binance', 'Coinbase', 'Kraken', 'Bybit', 'OKX'] as const

export const TIMEFRAMES = [
  { value: '1m', label: '1m' },
  { value: '5m', label: '5m' },
  { value: '15m', label: '15m' },
  { value: '1h', label: '1h' },
  { value: '4h', label: '4h' },
  { value: '1d', label: '1d' },
] as const

/**
 * Composant de contrôles intégrés au graphique
 * 
 * Contrôles disponibles :
 * - Boutons de symboles rapides (en haut)
 * - Menu d'options (en haut à droite)
 * - Boutons de timeframe (en bas)
 * - Animations fluides lors des changements
 */
export function ChartControls({
  symbol,
  exchange,
  timeframe,
  onSymbolChange,
  onExchangeChange,
  onTimeframeChange,
  onToggleInfo,
  onResetZoom,
  onToggleFullscreen,
  showInfo,
  isFullscreen,
}: ChartControlsProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false)
  const [isChanging, setIsChanging] = useState(false)

  // Animation lors du changement
  useEffect(() => {
    setIsChanging(true)
    const timer = setTimeout(() => setIsChanging(false), 300)
    return () => clearTimeout(timer)
  }, [symbol, exchange, timeframe])

  return (
    <>
      {/* Overlay de chargement lors des changements */}
      {isChanging && (
        <div className="absolute inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm transition-opacity duration-300">
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-500 border-t-transparent"></div>
            <span className="text-sm text-slate-400">Chargement...</span>
          </div>
        </div>
      )}

      {/* Boutons de symboles rapides (en haut, centré horizontalement) */}
      <div className="absolute left-1/2 top-4 z-40 -translate-x-1/2 transform flex flex-wrap gap-2 justify-center">
        {SYMBOLS.map((sym) => (
          <button
            key={sym.value}
            onClick={() => onSymbolChange(sym.value)}
            className={`
              rounded-lg px-4 py-2.5 text-sm font-semibold transition-all duration-200
              backdrop-blur-sm border
              ${
                symbol === sym.value
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg shadow-blue-500/50 scale-105'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95 hover:border-slate-600 hover:scale-105 hover:text-white'
              }
            `}
          >
            {sym.label}
          </button>
        ))}
      </div>

      {/* Menu d'options (en haut à droite) */}
      <div className="absolute right-4 top-4 z-40">
        <div className="relative">
          <button
            onClick={() => setIsMenuOpen(!isMenuOpen)}
            className={`
              rounded-lg p-2.5 transition-all duration-200 backdrop-blur-sm border
              ${
                isMenuOpen
                  ? 'bg-blue-600/90 text-white border-blue-500 shadow-lg shadow-blue-500/50'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95 hover:border-slate-600 hover:text-white'
              }
            `}
            aria-label="Menu options"
          >
            <svg
              className="h-5 w-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2.5}
                d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"
              />
            </svg>
          </button>

          {/* Menu déroulant */}
          {isMenuOpen && (
            <>
              {/* Overlay pour fermer le menu */}
              <div
                className="fixed inset-0 z-30"
                onClick={() => setIsMenuOpen(false)}
              />
              
              {/* Menu */}
              <div className="absolute right-0 top-12 z-40 w-64 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-3">
                  {/* En-tête du menu */}
                  <div className="mb-3 pb-2 border-b border-slate-700">
                    <h3 className="text-sm font-bold text-white">Options</h3>
                  </div>

                  {/* Sélection d'exchange */}
                  <div className="mb-3">
                    <label className="mb-2 block text-xs font-semibold text-slate-300">
                      Exchange
                    </label>
                    <select
                      value={exchange}
                      onChange={(e) => {
                        onExchangeChange(e.target.value)
                        setIsMenuOpen(false)
                      }}
                      className="w-full rounded-md border border-slate-600 bg-slate-900/90 px-3 py-2.5 text-sm font-medium text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-colors"
                    >
                      {EXCHANGES.map((ex) => (
                        <option key={ex} value={ex}>
                          {ex}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Séparateur */}
                  <div className="my-3 border-t border-slate-700" />

                  {/* Options */}
                  <div className="space-y-1.5">
                    <button
                      onClick={() => {
                        onToggleInfo()
                        setIsMenuOpen(false)
                      }}
                      className="w-full rounded-md px-3 py-2.5 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
                    >
                      <span className="flex items-center gap-3">
                        <span className={`text-base ${showInfo ? 'text-blue-500' : 'text-slate-500'}`}>
                          {showInfo ? '✓' : '○'}
                        </span>
                        <span>Afficher les infos</span>
                      </span>
                    </button>

                    <button
                      onClick={() => {
                        onResetZoom()
                        setIsMenuOpen(false)
                      }}
                      className="w-full rounded-md px-3 py-2.5 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
                    >
                      <span className="flex items-center gap-3">
                        <svg
                          className="h-5 w-5 text-slate-400"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                          />
                        </svg>
                        <span>Réinitialiser le zoom</span>
                      </span>
                    </button>

                    <button
                      onClick={() => {
                        onToggleFullscreen()
                        setIsMenuOpen(false)
                      }}
                      className="w-full rounded-md px-3 py-2.5 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
                    >
                      <span className="flex items-center gap-3">
                        <svg
                          className="h-5 w-5 text-slate-400"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d={isFullscreen 
                              ? "M6 18L18 6M6 6l12 12"
                              : "M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4"
                            }
                          />
                        </svg>
                        <span>{isFullscreen ? 'Quitter plein écran' : 'Plein écran'}</span>
                      </span>
                    </button>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Boutons de timeframe (en bas) */}
      <div className="absolute bottom-6 left-1/2 z-40 -translate-x-1/2 transform">
        <div className="flex gap-1.5 rounded-lg bg-slate-800/95 backdrop-blur-sm border border-slate-700 p-1.5 shadow-xl">
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf.value}
              onClick={() => onTimeframeChange(tf.value)}
              className={`
                rounded-md px-4 py-2.5 text-sm font-semibold transition-all duration-200 border
                ${
                  timeframe === tf.value
                    ? 'bg-blue-600 text-white border-blue-500 shadow-lg shadow-blue-500/50 scale-105'
                    : 'text-slate-200 border-slate-700 bg-slate-900/50 hover:bg-slate-700/80 hover:border-slate-600 hover:text-white hover:scale-105'
                }
              `}
            >
              {tf.label}
            </button>
          ))}
        </div>
      </div>
    </>
  )
}
