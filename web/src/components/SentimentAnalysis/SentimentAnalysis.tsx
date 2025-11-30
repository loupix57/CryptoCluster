'use client'

import { SentimentChart } from './SentimentChart'
import { useSentimentAnalysis } from './useSentimentAnalysis'
import type { SentimentAnalysisProps } from './types'

/**
 * Composant Analyseur de Sentiment
 * 
 * Analyse le sentiment des news, tweets et autres textes
 */
export function SentimentAnalysis({
  symbol = 'BTC/USDT',
  height = '100%',
  onSymbolChange,
}: SentimentAnalysisProps) {
  const {
    sentimentHistory,
    currentSentiment,
    averageSentiment,
    inputText,
    setInputText,
    analyzeText,
    loading,
    error,
  } = useSentimentAnalysis(symbol)

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="text-center">
          <div className="mb-4 inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-pink-500 border-r-transparent"></div>
          <p className="text-sm text-slate-400">Chargement de l'historique...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-sm text-red-400">{error}</p>
      </div>
    )
  }

  const getSentimentColor = (compound: number) => {
    if (compound > 0.1) return 'text-green-400'
    if (compound < -0.1) return 'text-red-400'
    return 'text-slate-400'
  }

  const getSentimentLabel = (compound: number) => {
    if (compound > 0.5) return 'Très Positif'
    if (compound > 0.1) return 'Positif'
    if (compound < -0.5) return 'Très Négatif'
    if (compound < -0.1) return 'Négatif'
    return 'Neutre'
  }

  return (
    <div className="relative h-full w-full overflow-hidden rounded-lg border border-slate-800 bg-slate-900/80">
      {/* Zone de saisie */}
      <div className="absolute left-4 top-4 right-4 z-50">
        <div className="flex gap-2">
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && analyzeText()}
            placeholder="Entrez du texte à analyser (news, tweets, etc.)"
            className="flex-1 rounded-lg border border-slate-700 bg-slate-800/95 px-4 py-2 text-sm text-white placeholder-slate-500 backdrop-blur-sm focus:border-pink-500 focus:outline-none"
          />
          <button
            onClick={analyzeText}
            className="rounded-lg bg-pink-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-pink-700"
          >
            Analyser
          </button>
        </div>
      </div>

      {/* Graphique */}
      <div className="mt-20 px-4">
        <SentimentChart history={sentimentHistory} height={height === '100%' ? '300px' : height} />
      </div>

      {/* Scores actuels */}
      {currentSentiment && (
        <div className="absolute bottom-4 left-4 right-4">
          <div className="rounded-lg border border-slate-700 bg-slate-800/95 p-4 backdrop-blur-sm">
            <div className="mb-3">
              <p className="text-xs text-slate-400">Sentiment actuel</p>
              <p className={`text-2xl font-bold ${getSentimentColor(currentSentiment.compound)}`}>
                {getSentimentLabel(currentSentiment.compound)}
              </p>
              <p className={`text-sm ${getSentimentColor(currentSentiment.compound)}`}>
                Compound: {currentSentiment.compound.toFixed(3)}
              </p>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div>
                <p className="text-xs text-green-400">Positif</p>
                <p className="text-lg font-semibold text-green-400">
                  {(currentSentiment.positive * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-xs text-red-400">Négatif</p>
                <p className="text-lg font-semibold text-red-400">
                  {(currentSentiment.negative * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-400">Neutre</p>
                <p className="text-lg font-semibold text-slate-400">
                  {(currentSentiment.neutral * 100).toFixed(1)}%
                </p>
              </div>
            </div>
            {averageSentiment && (
              <div className="mt-3 border-t border-slate-700 pt-3">
                <p className="text-xs text-slate-400">Moyenne (100 dernières heures)</p>
                <p className={`text-sm ${getSentimentColor(averageSentiment.compound)}`}>
                  Compound moyen: {averageSentiment.compound.toFixed(3)}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

