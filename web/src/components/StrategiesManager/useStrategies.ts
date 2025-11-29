import { useState, useEffect, useCallback } from 'react'
import type { StrategyInfo, StrategyPerformance } from './types'

// Configuration de l'API
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

/**
 * Hook personnalisé pour gérer les stratégies
 * 
 * Fonctionnalités :
 * - Récupération de la liste des stratégies
 * - Activation/désactivation
 * - Configuration des paramètres
 * - Récupération des statistiques
 */
export function useStrategies() {
  const [strategies, setStrategies] = useState<StrategyInfo[]>([])
  const [performances, setPerformances] = useState<Record<string, StrategyPerformance>>({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Récupérer la liste des stratégies
  const fetchStrategies = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`${API_BASE_URL}/api/strategies`)
      if (!response.ok) {
        throw new Error(`Erreur ${response.status}`)
      }
      const data: StrategyInfo[] = await response.json()
      setStrategies(data)
    } catch (err) {
      console.error('Erreur récupération stratégies:', err)
      // Fallback sur données mockées
      const mockStrategies: StrategyInfo[] = [
        {
          name: 'engulfing',
          description: 'Détecte les patterns de chandelles englobantes',
          params: { min_body_ratio: 0.6, min_engulfing_ratio: 1.2 },
          active: false,
        },
        {
          name: 'hammer_shooting_star',
          description: 'Détecte les patterns de marteau et étoile filante',
          params: { min_body_ratio: 0.3, min_shadow_ratio: 2.0 },
          active: false,
        },
        {
          name: 'three_soldiers_crows',
          description: 'Détecte les patterns de trois soldiers ou trois corbeaux',
          params: { min_body_ratio: 0.7, min_continuation_ratio: 0.8 },
          active: false,
        },
      ]
      setStrategies(mockStrategies)
    } finally {
      setLoading(false)
    }
  }, [])

  // Récupérer les détails d'une stratégie
  const fetchStrategy = useCallback(async (strategyName: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/strategies/${strategyName}`)
      if (!response.ok) {
        throw new Error(`Erreur ${response.status}`)
      }
      const data: StrategyInfo = await response.json()
      return data
    } catch (err) {
      console.error(`Erreur récupération stratégie ${strategyName}:`, err)
      throw err
    }
  }, [])

  // Activer/désactiver une stratégie
  const toggleStrategy = useCallback(
    async (strategyName: string) => {
      setStrategies((prev) =>
        prev.map((s) => (s.name === strategyName ? { ...s, active: !s.active } : s))
      )
      // TODO: Appel API pour activer/désactiver
    },
    []
  )

  // Mettre à jour les paramètres d'une stratégie
  const updateStrategyParams = useCallback(
    async (strategyName: string, params: Record<string, any>) => {
      setStrategies((prev) =>
        prev.map((s) => (s.name === strategyName ? { ...s, params } : s))
      )
      // TODO: Appel API pour sauvegarder les paramètres
    },
    []
  )

  // Récupérer les performances d'une stratégie
  const fetchPerformance = useCallback(async (strategyName: string) => {
    try {
      // TODO: Implémenter l'endpoint de performance
      // Pour l'instant, on génère des données mockées
      const mockPerformance: StrategyPerformance = {
        strategy_name: strategyName,
        total_trades: Math.floor(Math.random() * 100) + 10,
        winning_trades: Math.floor(Math.random() * 50) + 5,
        losing_trades: Math.floor(Math.random() * 30) + 2,
        win_rate: Math.random() * 0.3 + 0.5, // Entre 50% et 80%
        total_pnl: (Math.random() - 0.3) * 10000, // Entre -3000 et 7000
        total_pnl_percent: (Math.random() - 0.3) * 20, // Entre -6% et 14%
      }
      setPerformances((prev) => ({
        ...prev,
        [strategyName]: mockPerformance,
      }))
      return mockPerformance
    } catch (err) {
      console.error(`Erreur récupération performance ${strategyName}:`, err)
      throw err
    }
  }, [])

  // Charger les stratégies au montage
  useEffect(() => {
    fetchStrategies()
  }, [fetchStrategies])

  // Charger les performances pour les stratégies actives
  useEffect(() => {
    strategies
      .filter((s) => s.active)
      .forEach((s) => {
        if (!performances[s.name]) {
          fetchPerformance(s.name)
        }
      })
  }, [strategies, performances, fetchPerformance])

  return {
    strategies,
    performances,
    loading,
    error,
    fetchStrategies,
    fetchStrategy,
    toggleStrategy,
    updateStrategyParams,
    fetchPerformance,
    refresh: fetchStrategies,
  }
}

