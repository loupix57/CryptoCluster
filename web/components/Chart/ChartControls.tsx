/**
 * Contrôles pour le graphique
 * 
 * Permet de changer:
 * - L'exchange
 * - Le symbole
 * - Le timeframe
 */

'use client'

import { useState, useEffect } from 'react'
import { getExchanges, getSymbols } from '@/lib/api/api'

interface ChartControlsProps {
  exchange: string
  symbol: string
  timeframe: string
  onExchangeChange: (exchange: string) => void
  onSymbolChange: (symbol: string) => void
  onTimeframeChange: (timeframe: string) => void
}

const TIMEFRAMES = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']

export default function ChartControls({
  exchange,
  symbol,
  timeframe,
  onExchangeChange,
  onSymbolChange,
  onTimeframeChange,
}: ChartControlsProps) {
  const [exchanges, setExchanges] = useState<string[]>([])
  const [symbols, setSymbols] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  // Charger les exchanges disponibles
  useEffect(() => {
    loadExchanges()
  }, [])

  // Charger les symboles quand l'exchange change
  useEffect(() => {
    if (exchange) {
      loadSymbols(exchange)
    }
  }, [exchange])

  const loadExchanges = async () => {
    try {
      const data = await getExchanges()
      setExchanges(data)
      if (data.length > 0 && !exchange) {
        onExchangeChange(data[0])
      }
    } catch (error) {
      console.error('Erreur lors du chargement des exchanges:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadSymbols = async (ex: string) => {
    try {
      const data = await getSymbols(ex)
      setSymbols(data)
      if (data.length > 0 && !symbol) {
        onSymbolChange(data[0])
      }
    } catch (error) {
      console.error('Erreur lors du chargement des symboles:', error)
    }
  }

  return (
    <div className="bg-trading-card rounded-lg p-4">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Exchange */}
        <div>
          <label className="block text-sm font-medium mb-2">Exchange</label>
          <select
            value={exchange}
            onChange={(e) => onExchangeChange(e.target.value)}
            className="w-full bg-gray-800 text-white rounded px-3 py-2 border border-gray-700"
            disabled={loading}
          >
            {exchanges.map((ex) => (
              <option key={ex} value={ex}>
                {ex}
              </option>
            ))}
          </select>
        </div>

        {/* Symbole */}
        <div>
          <label className="block text-sm font-medium mb-2">Symbole</label>
          <select
            value={symbol}
            onChange={(e) => onSymbolChange(e.target.value)}
            className="w-full bg-gray-800 text-white rounded px-3 py-2 border border-gray-700"
            disabled={loading || symbols.length === 0}
          >
            {symbols.map((sym) => (
              <option key={sym} value={sym}>
                {sym}
              </option>
            ))}
          </select>
        </div>

        {/* Timeframe */}
        <div>
          <label className="block text-sm font-medium mb-2">Timeframe</label>
          <select
            value={timeframe}
            onChange={(e) => onTimeframeChange(e.target.value)}
            className="w-full bg-gray-800 text-white rounded px-3 py-2 border border-gray-700"
          >
            {TIMEFRAMES.map((tf) => (
              <option key={tf} value={tf}>
                {tf}
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  )
}

