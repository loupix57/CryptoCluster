'use client'

import { PricePrediction } from '@/components/PricePrediction'
import { AnomalyDetection } from '@/components/AnomalyDetection'
import { SentimentAnalysis } from '@/components/SentimentAnalysis'
import { RLAgent } from '@/components/RLAgent'

/**
 * Page AI - Tous les composants AI
 * 
 * Affiche tous les composants d'intelligence artificielle sur une seule page fullscreen
 */
export default function AIPage() {
  return (
    <div className="fixed inset-0 w-full h-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 overflow-auto">
      {/* En-tête fixe */}
      <header className="sticky top-0 z-50 border-b border-slate-800 bg-slate-900/95 backdrop-blur-sm px-6 py-4">
        <div className="mx-auto max-w-7xl">
          <h1 className="mb-1 text-3xl font-semibold text-white">Intelligence Artificielle</h1>
          <p className="text-sm text-slate-300">
            Tous les composants AI pour visualiser et interagir avec les fonctionnalités d'intelligence artificielle
          </p>
        </div>
      </header>

      {/* Grille de composants */}
      <div className="p-6">
        <div className="mx-auto max-w-7xl">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Price Prediction */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 shadow-lg">
              <div className="mb-4 flex items-center gap-2">
                <span className="text-2xl">🔮</span>
                <h2 className="text-xl font-semibold text-white">Prédiction de Prix ML</h2>
              </div>
              <div className="h-[600px]">
                <PricePrediction height="100%" />
              </div>
            </div>

            {/* Anomaly Detection */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 shadow-lg">
              <div className="mb-4 flex items-center gap-2">
                <span className="text-2xl">⚠️</span>
                <h2 className="text-xl font-semibold text-white">Détection d'Anomalies</h2>
              </div>
              <div className="h-[600px]">
                <AnomalyDetection height="100%" />
              </div>
            </div>

            {/* Sentiment Analysis */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 shadow-lg">
              <div className="mb-4 flex items-center gap-2">
                <span className="text-2xl">💬</span>
                <h2 className="text-xl font-semibold text-white">Analyse de Sentiment</h2>
              </div>
              <div className="h-[600px]">
                <SentimentAnalysis height="100%" />
              </div>
            </div>

            {/* RL Agent */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 shadow-lg">
              <div className="mb-4 flex items-center gap-2">
                <span className="text-2xl">🤖</span>
                <h2 className="text-xl font-semibold text-white">Agent Reinforcement Learning</h2>
              </div>
              <div className="h-[600px]">
                <RLAgent height="100%" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

