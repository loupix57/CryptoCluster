'use client'

import { useEffect, useRef } from 'react'
import { SYMBOLS, EXCHANGES, TIMEFRAMES } from './ChartControls'

interface ContextMenuProps {
  x: number
  y: number
  symbol: string
  exchange: string
  timeframe: string
  showInfo: boolean
  isFullscreen: boolean
  onSymbolChange: (symbol: string) => void
  onExchangeChange: (exchange: string) => void
  onTimeframeChange: (timeframe: string) => void
  onToggleInfo: () => void
  onResetZoom: () => void
  onToggleFullscreen: () => void
  onClose: () => void
}

/**
 * Menu contextuel au clic droit
 * 
 * Affiche un menu avec toutes les options principales :
 * - Changement de symbole
 * - Changement d'exchange
 * - Changement de timeframe
 * - Options diverses
 */
export function ContextMenu({
  x,
  y,
  symbol,
  exchange,
  timeframe,
  showInfo,
  isFullscreen,
  onSymbolChange,
  onExchangeChange,
  onTimeframeChange,
  onToggleInfo,
  onResetZoom,
  onToggleFullscreen,
  onClose,
}: ContextMenuProps) {
  const menuRef = useRef<HTMLDivElement>(null)

  // Fermer le menu si on clique en dehors
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        onClose()
      }
    }

    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose()
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    document.addEventListener('keydown', handleEscape)

    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      document.removeEventListener('keydown', handleEscape)
    }
  }, [onClose])

  // Ajuster la position pour que le menu reste dans la fenêtre
  const adjustedX = Math.min(x, window.innerWidth - 280)
  const adjustedY = Math.min(y, window.innerHeight - 400)

  return (
    <div
      ref={menuRef}
      className="fixed z-50 w-64 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl"
      style={{
        left: `${adjustedX}px`,
        top: `${adjustedY}px`,
      }}
    >
      <div className="p-2">
        {/* En-tête */}
        <div className="mb-2 pb-2 border-b border-slate-700">
          <h3 className="text-sm font-bold text-white">Menu contextuel</h3>
        </div>

        {/* Section Symboles */}
        <div className="mb-3">
          <label className="mb-2 block text-xs font-semibold text-slate-300">
            Symbole
          </label>
          <div className="grid grid-cols-3 gap-1.5">
            {SYMBOLS.map((sym) => (
              <button
                key={sym.value}
                onClick={() => {
                  onSymbolChange(sym.value)
                  onClose()
                }}
                className={`
                  rounded-md px-2 py-1.5 text-xs font-semibold transition-all
                  ${
                    symbol === sym.value
                      ? 'bg-blue-600 text-white shadow-md'
                      : 'bg-slate-700/50 text-slate-200 hover:bg-slate-600 hover:text-white'
                  }
                `}
              >
                {sym.label}
              </button>
            ))}
          </div>
        </div>

        {/* Section Exchange */}
        <div className="mb-3">
          <label className="mb-2 block text-xs font-semibold text-slate-300">
            Exchange
          </label>
          <select
            value={exchange}
            onChange={(e) => {
              onExchangeChange(e.target.value)
              onClose()
            }}
            className="w-full rounded-md border border-slate-600 bg-slate-900/90 px-3 py-2 text-sm font-medium text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-colors"
          >
            {EXCHANGES.map((ex) => (
              <option key={ex} value={ex}>
                {ex}
              </option>
            ))}
          </select>
        </div>

        {/* Section Timeframe */}
        <div className="mb-3">
          <label className="mb-2 block text-xs font-semibold text-slate-300">
            Timeframe
          </label>
          <div className="grid grid-cols-3 gap-1.5">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf.value}
                onClick={() => {
                  onTimeframeChange(tf.value)
                  onClose()
                }}
                className={`
                  rounded-md px-2 py-1.5 text-xs font-semibold transition-all
                  ${
                    timeframe === tf.value
                      ? 'bg-blue-600 text-white shadow-md'
                      : 'bg-slate-700/50 text-slate-200 hover:bg-slate-600 hover:text-white'
                  }
                `}
              >
                {tf.label}
              </button>
            ))}
          </div>
        </div>

        {/* Séparateur */}
        <div className="my-2 border-t border-slate-700" />

        {/* Options rapides */}
        <div className="space-y-1">
          <button
            onClick={() => {
              onToggleInfo()
              onClose()
            }}
            className="w-full rounded-md px-3 py-2 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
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
              onClose()
            }}
            className="w-full rounded-md px-3 py-2 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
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
              onClose()
            }}
            className="w-full rounded-md px-3 py-2 text-left text-sm font-medium text-slate-200 transition-all hover:bg-slate-700/80 hover:text-white"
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
  )
}

