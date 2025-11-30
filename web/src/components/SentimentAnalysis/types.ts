// Types pour le composant Sentiment Analysis

export interface SentimentScore {
  compound: number
  positive: number
  negative: number
  neutral: number
}

export interface SentimentHistory {
  date: string
  compound: number
  positive: number
  negative: number
  neutral: number
}

export interface SentimentAnalysisProps {
  symbol?: string
  height?: string
  onSymbolChange?: (symbol: string) => void
}

