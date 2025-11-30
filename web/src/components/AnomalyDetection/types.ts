// Types pour le composant Anomaly Detection

export interface Anomaly {
  time: string
  price: number
  severity: 'low' | 'medium' | 'high'
  zScore: string
}

export interface AnomalyDetector {
  id: string
  name: string
  description: string
  threshold: number
}

export interface AnomalyStats {
  total: number
  high: number
  medium: number
  low: number
  frequency: number
}

export interface AnomalyDetectionProps {
  symbol?: string
  exchange?: string
  height?: string
  onSymbolChange?: (symbol: string) => void
  onExchangeChange?: (exchange: string) => void
}

