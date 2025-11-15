/**
 * Vue d'ensemble des stratégies
 * 
 * Affiche un résumé des stratégies actives/inactives
 */

'use client'

import { Strategy } from '@/lib/api/api'

interface StrategiesOverviewProps {
  strategies: Strategy[]
}

export default function StrategiesOverview({ strategies }: StrategiesOverviewProps) {
  const activeCount = strategies.filter((s) => s.active).length
  const totalCount = strategies.length

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div className="bg-gray-800 rounded-lg p-4">
        <div className="text-sm text-gray-400">Total</div>
        <div className="text-2xl font-bold">{totalCount}</div>
      </div>
      <div className="bg-gray-800 rounded-lg p-4">
        <div className="text-sm text-gray-400">Actives</div>
        <div className="text-2xl font-bold text-trading-green">{activeCount}</div>
      </div>
      <div className="bg-gray-800 rounded-lg p-4">
        <div className="text-sm text-gray-400">Inactives</div>
        <div className="text-2xl font-bold text-gray-500">
          {totalCount - activeCount}
        </div>
      </div>
      <div className="bg-gray-800 rounded-lg p-4">
        <div className="text-sm text-gray-400">Taux d'activation</div>
        <div className="text-2xl font-bold">
          {totalCount > 0 ? ((activeCount / totalCount) * 100).toFixed(0) : 0}%
        </div>
      </div>
    </div>
  )
}

