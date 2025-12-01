'use client'

import { useEffect } from 'react'
import { useBidAsk } from './useBidAsk'
import type { BidAskPanelProps } from './types'

/**
 * Composant pour afficher les prix bid et ask de différents tickers
 * 
 * Affiche deux lignes par ticker :
 * - Ligne bid (prix d'achat)
 * - Ligne ask (prix de vente)
 */
export function BidAskPanel({
  symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT'],
  exchanges = ['binance'],
  height = '600px',
  className = '',
  refreshInterval = 5000,
}: BidAskPanelProps) {
  const { data, loading, error, refresh } = useBidAsk(symbols, exchanges)

  // Rafraîchissement automatique
  useEffect(() => {
    if (refreshInterval > 0) {
      const interval = setInterval(() => {
        refresh()
      }, refreshInterval)
      return () => clearInterval(interval)
    }
  }, [refreshInterval, refresh])

  if (loading) {
    return (
      <div
        className={`flex items-center justify-center rounded-lg border border-slate-800 bg-slate-950 p-6 ${className}`}
        style={{ height }}
      >
        <div className="text-slate-400">Chargement des données bid/ask...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div
        className={`flex items-center justify-center rounded-lg border border-red-800 bg-slate-950 p-6 ${className}`}
        style={{ height }}
      >
        <div className="text-red-400">{error}</div>
      </div>
    )
  }

  // Grouper les données par symbole pour un affichage plus clair
  const groupedBySymbol = data.reduce((acc, item) => {
    if (!acc[item.symbol]) {
      acc[item.symbol] = []
    }
    acc[item.symbol].push(item)
    return acc
  }, {} as Record<string, typeof data>)

  return (
    <div
      className={`relative w-full rounded-lg border border-slate-800 bg-slate-950 p-6 ${className}`}
      style={{ height }}
    >
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-200">Bid / Ask</h2>
        <button
          onClick={refresh}
          className="rounded bg-slate-800 px-3 py-1 text-sm text-slate-300 transition-colors hover:bg-slate-700"
        >
          Actualiser
        </button>
      </div>

      <div className="space-y-6 overflow-y-auto" style={{ maxHeight: `calc(${height} - 80px)` }}>
        {Object.entries(groupedBySymbol).map(([symbol, items]) => (
          <div key={symbol} className="space-y-2">
            <h3 className="text-sm font-medium text-slate-400">{symbol}</h3>
            
            {items.map((item) => (
              <div key={`${item.exchange}-${item.symbol}`} className="space-y-1">
                {/* Ligne Bid */}
                <div className="flex items-center justify-between rounded bg-slate-900/50 px-3 py-2">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-medium text-slate-500">{item.exchange}</span>
                    <span className="text-sm font-medium text-green-400">BID</span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-sm font-mono text-green-400">{item.bid.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
                    <span className="text-xs text-slate-500">
                      Spread: {item.spreadPercent.toFixed(4)}%
                    </span>
                  </div>
                </div>

                {/* Ligne Ask */}
                <div className="flex items-center justify-between rounded bg-slate-900/50 px-3 py-2">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-medium text-slate-500">{item.exchange}</span>
                    <span className="text-sm font-medium text-red-400">ASK</span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-sm font-mono text-red-400">{item.ask.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
                    <span className="text-xs text-slate-500">
                      {item.spread.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}

