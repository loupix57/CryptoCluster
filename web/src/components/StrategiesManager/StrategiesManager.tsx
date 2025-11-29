'use client'

import { useStrategies } from './useStrategies'
import { StrategyCard } from './StrategyCard'
import { StrategiesControls } from './StrategiesControls'
import type { StrategiesManagerProps } from './types'

/**
 * Composant principal du gestionnaire de stratégies
 * 
 * Fonctionnalités :
 * - Liste des stratégies disponibles
 * - Activation/désactivation
 * - Configuration des paramètres
 * - Statistiques de performance
 */
export function StrategiesManager({ height = 'auto', className = '' }: StrategiesManagerProps) {
  const {
    strategies,
    performances,
    loading,
    error,
    toggleStrategy,
    updateStrategyParams,
    fetchPerformance,
    refresh,
  } = useStrategies()

  return (
    <div className={`relative w-full space-y-6 rounded-lg border border-slate-800 bg-slate-950 p-6 ${className}`} style={{ height }}>
      {/* Contrôles interactifs intégrés */}
      <StrategiesControls
        strategies={strategies}
        onRefresh={refresh}
        activeCount={strategies.filter((s) => s.active).length}
      />

      {/* En-tête */}
      <div className="space-y-2 pt-16">
        <h2 className="text-2xl font-bold text-white">Gestionnaire de Stratégies</h2>
        <p className="text-sm text-slate-400">
          Gérez vos stratégies de trading : activez, configurez et suivez leurs performances
        </p>
      </div>

      {/* État de chargement */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-500 border-t-transparent"></div>
            <span className="text-sm text-slate-400">Chargement des stratégies...</span>
          </div>
        </div>
      )}

      {/* Erreur */}
      {error && (
        <div className="rounded-lg border border-red-500/50 bg-red-500/10 p-4">
          <p className="text-sm text-red-400">Erreur: {error}</p>
        </div>
      )}

      {/* Liste des stratégies */}
      {!loading && !error && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {strategies.map((strategy) => (
            <StrategyCard
              key={strategy.name}
              strategy={strategy}
              performance={performances[strategy.name]}
              onToggle={toggleStrategy}
              onUpdateParams={updateStrategyParams}
            />
          ))}
        </div>
      )}

      {/* Message si aucune stratégie */}
      {!loading && !error && strategies.length === 0 && (
        <div className="flex items-center justify-center py-12">
          <p className="text-slate-400">Aucune stratégie disponible</p>
        </div>
      )}
    </div>
  )
}

