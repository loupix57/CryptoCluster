// Types pour le panneau d'indicateurs techniques

export interface IndicatorValue {
  value: number
  timestamp_ms: number
}

export interface IndicatorHistory {
  exchange_id: string
  symbol: string
  indicator_name: string
  history: IndicatorValue[]
  count: number
}

export interface IndicatorAlert {
  id: string
  indicator_name: string
  symbol: string
  exchange: string
  condition: 'above' | 'below'
  threshold: number
  active: boolean
  triggered: boolean
  lastTriggered?: number
}

export interface IndicatorConfig {
  name: string
  label: string
  description: string
  min: number
  max: number
  defaultThreshold?: number
  color: string
  unit?: string
}

export interface IndicatorsPanelProps {
  exchange?: string
  symbol?: string
  height?: string | number
  className?: string
  showControls?: boolean
  onExchangeChange?: (exchange: string) => void
  onSymbolChange?: (symbol: string) => void
}

