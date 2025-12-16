import React, { useMemo } from 'react'
import { View, Text, StyleSheet, Dimensions } from 'react-native'
import Svg, { Line, Rect } from 'react-native-svg'
import { useCandlestickData } from './useCandlestickData'
import type { CandlestickChartProps } from './types'

const { width: SCREEN_WIDTH } = Dimensions.get('window')
const CHART_PADDING = 40
const CHART_WIDTH = SCREEN_WIDTH - CHART_PADDING * 2

/**
 * Composant CandlestickChart pour React Native
 * 
 * Affiche un graphique de chandelles (candlesticks) avec :
 * - Graphique candlestick interactif
 * - Informations OHLC
 * - Statistiques 24h
 */
export function CandlestickChart({
  height = 400,
  startPrice = 42000,
  symbol: initialSymbol,
  exchange: initialExchange,
  timeframe: initialTimeframe,
  showInfo = true,
}: CandlestickChartProps) {
  const symbol = initialSymbol || 'BTC/USDT'
  const exchange = initialExchange || 'Binance'
  const timeframe = initialTimeframe || '1m'

  // Hook personnalisé pour gérer les données
  const { chartData, chartInfo } = useCandlestickData(
    startPrice,
    symbol,
    exchange,
    timeframe
  )

  const { candles } = chartData
  const { lastCandle, change, changePercent, changeColor, high24h, low24h } = chartInfo

  // Calcul des dimensions du graphique
  const chartHeight = height - (showInfo ? 120 : 40)
  const chartAreaHeight = chartHeight - 40

  // Calcul des valeurs min/max pour l'échelle
  const minPrice = Math.min(...candles.map(c => c.low))
  const maxPrice = Math.max(...candles.map(c => c.high))
  const priceRange = maxPrice - minPrice
  const pricePadding = priceRange * 0.1

  // Fonction pour convertir le prix en coordonnée Y
  const priceToY = (price: number) => {
    const normalizedPrice = (price - minPrice + pricePadding) / (priceRange + pricePadding * 2)
    return chartAreaHeight - (normalizedPrice * chartAreaHeight) + 20
  }

  // Fonction pour convertir l'index en coordonnée X
  const indexToX = (index: number) => {
    return (index / (candles.length - 1)) * (SCREEN_WIDTH - CHART_PADDING * 2)
  }

  // Génération des éléments SVG pour les chandelles
  const candlestickElements = useMemo(() => {
    const visibleCandles = candles.slice(-100) // Afficher les 100 dernières chandelles
    const step = Math.max(1, Math.floor(visibleCandles.length / 50)) // Limiter à 50 chandelles visibles

    // Calcul des valeurs min/max pour cette portion visible
    const minPrice = Math.min(...visibleCandles.map(c => c.low))
    const maxPrice = Math.max(...visibleCandles.map(c => c.high))
    const priceRange = maxPrice - minPrice
    const pricePadding = priceRange * 0.1

    // Fonctions locales pour cette portion
    const priceToYLocal = (price: number) => {
      const normalizedPrice = (price - minPrice + pricePadding) / (priceRange + pricePadding * 2)
      return chartAreaHeight - (normalizedPrice * chartAreaHeight) + 20
    }

    const indexToXLocal = (index: number) => {
      return (index / (visibleCandles.length - 1)) * (SCREEN_WIDTH - CHART_PADDING * 2)
    }

    return visibleCandles
      .filter((_, index) => index % step === 0)
      .map((candle, index) => {
        const x = indexToXLocal(index * step)
        const isBullish = candle.close >= candle.open
        const bodyTop = priceToYLocal(Math.max(candle.open, candle.close))
        const bodyBottom = priceToYLocal(Math.min(candle.open, candle.close))
        const bodyHeight = Math.abs(bodyBottom - bodyTop) || 2
        const wickTop = priceToYLocal(candle.high)
        const wickBottom = priceToYLocal(candle.low)

        return (
          <React.Fragment key={index}>
            {/* Mèche (wick) */}
            <Line
              x1={x}
              y1={wickTop}
              x2={x}
              y2={wickBottom}
              stroke={isBullish ? '#16a34a' : '#dc2626'}
              strokeWidth={1}
            />
            {/* Corps (body) */}
            <Rect
              x={x - 3}
              y={bodyTop}
              width={6}
              height={bodyHeight}
              fill={isBullish ? '#16a34a' : '#dc2626'}
            />
          </React.Fragment>
        )
      })
  }, [candles, chartAreaHeight])

  return (
    <View style={[styles.container, { height }]}>
      {/* Informations en haut */}
      {showInfo && (
        <View style={styles.infoContainer}>
          <View style={styles.infoRow}>
            <Text style={styles.symbolText}>{symbol}</Text>
            <Text style={[styles.priceText, { color: changeColor }]}>
              ${lastCandle.close.toFixed(2)}
            </Text>
          </View>
          <View style={styles.infoRow}>
            <Text style={styles.exchangeText}>{exchange} • {timeframe}</Text>
            <Text style={[styles.changeText, { color: changeColor }]}>
              {change >= 0 ? '+' : ''}{change.toFixed(2)} ({changePercent}%)
            </Text>
          </View>
          <View style={styles.statsRow}>
            <View style={styles.statItem}>
              <Text style={styles.statLabel}>24h High</Text>
              <Text style={styles.statValue}>${high24h.toFixed(2)}</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statLabel}>24h Low</Text>
              <Text style={styles.statValue}>${low24h.toFixed(2)}</Text>
            </View>
            <View style={styles.statItem}>
              <Text style={styles.statLabel}>OHLC</Text>
              <Text style={styles.statValue}>
                O:${lastCandle.open.toFixed(0)} H:${lastCandle.high.toFixed(0)} L:${lastCandle.low.toFixed(0)} C:${lastCandle.close.toFixed(0)}
              </Text>
            </View>
          </View>
        </View>
      )}

      {/* Graphique SVG */}
      <View style={styles.chartContainer}>
        <View style={styles.chartWrapper}>
          {/* Labels de prix à gauche */}
          <View style={styles.priceLabels}>
            <Text style={styles.priceLabel}>{maxPrice.toFixed(0)}</Text>
            <Text style={styles.priceLabel}>{minPrice.toFixed(0)}</Text>
          </View>
          <Svg width={SCREEN_WIDTH - CHART_PADDING} height={chartHeight} style={styles.svg}>
            {/* Ligne de prix actuel */}
            <Line
              x1={0}
              y1={priceToY(lastCandle.close)}
              x2={SCREEN_WIDTH - CHART_PADDING * 2}
              y2={priceToY(lastCandle.close)}
              stroke={changeColor}
              strokeWidth={1}
              strokeDasharray="5,5"
              opacity={0.5}
            />
            {/* Chandelles */}
            {candlestickElements}
            {/* Axe Y - prix */}
            <Line
              x1={0}
              y1={20}
              x2={0}
              y2={chartAreaHeight + 20}
              stroke="#475569"
              strokeWidth={1}
            />
          </Svg>
        </View>
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: '#0f172a',
    borderRadius: 8,
    overflow: 'hidden',
  },
  infoContainer: {
    padding: 16,
    backgroundColor: '#1e293b',
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  symbolText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  priceText: {
    fontSize: 20,
    fontWeight: 'bold',
  },
  exchangeText: {
    fontSize: 12,
    color: '#94a3b8',
  },
  changeText: {
    fontSize: 14,
    fontWeight: '600',
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 8,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  statItem: {
    flex: 1,
  },
  statLabel: {
    fontSize: 10,
    color: '#64748b',
    marginBottom: 4,
  },
  statValue: {
    fontSize: 12,
    color: '#e2e8f0',
    fontWeight: '500',
  },
  chartContainer: {
    flex: 1,
    backgroundColor: '#0f172a',
  },
  chartWrapper: {
    flexDirection: 'row',
    flex: 1,
  },
  priceLabels: {
    width: CHART_PADDING,
    justifyContent: 'space-between',
    paddingVertical: 20,
    paddingLeft: 8,
  },
  priceLabel: {
    fontSize: 10,
    color: '#94a3b8',
  },
  svg: {
    flex: 1,
  },
})

