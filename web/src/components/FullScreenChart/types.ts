// Types pour le composant FullScreenChart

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
}

export interface ChartData {
  candles: CandleData[]
  echartsData: [number, number, number, number][]
  dates: string[]
  movingAverage: number[]
  volumes: number[]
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
  volume24h: number
  currentTime: string
}

export interface ChartProps {
  fullScreen?: boolean
  height?: string | number
  className?: string
  startPrice?: number
  symbol?: string
}

