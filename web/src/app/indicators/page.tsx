'use client'

import { useState } from 'react'
import { IndicatorsPanel } from '@/components/IndicatorsPanel'

/**
 * Page de démonstration du panneau d'indicateurs techniques
 */
export default function IndicatorsPage() {
  const [exchange, setExchange] = useState('binance')
  const [symbol, setSymbol] = useState('BTC/USDT')

  return (
    <div className="min-h-screen w-full bg-slate-950 p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* En-tête */}
        <header className="space-y-2">
          <h1 className="text-3xl font-bold text-white">Panneau d'Indicateurs Techniques</h1>
          <p className="text-slate-400">
            Visualisez et analysez les indicateurs techniques avec graphiques, alertes et comparaisons
          </p>
        </header>

        {/* Sélecteurs */}
        <div className="grid grid-cols-1 gap-4 rounded-lg border border-slate-800 bg-slate-900 p-6 md:grid-cols-2">
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-300">Exchange</label>
            <select
              value={exchange}
              onChange={(e) => setExchange(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="binance">Binance</option>
              <option value="coinbase">Coinbase</option>
              <option value="kraken">Kraken</option>
              <option value="bybit">Bybit</option>
            </select>
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-300">Symbole</label>
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="BTC/USDT">BTC/USDT</option>
              <option value="ETH/USDT">ETH/USDT</option>
              <option value="BNB/USDT">BNB/USDT</option>
              <option value="SOL/USDT">SOL/USDT</option>
              <option value="XRP/USDT">XRP/USDT</option>
            </select>
          </div>
        </div>

        {/* Panneau d'indicateurs */}
        <IndicatorsPanel
          exchange={exchange}
          symbol={symbol}
          height="auto"
          onExchangeChange={setExchange}
          onSymbolChange={setSymbol}
        />

        {/* Instructions */}
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-lg font-semibold text-white">Comment utiliser :</h2>
          <ul className="space-y-2 text-sm text-slate-400">
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Sélectionner des indicateurs</strong> : Cliquez sur les boutons pour
                ajouter/retirer des indicateurs
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Créer des alertes</strong> : Cliquez sur "+ Nouvelle alerte" pour
                configurer un seuil d'alerte
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Mode comparaison</strong> : Activez le mode comparaison pour voir tous
                les indicateurs côte à côte
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-blue-500">•</span>
              <span>
                <strong className="text-white">Zoom et navigation</strong> : Utilisez le slider en bas des graphiques
                pour zoomer et naviguer dans l'historique
              </span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  )
}

