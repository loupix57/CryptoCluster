// Types pour le panneau d'indicateurs techniques

export interface IndicatorData {
  indicator_name: string
  value: number
  timestamp: number
}

export interface IndicatorHistory {
  indicator_name: string
  history: IndicatorData[]
}

export interface IndicatorsPanelProps {
  exchange?: string
  symbol?: string
  height?: number
  showControls?: boolean
  onExchangeChange?: (exchange: string) => void
  onSymbolChange?: (symbol: string) => void
}

