'use client'

import { useState, useEffect, useMemo } from 'react'
import { generateCandles } from '@/lib/mockData'
import { generateAnomalies } from '@/lib/mockAIData'

export function useAnomalyDetection(symbol: string = 'BTC/USDT', detectorId: string = 'zscore') {
  const [anomalies, setAnomalies] = useState<Array<{ time: string; price: number; severity: string; zScore: string }>>([])
  const [candles, setCandles] = useState<Array<{ time: string; close: number }>>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Détecteurs disponibles
  const detectors = useMemo(
    () => [
      {
        id: 'zscore',
        name: 'Z-Score',
        description: 'Détection basée sur l\'écart-type',
        threshold: 2.0,
      },
      {
        id: 'iqr',
        name: 'IQR (Interquartile Range)',
        description: 'Détection basée sur les quartiles',
        threshold: 1.5,
      },
      {
        id: 'isolation_forest',
        name: 'Isolation Forest',
        description: 'Algorithme d\'isolation forest',
        threshold: 0.1,
      },
    ],
    []
  )

  const selectedDetector = detectors.find((d) => d.id === detectorId) || detectors[0]

  // Charger les anomalies
  useEffect(() => {
    setLoading(true)
    setError(null)

    setTimeout(() => {
      try {
        const startPrice = symbol.includes('BTC') ? 42000 : symbol.includes('ETH') ? 2500 : 100
        const generatedCandles = generateCandles(200, startPrice)

        const candlesData = generatedCandles.map((candle, index) => ({
          time: new Date(Date.now() - (200 - index) * 5 * 60000).toISOString(),
          close: candle.close,
        }))

        setCandles(candlesData)

        const detectedAnomalies = generateAnomalies(candlesData, selectedDetector.threshold)
        setAnomalies(detectedAnomalies)

        setLoading(false)
      } catch (err) {
        setError('Erreur lors de la détection des anomalies')
        setLoading(false)
      }
    }, 500)
  }, [symbol, detectorId, selectedDetector.threshold])

  // Statistiques
  const stats = useMemo(() => {
    const total = anomalies.length
    const high = anomalies.filter((a) => a.severity === 'high').length
    const medium = anomalies.filter((a) => a.severity === 'medium').length
    const low = anomalies.filter((a) => a.severity === 'low').length
    const frequency = candles.length > 0 ? (total / candles.length) * 100 : 0

    return { total, high, medium, low, frequency }
  }, [anomalies, candles.length])

  return {
    anomalies,
    candles,
    detectors,
    selectedDetector,
    stats,
    loading,
    error,
  }
}

