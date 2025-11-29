import { useMemo } from 'react'
import type { EChartsOption } from 'echarts'
import type { ChartData, ChartInfo } from './types'

// Hook pour générer la configuration ECharts simplifiée (chandelles uniquement)
export function useCandlestickConfig(
  chartData: ChartData,
  chartInfo: ChartInfo,
  showInfo = true,
  showTooltip = true
): EChartsOption {
  const { echartsData, dates, metadata } = chartData
  const { lastCandle, change, changePercent, changeColor, high24h, low24h, currentTime } = chartInfo

  return useMemo(
    () => ({
      backgroundColor: '#0f172a',
      textStyle: {
        color: '#e2e8f0',
        fontFamily: 'system-ui, -apple-system, sans-serif',
      },
      grid: {
        left: '0%',
        right: '0%',
        bottom: '10%',
        top: showInfo ? '10%' : '0%',
      },
      graphic: showInfo
        ? buildGraphicElements(metadata, lastCandle, change, changePercent, changeColor, high24h, low24h, currentTime)
        : [],
      xAxis: buildXAxis(dates),
      yAxis: buildYAxis(),
      dataZoom: buildDataZoom(),
      series: buildCandlestickSeries(echartsData),
      tooltip: showTooltip ? buildTooltip() : { show: false },
    }),
    [echartsData, dates, metadata, lastCandle, change, changePercent, changeColor, high24h, low24h, currentTime, showInfo, showTooltip]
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
  currentTime: string
) {
  return [
    // Informations en haut à gauche
    {
      type: 'group',
      left: 24,
      top: 24,
      children: [
        {
          type: 'text',
          style: {
            text: metadata.symbol,
            fontSize: 20,
            fontWeight: 'bold',
            fill: '#ffffff',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 26,
          style: {
            text: `${metadata.exchange} · ${metadata.timeframe}`,
            fontSize: 13,
            fill: '#cbd5e1',
            fontWeight: '500',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 48,
          style: {
            text: lastCandle.close.toFixed(2),
            fontSize: 20,
            fontWeight: 'bold',
            fill: changeColor,
          },
        },
        {
          type: 'text',
          left: 0,
          top: 72,
          style: {
            text: `${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
            fontSize: 15,
            fontWeight: '600',
            fill: changeColor,
          },
        },
        {
          type: 'text',
          left: 0,
          top: 100,
          style: {
            text: `O ${lastCandle.open.toFixed(2)}  H ${lastCandle.high.toFixed(2)}  L ${lastCandle.low.toFixed(2)}  C ${lastCandle.close.toFixed(2)}`,
            fontSize: 12,
            fill: '#cbd5e1',
            fontWeight: '500',
          },
        },
        {
          type: 'rect',
          left: 0,
          top: 110,
          shape: {
            width: 200,
            height: 1,
          },
          style: {
            fill: '#334155',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 130,
          style: {
            text: `24h High: ${high24h.toFixed(2)}`,
            fontSize: 12,
            fontWeight: '600',
            fill: '#16a34a',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 148,
          style: {
            text: `24h Low: ${low24h.toFixed(2)}`,
            fontSize: 12,
            fontWeight: '600',
            fill: '#dc2626',
          },
        },
      ],
    },
    // Prix actuel en haut à droite
    {
      type: 'group',
      right: 24,
      top: 24,
      children: [
        {
          type: 'text',
          style: {
            text: metadata.symbol.replace('/', ''),
            fontSize: 12,
            fill: '#cbd5e1',
            fontWeight: '500',
            textAlign: 'right',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 22,
          style: {
            text: lastCandle.close.toFixed(2),
            fontSize: 26,
            fontWeight: 'bold',
            fill: changeColor,
            textAlign: 'right',
          },
        },
        {
          type: 'text',
          left: 0,
          top: 54,
          style: {
            text: currentTime,
            fontSize: 12,
            fill: '#94a3b8',
            fontWeight: '500',
            textAlign: 'right',
          },
        },
      ],
    },
  ]
}

// Fonction pour construire l'axe X
function buildXAxis(dates: string[]) {
  return {
    type: 'category' as const,
    data: dates,
    scale: true,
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
  }
}

// Fonction pour construire l'axe Y
function buildYAxis() {
  return {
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
    splitArea: {
      show: true,
      areaStyle: {
        color: ['rgba(30, 41, 59, 0.3)', 'rgba(30, 41, 59, 0.1)'],
      },
    },
  }
}

// Fonction pour construire le dataZoom
function buildDataZoom() {
  return [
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

// Fonction pour construire la série candlestick
function buildCandlestickSeries(echartsData: [number, number, number, number][]) {
  return [
    {
      name: 'Candlestick',
      type: 'candlestick' as const,
      data: echartsData,
      itemStyle: {
        color: '#16a34a',
        color0: '#dc2626',
        borderColor: '#16a34a',
        borderColor0: '#dc2626',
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
        }
      })

      return result
    },
  }
}

