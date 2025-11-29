'use client'

import ReactECharts from 'echarts-for-react'
import { useChartData } from './useChartData'
import { useChartConfig } from './useChartConfig'
import type { ChartProps } from './types'

/**
 * Composant FullScreenChart
 * 
 * Affiche un graphique de trading avec :
 * - Graphique candlestick avec moyenne mobile
 * - Histogramme de volume
 * - Informations OHLC et statistiques 24h
 * - Tooltip détaillé
 * 
 * Props :
 * - fullScreen: Si true, le graphique occupe tout l'écran (défaut: true)
 * - height: Hauteur personnalisée si fullScreen est false
 * - className: Classes CSS supplémentaires
 * 
 * Architecture :
 * - Séparation des responsabilités avec des hooks personnalisés
 * - Configuration ECharts modulaire avec des fonctions de construction
 * - Types TypeScript pour la sécurité des types
 */
export function FullScreenChart({
  fullScreen = true,
  height = '600px',
  className = '',
  startPrice = 42000,
  symbol,
}: ChartProps = {}) {
  // Hook personnalisé pour gérer les données (pattern: Custom Hook)
  const { chartData, chartInfo } = useChartData(startPrice, symbol)

  // Hook personnalisé pour générer la configuration ECharts (pattern: Custom Hook)
  const chartOption = useChartConfig(chartData, chartInfo)

  if (fullScreen) {
    return (
      <div className="fixed inset-0 w-full h-full bg-slate-950 overflow-hidden p-0 m-0">
        <ReactECharts
          option={chartOption}
          style={{ width: '100%', height: '100%', margin: 0, padding: 0 }}
          opts={{ renderer: 'canvas', devicePixelRatio: 2 }}
        />
      </div>
    )
  }

  return (
    <div className={`relative w-full bg-slate-950 rounded-lg overflow-hidden ${className}`} style={{ height }}>
      <ReactECharts
        option={chartOption}
        style={{ width: '100%', height: '100%', margin: 0, padding: 0 }}
        opts={{ renderer: 'canvas', devicePixelRatio: 2 }}
      />
    </div>
  )
}

