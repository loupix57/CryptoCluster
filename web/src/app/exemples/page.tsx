'use client'

import { useMemo } from 'react'
import ReactECharts from 'echarts-for-react'
import {
  generateCandles,
  convertToEChartsFormat,
  generateDates,
  buildSimpleMovingAverage,
  generateVolumes,
  calculateRSI,
  calculateBollingerBands,
  calculateMACD,
  generateBuySellMarkers,
  calculateCumulativePnL,
  generateMetadata,
} from '@/lib/mockData'
import { ExampleChart } from '@/components/ExampleChart'

export default function ExemplesPage() {
  // Génération des données mockées
  const candles = useMemo(() => generateCandles(200, 42000), [])
  const echartsData = useMemo(() => convertToEChartsFormat(candles), [candles])
  const dates = useMemo(() => generateDates(candles), [candles])
  const movingAverage = useMemo(() => buildSimpleMovingAverage(candles, 20), [candles])
  const volumes = useMemo(() => generateVolumes(candles), [candles])
  const rsi = useMemo(() => calculateRSI(candles, 14), [candles])
  const bollinger = useMemo(() => calculateBollingerBands(candles, 20, 2), [candles])
  const macd = useMemo(() => calculateMACD(candles), [candles])
  const markers = useMemo(() => generateBuySellMarkers(candles), [candles])
  const pnl = useMemo(() => calculateCumulativePnL(candles), [candles])
  const metadata = useMemo(() => generateMetadata(), [])

  // Dernière bougie pour afficher les infos
  const lastCandle = candles[candles.length - 1]
  const prevCandle = candles[candles.length - 2]
  const change = lastCandle.close - prevCandle.close
  const changePercent = ((change / prevCandle.close) * 100).toFixed(2)
  const changeColor = change >= 0 ? '#16a34a' : '#dc2626'

  // Configuration pour le style TradingView-like
  const baseConfig = {
    backgroundColor: '#0f172a',
    textStyle: {
      color: '#e2e8f0',
      fontFamily: 'system-ui, -apple-system, sans-serif',
    },
    grid: {
      left: '8%',
      right: '12%',
      bottom: '15%',
      top: '15%',
      containLabel: false,
    },
  }

  // Exemple 1 : Candlestick avec infos OHLC en haut à gauche et prix à droite
  const candlestickWithInfo = useMemo(
    () => ({
      ...baseConfig,
      graphic: [
        // Informations en haut à gauche
        {
          type: 'group',
          left: 20,
          top: 20,
          children: [
            {
              type: 'text',
              style: {
                text: `${metadata.symbol}\n${metadata.exchange} · ${metadata.timeframe}`,
                fontSize: 14,
                fontWeight: 'bold',
                fill: '#e2e8f0',
              },
            },
            {
              type: 'text',
              left: 0,
              top: 35,
              style: {
                text: `${lastCandle.close.toFixed(2)} ${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
                fontSize: 12,
                fill: changeColor,
              },
            },
            {
              type: 'text',
              left: 0,
              top: 55,
              style: {
                text: `O ${lastCandle.open.toFixed(2)}  H ${lastCandle.high.toFixed(2)}  L ${lastCandle.low.toFixed(2)}  C ${lastCandle.close.toFixed(2)}`,
                fontSize: 11,
                fill: '#94a3b8',
              },
            },
          ],
        },
        // Prix actuel en haut à droite
        {
          type: 'group',
          right: 20,
          top: 20,
          children: [
            {
              type: 'rect',
              shape: {
                width: 180,
                height: 50,
                r: 4,
              },
              style: {
                fill: changeColor,
                opacity: 0.2,
              },
            },
            {
              type: 'text',
              left: 'center',
              top: 'center',
              style: {
                text: `BTCUSDT\n${lastCandle.close.toFixed(2)}\n${new Date().toLocaleTimeString('fr-FR')}`,
                fontSize: 12,
                fontWeight: 'bold',
                fill: changeColor,
                textAlign: 'center',
              },
            },
          ],
        },
      ],
      xAxis: {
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
      },
      yAxis: {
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
      ],
      series: [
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
      ],
      tooltip: {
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
          const date = new Date(param.axisValue).toLocaleString('fr-FR')
          const data = param.data as [number, number, number, number]
          const [open, close, low, high] = data
          return `
            <div style="margin-bottom: 4px;"><strong>${date}</strong></div>
            <div style="margin: 2px 0;">
              O: ${open.toFixed(2)}<br/>
              H: ${high.toFixed(2)}<br/>
              L: ${low.toFixed(2)}<br/>
              C: ${close.toFixed(2)}
            </div>
          `
        },
      },
    }),
    [echartsData, dates, lastCandle, change, changePercent, changeColor, metadata]
  )

  // Exemple 2 : Avec volume et moyenne mobile
  const candlestickWithVolume = useMemo(
    () => ({
      ...baseConfig,
      grid: [
        {
          left: '8%',
          right: '12%',
          bottom: '60%',
          top: '15%',
        },
        {
          left: '8%',
          right: '12%',
          bottom: '15%',
          top: '45%',
        },
      ],
      graphic: [
        {
          type: 'group',
          left: 20,
          top: 20,
          children: [
            {
              type: 'text',
              style: {
                text: `${metadata.symbol}\n${metadata.exchange} · ${metadata.timeframe}`,
                fontSize: 14,
                fontWeight: 'bold',
                fill: '#e2e8f0',
              },
            },
            {
              type: 'text',
              left: 0,
              top: 35,
              style: {
                text: `${lastCandle.close.toFixed(2)} ${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
                fontSize: 12,
                fill: changeColor,
              },
            },
          ],
        },
      ],
      xAxis: [
        {
          type: 'category' as const,
          data: dates,
          scale: true,
          boundaryGap: false,
          gridIndex: 0,
          axisLine: { show: false },
          axisLabel: { show: false },
          splitLine: { show: false },
        },
        {
          type: 'category' as const,
          data: dates,
          scale: true,
          boundaryGap: false,
          gridIndex: 1,
          axisLine: { show: false },
          axisLabel: {
            color: '#64748b',
            fontSize: 11,
            formatter: (value: string) => {
              const date = new Date(value)
              return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
            },
          },
          splitLine: { show: false },
        },
      ],
      yAxis: [
        {
          scale: true,
          position: 'right' as const,
          gridIndex: 0,
          axisLine: { show: false },
          axisLabel: {
            color: '#64748b',
            fontSize: 11,
            formatter: (value: number) => value.toFixed(0),
          },
          splitLine: {
            show: true,
            lineStyle: { color: '#1e293b', type: 'solid' as const },
          },
        },
        {
          scale: true,
          position: 'right' as const,
          gridIndex: 1,
          axisLine: { show: false },
          axisLabel: {
            color: '#64748b',
            fontSize: 11,
          },
          splitLine: { show: false },
        },
      ],
      dataZoom: [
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
          handleStyle: { color: '#3b82f6' },
          textStyle: { color: '#94a3b8' },
          borderColor: '#1e293b',
        },
      ],
      series: [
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
          smooth: true,
          lineStyle: { color: '#facc15', width: 2 },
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
              return candle.close >= candle.open ? 'rgba(22, 163, 74, 0.3)' : 'rgba(220, 38, 38, 0.3)'
            },
          },
        },
      ],
      tooltip: {
        trigger: 'axis' as const,
        axisPointer: { type: 'cross' as const },
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
      },
    }),
    [echartsData, dates, movingAverage, volumes, candles, lastCandle, change, changePercent, changeColor, metadata]
  )

  // Exemple 3 : Avec indicateurs RSI et MACD
  const candlestickWithIndicators = useMemo(
    () => ({
      ...baseConfig,
      grid: [
        { left: '8%', right: '12%', bottom: '65%', top: '15%' },
        { left: '8%', right: '12%', bottom: '40%', top: '50%' },
        { left: '8%', right: '12%', bottom: '15%', top: '65%' },
      ],
      graphic: [
        {
          type: 'group',
          left: 20,
          top: 20,
          children: [
            {
              type: 'text',
              style: {
                text: `${metadata.symbol}\n${metadata.exchange} · ${metadata.timeframe}`,
                fontSize: 14,
                fontWeight: 'bold',
                fill: '#e2e8f0',
              },
            },
            {
              type: 'text',
              left: 0,
              top: 35,
              style: {
                text: `${lastCandle.close.toFixed(2)} ${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
                fontSize: 12,
                fill: changeColor,
              },
            },
            {
              type: 'text',
              left: 0,
              top: 55,
              style: {
                text: `RSI(14): ${rsi[rsi.length - 1].toFixed(2)}`,
                fontSize: 11,
                fill: rsi[rsi.length - 1] > 70 ? '#f87171' : rsi[rsi.length - 1] < 30 ? '#22c55e' : '#94a3b8',
              },
            },
          ],
        },
      ],
      xAxis: [
        { type: 'category' as const, data: dates, scale: true, boundaryGap: false, gridIndex: 0, axisLine: { show: false }, axisLabel: { show: false }, splitLine: { show: false } },
        { type: 'category' as const, data: dates, scale: true, boundaryGap: false, gridIndex: 1, axisLine: { show: false }, axisLabel: { show: false }, splitLine: { show: false } },
        {
          type: 'category' as const,
          data: dates,
          scale: true,
          boundaryGap: false,
          gridIndex: 2,
          axisLine: { show: false },
          axisLabel: {
            color: '#64748b',
            fontSize: 11,
            formatter: (value: string) => {
              const date = new Date(value)
              return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
            },
          },
          splitLine: { show: false },
        },
      ],
      yAxis: [
        {
          scale: true,
          position: 'right' as const,
          gridIndex: 0,
          axisLine: { show: false },
          axisLabel: { color: '#64748b', fontSize: 11, formatter: (value: number) => value.toFixed(0) },
          splitLine: { show: true, lineStyle: { color: '#1e293b' } },
        },
        {
          scale: true,
          position: 'right' as const,
          gridIndex: 1,
          min: 0,
          max: 100,
          axisLine: { show: false },
          axisLabel: { color: '#64748b', fontSize: 11 },
          splitLine: {
            show: true,
            lineStyle: [
              { color: '#dc2626', type: 'dashed' as const },
              { color: '#1e293b', type: 'solid' as const },
              { color: '#1e293b', type: 'solid' as const },
              { color: '#16a34a', type: 'dashed' as const },
            ] as any,
          },
        },
        {
          scale: true,
          position: 'right' as const,
          gridIndex: 2,
          axisLine: { show: false },
          axisLabel: { color: '#64748b', fontSize: 11 },
          splitLine: { show: false },
        },
      ],
      dataZoom: [
        {
          type: 'inside' as const,
          xAxisIndex: [0, 1, 2],
          start: 70,
          end: 100,
        },
        {
          type: 'slider' as const,
          xAxisIndex: [0, 1, 2],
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
          name: 'Candlestick',
          type: 'candlestick' as const,
          data: echartsData,
          xAxisIndex: 0,
          yAxisIndex: 0,
          itemStyle: { color: '#16a34a', color0: '#dc2626', borderColor: '#16a34a', borderColor0: '#dc2626' },
        },
        {
          name: 'RSI(14)',
          type: 'line' as const,
          data: rsi,
          xAxisIndex: 1,
          yAxisIndex: 1,
          lineStyle: { color: '#8b5cf6', width: 2 },
          symbol: 'none',
          markLine: {
            data: [
              { yAxis: 70, name: 'Surachat', lineStyle: { color: '#dc2626', type: 'dashed' as const } },
              { yAxis: 30, name: 'Survente', lineStyle: { color: '#16a34a', type: 'dashed' as const } },
            ],
          },
        },
        {
          name: 'MACD',
          type: 'line' as const,
          data: macd.macd,
          xAxisIndex: 2,
          yAxisIndex: 2,
          lineStyle: { color: '#3b82f6', width: 2 },
          symbol: 'none',
        },
        {
          name: 'Signal',
          type: 'line' as const,
          data: macd.signal,
          xAxisIndex: 2,
          yAxisIndex: 2,
          lineStyle: { color: '#f59e0b', width: 2 },
          symbol: 'none',
        },
        {
          name: 'Histogram',
          type: 'bar' as const,
          data: macd.histogram,
          xAxisIndex: 2,
          yAxisIndex: 2,
          itemStyle: {
            color: (params: any) => (params.value >= 0 ? 'rgba(22, 163, 74, 0.5)' : 'rgba(220, 38, 38, 0.5)'),
          },
        },
      ],
      tooltip: {
        trigger: 'axis' as const,
        axisPointer: { type: 'cross' as const },
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
      },
    }),
    [echartsData, dates, rsi, macd, lastCandle, change, changePercent, changeColor, metadata]
  )

  // Exemple 4 : Avec bandes de Bollinger et markers BUY/SELL
  const candlestickWithBollinger = useMemo(
    () => ({
      ...baseConfig,
      graphic: [
        {
          type: 'group',
          left: 20,
          top: 20,
          children: [
            {
              type: 'text',
              style: {
                text: `${metadata.symbol}\n${metadata.exchange} · ${metadata.timeframe}`,
                fontSize: 14,
                fontWeight: 'bold',
                fill: '#e2e8f0',
              },
            },
            {
              type: 'text',
              left: 0,
              top: 35,
              style: {
                text: `${lastCandle.close.toFixed(2)} ${change >= 0 ? '+' : ''}${change.toFixed(2)} (${change >= 0 ? '+' : ''}${changePercent}%)`,
                fontSize: 12,
                fill: changeColor,
              },
            },
            {
              type: 'text',
              left: 0,
              top: 55,
              style: {
                text: `O ${lastCandle.open.toFixed(2)}  H ${lastCandle.high.toFixed(2)}  L ${lastCandle.low.toFixed(2)}  C ${lastCandle.close.toFixed(2)}`,
                fontSize: 11,
                fill: '#94a3b8',
              },
            },
          ],
        },
      ],
      xAxis: {
        type: 'category' as const,
        data: dates,
        scale: true,
        boundaryGap: false,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: string) => {
            const date = new Date(value)
            return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
          },
        },
        splitLine: { show: false },
      },
      yAxis: {
        scale: true,
        position: 'right' as const,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: number) => value.toFixed(0),
        },
        splitLine: {
          show: true,
          lineStyle: { color: '#1e293b', type: 'solid' as const },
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
          name: 'Candlestick',
          type: 'candlestick' as const,
          data: echartsData,
          itemStyle: { color: '#16a34a', color0: '#dc2626', borderColor: '#16a34a', borderColor0: '#dc2626' },
        },
        {
          name: 'Bollinger Upper',
          type: 'line' as const,
          data: bollinger.upper,
          lineStyle: { color: '#8b5cf6', width: 1, type: 'dashed' as const },
          symbol: 'none',
        },
        {
          name: 'Bollinger Middle',
          type: 'line' as const,
          data: bollinger.middle,
          lineStyle: { color: '#facc15', width: 2 },
          symbol: 'none',
        },
        {
          name: 'Bollinger Lower',
          type: 'line' as const,
          data: bollinger.lower,
          lineStyle: { color: '#8b5cf6', width: 1, type: 'dashed' as const },
          symbol: 'none',
        },
        {
          name: 'BUY/SELL',
          type: 'scatter' as const,
          data: markers.map((m) => [m.coord[0], m.coord[1]]),
          symbol: 'triangle',
          symbolSize: 15,
          itemStyle: {
            color: (params: any) => {
              const marker = markers[params.dataIndex]
              return marker.itemStyle.color
            },
          },
          label: {
            show: true,
            position: 'top' as const,
            formatter: (params: any) => {
              const marker = markers[params.dataIndex]
              return marker.value
            },
            color: '#e2e8f0',
            fontSize: 10,
            fontWeight: 'bold' as const,
          },
        },
      ],
      tooltip: {
        trigger: 'axis' as const,
        axisPointer: { type: 'cross' as const },
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
      },
    }),
    [echartsData, dates, bollinger, markers, lastCandle, change, changePercent, changeColor, metadata]
  )

  // Exemple 5 : PnL cumulatif
  const pnlChart = useMemo(
    () => ({
      ...baseConfig,
      grid: {
        left: '8%',
        right: '12%',
        bottom: '15%',
        top: '15%',
      },
      graphic: [
        {
          type: 'group',
          left: 20,
          top: 20,
          children: [
            {
              type: 'text',
              style: {
                text: 'PnL Cumulatif',
                fontSize: 14,
                fontWeight: 'bold',
                fill: '#e2e8f0',
              },
            },
            {
              type: 'text',
              left: 0,
              top: 25,
              style: {
                text: `Total: ${pnl[pnl.length - 1].toFixed(2)} USDT`,
                fontSize: 12,
                fill: pnl[pnl.length - 1] >= 0 ? '#16a34a' : '#dc2626',
              },
            },
          ],
        },
      ],
      xAxis: {
        type: 'category' as const,
        data: dates,
        scale: true,
        boundaryGap: false,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: string) => {
            const date = new Date(value)
            return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`
          },
        },
        splitLine: { show: false },
      },
      yAxis: {
        scale: true,
        position: 'right' as const,
        axisLine: { show: false },
        axisLabel: {
          color: '#64748b',
          fontSize: 11,
          formatter: (value: number) => value.toFixed(0),
        },
        splitLine: {
          show: true,
          lineStyle: { color: '#1e293b', type: 'solid' as const },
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
          name: 'PnL Cumulatif',
          type: 'line' as const,
          data: pnl,
          smooth: true,
          areaStyle: {
            color: {
              type: 'linear' as const,
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(22, 163, 74, 0.3)' },
                { offset: 1, color: 'rgba(22, 163, 74, 0.05)' },
              ],
            },
          },
          lineStyle: { color: '#16a34a', width: 2 },
          symbol: 'none',
          markLine: {
            data: [{ yAxis: 0, name: 'Break-even', lineStyle: { color: '#64748b', type: 'dashed' as const } }],
          },
        },
      ],
      tooltip: {
        trigger: 'axis' as const,
        axisPointer: { type: 'cross' as const },
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        borderColor: '#334155',
        textStyle: { color: '#e2e8f0' },
      },
    }),
    [dates, pnl]
  )

  return (
    <main className="min-h-screen w-full bg-slate-950 text-slate-50 px-6 py-12">
      <section className="mx-auto flex max-w-7xl flex-col gap-10">
        <header className="space-y-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Frontend Next.js · ECharts</p>
          <h1 className="text-4xl font-semibold text-white">Exemples de graphiques</h1>
          <p className="text-base text-slate-300">
            Exemples de graphiques de trading avec ECharts : style TradingView avec colonne de prix à droite et infos OHLC en haut à gauche.
          </p>
        </header>

        <ExampleChart
          title="1. Candlestick avec infos OHLC et prix actuel"
          description="Graphique candlestick avec colonne de prix à droite, informations OHLC et change en haut à gauche, et prix actuel en haut à droite."
          option={candlestickWithInfo}
          height={600}
          notes={
            <p>
              <strong>Fonctionnalités :</strong> Colonne de prix à droite, infos OHLC dynamiques en haut à gauche, prix actuel en haut à droite avec
              timestamp, zoom et pan intégrés.
            </p>
          }
        />

        <ExampleChart
          title="2. Candlestick avec volume et moyenne mobile"
          description="Graphique principal avec bougies, moyenne mobile (20), et histogramme de volume en dessous."
          option={candlestickWithVolume}
          height={700}
          notes={
            <p>
              <strong>Fonctionnalités :</strong> Deux panneaux (prix + volume), moyenne mobile superposée, volume coloré selon la direction des bougies.
            </p>
          }
        />

        <ExampleChart
          title="3. Candlestick avec indicateurs RSI et MACD"
          description="Graphique principal avec bougies, RSI au milieu (avec zones de surachat/survente), et MACD en bas avec histogramme."
          option={candlestickWithIndicators}
          height={800}
          notes={
            <p>
              <strong>Fonctionnalités :</strong> Trois panneaux (prix, RSI, MACD), RSI avec lignes de référence à 30/70, MACD avec signal et histogramme.
            </p>
          }
        />

        <ExampleChart
          title="4. Candlestick avec bandes de Bollinger et markers BUY/SELL"
          description="Graphique avec bougies, bandes de Bollinger (upper, middle, lower), et markers de signaux d'achat/vente basés sur le RSI."
          option={candlestickWithBollinger}
          height={600}
          notes={
            <p>
              <strong>Fonctionnalités :</strong> Bandes de Bollinger avec moyenne mobile centrale, markers BUY (vert) et SELL (rouge) basés sur les
              signaux RSI.
            </p>
          }
        />

        <ExampleChart
          title="5. PnL cumulatif"
          description="Graphique montrant l'évolution du profit/perte cumulatif au fil du temps."
          option={pnlChart}
          height={500}
          notes={
            <p>
              <strong>Fonctionnalités :</strong> Aire remplie avec dégradé, ligne de break-even, affichage du PnL total en haut à gauche.
            </p>
          }
        />
      </section>
      </main>
  )
}

