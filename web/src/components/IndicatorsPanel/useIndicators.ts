import { useState, useEffect, useCallback } from 'react'
import type { IndicatorHistory, IndicatorAlert } from './types'
import { generateMockIndicator } from '@/lib/mockIndicators'

// Configuration de l'API (à adapter selon ton setup)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const USE_MOCK_DATA = process.env.NEXT_PUBLIC_USE_MOCK_INDICATORS === 'true' || false

/**
 * Hook personnalisé pour gérer les indicateurs techniques
 * 
 * Fonctionnalités :
 * - Récupération des valeurs actuelles
 * - Récupération de l'historique
 * - Gestion des alertes
 * - Mise à jour périodique
 */
export function useIndicators(exchange: string, symbol: string) {
  const [indicators, setIndicators] = useState<Record<string, IndicatorHistory>>({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [alerts, setAlerts] = useState<IndicatorAlert[]>([])

  // Récupérer la dernière valeur d'un indicateur
  const fetchIndicator = useCallback(
    async (indicatorName: string) => {
      try {
        const response = await fetch(
          `${API_BASE_URL}/api/indicators/${exchange}/${symbol}/${indicatorName}`
        )
        if (!response.ok) {
          throw new Error(`Erreur ${response.status}`)
        }
        const data = await response.json()
        return data
      } catch (err) {
        console.error(`Erreur récupération ${indicatorName}:`, err)
        throw err
      }
    },
    [exchange, symbol]
  )

  // Récupérer l'historique d'un indicateur
  const fetchIndicatorHistory = useCallback(
    async (indicatorName: string, fromTimestamp?: number, toTimestamp?: number) => {
      // Utiliser des données mockées si configuré ou si l'API n'est pas disponible
      if (USE_MOCK_DATA) {
        const mockData = generateMockIndicator(indicatorName, 200, 42000)
        return {
          exchange_id: exchange,
          symbol: symbol,
          indicator_name: indicatorName,
          history: mockData,
          count: mockData.length,
        }
      }

      try {
        let url = `${API_BASE_URL}/api/indicators/${exchange}/${symbol}/${indicatorName}/history`
        const params = new URLSearchParams()
        if (fromTimestamp) params.append('from_timestamp_ms', fromTimestamp.toString())
        if (toTimestamp) params.append('to_timestamp_ms', toTimestamp.toString())
        if (params.toString()) url += `?${params.toString()}`

        const response = await fetch(url)
        if (!response.ok) {
          // Fallback sur données mockées en cas d'erreur
          console.warn(`API non disponible, utilisation de données mockées pour ${indicatorName}`)
          const mockData = generateMockIndicator(indicatorName, 200, 42000)
          return {
            exchange_id: exchange,
            symbol: symbol,
            indicator_name: indicatorName,
            history: mockData,
            count: mockData.length,
          }
        }
        const data: IndicatorHistory = await response.json()
        return data
      } catch (err) {
        // Fallback sur données mockées en cas d'erreur
        console.warn(`Erreur récupération historique ${indicatorName}, utilisation de données mockées:`, err)
        const mockData = generateMockIndicator(indicatorName, 200, 42000)
        return {
          exchange_id: exchange,
          symbol: symbol,
          indicator_name: indicatorName,
          history: mockData,
          count: mockData.length,
        }
      }
    },
    [exchange, symbol]
  )

  // Charger un indicateur avec son historique
  const loadIndicator = useCallback(
    async (indicatorName: string) => {
      setLoading(true)
      setError(null)
      try {
        const history = await fetchIndicatorHistory(indicatorName)
        setIndicators((prev) => ({
          ...prev,
          [indicatorName]: history,
        }))
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erreur inconnue')
      } finally {
        setLoading(false)
      }
    },
    [fetchIndicatorHistory]
  )

  // Charger plusieurs indicateurs
  const loadIndicators = useCallback(
    async (indicatorNames: string[]) => {
      setLoading(true)
      setError(null)
      try {
        const promises = indicatorNames.map((name) => fetchIndicatorHistory(name))
        const results = await Promise.allSettled(promises)
        
        const newIndicators: Record<string, IndicatorHistory> = {}
        results.forEach((result, index) => {
          if (result.status === 'fulfilled') {
            newIndicators[indicatorNames[index]] = result.value
          }
        })
        
        setIndicators((prev) => ({ ...prev, ...newIndicators }))
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erreur inconnue')
      } finally {
        setLoading(false)
      }
    },
    [fetchIndicatorHistory]
  )

  // Ajouter une alerte
  const addAlert = useCallback(
    (alert: Omit<IndicatorAlert, 'id' | 'triggered' | 'lastTriggered'>) => {
      const newAlert: IndicatorAlert = {
        ...alert,
        id: `${alert.indicator_name}_${alert.symbol}_${Date.now()}`,
        triggered: false,
      }
      setAlerts((prev) => [...prev, newAlert])
    },
    []
  )

  // Supprimer une alerte
  const removeAlert = useCallback((alertId: string) => {
    setAlerts((prev) => prev.filter((a) => a.id !== alertId))
  }, [])

  // Toggle alerte active/inactive
  const toggleAlert = useCallback((alertId: string) => {
    setAlerts((prev) =>
      prev.map((a) => (a.id === alertId ? { ...a, active: !a.active } : a))
    )
  }, [])

  // Vérifier les alertes
  const checkAlerts = useCallback(() => {
    setAlerts((prev) =>
      prev.map((alert) => {
        if (!alert.active) return alert

        const indicator = indicators[alert.indicator_name]
        if (!indicator || indicator.history.length === 0) return alert

        const latestValue = indicator.history[indicator.history.length - 1].value
        const shouldTrigger =
          (alert.condition === 'above' && latestValue > alert.threshold) ||
          (alert.condition === 'below' && latestValue < alert.threshold)

        if (shouldTrigger && !alert.triggered) {
          return {
            ...alert,
            triggered: true,
            lastTriggered: Date.now(),
          }
        }

        if (!shouldTrigger && alert.triggered) {
          return {
            ...alert,
            triggered: false,
          }
        }

        return alert
      })
    )
  }, [indicators])

  // Vérifier les alertes quand les indicateurs changent
  useEffect(() => {
    checkAlerts()
  }, [indicators, checkAlerts])

  // Mise à jour périodique (toutes les 30 secondes)
  useEffect(() => {
    const interval = setInterval(() => {
      const indicatorNames = Object.keys(indicators)
      if (indicatorNames.length > 0) {
        loadIndicators(indicatorNames)
      }
    }, 30000)

    return () => clearInterval(interval)
  }, [indicators, loadIndicators])

  return {
    indicators,
    loading,
    error,
    alerts,
    loadIndicator,
    loadIndicators,
    addAlert,
    removeAlert,
    toggleAlert,
    refresh: () => {
      const indicatorNames = Object.keys(indicators)
      if (indicatorNames.length > 0) {
        loadIndicators(indicatorNames)
      }
    },
  }
}

