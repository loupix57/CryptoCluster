// Types pour le gestionnaire de stratégies

export interface StrategyInfo {
  name: string
  description?: string
  params?: Record<string, any>
  active: boolean
}

export interface StrategyPerformance {
  strategy_name: string
  total_trades: number
  winning_trades: number
  losing_trades: number
  win_rate: number
  total_pnl: number
  total_pnl_percent: number
}

export interface StrategyConfig {
  name: string
  label: string
  description: string
  params: {
    name: string
    label: string
    type: 'number' | 'boolean' | 'string'
    default: any
    min?: number
    max?: number
    step?: number
    options?: string[]
  }[]
  color: string
}

export interface StrategiesManagerProps {
  height?: string | number
  className?: string
}

