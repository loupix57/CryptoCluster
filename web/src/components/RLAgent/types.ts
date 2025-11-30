// Types pour le composant RL Agent

export interface QTable {
  [state: string]: {
    [action: string]: number
  }
}

export interface RLAction {
  date: string
  state: string
  action: string
  reward: number
  qValue: number
}

export interface RLConfig {
  epsilon: number
  learningRate: number
  discountFactor: number
}

export interface RLAgentProps {
  height?: string
}

