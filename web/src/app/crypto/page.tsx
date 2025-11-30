'use client'

import Link from 'next/link'

/**
 * Page de sélection des cryptos
 * 
 * Liste toutes les cryptos disponibles avec liens vers leurs analyses complètes
 */
export default function CryptoPage() {
  const cryptos = [
    { symbol: 'BTC', name: 'Bitcoin', color: '#f59e0b', icon: '₿' },
    { symbol: 'ETH', name: 'Ethereum', color: '#627eea', icon: 'Ξ' },
    { symbol: 'BNB', name: 'Binance Coin', color: '#f3ba2f', icon: 'BNB' },
    { symbol: 'SOL', name: 'Solana', color: '#14f195', icon: '◎' },
    { symbol: 'XRP', name: 'Ripple', color: '#23292f', icon: 'XRP' },
    { symbol: 'ADA', name: 'Cardano', color: '#0033ad', icon: 'ADA' },
    { symbol: 'DOGE', name: 'Dogecoin', color: '#c2a633', icon: 'DOGE' },
    { symbol: 'MATIC', name: 'Polygon', color: '#8247e5', icon: 'MATIC' },
  ]

  return (
    <div className="min-h-screen w-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-6">
      <div className="mx-auto max-w-7xl">
        <header className="mb-8">
          <h1 className="mb-2 text-4xl font-semibold text-white">Analyse de Cryptomonnaies</h1>
          <p className="text-base text-slate-300">
            Sélectionnez une crypto pour accéder à son analyse complète avec tous les outils
          </p>
        </header>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {cryptos.map((crypto) => (
            <Link
              key={crypto.symbol}
              href={`/crypto/${crypto.symbol}`}
              className="group relative overflow-hidden rounded-xl border border-slate-800 bg-slate-900/50 p-6 transition-all hover:border-slate-700 hover:bg-slate-900/80 hover:shadow-xl"
            >
              {/* Gradient de fond avec couleur de la crypto */}
              <div
                className="absolute inset-0 opacity-10 transition-opacity group-hover:opacity-20"
                style={{ background: `linear-gradient(135deg, ${crypto.color} 0%, transparent 100%)` }}
              />

              <div className="relative">
                <div className="mb-4 flex items-center gap-3">
                  <div
                    className="flex h-12 w-12 items-center justify-center rounded-full text-2xl font-bold"
                    style={{ backgroundColor: `${crypto.color}20`, color: crypto.color }}
                  >
                    {crypto.icon}
                  </div>
                  <div>
                    <h2 className="text-xl font-semibold text-white">{crypto.name}</h2>
                    <p className="text-sm text-slate-400">{crypto.symbol}/USDT</p>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center gap-2 text-sm text-slate-400">
                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                      />
                    </svg>
                    <span>Analyse complète</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-slate-400">
                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M13 7l5 5m0 0l-5 5m5-5H6"
                      />
                    </svg>
                    <span>Voir l'analyse</span>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  )
}

