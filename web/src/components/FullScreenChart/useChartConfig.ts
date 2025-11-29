import { useMemo } from 'react'
import type { EChartsOption } from 'echarts'
import type { ChartData, ChartInfo, CandleData } from './types'

// Hook pour générer la configuration ECharts
export function useChartConfig(chartData: ChartData, chartInfo: ChartInfo): EChartsOption {
  const { echartsData, dates, movingAverage, volumes, candles, metadata } = chartData
  const { lastCandle, change, changePercent, changeColor, high24h, low24h, volume24h, currentTime } = chartInfo

  return useMemo(
    () => ({
      backgroundColor: '#0f172a',
      textStyle: {
        color: '#e2e8f0',
        fontFamily: 'system-ui, -apple-system, sans-serif',
      },
      grid: [
        {
          left: '0%',
          right: '0%',
          bottom: '60%',
          top: '0%',
        },
        {
          left: '0%',
          right: '0%',
          bottom: '0%',
          top: '45%',
        },
      ],
      graphic: buildGraphicElements(metadata, lastCandle, change, changePercent, changeColor, high24h, low24h, volume24h, currentTime),
      xAxis: buildXAxis(dates),
      yAxis: buildYAxis(),
      dataZoom: buildDataZoom(),
      series: buildSeries(echartsData, movingAverage, volumes, candles),
      tooltip: buildTooltip(),
    }),
    [echartsData, dates, movingAverage, volumes, candles, metadata, lastCandle, change, changePercent, changeColor, high24h, low24h, volume24h, currentTime]
  )
}

