/**
 * Composant pour afficher le prix en temps réel
 * 
 * Utilise WebSocket pour recevoir les mises à jour de prix
 * et affiche le prix actuel avec la variation
 */

'use client'

import { useTicker } from '@/lib/hooks/useTicker'

interface PriceTickerProps {
  exchange: string
  symbol: string
}

export default function PriceTicker({ exchange, symbol }: PriceTickerProps) {
  const { isConnected, ticker } = useTicker(exchange, symbol)

  // Extraire le nom de la crypto depuis le symbole (ex: BTC/USDT -> BTC)
  const cryptoName = symbol.split('/')[0]

  return (
    <div className="bg-trading-card rounded-lg p-4 border border-gray-700">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm text-gray-400">{cryptoName}</div>
          <div className="text-2xl font-bold">
            {ticker ? `$${ticker.price.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '--'}
          </div>
          <div className="text-xs text-gray-500">{symbol}</div>
        </div>
        <div className="text-right">
          <div
            className={`w-3 h-3 rounded-full ${
              isConnected ? 'bg-trading-green' : 'bg-gray-500'
            }`}
            title={isConnected ? 'Connecté' : 'Déconnecté'}
          />
          {ticker && (
            <div className="text-xs text-gray-400 mt-1">
              {new Date(ticker.timestamp).toLocaleTimeString('fr-FR')}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

