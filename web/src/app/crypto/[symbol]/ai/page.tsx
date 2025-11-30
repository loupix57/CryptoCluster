'use client'

import { PricePrediction } from '@/components/PricePrediction'
import { AnomalyDetection } from '@/components/AnomalyDetection'
import { SentimentAnalysis } from '@/components/SentimentAnalysis'
import { RLAgent } from '@/components/RLAgent'
import Link from 'next/link'
import { useParams } from 'next/navigation'

/**
 * Page AI pour une crypto spécifique
 * 
 * Assemble directement les composants AI
 */
export default function CryptoAIPage() {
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
            <h1 className="text-xl font-semibold text-white">{fullSymbol} - Intelligence Artificielle</h1>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href={`/crypto/${symbol}/trading`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-800 hover:text-white"
            >
              Trading
            </Link>
            <Link
              href={`/crypto/${symbol}`}
              className="rounded-lg px-4 py-2 text-sm font-semibold text-blue-400 transition-colors hover:bg-slate-800"
            >
              Vue complète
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

      <div className="grid h-full grid-cols-2 grid-rows-2 gap-4 p-4 pt-20">
        {/* Prédiction de Prix ML */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/50">
          <PricePrediction
            height="100%"
            symbol={fullSymbol}
            exchange="binance"
          />
        </div>

        {/* Détection d'Anomalies */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/50">
          <AnomalyDetection
            height="100%"
            symbol={fullSymbol}
            exchange="binance"
          />
        </div>

        {/* Analyse de Sentiment */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/50">
          <SentimentAnalysis
            height="100%"
            symbol={fullSymbol}
          />
        </div>

        {/* Agent RL */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/50">
          <RLAgent height="100%" />
        </div>
      </div>
    </div>
  )
}
