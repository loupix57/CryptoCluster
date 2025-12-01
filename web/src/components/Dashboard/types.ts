// Types pour le système de dashboard modulaire

export type DashboardWidgetType =
  | 'candlestick-chart'
  | 'indicators-panel'
  | 'strategies-manager'
  | 'price-prediction'
  | 'anomaly-detection'
  | 'sentiment-analysis'
  | 'rl-agent'
  | 'model-manager'
  | 'bid-ask-panel'
  | 'custom'

export interface DashboardWidget {
  id: string
  type: DashboardWidgetType
  title: string
  x: number // Position en colonnes (grid)
  y: number // Position en lignes (grid)
  w: number // Largeur en colonnes
  h: number // Hauteur en lignes
  config?: Record<string, any> // Configuration spécifique au widget
  minimized?: boolean
  isDragging?: boolean // État de drag en cours
}

export interface DashboardLayout {
  id: string
  name: string
  widgets: DashboardWidget[]
  columns: number // Nombre de colonnes dans la grille
  rowHeight: number // Hauteur d'une ligne en pixels
}

export interface DashboardProps {
  layout?: DashboardLayout
  onLayoutChange?: (layout: DashboardLayout) => void
  fullScreen?: boolean
  className?: string
}

