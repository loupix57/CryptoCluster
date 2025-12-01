'use client'

import Link from 'next/link'

/**
 * Page d'accueil - Liste des cryptomonnaies
 * 
 * Affiche toutes les cryptos disponibles avec accès direct à leurs pages d'analyse
 */
export default function Home() {
  const cryptos = [
    { symbol: 'BTC', name: 'Bitcoin', color: '#f59e0b', icon: '₿', description: 'La première et plus grande cryptomonnaie' },
    { symbol: 'ETH', name: 'Ethereum', color: '#627eea', icon: 'Ξ', description: 'Plateforme de contrats intelligents' },
    { symbol: 'BNB', name: 'Binance Coin', color: '#f3ba2f', icon: 'BNB', description: 'Token natif de Binance' },
    { symbol: 'SOL', name: 'Solana', color: '#14f195', icon: '◎', description: 'Blockchain haute performance' },
    { symbol: 'XRP', name: 'Ripple', color: '#23292f', icon: 'XRP', description: 'Réseau de paiement global' },
    { symbol: 'ADA', name: 'Cardano', color: '#0033ad', icon: 'ADA', description: 'Plateforme blockchain de recherche' },
    { symbol: 'DOGE', name: 'Dogecoin', color: '#c2a633', icon: 'DOGE', description: 'Cryptomonnaie communautaire' },
    { symbol: 'MATIC', name: 'Polygon', color: '#8247e5', icon: 'MATIC', description: 'Solution de scaling Ethereum' },
    { symbol: 'DOT', name: 'Polkadot', color: '#e6007a', icon: 'DOT', description: 'Réseau multi-blockchain' },
    { symbol: 'LINK', name: 'Chainlink', color: '#375bd2', icon: 'LINK', description: 'Oracle décentralisé' },
    { symbol: 'AVAX', name: 'Avalanche', color: '#e84142', icon: 'AVAX', description: 'Plateforme DeFi rapide' },
    { symbol: 'UNI', name: 'Uniswap', color: '#ff007a', icon: 'UNI', description: 'Exchange décentralisé' },
  ]

  return (
    <div className="min-h-screen w-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950">
      {/* Navigation en haut */}
      <nav className="border-b border-slate-800 bg-slate-900/95 backdrop-blur-sm">
        <div className="mx-auto max-w-7xl px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-6">
              <h1 className="text-2xl font-bold text-white">CryptoCluster</h1>
              <div className="h-6 w-px bg-slate-700" />
              <span className="text-sm text-slate-400">Plateforme d'analyse de trading</span>
            </div>

            <div className="flex items-center gap-3">
              <Link
                href="/trading"
                className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
              >
                Trading
              </Link>
              <Link
                href="/ai"
                className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
              >
                AI
              </Link>
              <Link
                href="/analytics"
                className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
              >
                Analytics
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Contenu principal */}
      <div className="mx-auto max-w-7xl px-6 py-8">
        {/* En-tête */}
        <header className="mb-8">
          <h2 className="mb-2 text-4xl font-semibold text-white">Cryptomonnaies</h2>
          <p className="text-base text-slate-300">
            Sélectionnez une crypto pour accéder à son analyse complète avec graphiques, indicateurs techniques et outils AI
          </p>
        </header>

        {/* Grille de cryptos */}
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {cryptos.map((crypto) => (
            <Link
              key={crypto.symbol}
              href={`/crypto/${crypto.symbol}`}
              className="group relative overflow-hidden rounded-xl border border-slate-800 bg-slate-900/50 p-6 transition-all hover:border-slate-700 hover:bg-slate-900/80 hover:shadow-xl hover:shadow-slate-900/50"
            >
              {/* Gradient de fond avec couleur de la crypto */}
              <div
                className="absolute inset-0 opacity-10 transition-opacity group-hover:opacity-20"
                style={{ background: `linear-gradient(135deg, ${crypto.color} 0%, transparent 100%)` }}
              />

              <div className="relative">
                {/* En-tête de la carte */}
                <div className="mb-4 flex items-center gap-3">
                  <div
                    className="flex h-14 w-14 items-center justify-center rounded-full text-2xl font-bold transition-transform group-hover:scale-110"
                    style={{ backgroundColor: `${crypto.color}20`, color: crypto.color }}
                  >
                    {crypto.icon}
                  </div>
                  <div className="flex-1">
                    <h3 className="text-xl font-semibold text-white">{crypto.name}</h3>
                    <p className="text-sm font-mono text-slate-400">{crypto.symbol}/USDT</p>
                  </div>
                </div>

                {/* Description */}
                <p className="mb-4 text-sm text-slate-400">{crypto.description}</p>

                {/* Actions */}
                <div className="flex items-center gap-2 text-sm text-slate-400">
                  <svg className="h-4 w-4 transition-transform group-hover:translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                    />
                  </svg>
                  <span className="transition-colors group-hover:text-slate-300">Voir l'analyse complète</span>
                  <svg className="ml-auto h-4 w-4 transition-transform group-hover:translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 7l5 5m0 0l-5 5m5-5H6"
                    />
                  </svg>
                </div>
              </div>
            </Link>
          ))}
        </div>

        {/* Section d'information */}
        <div className="mt-12 rounded-xl border border-slate-800 bg-slate-900/50 p-6">
          <h3 className="mb-4 text-xl font-semibold text-white">Fonctionnalités disponibles</h3>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-blue-600/20 p-2">
                <svg className="h-5 w-5 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
              </div>
              <div>
                <h4 className="mb-1 font-semibold text-white">Graphiques & Indicateurs</h4>
                <p className="text-sm text-slate-400">Graphiques candlestick et indicateurs techniques en temps réel</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-purple-600/20 p-2">
                <svg className="h-5 w-5 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </div>
              <div>
                <h4 className="mb-1 font-semibold text-white">Intelligence Artificielle</h4>
                <p className="text-sm text-slate-400">Prédictions de prix, détection d'anomalies et analyse de sentiment</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-green-600/20 p-2">
                <svg className="h-5 w-5 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <h4 className="mb-1 font-semibold text-white">Stratégies de Trading</h4>
                <p className="text-sm text-slate-400">Gestion et configuration de stratégies automatisées</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
