/**
 * Composant graphique de trading avec TradingView Lightweight Charts
 * 
 * Affiche les bougies OHLCV avec possibilité d'ajouter:
 * - Indicateurs techniques
 * - Signaux de trading (marqueurs BUY/SELL)
 * - Volume
 */

'use client'

import { useEffect, useRef, useState } from 'react'
import { createChart, IChartApi, ISeriesApi } from 'lightweight-charts'
import { getCandles, Candle } from '@/lib/api/api'

interface TradingChartProps {
  exchange: string
  symbol: string
  timeframe: string
}

export default function TradingChart({ exchange, symbol, timeframe }: TradingChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    if (!chartContainerRef.current) return

    // Créer le graphique
    const chart = createChart(chartContainerRef.current, {
      width: chartContainerRef.current.clientWidth,
      height: 600,
      layout: {
        background: { color: '#1e293b' },
        textColor: '#d1d5db',
      },
      grid: {
        vertLines: { color: '#334155' },
        horzLines: { color: '#334155' },
      },
    })

    // Créer la série de bougies
    const candlestickSeries = chart.addCandlestickSeries({
      upColor: '#10b981', // Vert pour les bougies haussières
      downColor: '#ef4444', // Rouge pour les bougies baissières
      borderVisible: false,
      wickUpColor: '#10b981',
      wickDownColor: '#ef4444',
    })

    chartRef.current = chart
    candlestickSeriesRef.current = candlestickSeries

    // Charger les données
    loadCandles()

    // Gérer le redimensionnement
    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({
          width: chartContainerRef.current.clientWidth,
        })
      }
    }

    window.addEventListener('resize', handleResize)

    // Nettoyage
    return () => {
      window.removeEventListener('resize', handleResize)
      chart.remove()
    }
  }, [exchange, symbol, timeframe])

  // Charger les bougies depuis l'API
  const loadCandles = async () => {
    try {
      setIsLoading(true)
      const candles = await getCandles({
        exchange,
        symbol,
        timeframe,
        limit: 500, // Charger 500 bougies
      })

      if (candlestickSeriesRef.current && candles.length > 0) {
        // Convertir les bougies au format TradingView
        const formattedCandles = candles.map((candle: Candle) => ({
          time: new Date(candle.timestamp).getTime() / 1000, // Timestamp en secondes
          open: candle.open,
          high: candle.high,
          low: candle.low,
          close: candle.close,
        }))

        candlestickSeriesRef.current.setData(formattedCandles as any)
      }
    } catch (error) {
      console.error('Erreur lors du chargement des bougies:', error)
    } finally {
      setIsLoading(false)
    }
  }

  // Recharger quand les paramètres changent
  useEffect(() => {
    if (candlestickSeriesRef.current) {
      loadCandles()
    }
  }, [exchange, symbol, timeframe])

  return (
    <div className="relative">
      {isLoading && (
        <div className="absolute inset-0 flex items-center justify-center bg-trading-card bg-opacity-50 z-10">
          <div className="text-gray-400">Chargement des données...</div>
        </div>
      )}
      <div ref={chartContainerRef} className="w-full" style={{ height: '600px' }} />
    </div>
  )
}

