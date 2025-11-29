'use client'

import { CandlestickChart } from '@/components/CandlestickChart'

/**
 * Page avec graphique candlestick et contrôles intégrés
 * 
 * Tous les contrôles sont maintenant intégrés directement dans le composant :
 * - Boutons de symboles rapides (en haut à gauche)
 * - Menu d'options (en haut à droite)
 * - Boutons de timeframe (en bas)
 * - Animations fluides lors des changements
 */
export default function CandlestickPage() {
  return (
    <div className="min-h-screen w-full bg-slate-950 p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* En-tête */}
        <header className="space-y-2">
          <h1 className="text-3xl font-bold text-white">Graphique Candlestick avec Contrôles Intégrés</h1>
          <p className="text-slate-400">
            Tous les contrôles sont intégrés directement dans le graphique. Utilisez les boutons pour changer le symbole, 
            l'exchange, le timeframe, et accéder aux options.
          </p>
        </header>

        {/* Graphique avec contrôles intégrés */}
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
          <CandlestickChart
            fullScreen={false}
            height="700px"
            symbol="BTC/USDT"
            exchange="Binance"
            timeframe="1m"
            showInfo={true}
            showTooltip={true}
          />
        </div>

        {/* Instructions */}
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-lg font-semibold text-white">Comment utiliser les contrôles :</h2>
          <ul className="space-y-2 text-sm text-slate-400">
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Boutons de symboles</strong> (en haut à gauche) : Cliquez pour changer rapidement de crypto
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Menu d'options</strong> (en haut à droite) : Cliquez sur les trois points pour accéder aux options (exchange, afficher/masquer les infos, reset zoom, plein écran)
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Boutons de timeframe</strong> (en bas) : Cliquez pour changer la période (1m, 5m, 15m, 1h, 4h, 1d)
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Animations</strong> : Les changements sont animés avec un indicateur de chargement
              </span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  )
}

