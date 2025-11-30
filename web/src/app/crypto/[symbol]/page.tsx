'use client'

import { CandlestickChart } from '@/components/CandlestickChart'
import { IndicatorsPanel } from '@/components/IndicatorsPanel'
import { StrategiesManager } from '@/components/StrategiesManager'
import Link from 'next/link'
import { useParams } from 'next/navigation'

/**
 * Page d'analyse complète d'une crypto
 * 
 * Assemble directement les composants sans passer par le Dashboard
 */
export default function CryptoAnalysisPage() {
  const params = useParams()
  const symbol = (params.symbol as string).toUpperCase()
  const fullSymbol = `${symbol}/USDT`

  return (
    <div className="fixed inset-0 w-full h-full bg-slate-950">
      {/* Navigation en haut */}
      <nav className="absolute top-0 left-0 right-0 z-50 border-b border-slate-800 bg-slate-900/95 backdrop-blur-sm">
        <div className="flex items-center justify-between px-6 py-3">
          <div className="flex items-center gap-4">
            <Link
              href="/crypto"
              className="rounded-lg px-3 py-1.5 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              ← Retour
            </Link>
            <div className="h-6 w-px bg-slate-700" />
            <h1 className="text-xl font-semibold text-white">{fullSymbol}</h1>
            <span className="rounded-full bg-blue-600/20 px-3 py-1 text-xs font-semibold text-blue-400">
              Analyse complète
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href={`/crypto/${symbol}/trading`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              Trading
            </Link>
            <Link
              href={`/crypto/${symbol}/ai`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              AI
            </Link>
            <Link
              href={`/crypto/${symbol}/analytics`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              Analytics
            </Link>
          </div>
        </div>
      </nav>

      {/* Contenu avec marge pour la navigation */}
      <div className="flex h-full pt-16">
        {/* Graphique Candlestick en pleine largeur */}
        <div className="flex-1">
          <CandlestickChart
            fullScreen={false}
            height="100%"
            symbol={fullSymbol}
            exchange="binance"
            timeframe="1m"
            showControls={false}
          />
        </div>

        {/* Panneau d'indicateurs à droite */}
        <div className="w-96 border-l border-slate-800">
          <IndicatorsPanel
            height="100%"
            symbol={fullSymbol}
            exchange="binance"
            showControls={false}
          />
        </div>
      </div>
    </div>
  )
}
