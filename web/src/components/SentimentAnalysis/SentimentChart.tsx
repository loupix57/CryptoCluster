'use client'

import ReactECharts from 'echarts-for-react'
import type { SentimentHistory } from './types'

interface SentimentChartProps {
  history: SentimentHistory[]
  height?: string
}

/**
 * Graphique d'évolution du sentiment dans le temps
 */
export function SentimentChart({ history, height = '300px' }: SentimentChartProps) {
  const dates = history.map((h) => h.date)
  const compound = history.map((h) => h.compound)
  const positive = history.map((h) => h.positive * 100)
  const negative = history.map((h) => h.negative * 100)
  const neutral = history.map((h) => h.neutral * 100)

  const option = {
    backgroundColor: 'transparent',
    textStyle: {
      color: '#e2e8f0',
      fontFamily: 'system-ui, -apple-system, sans-serif',
    },
    grid: {
      left: '8%',
      right: '12%',
      bottom: '15%',
      top: '10%',
    },
    tooltip: {
      trigger: 'axis' as const,
      axisPointer: {
        type: 'cross' as const,
      },
      backgroundColor: 'rgba(15, 23, 42, 0.95)',
      borderColor: '#334155',
      textStyle: {
        color: '#e2e8f0',
      },
    },
    legend: {
      data: ['Compound', 'Positif', 'Négatif', 'Neutre'],
      textStyle: {
        color: '#e2e8f0',
      },
      top: 10,
    },
    xAxis: {
      type: 'category' as const,
      data: dates,
      boundaryGap: false,
      axisLine: {
        show: false,
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
        formatter: (value: string) => {
          const date = new Date(value)
          return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}h`
        },
      },
      splitLine: {
        show: false,
      },
    },
    yAxis: [
      {
        type: 'value' as const,
        name: 'Compound',
        min: -1,
        max: 1,
        position: 'left' as const,
        axisLine: {
          show: false,
        },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
        },
        splitLine: {
          show: true,
          lineStyle: {
            color: '#1e293b',
            type: 'solid' as const,
          },
        },
      },
      {
        type: 'value' as const,
        name: 'Pourcentage',
        min: 0,
        max: 100,
        position: 'right' as const,
        axisLine: {
          show: false,
        },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: number) => `${value}%`,
        },
        splitLine: {
          show: false,
        },
      },
    ],
    dataZoom: [
      {
        type: 'inside' as const,
        start: 70,
        end: 100,
      },
    ],
    series: [
      {
        name: 'Compound',
        type: 'line' as const,
        data: compound,
        smooth: true,
        yAxisIndex: 0,
        lineStyle: {
          color: '#8b5cf6',
          width: 2,
        },
        itemStyle: {
          color: '#8b5cf6',
        },
        symbol: 'none',
        markLine: {
          data: [
            { yAxis: 0, name: 'Neutre', lineStyle: { color: '#64748b', type: 'dashed' as const } },
          ],
        },
      },
      {
        name: 'Positif',
        type: 'line' as const,
        data: positive,
        smooth: true,
        yAxisIndex: 1,
        lineStyle: {
          color: '#22c55e',
          width: 2,
        },
        itemStyle: {
          color: '#22c55e',
        },
        symbol: 'none',
      },
      {
        name: 'Négatif',
        type: 'line' as const,
        data: negative,
        smooth: true,
        yAxisIndex: 1,
        lineStyle: {
          color: '#ef4444',
          width: 2,
        },
        itemStyle: {
          color: '#ef4444',
        },
        symbol: 'none',
      },
      {
        name: 'Neutre',
        type: 'line' as const,
        data: neutral,
        smooth: true,
        yAxisIndex: 1,
        lineStyle: {
          color: '#64748b',
          width: 2,
        },
        itemStyle: {
          color: '#64748b',
        },
        symbol: 'none',
      },
    ],
  }

  return <ReactECharts option={option} style={{ height, width: '100%' }} />
}

