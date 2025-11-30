'use client'

import ReactECharts from 'echarts-for-react'
import type { Anomaly } from './types'

interface AnomalyChartProps {
  candles: Array<{ time: string; close: number }>
  anomalies: Anomaly[]
  height?: string
}

/**
 * Graphique avec anomalies marquées
 */
export function AnomalyChart({ candles, anomalies, height = '400px' }: AnomalyChartProps) {
  const dates = candles.map((c) => c.time)
  const prices = candles.map((c) => c.close)

  // Marquer les anomalies
  const anomalyMarkers = anomalies.map((anomaly) => {
    const index = dates.findIndex((d) => d === anomaly.time)
    return {
      coord: [index, anomaly.price],
      value: anomaly.severity === 'high' ? '⚠️ HIGH' : anomaly.severity === 'medium' ? '⚠️ MED' : '⚠️',
      itemStyle: {
        color:
          anomaly.severity === 'high'
            ? '#ef4444'
            : anomaly.severity === 'medium'
              ? '#f59e0b'
              : '#eab308',
      },
    }
  })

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
        name: 'Prix',
        type: 'line' as const,
        data: prices,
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
        name: 'Anomalies',
        type: 'scatter' as const,
        data: anomalyMarkers.map((m) => m.coord),
        symbol: 'circle',
        symbolSize: 20,
        itemStyle: {
          color: (params: any) => {
            const marker = anomalyMarkers[params.dataIndex]
            return marker.itemStyle.color
          },
        },
        label: {
          show: true,
          position: 'top' as const,
          formatter: (params: any) => {
            const marker = anomalyMarkers[params.dataIndex]
            return marker.value
          },
          color: '#e2e8f0',
          fontSize: 10,
          fontWeight: 'bold' as const,
        },
      },
    ],
  }

  return <ReactECharts option={option} style={{ height, width: '100%' }} />
}

