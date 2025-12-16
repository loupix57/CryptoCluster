import React, { useState, useMemo } from 'react'
import { View, Text, StyleSheet, ScrollView } from 'react-native'
import { IndicatorChart } from './IndicatorChart'
import type { IndicatorsPanelProps, IndicatorHistory } from './types'

// Génération de données mockées pour les indicateurs
const generateIndicatorData = (name: string, baseValue: number): IndicatorHistory => {
  const history = Array.from({ length: 50 }, (_, i) => ({
    indicator_name: name,
    value: baseValue + (Math.random() - 0.5) * 20,
    timestamp: Date.now() - (50 - i) * 60000,
  }))
  return {
    indicator_name: name,
    history,
  }
}

/**
 * Composant principal du panneau d'indicateurs techniques
 */
export function IndicatorsPanel({
  exchange = 'Binance',
  symbol = 'BTC/USDT',
  height = 600,
  showControls = true,
}: IndicatorsPanelProps) {
  const [selectedIndicators] = useState<string[]>(['RSI', 'MACD', 'Bollinger Bands'])

  // Génération des indicateurs mockés
  const indicators = useMemo(() => {
    return selectedIndicators.map(name => {
      let baseValue = 50
      if (name === 'RSI') baseValue = 55
      if (name === 'MACD') baseValue = 0
      if (name === 'Bollinger Bands') baseValue = 50
      return generateIndicatorData(name, baseValue)
    })
  }, [selectedIndicators])

  return (
    <View style={[styles.container, { height }]}>
      {showControls && (
        <View style={styles.header}>
          <Text style={styles.title}>Indicateurs Techniques</Text>
          <Text style={styles.subtitle}>
            {symbol} sur {exchange}
          </Text>
        </View>
      )}
      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {indicators.map((indicator) => (
          <IndicatorChart key={indicator.indicator_name} indicator={indicator} height={200} />
        ))}
      </ScrollView>
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: '#0f172a',
    borderRadius: 8,
    padding: 16,
  },
  header: {
    marginBottom: 16,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: '#94a3b8',
  },
  scrollView: {
    flex: 1,
  },
})

