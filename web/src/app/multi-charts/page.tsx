import { FullScreenChart } from '@/components/FullScreenChart'

/**
 * Page Multi-Charts
 * 
 * Affiche plusieurs graphiques de trading côte à côte dans différentes configurations.
 * Permet de comparer différents actifs ou timeframes simultanément.
 */
export default function MultiChartsPage() {
  return (
    <div className="min-h-screen w-full bg-slate-950 p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* En-tête */}
        <header className="space-y-2">
          <h1 className="text-3xl font-bold text-white">Multi-Charts Trading</h1>
          <p className="text-slate-400">
            Comparaison de plusieurs graphiques de trading en temps réel
          </p>
        </header>

        {/* Grille 2 colonnes */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* Graphique 1 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">BTC/USDT - 1m</h2>
              <span className="text-xs text-slate-500">Graphique principal</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
              <FullScreenChart fullScreen={false} height="500px" startPrice={42000} symbol="BTC/USDT" />
            </div>
          </div>

          {/* Graphique 2 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">BTC/USDT - 5m</h2>
              <span className="text-xs text-slate-500">Vue 5 minutes</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
              <FullScreenChart fullScreen={false} height="500px" startPrice={41800} symbol="BTC/USDT" />
            </div>
          </div>
        </div>

        {/* Grille 3 colonnes */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {/* Graphique 3 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">ETH/USDT</h2>
              <span className="text-xs text-slate-500">1m</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
              <FullScreenChart fullScreen={false} height="400px" startPrice={2800} symbol="ETH/USDT" />
            </div>
          </div>

          {/* Graphique 4 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">BNB/USDT</h2>
              <span className="text-xs text-slate-500">1m</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
              <FullScreenChart fullScreen={false} height="400px" startPrice={650} symbol="BNB/USDT" />
            </div>
          </div>

          {/* Graphique 5 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">SOL/USDT</h2>
              <span className="text-xs text-slate-500">1m</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
              <FullScreenChart fullScreen={false} height="400px" startPrice={150} symbol="SOL/USDT" />
            </div>
          </div>
        </div>

        {/* Graphique large en bas */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">BTC/USDT - Vue d'ensemble</h2>
            <span className="text-xs text-slate-500">Analyse complète</span>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900 p-2">
            <FullScreenChart fullScreen={false} height="600px" startPrice={42500} symbol="BTC/USDT" />
          </div>
        </div>
      </div>
    </div>
  )
}

