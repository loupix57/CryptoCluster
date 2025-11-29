import { useMemo } from 'react'
import {
  generateCandles,
  convertToEChartsFormat,
  generateDates,
  generateMetadata,
} from '@/lib/mockData'
import type { ChartData, ChartInfo, ChartMetadata } from './types'

// Hook personnalisé pour gérer les données du graphique candlestick uniquement
export function useCandlestickData(
  startPrice = 42000,
  customSymbol?: string,
  customExchange?: string,
  customTimeframe?: string
) {
  // Génération des données mockées
  const candles = useMemo(() => generateCandles(200, startPrice), [startPrice])
  const echartsData = useMemo(() => convertToEChartsFormat(candles), [candles])
  const dates = useMemo(() => generateDates(candles), [candles])
  
  const baseMetadata = useMemo(() => generateMetadata(), [])
  const metadata: ChartMetadata = useMemo(
    () => ({
      symbol: customSymbol || baseMetadata.symbol,
      exchange: customExchange || baseMetadata.exchange,
      timeframe: customTimeframe || baseMetadata.timeframe,
    }),
    [customSymbol, customExchange, customTimeframe, baseMetadata]
  )

  // Calcul des informations dérivées
  const chartInfo = useMemo<ChartInfo>(() => {
    const lastCandle = candles[candles.length - 1]
    const prevCandle = candles[candles.length - 2]
    const change = lastCandle.close - prevCandle.close
    const changePercent = ((change / prevCandle.close) * 100).toFixed(2)
    const changeColor = change >= 0 ? '#16a34a' : '#dc2626'
    const high24h = Math.max(...candles.map(c => c.high))
    const low24h = Math.min(...candles.map(c => c.low))
    const currentTime = new Date().toLocaleTimeString('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })

    return {
      lastCandle,
      prevCandle,
      change,
      changePercent,
      changeColor,
      high24h,
      low24h,
      currentTime,
    }
  }, [candles])

  const chartData: ChartData = useMemo(
    () => ({
      candles,
      echartsData,
      dates,
      metadata,
    }),
    [candles, echartsData, dates, metadata]
  )

  return {
    chartData,
    chartInfo,
  }
}

