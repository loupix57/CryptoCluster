// Configuration des widgets disponibles pour le dashboard

import type { DashboardWidgetType } from './types'

export interface WidgetConfig {
  type: DashboardWidgetType
  label: string
  description: string
  icon: string
  defaultWidth: number
  defaultHeight: number
  minWidth: number
  minHeight: number
  maxWidth?: number
  maxHeight?: number
  color: string
}

/**
 * Configuration des widgets disponibles
 */
export const WIDGET_CONFIGS: Record<DashboardWidgetType, WidgetConfig> = {
  'candlestick-chart': {
    type: 'candlestick-chart',
    label: 'Graphique Candlestick',
    description: 'Graphique de chandelles avec contrôles interactifs',
    icon: '📈',
    defaultWidth: 6,
    defaultHeight: 8,
    minWidth: 4,
    minHeight: 6,
    maxWidth: 12,
    maxHeight: 12,
    color: '#3b82f6',
  },
  'indicators-panel': {
    type: 'indicators-panel',
    label: 'Indicateurs Techniques',
    description: 'Panneau d\'indicateurs techniques avec alertes',
    icon: '📊',
    defaultWidth: 6,
    defaultHeight: 8,
    minWidth: 4,
    minHeight: 6,
    maxWidth: 12,
    maxHeight: 12,
    color: '#8b5cf6',
  },
  'strategies-manager': {
    type: 'strategies-manager',
    label: 'Gestionnaire de Stratégies',
    description: 'Gérer et configurer les stratégies de trading',
    icon: '⚙️',
    defaultWidth: 6,
    defaultHeight: 6,
    minWidth: 4,
    minHeight: 4,
    maxWidth: 12,
    maxHeight: 10,
    color: '#10b981',
  },
  'price-prediction': {
    type: 'price-prediction',
    label: 'Prédiction de Prix',
    description: 'Prédictions ML de prix avec graphiques',
    icon: '🔮',
    defaultWidth: 4,
    defaultHeight: 6,
    minWidth: 3,
    minHeight: 4,
    maxWidth: 8,
    maxHeight: 10,
    color: '#f59e0b',
  },
  'anomaly-detection': {
    type: 'anomaly-detection',
    label: 'Détection d\'Anomalies',
    description: 'Détecter les anomalies dans les données de marché',
    icon: '⚠️',
    defaultWidth: 4,
    defaultHeight: 6,
    minWidth: 3,
    minHeight: 4,
    maxWidth: 8,
    maxHeight: 10,
    color: '#ef4444',
  },
  'sentiment-analysis': {
    type: 'sentiment-analysis',
    label: 'Analyse de Sentiment',
    description: 'Analyser le sentiment des news et tweets',
    icon: '💬',
    defaultWidth: 4,
    defaultHeight: 5,
    minWidth: 3,
    minHeight: 4,
    maxWidth: 8,
    maxHeight: 8,
    color: '#ec4899',
  },
  'rl-agent': {
    type: 'rl-agent',
    label: 'Agent RL',
    description: 'Visualiser l\'agent de reinforcement learning',
    icon: '🤖',
    defaultWidth: 4,
    defaultHeight: 6,
    minWidth: 3,
    minHeight: 4,
    maxWidth: 8,
    maxHeight: 10,
    color: '#06b6d4',
  },
  'bid-ask-panel': {
    type: 'bid-ask-panel',
    label: 'Bid / Ask',
    description: 'Afficher les prix bid et ask de différents tickers',
    icon: '💰',
    defaultWidth: 4,
    defaultHeight: 6,
    minWidth: 3,
    minHeight: 4,
    maxWidth: 8,
    maxHeight: 10,
    color: '#14b8a6',
  },
  'model-manager': {
    type: 'model-manager',
    label: 'Gestionnaire de Modèles',
    description: 'Gérer les modèles ML et leurs performances',
    icon: '🧠',
    defaultWidth: 6,
    defaultHeight: 6,
    minWidth: 4,
    minHeight: 4,
    maxWidth: 12,
    maxHeight: 10,
    color: '#6366f1',
  },
  custom: {
    type: 'custom',
    label: 'Widget Personnalisé',
    description: 'Widget personnalisé',
    icon: '➕',
    defaultWidth: 4,
    defaultHeight: 4,
    minWidth: 2,
    minHeight: 2,
    maxWidth: 12,
    maxHeight: 12,
    color: '#64748b',
  },
}

// Liste des widgets disponibles
export const AVAILABLE_WIDGETS = Object.keys(WIDGET_CONFIGS) as DashboardWidgetType[]

// Widgets recommandés pour commencer
export const RECOMMENDED_WIDGETS: DashboardWidgetType[] = [
  'candlestick-chart',
  'indicators-panel',
  'strategies-manager',
]

