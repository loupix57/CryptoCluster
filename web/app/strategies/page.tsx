/**
 * Page de gestion des stratégies
 * 
 * Permet de:
 * - Voir toutes les stratégies disponibles
 * - Activer/désactiver des stratégies
 * - Voir la performance de chaque stratégie
 * - Configurer les paramètres
 */

'use client'

import { useQuery } from '@tanstack/react-query'
import { getStrategies } from '@/lib/api/api'
import StrategiesList from '@/components/Strategies/StrategiesList'

export default function StrategiesPage() {
  // Récupérer les stratégies
  const { data: strategies, isLoading, refetch } = useQuery({
    queryKey: ['strategies'],
    queryFn: getStrategies,
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Stratégies de Trading</h1>
      </div>

      {isLoading ? (
        <div className="text-gray-400">Chargement des stratégies...</div>
      ) : (
        <StrategiesList strategies={strategies || []} onUpdate={refetch} />
      )}
    </div>
  )
}

