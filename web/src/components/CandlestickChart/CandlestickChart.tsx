'use client'

import { useState, useRef, useCallback, useEffect } from 'react'
import ReactECharts from 'echarts-for-react'
import { useCandlestickData } from './useCandlestickData'
import { useCandlestickConfig } from './useCandlestickConfig'
import { ChartControls, SYMBOLS } from './ChartControls'
import { ContextMenu } from './ContextMenu'
import type { CandlestickChartProps } from './types'

/**
 * Composant CandlestickChart
 * 
 * Graphique simplifié affichant uniquement les chandelles (candlesticks).
 * Contrôles interactifs intégrés directement dans le graphique :
 * - Boutons de symboles rapides (en haut)
 * - Menu d'options (en haut à droite)
 * - Boutons de timeframe (en bas)
 * - Animations fluides lors des changements
 * 
 * Props :
 * - fullScreen: Si true, le graphique occupe tout l'écran (défaut: false)
 * - height: Hauteur personnalisée (défaut: '600px')
 * - className: Classes CSS supplémentaires
 * - startPrice: Prix de départ pour génération données (défaut: 42000)
 * - symbol: Symbole initial (ex: "BTC/USDT")
 * - exchange: Exchange initial (ex: "Binance")
 * - timeframe: Timeframe initial (ex: "1m", "5m", "1h")
 * - showInfo: Afficher les infos OHLC en haut (défaut: true)
 * - showTooltip: Afficher le tooltip au survol (défaut: true)
 * - onSymbolChange: Callback lors du changement de symbole
 * - onExchangeChange: Callback lors du changement d'exchange
 * - onTimeframeChange: Callback lors du changement de timeframe
 * 
 * Architecture :
 * - Même structure modulaire que FullScreenChart
 * - Simplifié pour afficher uniquement les chandelles
 * - Contrôles interactifs intégrés avec animations
 */
