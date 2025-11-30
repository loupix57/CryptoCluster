'use client'

import { useState, useEffect } from 'react'
import { generateRLData } from '@/lib/mockAIData'

export function useRLAgent() {
  const [qTable, setQTable] = useState<Record<string, Record<string, number>>>({})
  const [actionHistory, setActionHistory] = useState<Array<{
    date: string
    state: string
    action: string
    reward: number
    qValue: number
  }>>([])
  const [currentState, setCurrentState] = useState('')
  const [config, setConfig] = useState({ epsilon: 0.1, learningRate: 0.01, discountFactor: 0.95 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    setError(null)

    setTimeout(() => {
      try {
        const data = generateRLData()
        setQTable(data.qTable)
        setActionHistory(data.actionHistory)
        setCurrentState(data.currentState)
        setConfig({
          epsilon: data.epsilon,
          learningRate: data.learningRate,
          discountFactor: 0.95,
        })
        setLoading(false)
      } catch (err) {
        setError('Erreur lors du chargement des données RL')
        setLoading(false)
      }
    }, 500)
  }, [])

  const totalReward = actionHistory.reduce((sum, a) => sum + a.reward, 0)
  const states = Object.keys(qTable)
  const actions = states.length > 0 ? Object.keys(qTable[states[0]]) : []

  return {
    qTable,
    actionHistory,
    currentState,
    config,
    setConfig,
    states,
    actions,
    totalReward,
    loading,
    error,
  }
}

