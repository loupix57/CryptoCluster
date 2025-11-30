'use client'

import { QTableHeatmap } from './QTableHeatmap'
import { RLActionsChart } from './RLActionsChart'
import { useRLAgent } from './useRLAgent'
import type { RLAgentProps } from './types'

/**
 * Composant Visualiseur d'Agent RL
 * 
 * Visualise l'état et l'apprentissage de l'agent de reinforcement learning
 */
export function RLAgent({ height = '100%' }: RLAgentProps) {
  const {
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
  } = useRLAgent()

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="text-center">
          <div className="mb-4 inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-cyan-500 border-r-transparent"></div>
          <p className="text-sm text-slate-400">Chargement des données RL...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-sm text-red-400">{error}</p>
      </div>
    )
  }

  return (
    <div className="relative h-full w-full overflow-hidden rounded-lg border border-slate-800 bg-slate-900/80">
      {/* État actuel et config */}
      <div className="absolute left-4 top-4 z-50">
        <div className="rounded-lg border border-slate-700 bg-slate-800/95 p-3 backdrop-blur-sm">
          <div className="mb-2">
            <p className="text-xs text-slate-400">État actuel</p>
            <p className="text-lg font-semibold text-cyan-400">{currentState}</p>
          </div>
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div>
              <p className="text-slate-400">Epsilon</p>
              <p className="text-white">{config.epsilon.toFixed(3)}</p>
            </div>
            <div>
              <p className="text-slate-400">Learning Rate</p>
              <p className="text-white">{config.learningRate.toFixed(3)}</p>
            </div>
            <div>
              <p className="text-slate-400">Récompense</p>
              <p className={`font-semibold ${totalReward >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                {totalReward.toFixed(2)}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Table Q */}
      <div className="mt-20 px-4">
        <div className="mb-2">
          <p className="text-sm font-semibold text-white">Table Q (Heatmap)</p>
        </div>
        <QTableHeatmap qTable={qTable} states={states} actions={actions} height="300px" />
      </div>

      {/* Graphique actions/récompenses */}
      <div className="mt-4 px-4">
        <div className="mb-2">
          <p className="text-sm font-semibold text-white">Historique Actions & Récompenses</p>
        </div>
        <RLActionsChart actionHistory={actionHistory} height="300px" />
      </div>
    </div>
  )
}

