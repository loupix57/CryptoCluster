/**
 * Page graphique de trading
 * 
 * Affiche un graphique de bougies avec TradingView Lightweight Charts
 * Permet de visualiser les prix, volumes et signaux de trading
 */

'use client'

import { useState } from 'react'
import TradingChart from '@/components/Chart/TradingChart'
import ChartControls from '@/components/Chart/ChartControls'

export default function ChartPage() {
  // État pour les paramètres du graphique
  const [exchange, setExchange] = useState('binance')
  const [symbol, setSymbol] = useState('BTC/USDT')
  const [timeframe, setTimeframe] = useState('1h')

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Graphique de Trading</h1>

      {/* Contrôles du graphique */}
      <ChartControls
        exchange={exchange}
        symbol={symbol}
        timeframe={timeframe}
        onExchangeChange={setExchange}
        onSymbolChange={setSymbol}
        onTimeframeChange={setTimeframe}
      />

      {/* Graphique principal */}
      <div className="bg-trading-card rounded-lg p-4">
        <TradingChart
          exchange={exchange}
          symbol={symbol}
          timeframe={timeframe}
        />
      </div>
    </div>
  )
}

