import React, { useState } from 'react'
import { StatusBar } from 'expo-status-bar'
import { StyleSheet, View, ScrollView, Text, TouchableOpacity } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { CandlestickChart } from './src/components/CandlestickChart'
import { IndicatorsPanel } from './src/components/IndicatorsPanel'

export default function App() {
  const [symbol, setSymbol] = useState('BTC/USDT')
  const [exchange, setExchange] = useState('Binance')
  const [timeframe, setTimeframe] = useState('1m')
  const [activeTab, setActiveTab] = useState<'chart' | 'indicators'>('chart')

  const symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT']
  const timeframes = ['1m', '5m', '15m', '1h', '4h', '1d']

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="light" />
      
      {/* En-tête */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>CryptoCluster</Text>
        <Text style={styles.headerSubtitle}>Graphiques Financiers</Text>
      </View>

      {/* Sélecteur de symboles */}
      <View style={styles.symbolSelector}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          {symbols.map((sym) => (
            <TouchableOpacity
              key={sym}
              style={[
                styles.symbolButton,
                symbol === sym && styles.symbolButtonActive,
              ]}
              onPress={() => setSymbol(sym)}
            >
              <Text
                style={[
                  styles.symbolButtonText,
                  symbol === sym && styles.symbolButtonTextActive,
                ]}
              >
                {sym}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </View>

      {/* Sélecteur de timeframes */}
      <View style={styles.timeframeSelector}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          {timeframes.map((tf) => (
            <TouchableOpacity
              key={tf}
              style={[
                styles.timeframeButton,
                timeframe === tf && styles.timeframeButtonActive,
              ]}
              onPress={() => setTimeframe(tf)}
            >
              <Text
                style={[
                  styles.timeframeButtonText,
                  timeframe === tf && styles.timeframeButtonTextActive,
                ]}
              >
                {tf}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </View>

      {/* Onglets */}
      <View style={styles.tabs}>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'chart' && styles.tabActive]}
          onPress={() => setActiveTab('chart')}
        >
          <Text
            style={[styles.tabText, activeTab === 'chart' && styles.tabTextActive]}
          >
            Graphique
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'indicators' && styles.tabActive]}
          onPress={() => setActiveTab('indicators')}
        >
          <Text
            style={[
              styles.tabText,
              activeTab === 'indicators' && styles.tabTextActive,
            ]}
          >
            Indicateurs
          </Text>
        </TouchableOpacity>
      </View>

      {/* Contenu */}
      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        {activeTab === 'chart' && (
          <View style={styles.chartContainer}>
            <CandlestickChart
              height={500}
              symbol={symbol}
              exchange={exchange}
              timeframe={timeframe}
              showInfo={true}
              onSymbolChange={setSymbol}
              onExchangeChange={setExchange}
              onTimeframeChange={setTimeframe}
            />
          </View>
        )}

        {activeTab === 'indicators' && (
          <View style={styles.indicatorsContainer}>
            <IndicatorsPanel
              symbol={symbol}
              exchange={exchange}
              height={800}
              showControls={true}
              onSymbolChange={setSymbol}
              onExchangeChange={setExchange}
            />
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
  },
  header: {
    padding: 16,
    backgroundColor: '#1e293b',
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 4,
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#94a3b8',
  },
  symbolSelector: {
    paddingVertical: 12,
    paddingHorizontal: 16,
    backgroundColor: '#1e293b',
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  symbolButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    marginRight: 8,
    borderRadius: 20,
    backgroundColor: '#334155',
  },
  symbolButtonActive: {
    backgroundColor: '#3b82f6',
  },
  symbolButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#94a3b8',
  },
  symbolButtonTextActive: {
    color: '#ffffff',
  },
  timeframeSelector: {
    paddingVertical: 12,
    paddingHorizontal: 16,
    backgroundColor: '#1e293b',
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  timeframeButton: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    marginRight: 8,
    borderRadius: 16,
    backgroundColor: '#334155',
  },
  timeframeButtonActive: {
    backgroundColor: '#3b82f6',
  },
  timeframeButtonText: {
    fontSize: 12,
    fontWeight: '500',
    color: '#94a3b8',
  },
  timeframeButtonTextActive: {
    color: '#ffffff',
  },
  tabs: {
    flexDirection: 'row',
    backgroundColor: '#1e293b',
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  tab: {
    flex: 1,
    paddingVertical: 12,
    alignItems: 'center',
    borderBottomWidth: 2,
    borderBottomColor: 'transparent',
  },
  tabActive: {
    borderBottomColor: '#3b82f6',
  },
  tabText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#94a3b8',
  },
  tabTextActive: {
    color: '#3b82f6',
  },
  content: {
    flex: 1,
  },
  chartContainer: {
    padding: 16,
  },
  indicatorsContainer: {
    padding: 16,
  },
})
