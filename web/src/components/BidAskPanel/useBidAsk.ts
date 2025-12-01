'use client'

import { useState, useEffect, useCallback } from 'react'
import type { BidAskData } from './types'

// Configuration de l'API
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const USE_MOCK_DATA = process.env.NEXT_PUBLIC_USE_MOCK_DATA === 'true' || true

// Générer des données mockées pour bid/ask
function generateMockBidAsk(exchange: string, symbol: string, basePrice: number): BidAskData {
  // Générer un prix de base avec variation
  const variation = (Math.random() - 0.5) * 0.02 // Variation de ±1%
  const price = basePrice * (1 + variation)
  
  // Spread typique entre 0.01% et 0.1%
  const spreadPercent = 0.01 + Math.random() * 0.09
  const spread = price * (spreadPercent / 100)
  
  // Bid légèrement en dessous du prix, ask légèrement au-dessus
  const bid = price - spread / 2
  const ask = price + spread / 2
  
  return {
    exchange,
    symbol,
    bid: Number(bid.toFixed(2)),
    ask: Number(ask.toFixed(2)),
    spread: Number(spread.toFixed(2)),
    spreadPercent: Number(spreadPercent.toFixed(4)),
    timestamp: Date.now(),
  }
}

// Prix de base par symbole
const BASE_PRICES: Record<string, number> = {
  'BTC/USDT': 42000,
  'ETH/USDT': 2500,
  'BNB/USDT': 300,
  'SOL/USDT': 100,
  'ADA/USDT': 0.5,
  'XRP/USDT': 0.6,
  'DOGE/USDT': 0.08,
  'DOT/USDT': 7,
}

export function useBidAsk(symbols: string[] = ['BTC/USDT'], exchanges: string[] = ['binance']) {
  const [data, setData] = useState<BidAskData[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchBidAsk = useCallback(async () => {
    if (USE_MOCK_DATA) {
      // Générer des données mockées pour toutes les combinaisons
      const mockData: BidAskData[] = []
      for (const exchange of exchanges) {
        for (const symbol of symbols) {
          const basePrice = BASE_PRICES[symbol] || 1000
          mockData.push(generateMockBidAsk(exchange, symbol, basePrice))
        }
      }
      setData(mockData)
      setLoading(false)
      return
    }

    try {
      setError(null)
      const promises = exchanges.flatMap((exchange) =>
        symbols.map(async (symbol) => {
          try {
            const response = await fetch(`${API_BASE_URL}/api/ticker/${exchange}/${symbol}`)
            if (!response.ok) {
              throw new Error(`Erreur ${response.status}`)
            }
            const ticker = await response.json()
            return {
              exchange,
              symbol,
              bid: ticker.bid || 0,
              ask: ticker.ask || 0,
              spread: (ticker.ask || 0) - (ticker.bid || 0),
              spreadPercent: ticker.bid
                ? (((ticker.ask || 0) - (ticker.bid || 0)) / ticker.bid) * 100
                : 0,
              timestamp: ticker.timestamp || Date.now(),
            } as BidAskData
          } catch (err) {
            console.error(`Erreur récupération ${exchange}/${symbol}:`, err)
            // Fallback sur données mockées
            const basePrice = BASE_PRICES[symbol] || 1000
            return generateMockBidAsk(exchange, symbol, basePrice)
          }
        })
      )

      const results = await Promise.all(promises)
      setData(results)
      setLoading(false)
    } catch (err) {
      console.error('Erreur récupération bid/ask:', err)
      setError('Erreur lors de la récupération des données')
      setLoading(false)
    }
  }, [symbols, exchanges])

  useEffect(() => {
    fetchBidAsk()
  }, [fetchBidAsk])

  return {
    data,
    loading,
    error,
    refresh: fetchBidAsk,
  }
}

