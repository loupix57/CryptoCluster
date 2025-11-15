/**
 * Liste des signaux de trading
 * 
 * Affiche les signaux récents avec:
 * - Type (BUY/SELL)
 * - Symbole
 * - Prix
 * - Force du signal
 * - Raison
 */

'use client'

import { Signal } from '@/lib/api/api'

interface SignalsListProps {
  signals: Signal[]
}

export default function SignalsList({ signals }: SignalsListProps) {
  if (signals.length === 0) {
    return <div className="text-gray-400">Aucun signal disponible</div>
  }

  return (
    <div className="space-y-2">
      {signals.map((signal, index) => (
        <div
          key={index}
          className={`p-4 rounded-lg border ${
            signal.signal_type === 'BUY'
              ? 'bg-green-900 bg-opacity-20 border-green-500'
              : signal.signal_type === 'SELL'
              ? 'bg-red-900 bg-opacity-20 border-red-500'
              : 'bg-gray-800 border-gray-700'
          }`}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              {/* Type de signal */}
              <span
                className={`px-3 py-1 rounded font-semibold ${
                  signal.signal_type === 'BUY'
                    ? 'bg-trading-green text-white'
                    : signal.signal_type === 'SELL'
                    ? 'bg-trading-red text-white'
                    : 'bg-gray-600 text-white'
                }`}
              >
                {signal.signal_type}
              </span>

              {/* Symbole */}
              <span className="font-medium">{signal.symbol}</span>

              {/* Prix */}
              <span className="text-gray-400">${signal.price.toFixed(2)}</span>

              {/* Force */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-400">Force:</span>
                <div className="w-24 h-2 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className={`h-full ${
                      signal.signal_type === 'BUY' ? 'bg-trading-green' : 'bg-trading-red'
                    }`}
                    style={{ width: `${signal.strength * 100}%` }}
                  />
                </div>
                <span className="text-sm text-gray-400">
                  {(signal.strength * 100).toFixed(0)}%
                </span>
              </div>
            </div>

            {/* Timestamp */}
            <div className="text-sm text-gray-400">
              {new Date(signal.timestamp).toLocaleString('fr-FR')}
            </div>
          </div>

          {/* Raison */}
          <div className="mt-2 text-sm text-gray-300">{signal.reason}</div>

          {/* Stratégie */}
          <div className="mt-1 text-xs text-gray-500">
            Stratégie: {signal.strategy}
          </div>
        </div>
      ))}
    </div>
  )
}

