/**
 * Page d'accueil - Dashboard
 * 
 * Affiche une vue d'ensemble du système de trading:
 * - Signaux récents
 * - Performance globale
 * - État des stratégies
 * - Prix en temps réel
 */

'use client'

import { useQuery } from '@tanstack/react-query'
import { getSignals, getStrategies } from '@/lib/api/api'
import SignalsList from '@/components/Signals/SignalsList'
import StrategiesOverview from '@/components/Strategies/StrategiesOverview'
import PriceTicker from '@/components/Dashboard/PriceTicker'

export default function HomePage() {
  // Récupérer les signaux récents
  const { data: signals, isLoading: signalsLoading } = useQuery({
    queryKey: ['signals', 'latest'],
    queryFn: () => getSignals({ limit: 10 }),
    refetchInterval: 5000, // Rafraîchir toutes les 5 secondes
  })

  // Récupérer les stratégies
  const { data: strategies, isLoading: strategiesLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: getStrategies,
  })

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Dashboard</h1>

      {/* Prix en temps réel */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <PriceTicker exchange="binance" symbol="BTC/USDT" />
        <PriceTicker exchange="binance" symbol="ETH/USDT" />
        <PriceTicker exchange="binance" symbol="BNB/USDT" />
      </div>

      {/* Vue d'ensemble des stratégies */}
      <div className="bg-trading-card rounded-lg p-6">
        <h2 className="text-xl font-semibold mb-4">Stratégies</h2>
        {strategiesLoading ? (
          <div className="text-gray-400">Chargement...</div>
        ) : (
          <StrategiesOverview strategies={strategies || []} />
        )}
      </div>

      {/* Signaux récents */}
      <div className="bg-trading-card rounded-lg p-6">
        <h2 className="text-xl font-semibold mb-4">Signaux récents</h2>
        {signalsLoading ? (
          <div className="text-gray-400">Chargement...</div>
        ) : (
          <SignalsList signals={signals || []} />
        )}
      </div>
    </div>
  )
}

