'use client'

import ReactECharts from 'echarts-for-react'
import type { QTable } from './types'

interface QTableHeatmapProps {
  qTable: QTable
  states: string[]
  actions: string[]
  height?: string
}

/**
 * Visualisation de la table Q en heatmap
 */
export function QTableHeatmap({ qTable, states, actions, height = '300px' }: QTableHeatmapProps) {
  const data: Array<[number, number, number]> = []

  states.forEach((state, stateIndex) => {
    actions.forEach((action, actionIndex) => {
      const value = qTable[state]?.[action] || 0
      data.push([actionIndex, stateIndex, value])
    })
  })

  const option = {
    backgroundColor: 'transparent',
    textStyle: {
      color: '#e2e8f0',
      fontFamily: 'system-ui, -apple-system, sans-serif',
    },
    grid: {
      left: '15%',
      right: '10%',
      bottom: '15%',
      top: '10%',
    },
    tooltip: {
      trigger: 'item' as const,
      backgroundColor: 'rgba(15, 23, 42, 0.95)',
      borderColor: '#334155',
      textStyle: {
        color: '#e2e8f0',
      },
      formatter: (params: any) => {
        const state = states[params.value[1]]
        const action = actions[params.value[0]]
        const value = params.value[2]
        return `${state} / ${action}<br/>Q-value: ${value.toFixed(2)}`
      },
    },
    xAxis: {
      type: 'category' as const,
      data: actions,
      axisLine: {
        show: false,
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
      },
      splitLine: {
        show: false,
      },
    },
    yAxis: {
      type: 'category' as const,
      data: states,
      axisLine: {
        show: false,
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
      },
      splitLine: {
        show: false,
      },
    },
    visualMap: {
      min: -10,
      max: 10,
      calculable: true,
      orient: 'vertical' as const,
      left: 'right',
      top: 'center',
      inRange: {
        color: ['#ef4444', '#64748b', '#22c55e'],
      },
      textStyle: {
        color: '#e2e8f0',
      },
    },
    series: [
      {
        name: 'Q-Value',
        type: 'heatmap' as const,
        data: data,
        label: {
          show: true,
          color: '#e2e8f0',
          fontSize: 10,
          formatter: (params: any) => params.value[2].toFixed(1),
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.5)',
          },
        },
      },
    ],
  }

  return <ReactECharts option={option} style={{ height, width: '100%' }} />
}

