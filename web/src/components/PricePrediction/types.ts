// Types pour le composant Price Prediction

export interface PricePrediction {
  date: string
  actual: number
  predicted: number
}

export interface PredictionMetrics {
  mae: number
  rmse: number
  mape: number
}

export interface MLModel {
  id: string
  name: string
  type: 'sklearn' | 'xgboost'
  accuracy: number
  loaded: boolean
  features: string[]
}

export interface PricePredictionProps {
  symbol?: string
  exchange?: string
  height?: string
  onSymbolChange?: (symbol: string) => void
  onExchangeChange?: (exchange: string) => void
}

