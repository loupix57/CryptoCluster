import { useMemo } from 'react'
import {
  generateCandles,
  convertToEChartsFormat,
  generateDates,
  buildSimpleMovingAverage,
  generateVolumes,
  generateMetadata,
} from '@/lib/mockData'
import type { ChartData, ChartInfo, ChartMetadata } from './types'

// Hook personnalisé pour gérer toutes les données du graphique
export function useChartData(startPrice = 42000, customSymbol?: string) {
  // Génération des données mockées avec prix de départ personnalisable
  const candles = useMemo(() => generateCandles(200, startPrice), [startPrice])
  const echartsData = useMemo(() => convertToEChartsFormat(candles), [candles])
  const dates = useMemo(() => generateDates(candles), [candles])
  const movingAverage = useMemo(() => buildSimpleMovingAverage(candles, 20), [candles])
  const volumes = useMemo(() => generateVolumes(candles), [candles])
  const metadata = useMemo<ChartMetadata>(() => {
    const defaultMetadata = generateMetadata()
    return customSymbol
      ? { ...defaultMetadata, symbol: customSymbol }
      : defaultMetadata
  }, [customSymbol])

  // Calcul des informations dérivées
  const chartInfo = useMemo<ChartInfo>(() => {
    const lastCandle = candles[candles.length - 1]
    const prevCandle = candles[candles.length - 2]
    const change = lastCandle.close - prevCandle.close
    const changePercent = ((change / prevCandle.close) * 100).toFixed(2)
    const changeColor = change >= 0 ? '#16a34a' : '#dc2626'
    const high24h = Math.max(...candles.map(c => c.high))
    const low24h = Math.min(...candles.map(c => c.low))
    const volume24h = volumes.reduce((sum, v) => sum + v, 0)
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
      volume24h,
      currentTime,
    }
  }, [candles, volumes])

  const chartData: ChartData = useMemo(
    () => ({
      candles,
      echartsData,
      dates,
      movingAverage,
      volumes,
      metadata,
    }),
    [candles, echartsData, dates, movingAverage, volumes, metadata]
  )

  return {
    chartData,
    chartInfo,
  }
}

