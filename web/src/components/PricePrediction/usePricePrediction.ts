'use client'

import { useState, useEffect, useMemo } from 'react'
import { generatePricePredictions, calculateMetrics, generateFeatureImportance } from '@/lib/mockAIData'

export function usePricePrediction(symbol: string = 'BTC/USDT') {
  const [predictions, setPredictions] = useState<Array<{ date: string; actual: number; predicted: number }>>([])
  const [metrics, setMetrics] = useState<{ mae: number; rmse: number; mape: number } | null>(null)
  const [selectedModel, setSelectedModel] = useState<string>('sklearn')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Modèles disponibles
  const models = useMemo(
    () => [
      {
        id: 'sklearn',
        name: 'Scikit-learn Random Forest',
        type: 'sklearn' as const,
        accuracy: 0.87,
        loaded: true,
        features: ['price_change_1h', 'volume_24h', 'rsi_14', 'macd'],
      },
      {
        id: 'xgboost',
        name: 'XGBoost Gradient Boosting',
        type: 'xgboost' as const,
        accuracy: 0.91,
        loaded: true,
        features: ['price_change_1h', 'volume_24h', 'rsi_14', 'macd', 'bollinger_position'],
      },
    ],
    []
  )

  // Feature importance
  const featureImportance = useMemo(() => generateFeatureImportance(), [])

  // Charger les prédictions
  useEffect(() => {
    setLoading(true)
    setError(null)

    // Simuler un appel API
    setTimeout(() => {
      try {
        const startPrice = symbol.includes('BTC') ? 42000 : symbol.includes('ETH') ? 2500 : 100
        const data = generatePricePredictions(100, startPrice)

        const predictionsData = data.dates.map((date, i) => ({
          date,
          actual: data.actual[i],
          predicted: data.predictions[i],
        }))

        setPredictions(predictionsData)

        const calculatedMetrics = calculateMetrics(data.actual, data.predictions)
        if (calculatedMetrics) {
          setMetrics(calculatedMetrics)
        }

        setLoading(false)
      } catch (err) {
        setError('Erreur lors du chargement des prédictions')
        setLoading(false)
      }
    }, 500)
  }, [symbol, selectedModel])

  return {
    predictions,
    metrics,
    models,
    selectedModel,
    setSelectedModel,
    featureImportance,
    loading,
    error,
  }
}

