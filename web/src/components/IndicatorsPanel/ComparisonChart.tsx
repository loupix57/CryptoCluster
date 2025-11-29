'use client'

import { useMemo } from 'react'
import ReactECharts from 'echarts-for-react'
import type { EChartsOption } from 'echarts'
import type { IndicatorHistory } from './types'
import { INDICATOR_CONFIGS } from './indicatorConfigs'

interface ComparisonChartProps {
  indicators: IndicatorHistory[]
  height?: number
}

/**
 * Composant pour comparer plusieurs indicateurs sur le même graphique
 */
export function ComparisonChart({ indicators, height = 400 }: ComparisonChartProps) {
  const option = useMemo<EChartsOption>(() => {
    if (indicators.length === 0) {
      return {
        backgroundColor: '#0f172a',
        textStyle: { color: '#e2e8f0' },
        title: {
          text: 'Aucun indicateur à comparer',
          left: 'center',
          top: 'middle',
          textStyle: { color: '#94a3b8', fontSize: 14 },
        },
      }
    }

    // Trouver le plus long historique pour l'axe X
    const longestHistory = indicators.reduce(
      (longest, current) => (current.history.length > longest.history.length ? current : longest),
      indicators[0]
    )

    // Aligner toutes les séries sur les mêmes timestamps
    const baseTimestamps = longestHistory.history.map((h) => h.timestamp_ms)
    const dates = baseTimestamps.map((ts) => new Date(ts).toLocaleString('fr-FR'))

    // Créer les séries pour chaque indicateur
    const series = indicators.map((indicator) => {
      const config = INDICATOR_CONFIGS[indicator.indicator_name]
      const valuesMap = new Map(
        indicator.history.map((h) => [h.timestamp_ms, h.value])
      )

      // Aligner les valeurs sur les timestamps de base
      const values = baseTimestamps.map((ts) => valuesMap.get(ts) ?? null)

      return {
        name: config?.label || indicator.indicator_name,
        type: 'line' as const,
        data: values,
        smooth: true,
        lineStyle: {
          color: config?.color || '#3b82f6',
          width: 2,
        },
        itemStyle: {
          color: config?.color || '#3b82f6',
        },
        symbol: 'circle' as const,
        symbolSize: 4,
        connectNulls: false,
      }
    })

    // Créer les axes Y multiples si nécessaire (pour des échelles différentes)
    const yAxes = indicators.map((indicator, index) => {
      const config = INDICATOR_CONFIGS[indicator.indicator_name]
      return {
        type: 'value' as const,
        name: config?.label || indicator.indicator_name,
        position: index === 0 ? ('left' as const) : ('right' as const),
        offset: index * 60,
        axisLine: {
          show: true,
          lineStyle: {
            color: config?.color || '#3b82f6',
          },
        },
        axisLabel: {
          color: config?.color || '#3b82f6',
          fontSize: 11,
          formatter: (value: number) => value.toFixed(2),
        },
        splitLine: {
          show: index === 0,
          lineStyle: {
            color: '#1e293b',
            type: 'solid' as const,
          },
        },
      }
    })

    return {
      backgroundColor: '#0f172a',
      textStyle: {
        color: '#e2e8f0',
        fontFamily: 'system-ui, -apple-system, sans-serif',
      },
      legend: {
        data: indicators.map((ind) => INDICATOR_CONFIGS[ind.indicator_name]?.label || ind.indicator_name),
        top: 10,
        textStyle: {
          color: '#e2e8f0',
        },
      },
      grid: {
        left: '10%',
        right: '15%',
        bottom: '15%',
        top: '20%',
      },
      tooltip: {
        trigger: 'axis' as const,
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
        axisPointer: {
          type: 'cross' as const,
        },
      },
      xAxis: {
        type: 'category' as const,
        data: dates,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 10,
          rotate: 45,
          formatter: (value: string) => {
            const date = new Date(value)
            return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
          },
        },
        splitLine: { show: false },
      },
      yAxis: yAxes,
      dataZoom: [
        {
          type: 'inside' as const,
          start: Math.max(0, (longestHistory.history.length - 100) / longestHistory.history.length * 100),
          end: 100,
        },
        {
          type: 'slider' as const,
          start: Math.max(0, (longestHistory.history.length - 100) / longestHistory.history.length * 100),
          end: 100,
          height: 20,
          handleIcon: 'path://M10.7,11.9v-1.3H9.3v1.3c-4.9,0.3-8.8,4.4-8.8,9.4c0,5,3.9,9.1,8.8,9.4v1.3h1.3v-1.3c4.9-0.3,8.8-4.4,8.8-9.4C19.5,16.3,15.6,12.2,10.7,11.9z M13.3,24.4H6.7V23.1h6.6V24.4z M13.3,19.6H6.7v-1.4h6.6V19.6z',
          handleSize: '80%',
          handleStyle: { color: '#3b82f6' },
          textStyle: { color: '#94a3b8' },
          borderColor: '#1e293b',
        },
      ],
      series,
    }
  }, [indicators])

  return (
    <div className="w-full rounded-lg border border-slate-800 bg-slate-900/80 p-4">
      <ReactECharts
        option={option}
        style={{ width: '100%', height: `${height}px` }}
        opts={{ renderer: 'canvas', devicePixelRatio: 2 }}
      />
    </div>
  )
}

