'use client'

import { CandlestickChart } from '@/components/CandlestickChart'
import { IndicatorsPanel } from '@/components/IndicatorsPanel'
import { PricePrediction } from '@/components/PricePrediction'
import Link from 'next/link'
import { useParams } from 'next/navigation'

/**
 * Page Analytics pour une crypto spécifique
 * 
 * Assemble directement les composants analytics
 */
export default function CryptoAnalyticsPage() {
  const params = useParams()
  const symbol = (params.symbol as string).toUpperCase()
  const fullSymbol = `${symbol}/USDT`

  return (
    <div className="fixed inset-0 w-full h-full bg-slate-950">
      <nav className="absolute top-0 left-0 right-0 z-50 border-b border-slate-800 bg-slate-900/95 backdrop-blur-sm">
        <div className="flex items-center justify-between px-6 py-3">
          <div className="flex items-center gap-4">
            <Link
              href={`/crypto/${symbol}`}
              className="rounded-lg px-3 py-1.5 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              ← Retour
            </Link>
            <div className="h-6 w-px bg-slate-700" />
            <h1 className="text-xl font-semibold text-white">{fullSymbol} - Analytics</h1>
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
              href={`/crypto/${symbol}`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-blue-400 transition-colors hover:bg-slate-800"
            >
              Vue complète
            </Link>
          </div>
        </div>
      </nav>

      <div className="flex h-full flex-col pt-16">
        {/* Graphique Candlestick en pleine largeur en haut */}
        <div className="h-2/3">
          <CandlestickChart
            fullScreen={false}
            height="100%"
            symbol={fullSymbol}
            exchange="binance"
            timeframe="1h"
            showControls={false}
          />
        </div>

        {/* Panneaux en bas */}
        <div className="flex h-1/3 border-t border-slate-800">
          {/* Indicateurs */}
          <div className="flex-1">
            <IndicatorsPanel
              height="100%"
              symbol={fullSymbol}
              exchange="binance"
              showControls={false}
            />
          </div>

          {/* Prédiction */}
          <div className="w-96 border-l border-slate-800">
            <PricePrediction
              height="100%"
              symbol={fullSymbol}
              exchange="binance"
            />
          </div>
        </div>
      </div>
    </div>
  )
}
