'use client'

import { useState, useEffect, useMemo } from 'react'
import { generateSentimentHistory, analyzeSentiment } from '@/lib/mockAIData'

export function useSentimentAnalysis(symbol: string = 'BTC/USDT') {
  const [sentimentHistory, setSentimentHistory] = useState<Array<{
    date: string
    compound: number
    positive: number
    negative: number
    neutral: number
  }>>([])
  const [currentSentiment, setCurrentSentiment] = useState<{
    compound: number
    positive: number
    negative: number
    neutral: number
  } | null>(null)
  const [inputText, setInputText] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Charger l'historique
  useEffect(() => {
    setLoading(true)
    setError(null)

    setTimeout(() => {
      try {
        const data = generateSentimentHistory(100)
        setSentimentHistory(data.history)
        setCurrentSentiment(data.history[data.history.length - 1])
        setLoading(false)
      } catch (err) {
        setError('Erreur lors du chargement de l\'historique')
        setLoading(false)
      }
    }, 500)
  }, [symbol])

  // Analyser le texte saisi
  const analyzeText = () => {
    if (!inputText.trim()) return

    try {
      const result = analyzeSentiment(inputText)
      setCurrentSentiment(result)
    } catch (err) {
      setError('Erreur lors de l\'analyse')
    }
  }

  // Score moyen
  const averageSentiment = useMemo(() => {
    if (sentimentHistory.length === 0) return null

    const avg = sentimentHistory.reduce(
      (acc, s) => ({
        compound: acc.compound + s.compound,
        positive: acc.positive + s.positive,
        negative: acc.negative + s.negative,
        neutral: acc.neutral + s.neutral,
      }),
      { compound: 0, positive: 0, negative: 0, neutral: 0 }
    )

    return {
      compound: avg.compound / sentimentHistory.length,
      positive: avg.positive / sentimentHistory.length,
      negative: avg.negative / sentimentHistory.length,
      neutral: avg.neutral / sentimentHistory.length,
    }
  }, [sentimentHistory])

  return {
    sentimentHistory,
    currentSentiment,
    averageSentiment,
    inputText,
    setInputText,
    analyzeText,
    loading,
    error,
  }
}

