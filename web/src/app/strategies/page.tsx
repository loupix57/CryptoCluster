'use client'

import { StrategiesManager } from '@/components/StrategiesManager'

/**
 * Page de gestion des stratégies de trading
 */
export default function StrategiesPage() {
  return (
    <div className="min-h-screen w-full bg-slate-950 p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* En-tête */}
        <header className="space-y-2">
          <h1 className="text-3xl font-bold text-white">Gestionnaire de Stratégies</h1>
          <p className="text-slate-400">
            Gérez vos stratégies de trading : activez, configurez les paramètres et suivez leurs performances
          </p>
        </header>

        {/* Gestionnaire de stratégies */}
        <StrategiesManager height="auto" />

        {/* Instructions */}
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-lg font-semibold text-white">Comment utiliser :</h2>
          <ul className="space-y-2 text-sm text-slate-400">
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Activer une stratégie</strong> : Cliquez sur le bouton "Activer" pour
                démarrer une stratégie
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Configurer les paramètres</strong> : Cliquez sur "Configurer" pour
                ajuster les paramètres d'une stratégie
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Suivre les performances</strong> : Les statistiques (win rate, PnL)
                s'affichent automatiquement pour les stratégies actives
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Actualiser</strong> : Utilisez le menu en haut à droite pour
                actualiser les données
              </span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  )
}

