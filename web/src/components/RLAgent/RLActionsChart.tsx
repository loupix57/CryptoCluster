'use client'

import ReactECharts from 'echarts-for-react'
import type { RLAction } from './types'

interface RLActionsChartProps {
  actionHistory: RLAction[]
  height?: string
}

/**
 * Graphique des actions et récompenses dans le temps
 */
export function RLActionsChart({ actionHistory, height = '300px' }: RLActionsChartProps) {
  const dates = actionHistory.map((a) => a.date)
  const rewards = actionHistory.map((a) => a.reward)
  const qValues = actionHistory.map((a) => a.qValue)

  const actions = actionHistory.map((a) => {
    const colors: Record<string, string> = { buy: '#22c55e', hold: '#64748b', sell: '#ef4444' }
    return {
      value: a.action === 'buy' ? 1 : a.action === 'sell' ? -1 : 0,
      itemStyle: { color: colors[a.action] || '#64748b' },
    }
  })

  const option = {
    backgroundColor: 'transparent',
    textStyle: {
      color: '#e2e8f0',
      fontFamily: 'system-ui, -apple-system, sans-serif',
    },
    grid: [
      { left: '8%', right: '12%', bottom: '60%', top: '10%' },
      { left: '8%', right: '12%', bottom: '15%', top: '50%' },
    ],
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
      data: ['Actions', 'Récompenses', 'Q-Values'],
      textStyle: {
        color: '#e2e8f0',
      },
      top: 10,
    },
    xAxis: [
      {
        type: 'category' as const,
        data: dates,
        gridIndex: 0,
        axisLine: { show: false },
        axisLabel: { show: false },
        splitLine: { show: false },
      },
      {
        type: 'category' as const,
        data: dates,
        gridIndex: 1,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: string) => {
            const date = new Date(value)
            return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}h`
          },
        },
        splitLine: { show: false },
      },
    ],
    yAxis: [
      {
        type: 'value' as const,
        gridIndex: 0,
        name: 'Action',
        min: -1.5,
        max: 1.5,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: number) => {
            if (value === 1) return 'BUY'
            if (value === -1) return 'SELL'
            return 'HOLD'
          },
        },
        splitLine: {
          show: true,
          lineStyle: { color: '#1e293b' },
        },
      },
      {
        type: 'value' as const,
        gridIndex: 1,
        name: 'Récompense / Q-Value',
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
        },
        splitLine: {
          show: true,
          lineStyle: { color: '#1e293b' },
        },
      },
    ],
    dataZoom: [
      {
        type: 'inside' as const,
        xAxisIndex: [0, 1],
        start: 70,
        end: 100,
      },
    ],
    series: [
      {
        name: 'Actions',
        type: 'scatter' as const,
        data: actions,
        xAxisIndex: 0,
        yAxisIndex: 0,
        symbolSize: 15,
      },
      {
        name: 'Récompenses',
        type: 'line' as const,
        data: rewards,
        xAxisIndex: 1,
        yAxisIndex: 1,
        smooth: true,
        lineStyle: { color: '#06b6d4', width: 2 },
        itemStyle: { color: '#06b6d4' },
        symbol: 'none',
        areaStyle: {
          color: {
            type: 'linear' as const,
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(6, 182, 212, 0.3)' },
              { offset: 1, color: 'rgba(6, 182, 212, 0.05)' },
            ],
          },
        },
      },
      {
        name: 'Q-Values',
        type: 'line' as const,
        data: qValues,
        xAxisIndex: 1,
        yAxisIndex: 1,
        smooth: true,
        lineStyle: { color: '#8b5cf6', width: 2 },
        itemStyle: { color: '#8b5cf6' },
        symbol: 'none',
      },
    ],
  }

  return <ReactECharts option={option} style={{ height, width: '100%' }} />
}

