'use client'

import { useState } from 'react'
import { AnomalyChart } from './AnomalyChart'
import { useAnomalyDetection } from './useAnomalyDetection'
import type { AnomalyDetectionProps } from './types'

/**
 * Composant Panneau de Détection d'Anomalies
 * 
 * Détecte et visualise les anomalies dans les données de marché
 */
export function AnomalyDetection({
  symbol = 'BTC/USDT',
  exchange = 'binance',
  height = '100%',
  onSymbolChange,
  onExchangeChange,
}: AnomalyDetectionProps) {
  const [selectedDetector, setSelectedDetector] = useState('zscore')
  const { anomalies, candles, detectors, stats, loading, error } = useAnomalyDetection(
    symbol,
    selectedDetector
  )

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="text-center">
          <div className="mb-4 inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-red-500 border-r-transparent"></div>
          <p className="text-sm text-slate-400">Détection des anomalies...</p>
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
      <div className="absolute left-4 top-4 z-50 flex flex-wrap gap-2">
        {detectors.map((detector) => (
          <button
            key={detector.id}
            onClick={() => setSelectedDetector(detector.id)}
            className={`
              rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200 border backdrop-blur-sm
              ${
                selectedDetector === detector.id
                  ? 'bg-red-600 text-white border-red-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            {detector.name}
          </button>
        ))}
      </div>

      {/* Graphique */}
      <div className="mt-16 px-4">
        <AnomalyChart candles={candles} anomalies={anomalies} height={height === '100%' ? '400px' : height} />
      </div>

      {/* Statistiques */}
      <div className="absolute bottom-4 left-4 right-4">
        <div className="rounded-lg border border-slate-700 bg-slate-800/95 p-3 backdrop-blur-sm">
          <div className="grid grid-cols-5 gap-4">
            <div>
              <p className="text-xs text-slate-400">Total</p>
              <p className="text-lg font-semibold text-white">{stats.total}</p>
            </div>
            <div>
              <p className="text-xs text-red-400">Haute</p>
              <p className="text-lg font-semibold text-red-400">{stats.high}</p>
            </div>
            <div>
              <p className="text-xs text-yellow-400">Moyenne</p>
              <p className="text-lg font-semibold text-yellow-400">{stats.medium}</p>
            </div>
            <div>
              <p className="text-xs text-yellow-300">Basse</p>
              <p className="text-lg font-semibold text-yellow-300">{stats.low}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Fréquence</p>
              <p className="text-lg font-semibold text-white">{stats.frequency.toFixed(2)}%</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

