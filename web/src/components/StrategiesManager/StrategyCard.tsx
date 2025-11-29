'use client'

import { useState } from 'react'
import type { StrategyInfo, StrategyPerformance } from './types'
import { STRATEGY_CONFIGS } from './strategyConfigs'
import { StrategyConfigModal } from './StrategyConfigModal'

interface StrategyCardProps {
  strategy: StrategyInfo
  performance?: StrategyPerformance
  onToggle: (strategyName: string) => void
  onUpdateParams: (strategyName: string, params: Record<string, any>) => void
}

/**
 * Carte d'affichage d'une stratégie
 */
export function StrategyCard({ strategy, performance, onToggle, onUpdateParams }: StrategyCardProps) {
  const [isConfigOpen, setIsConfigOpen] = useState(false)
  const config = STRATEGY_CONFIGS[strategy.name]

  if (!config) {
    return null
  }

  const winRate = performance ? performance.win_rate * 100 : 0
  const pnl = performance?.total_pnl || 0
  const pnlPercent = performance?.total_pnl_percent || 0

  return (
    <>
      <div
        className={`
          rounded-lg border p-4 transition-all
          ${
            strategy.active
              ? 'border-blue-500 bg-blue-500/10'
              : 'border-slate-700 bg-slate-800/50'
          }
        `}
      >
        {/* En-tête */}
        <div className="mb-4 flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <div
                className="h-3 w-3 rounded-full"
                style={{ backgroundColor: config.color }}
              ></div>
              <h3 className="text-lg font-bold text-white">{config.label}</h3>
              <span
                className={`
                  rounded-full px-2 py-0.5 text-xs font-semibold
                  ${
                    strategy.active
                      ? 'bg-green-500/20 text-green-400'
                      : 'bg-slate-700 text-slate-400'
                  }
                `}
              >
                {strategy.active ? 'ACTIVE' : 'INACTIVE'}
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-400">{config.description}</p>
          </div>
        </div>

        {/* Statistiques de performance */}
        {performance && strategy.active && (
          <div className="mb-4 grid grid-cols-2 gap-4 rounded-lg bg-slate-900/50 p-3">
            <div>
              <p className="text-xs text-slate-400">Win Rate</p>
              <p className="text-lg font-bold text-white">{winRate.toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Total Trades</p>
              <p className="text-lg font-bold text-white">{performance.total_trades}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">PnL</p>
              <p
                className={`text-lg font-bold ${pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}
              >
                {pnl >= 0 ? '+' : ''}
                {pnl.toFixed(2)} USDT
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-400">PnL %</p>
              <p
                className={`text-lg font-bold ${pnlPercent >= 0 ? 'text-green-400' : 'text-red-400'}`}
              >
                {pnlPercent >= 0 ? '+' : ''}
                {pnlPercent.toFixed(2)}%
              </p>
            </div>
          </div>
        )}

        {/* Paramètres actuels */}
        {strategy.params && Object.keys(strategy.params).length > 0 && (
          <div className="mb-4">
            <p className="mb-2 text-xs font-semibold text-slate-400">Paramètres actuels</p>
            <div className="space-y-1">
              {Object.entries(strategy.params).map(([key, value]) => {
                const paramConfig = config.params.find((p) => p.name === key)
                return (
                  <div key={key} className="flex justify-between text-xs">
                    <span className="text-slate-400">
                      {paramConfig?.label || key}:
                    </span>
                    <span className="font-medium text-white">{String(value)}</span>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-2">
          <button
            onClick={() => onToggle(strategy.name)}
            className={`
              flex-1 rounded-lg px-4 py-2 text-sm font-semibold transition-colors
              ${
                strategy.active
                  ? 'bg-red-600 text-white hover:bg-red-700'
                  : 'bg-green-600 text-white hover:bg-green-700'
              }
            `}
          >
            {strategy.active ? 'Désactiver' : 'Activer'}
          </button>
          <button
            onClick={() => setIsConfigOpen(true)}
            className="rounded-lg border border-slate-600 bg-slate-800 px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-700 hover:text-white"
          >
            Configurer
          </button>
        </div>
      </div>

      {/* Modal de configuration */}
      {isConfigOpen && (
        <StrategyConfigModal
          strategy={strategy}
          config={config}
          onClose={() => setIsConfigOpen(false)}
          onSave={(params) => {
            onUpdateParams(strategy.name, params)
            setIsConfigOpen(false)
          }}
        />
      )}
    </>
  )
}

