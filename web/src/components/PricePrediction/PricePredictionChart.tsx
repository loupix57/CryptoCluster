'use client'

import ReactECharts from 'echarts-for-react'
import type { PricePrediction } from './types'

interface PricePredictionChartProps {
  predictions: PricePrediction[]
  height?: string
}

/**
 * Graphique comparant prix réel vs prédit
 */
export function PricePredictionChart({ predictions, height = '400px' }: PricePredictionChartProps) {
  const dates = predictions.map((p) => p.date)
  const actual = predictions.map((p) => p.actual)
  const predicted = predictions.map((p) => p.predicted)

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
      formatter: (params: any) => {
        if (!params || params.length === 0) return ''
        const date = new Date(params[0].axisValue).toLocaleString('fr-FR')
        let result = `<div style="margin-bottom: 4px;"><strong>${date}</strong></div>`
        params.forEach((param: any) => {
          result += `<div style="margin: 2px 0;">
            <span style="display:inline-block;width:10px;height:10px;background-color:${param.color};margin-right:5px;"></span>
            ${param.seriesName}: ${param.value.toFixed(2)}
          </div>`
        })
        return result
      },
    },
    legend: {
      data: ['Prix réel', 'Prix prédit'],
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
          return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
        },
      },
      splitLine: {
        show: false,
      },
    },
    yAxis: {
      type: 'value' as const,
      scale: true,
      position: 'right' as const,
      axisLine: {
        show: false,
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
        formatter: (value: number) => value.toFixed(0),
      },
      splitLine: {
        show: true,
        lineStyle: {
          color: '#1e293b',
          type: 'solid' as const,
        },
      },
    },
    dataZoom: [
      {
        type: 'inside' as const,
        start: 70,
        end: 100,
      },
      {
        type: 'slider' as const,
        start: 70,
        end: 100,
        height: 20,
        handleStyle: { color: '#3b82f6' },
        textStyle: { color: '#94a3b8' },
        borderColor: '#1e293b',
      },
    ],
    series: [
      {
        name: 'Prix réel',
        type: 'line' as const,
        data: actual,
        smooth: true,
        lineStyle: {
          color: '#3b82f6',
          width: 2,
        },
        itemStyle: {
          color: '#3b82f6',
        },
        symbol: 'none',
        areaStyle: {
          color: {
            type: 'linear' as const,
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(59, 130, 246, 0.3)' },
              { offset: 1, color: 'rgba(59, 130, 246, 0.05)' },
            ],
          },
        },
      },
      {
        name: 'Prix prédit',
        type: 'line' as const,
        data: predicted,
        smooth: true,
        lineStyle: {
          color: '#f59e0b',
          width: 2,
          type: 'dashed' as const,
        },
        itemStyle: {
          color: '#f59e0b',
        },
        symbol: 'none',
      },
    ],
  }

  return <ReactECharts option={option} style={{ height, width: '100%' }} />
}

