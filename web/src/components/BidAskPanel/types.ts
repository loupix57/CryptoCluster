export interface BidAskData {
  exchange: string
  symbol: string
  bid: number
  ask: number
  spread: number
  spreadPercent: number
  timestamp: number
}

export interface BidAskPanelProps {
  symbols?: string[]
  exchanges?: string[]
  height?: string
  className?: string
  refreshInterval?: number
}