export function CandlestickChart({
  fullScreen = false,
  height = '600px',
  className = '',
  startPrice = 42000,
  symbol: initialSymbol,
  exchange: initialExchange,
  timeframe: initialTimeframe,
  showInfo: initialShowInfo = true,
  showTooltip = true,
  showControls = true,
  onSymbolChange: externalOnSymbolChange,
  onExchangeChange: externalOnExchangeChange,
  onTimeframeChange: externalOnTimeframeChange,
}: CandlestickChartProps = {}) {
  // État interne pour les contrôles
  const [symbol, setSymbol] = useState(initialSymbol || 'BTC/USDT')
  const [exchange, setExchange] = useState(initialExchange || 'Binance')
  const [timeframe, setTimeframe] = useState(initialTimeframe || '1m')
  const [showInfo, setShowInfo] = useState(initialShowInfo)
  const [isFullscreen, setIsFullscreen] = useState(fullScreen)
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number } | null>(null)

  // Référence pour le graphique ECharts (pour reset zoom)
  const chartRef = useRef<any>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  // Synchroniser avec la prop fullScreen si elle change
  useEffect(() => {
    setIsFullscreen(fullScreen)
  }, [fullScreen])

  // Trouver le prix de départ selon le symbole
  const currentSymbolData = SYMBOLS.find((s) => s.value === symbol)
  const currentStartPrice = currentSymbolData?.price || startPrice

  // Hook personnalisé pour gérer les données
  const { chartData, chartInfo } = useCandlestickData(
    currentStartPrice,
    symbol,
    exchange,
    timeframe
  )

  // Hook personnalisé pour générer la configuration ECharts
  const chartOption = useCandlestickConfig(chartData, chartInfo, showInfo, showTooltip)

  // Handlers pour les changements
  const handleSymbolChange = useCallback(
    (newSymbol: string) => {
      setSymbol(newSymbol)
      externalOnSymbolChange?.(newSymbol)
    },
    [externalOnSymbolChange]
  )

  const handleExchangeChange = useCallback(
    (newExchange: string) => {
      setExchange(newExchange)
      externalOnExchangeChange?.(newExchange)
    },
    [externalOnExchangeChange]
  )

  const handleTimeframeChange = useCallback(
    (newTimeframe: string) => {
      setTimeframe(newTimeframe)
      externalOnTimeframeChange?.(newTimeframe)
    },
    [externalOnTimeframeChange]
  )

  const handleToggleInfo = useCallback(() => {
    setShowInfo((prev) => !prev)
  }, [])

  const handleResetZoom = useCallback(() => {
    if (chartRef.current) {
      const chartInstance = chartRef.current.getEchartsInstance()
      chartInstance.dispatchAction({
        type: 'dataZoom',
        start: 70,
        end: 100,
      })
    }
  }, [])

  const handleToggleFullscreen = useCallback(() => {
    setIsFullscreen((prev) => {
      const newValue = !prev
      // Si on passe en plein écran, on peut utiliser l'API du navigateur
      if (newValue && !prev) {
        // Optionnel : utiliser l'API Fullscreen du navigateur
        if (document.documentElement.requestFullscreen) {
          document.documentElement.requestFullscreen().catch(() => {
            // Ignorer les erreurs (utilisateur a annulé, etc.)
          })
        }
      } else if (!newValue && prev) {
        // Sortir du plein écran
        if (document.exitFullscreen) {
          document.exitFullscreen().catch(() => {
            // Ignorer les erreurs
          })
        }
      }
      return newValue
    })
  }, [])

  // Gestion du menu contextuel
  const handleContextMenu = useCallback((event: React.MouseEvent) => {
    event.preventDefault()
    setContextMenu({
      x: event.clientX,
      y: event.clientY,
    })
  }, [])

  const handleCloseContextMenu = useCallback(() => {
    setContextMenu(null)
  }, [])

  const containerClass = isFullscreen
    ? 'fixed inset-0 w-full h-full bg-slate-950 overflow-hidden p-0 m-0'
    : `relative w-full bg-slate-950 rounded-lg overflow-hidden ${className}`

  const containerStyle = isFullscreen
    ? { width: '100%', height: '100%', margin: 0, padding: 0 }
    : { width: '100%', height, margin: 0, padding: 0 }

  return (
    <div
      ref={containerRef}
      className={containerClass}
      style={containerStyle}
      onContextMenu={handleContextMenu}
    >
      {/* Graphique ECharts */}
      <ReactECharts
        ref={chartRef}
        option={chartOption}
        style={{ width: '100%', height: '100%', margin: 0, padding: 0 }}
        opts={{ renderer: 'canvas', devicePixelRatio: 2 }}
      />

      {/* Contrôles interactifs intégrés */}
      {showControls && (
        <ChartControls
          symbol={symbol}
          exchange={exchange}
          timeframe={timeframe}
          onSymbolChange={handleSymbolChange}
          onExchangeChange={handleExchangeChange}
          onTimeframeChange={handleTimeframeChange}
          onToggleInfo={handleToggleInfo}
          onResetZoom={handleResetZoom}
          onToggleFullscreen={handleToggleFullscreen}
          showInfo={showInfo}
          isFullscreen={isFullscreen}
        />
      )}

      {/* Menu contextuel */}
      {showControls && contextMenu && (
        <ContextMenu
          x={contextMenu.x}
          y={contextMenu.y}
          symbol={symbol}
          exchange={exchange}
          timeframe={timeframe}
          showInfo={showInfo}
          isFullscreen={isFullscreen}
          onSymbolChange={handleSymbolChange}
          onExchangeChange={handleExchangeChange}
          onTimeframeChange={handleTimeframeChange}
          onToggleInfo={handleToggleInfo}
          onResetZoom={handleResetZoom}
          onToggleFullscreen={handleToggleFullscreen}
          onClose={handleCloseContextMenu}
        />
      )}
    </div>
  )
}

