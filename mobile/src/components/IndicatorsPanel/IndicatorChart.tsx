import React, { useMemo } from 'react'
import { View, Text, StyleSheet, Dimensions } from 'react-native'
import Svg, { Line, Polyline } from 'react-native-svg'
import type { IndicatorHistory } from './types'

const { width: SCREEN_WIDTH } = Dimensions.get('window')
const CHART_PADDING = 40

interface IndicatorChartProps {
  indicator: IndicatorHistory
  height?: number
}

/**
 * Composant pour afficher un graphique d'indicateur technique
 */
export function IndicatorChart({
  indicator,
  height = 200,
}: IndicatorChartProps) {
  const history = indicator.history || []
  const latestValue = history.length > 0 ? history[history.length - 1].value : 0

  // Calcul des dimensions
  const chartWidth = SCREEN_WIDTH - CHART_PADDING * 2
  const chartHeight = height - 60
  const chartAreaHeight = chartHeight - 20

  // Calcul des valeurs min/max
  const values = history.map(h => h.value)
  const minValue = Math.min(...values, 0)
  const maxValue = Math.max(...values, 100)
  const valueRange = maxValue - minValue || 1
  const valuePadding = valueRange * 0.1

  // Fonction pour convertir la valeur en coordonnée Y
  const valueToY = (value: number) => {
    const normalizedValue = (value - minValue + valuePadding) / (valueRange + valuePadding * 2)
    return chartAreaHeight - (normalizedValue * chartAreaHeight) + 10
  }

  // Fonction pour convertir l'index en coordonnée X
  const indexToX = (index: number) => {
    return (index / (history.length - 1 || 1)) * chartWidth
  }

  // Génération des points pour la ligne de l'indicateur
  const linePoints = useMemo(() => {
    if (history.length === 0) return []

    const visibleHistory = history.slice(-50) // Limiter à 50 points
    const chartW = SCREEN_WIDTH - CHART_PADDING * 2
    const chartH = chartHeight - 20
    const vals = visibleHistory.map(h => h.value)
    const minVal = Math.min(...vals, 0)
    const maxVal = Math.max(...vals, 100)
    const valRange = maxVal - minVal || 1
    const valPadding = valRange * 0.1

    const valueToYLocal = (value: number) => {
      const normalizedValue = (value - minVal + valPadding) / (valRange + valPadding * 2)
      return chartH - (normalizedValue * chartH) + 10
    }

    const indexToXLocal = (index: number) => {
      return (index / (visibleHistory.length - 1 || 1)) * chartW
    }

    return visibleHistory.map((item, index) => {
      const x = indexToXLocal(index)
      const y = valueToYLocal(item.value)
      return { x, y }
    })
  }, [history, chartHeight])

  // Couleur selon le type d'indicateur
  const getIndicatorColor = (name: string) => {
    if (name.toLowerCase().includes('rsi')) return '#3b82f6'
    if (name.toLowerCase().includes('macd')) return '#8b5cf6'
    if (name.toLowerCase().includes('bollinger')) return '#f59e0b'
    return '#10b981'
  }

  const color = getIndicatorColor(indicator.indicator_name)

  return (
    <View style={[styles.container, { height }]}>
      <View style={styles.header}>
        <Text style={styles.title}>{indicator.indicator_name}</Text>
        <Text style={[styles.value, { color }]}>
          {latestValue.toFixed(2)}
        </Text>
      </View>
      <View style={styles.chartContainer}>
        <Svg width={chartWidth} height={chartHeight}>
          {/* Ligne de référence pour la valeur actuelle */}
          {history.length > 1 && (
            <Line
              x1={0}
              y1={valueToY(latestValue)}
              x2={chartWidth}
              y2={valueToY(latestValue)}
              stroke={color}
              strokeWidth={1}
              strokeDasharray="5,5"
              opacity={0.3}
            />
          )}
          {/* Ligne de l'indicateur */}
          {linePoints.length > 1 && (
            <Polyline
              points={linePoints.map(p => `${p.x},${p.y}`).join(' ')}
              fill="none"
              stroke={color}
              strokeWidth={2}
            />
          )}
        </Svg>
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: '#1e293b',
    borderRadius: 8,
    padding: 12,
    marginBottom: 12,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  title: {
    fontSize: 14,
    fontWeight: '600',
    color: '#e2e8f0',
  },
  value: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  chartContainer: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
})