// Fonction pour construire les éléments graphiques (annotations)
function buildGraphicElements(
  metadata: ChartData['metadata'],
  lastCandle: ChartInfo['lastCandle'],
  change: number,
  changePercent: string,
  changeColor: string,
  high24h: number,
  low24h: number,
  volume24h: number,
  currentTime: string
) {
  return [
    // Informations en haut à gauche - Panneau principal
    {
      type: 'group',
      left: 24,
      top: 24,
      children: [
        // Titre principal
        {
          type: 'text',
          style: {
            text: metadata.symbol,
            fontSize: 18,
            fontWeight: 'bold',
            fill: '#ffffff',
          },
        },
        // Exchange et timeframe
        {
          type: 'text',
          left: 0,
          top: 22,
          style: {
            text: `${metadata.exchange} · ${metadata.timeframe}`,
            fontSize: 12,
            fill: '#94a3b8',
          },
        },
        // Prix actuel avec changement
        {
          type: 'text',
          left: 0,
          top: 42,
          style: {
            text: lastCandle.close.toFixed(2),
            fontSize: 16,
            fontWeight: 'bold',
            fill: changeColor,
          },
        },
        {
          type: 'text',
          left: 0,
          top: 62,
          style: {
            text: `${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
            fontSize: 13,
            fill: changeColor,
          },
        },
        // OHLC avec labels
        {
          type: 'text',
          left: 0,
          top: 88,
          style: {
            text: 'O',
            fontSize: 11,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 20,
          top: 88,
          style: {
            text: lastCandle.open.toFixed(2),
            fontSize: 11,
            fill: '#e2e8f0',
          },
        },
        {
          type: 'text',
          left: 90,
          top: 88,
          style: {
            text: 'H',
            fontSize: 11,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 110,
          top: 88,
          style: {
            text: lastCandle.high.toFixed(2),
            fontSize: 11,
            fill: '#e2e8f0',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 105,
          style: {
            text: 'L',
            fontSize: 11,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 20,
          top: 105,
          style: {
            text: lastCandle.low.toFixed(2),
            fontSize: 11,
            fill: '#e2e8f0',
          },
        },
        {
          type: 'text',
          left: 90,
          top: 105,
          style: {
            text: 'C',
            fontSize: 11,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 110,
          top: 105,
          style: {
            text: lastCandle.close.toFixed(2),
            fontSize: 11,
            fill: '#e2e8f0',
          },
        },
        // Séparateur
        {
          type: 'rect',
          left: 0,
          top: 130,
          shape: {
            width: 200,
            height: 1,
          },
          style: {
            fill: '#334155',
          },
        },
        // Infos 24h
        {
          type: 'text',
          left: 0,
          top: 145,
          style: {
            text: '24h High',
            fontSize: 10,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 70,
          top: 145,
          style: {
            text: high24h.toFixed(2),
            fontSize: 11,
            fill: '#16a34a',
            fontWeight: 'bold',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 162,
          style: {
            text: '24h Low',
            fontSize: 10,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 70,
          top: 162,
          style: {
            text: low24h.toFixed(2),
            fontSize: 11,
            fill: '#dc2626',
            fontWeight: 'bold',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 179,
          style: {
            text: '24h Volume',
            fontSize: 10,
            fill: '#64748b',
          },
        },
        {
          type: 'text',
          left: 70,
          top: 179,
          style: {
            text: volume24h.toLocaleString('fr-FR', { maximumFractionDigits: 0 }),
            fontSize: 11,
            fill: '#94a3b8',
          },
        },
      ],
    },
    // Prix actuel en haut à droite - Style minimaliste
    {
      type: 'group',
      right: 24,
      top: 24,
      children: [
        {
          type: 'text',
          style: {
            text: metadata.symbol.replace('/', ''),
            fontSize: 11,
            fill: '#94a3b8',
            textAlign: 'right',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 20,
          style: {
            text: lastCandle.close.toFixed(2),
            fontSize: 22,
            fontWeight: 'bold',
            fill: changeColor,
            textAlign: 'right',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 48,
          style: {
            text: currentTime,
            fontSize: 11,
            fill: '#64748b',
            textAlign: 'right',
          },
        },
      ],
    },
  ]
}

// Fonction pour construire les axes X
function buildXAxis(dates: string[]) {
  return [
    {
      type: 'category' as const,
      data: dates,
      scale: true,
      boundaryGap: false,
      gridIndex: 0,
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
    {
      type: 'category' as const,
      data: dates,
      scale: true,
      boundaryGap: false,
      gridIndex: 1,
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
  ]
}

// Fonction pour construire les axes Y
function buildYAxis() {
  return [
    {
      scale: true,
      position: 'right' as const,
      gridIndex: 0,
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
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(30, 41, 59, 0.3)', 'rgba(30, 41, 59, 0.1)'],
        },
      },
    },
    {
      scale: true,
      position: 'right' as const,
      gridIndex: 1,
      axisLine: {
        show: false,
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
        formatter: (value: number) => value.toFixed(0),
      },
      splitLine: {
        show: false,
      },
    },
  ]
}

// Fonction pour construire le dataZoom
function buildDataZoom() {
  return [
    {
      type: 'inside' as const,
      xAxisIndex: [0, 1],
      start: 70,
      end: 100,
    },
    {
      type: 'slider' as const,
      xAxisIndex: [0, 1],
      start: 70,
      end: 100,
      height: 20,
      handleIcon: 'path://M10.7,11.9v-1.3H9.3v1.3c-4.9,0.3-8.8,4.4-8.8,9.4c0,5,3.9,9.1,8.8,9.4v1.3h1.3v-1.3c4.9-0.3,8.8-4.4,8.8-9.4C19.5,16.3,15.6,12.2,10.7,11.9z M13.3,24.4H6.7V23.1h6.6V24.4z M13.3,19.6H6.7v-1.4h6.6V19.6z',
      handleSize: '80%',
      handleStyle: {
        color: '#3b82f6',
      },
      textStyle: {
        color: '#94a3b8',
      },
      borderColor: '#1e293b',
    },
  ]
}

// Fonction pour construire les séries
function buildSeries(
  echartsData: [number, number, number, number][],
  movingAverage: number[],
  volumes: number[],
  candles: CandleData[]
) {
  return [
    {
      name: 'Candlestick',
      type: 'candlestick' as const,
      data: echartsData,
      xAxisIndex: 0,
      yAxisIndex: 0,
      itemStyle: {
        color: '#16a34a',
        color0: '#dc2626',
        borderColor: '#16a34a',
        borderColor0: '#dc2626',
      },
    },
    {
      name: 'MA(20)',
      type: 'line' as const,
      data: movingAverage,
      xAxisIndex: 0,
      yAxisIndex: 0,
      lineStyle: {
        color: '#3b82f6',
        width: 2,
      },
      symbol: 'none',
    },
    {
      name: 'Volume',
      type: 'bar' as const,
      data: volumes,
      xAxisIndex: 1,
      yAxisIndex: 1,
      itemStyle: {
        color: (params: any) => {
          const candle = candles[params.dataIndex]
          return candle.close >= candle.open ? 'rgba(22, 163, 74, 0.5)' : 'rgba(220, 38, 38, 0.5)'
        },
      },
    },
  ]
}

// Fonction pour construire le tooltip
function buildTooltip() {
  return {
    trigger: 'axis' as const,
    axisPointer: {
      type: 'cross' as const,
    },
    backgroundColor: 'rgba(15, 23, 42, 0.95)',
    borderColor: '#334155',
    borderWidth: 1,
    textStyle: {
      color: '#e2e8f0',
    },
    formatter: (params: any) => {
      if (!params || params.length === 0) return ''
      const param = params[0]
      const date = new Date(param.axisValue)
      const dateStr = date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
      const timeStr = date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })

      let result = `
        <div style="padding: 8px 0; border-bottom: 1px solid #334155; margin-bottom: 8px;">
          <div style="font-size: 12px; color: #94a3b8; margin-bottom: 4px;">${dateStr}</div>
          <div style="font-size: 14px; font-weight: bold; color: #e2e8f0;">${timeStr}</div>
        </div>
      `

      params.forEach((p: any) => {
        if (p.seriesName === 'Candlestick') {
          const data = p.data as [number, number, number, number]
          const [open, close, low, high] = data
          const candleChange = close - open
          const candleChangePercent = ((candleChange / open) * 100).toFixed(2)
          const candleColor = candleChange >= 0 ? '#16a34a' : '#dc2626'

          result += `
            <div style="margin: 8px 0;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                <span style="color: #64748b; font-size: 11px;">Open</span>
                <span style="color: #e2e8f0; font-size: 11px; font-weight: bold;">${open.toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                <span style="color: #64748b; font-size: 11px;">High</span>
                <span style="color: #16a34a; font-size: 11px; font-weight: bold;">${high.toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                <span style="color: #64748b; font-size: 11px;">Low</span>
                <span style="color: #dc2626; font-size: 11px; font-weight: bold;">${low.toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                <span style="color: #64748b; font-size: 11px;">Close</span>
                <span style="color: #e2e8f0; font-size: 11px; font-weight: bold;">${close.toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; margin-top: 8px; padding-top: 6px; border-top: 1px solid #334155;">
                <span style="color: #64748b; font-size: 11px;">Change</span>
                <span style="color: ${candleColor}; font-size: 11px; font-weight: bold;">
                  ${candleChange >= 0 ? '+' : ''}${candleChange.toFixed(2)} (${candleChange >= 0 ? '+' : ''}${candleChangePercent}%)
                </span>
              </div>
            </div>
          `
        } else if (p.seriesName === 'MA(20)') {
          result += `
            <div style="display: flex; justify-content: space-between; margin: 6px 0; padding-top: 6px; border-top: 1px solid #334155;">
              <span style="color: #64748b; font-size: 11px;">MA(20)</span>
              <span style="color: #3b82f6; font-size: 11px; font-weight: bold;">${p.value.toFixed(2)}</span>
            </div>
          `
        } else if (p.seriesName === 'Volume') {
          result += `
            <div style="display: flex; justify-content: space-between; margin: 6px 0; padding-top: 6px; border-top: 1px solid #334155;">
              <span style="color: #64748b; font-size: 11px;">Volume</span>
              <span style="color: #e2e8f0; font-size: 11px; font-weight: bold;">${p.value.toLocaleString('fr-FR', { maximumFractionDigits: 0 })}</span>
            </div>
          `
        }
      })

      return result
    },
  }
}

