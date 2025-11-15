/**
 * Liste des stratégies avec gestion
 * 
 * Permet de voir toutes les stratégies et leur état
 */

'use client'

import { Strategy } from '@/lib/api/api'

interface StrategiesListProps {
  strategies: Strategy[]
  onUpdate?: () => void
}

export default function StrategiesList({ strategies, onUpdate }: StrategiesListProps) {
  if (strategies.length === 0) {
    return <div className="text-gray-400">Aucune stratégie disponible</div>
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {strategies.map((strategy) => (
        <div
          key={strategy.name}
          className="bg-trading-card rounded-lg p-6 border border-gray-700"
        >
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold capitalize">
              {strategy.name.replace(/_/g, ' ')}
            </h3>
            <span
              className={`px-2 py-1 rounded text-xs ${
                strategy.active
                  ? 'bg-trading-green text-white'
                  : 'bg-gray-600 text-white'
              }`}
            >
              {strategy.active ? 'Active' : 'Inactive'}
            </span>
          </div>

          {strategy.description && (
            <p className="text-sm text-gray-400 mb-4">{strategy.description}</p>
          )}

          {strategy.params && Object.keys(strategy.params).length > 0 && (
            <div className="mb-4">
              <div className="text-sm font-medium mb-2">Paramètres:</div>
              <div className="text-xs text-gray-400">
                {JSON.stringify(strategy.params, null, 2)}
              </div>
            </div>
          )}

          <button
            className={`w-full py-2 rounded ${
              strategy.active
                ? 'bg-red-600 hover:bg-red-700'
                : 'bg-trading-green hover:bg-green-600'
            } transition`}
            onClick={() => {
              // TODO: Implémenter l'activation/désactivation
              console.log('Toggle strategy:', strategy.name)
            }}
          >
            {strategy.active ? 'Désactiver' : 'Activer'}
          </button>
        </div>
      ))}
    </div>
  )
}

