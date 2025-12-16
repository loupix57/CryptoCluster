// Types pour le composant CandlestickChart

export interface ChartMetadata {
  symbol: string
  exchange: string
  timeframe: string
}

export interface CandleData {
  open: number
  high: number
  low: number
  close: number
  timestamp: number
  time: string
}

export interface ChartData {
  candles: CandleData[]
  dates: string[]
  metadata: ChartMetadata
}

export interface ChartInfo {
  lastCandle: CandleData
  prevCandle: CandleData
  change: number
  changePercent: string
  changeColor: string
  high24h: number
  low24h: number
  currentTime: string
}

export interface CandlestickChartProps {
  height?: number
  startPrice?: number
  symbol?: string
  exchange?: string
  timeframe?: string
  showInfo?: boolean
  onSymbolChange?: (symbol: string) => void
  onExchangeChange?: (exchange: string) => void
  onTimeframeChange?: (timeframe: string) => void
}

