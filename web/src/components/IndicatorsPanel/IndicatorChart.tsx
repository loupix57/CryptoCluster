'use client'

import { useMemo } from 'react'
import ReactECharts from 'echarts-for-react'
import type { EChartsOption } from 'echarts'
import type { IndicatorHistory } from './types'
import { INDICATOR_CONFIGS } from './indicatorConfigs'

interface IndicatorChartProps {
  indicator: IndicatorHistory
  height?: number
  showThreshold?: boolean
  threshold?: number
  thresholdCondition?: 'above' | 'below'
}

/**
 * Composant pour afficher un graphique d'indicateur technique
 */
export function IndicatorChart({
  indicator,
  height = 300,
  showThreshold = false,
  threshold,
  thresholdCondition = 'above',
}: IndicatorChartProps) {
  const config = INDICATOR_CONFIGS[indicator.indicator_name]

  const option = useMemo<EChartsOption>(() => {
    const history = indicator.history
    if (history.length === 0) {
      return {
        backgroundColor: '#0f172a',
        textStyle: { color: '#e2e8f0' },
        title: {
          text: 'Aucune donnée disponible',
          left: 'center',
          top: 'middle',
          textStyle: { color: '#94a3b8', fontSize: 14 },
        },
      }
    }

    const dates = history.map((h) => new Date(h.timestamp_ms).toLocaleString('fr-FR'))
    const values = history.map((h) => h.value)
    const latestValue = values[values.length - 1]

    // Lignes de seuil pour les alertes
    const thresholdLines: any[] = []
    if (showThreshold && threshold !== undefined) {
      thresholdLines.push({
        type: 'line' as const,
        data: Array(history.length).fill(threshold),
        lineStyle: {
          color: thresholdCondition === 'above' ? '#ef4444' : '#10b981',
          type: 'dashed' as const,
          width: 2,
        },
        label: {
          show: true,
          position: 'right' as const,
          formatter: `Seuil: ${threshold.toFixed(2)}`,
          color: thresholdCondition === 'above' ? '#ef4444' : '#10b981',
          fontSize: 11,
        },
        silent: true,
      })
    }

    return {
      backgroundColor: '#0f172a',
      textStyle: {
        color: '#e2e8f0',
        fontFamily: 'system-ui, -apple-system, sans-serif',
      },
      grid: {
        left: '10%',
        right: '10%',
        bottom: '15%',
        top: '15%',
      },
      title: {
        text: config?.label || indicator.indicator_name,
        left: 'center',
        top: 10,
        textStyle: {
          color: '#ffffff',
          fontSize: 14,
          fontWeight: 'bold',
        },
      },
      tooltip: {
        trigger: 'axis' as const,
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
        formatter: (params: any) => {
          if (!params || params.length === 0) return ''
          const param = params[0]
          const date = new Date(history[param.dataIndex].timestamp_ms)
          return `
            <div style="padding: 8px 0;">
              <div style="font-size: 12px; color: #94a3b8; margin-bottom: 4px;">
                ${date.toLocaleDateString('fr-FR')} ${date.toLocaleTimeString('fr-FR')}
              </div>
              <div style="font-size: 14px; font-weight: bold; color: ${config?.color || '#3b82f6'};">
                ${param.seriesName}: ${param.value.toFixed(2)}${config?.unit || ''}
              </div>
            </div>
          `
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
      yAxis: {
        type: 'value' as const,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: number) => value.toFixed(2),
        },
        splitLine: {
          show: true,
          lineStyle: { color: '#1e293b', type: 'solid' as const },
        },
        splitArea: {
          show: true,
          areaStyle: {
            color: ['rgba(30, 41, 59, 0.3)', 'rgba(30, 41, 59, 0.1)'],
          },
        },
      },
      dataZoom: [
        {
          type: 'inside' as const,
          start: Math.max(0, (history.length - 100) / history.length * 100),
          end: 100,
        },
        {
          type: 'slider' as const,
          start: Math.max(0, (history.length - 100) / history.length * 100),
          end: 100,
          height: 20,
          handleIcon: 'path://M10.7,11.9v-1.3H9.3v1.3c-4.9,0.3-8.8,4.4-8.8,9.4c0,5,3.9,9.1,8.8,9.4v1.3h1.3v-1.3c4.9-0.3,8.8-4.4,8.8-9.4C19.5,16.3,15.6,12.2,10.7,11.9z M13.3,24.4H6.7V23.1h6.6V24.4z M13.3,19.6H6.7v-1.4h6.6V19.6z',
          handleSize: '80%',
          handleStyle: { color: '#3b82f6' },
          textStyle: { color: '#94a3b8' },
          borderColor: '#1e293b',
        },
      ],
      series: [
        {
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
          areaStyle: {
            color: {
              type: 'linear' as const,
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: `${config?.color || '#3b82f6'}40` },
                { offset: 1, color: `${config?.color || '#3b82f6'}00` },
              ],
            },
          },
          markPoint: {
            data: [
              {
                type: 'max',
                name: 'Max',
                itemStyle: { color: '#10b981' },
              },
              {
                type: 'min',
                name: 'Min',
                itemStyle: { color: '#ef4444' },
              },
            ],
          },
        },
        ...thresholdLines,
      ],
      graphic: [
        {
          type: 'text',
          right: 20,
          top: 40,
          style: {
            text: `Actuel: ${latestValue.toFixed(2)}${config?.unit || ''}`,
            fontSize: 16,
            fontWeight: 'bold',
            fill: config?.color || '#3b82f6',
          },
        },
      ],
    }
  }, [indicator, showThreshold, threshold, thresholdCondition, config])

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

