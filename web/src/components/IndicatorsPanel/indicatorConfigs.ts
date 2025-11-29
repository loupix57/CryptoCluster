// Configuration des indicateurs techniques disponibles

import type { IndicatorConfig } from './types'

/**
 * Configuration des indicateurs techniques
 * 
 * Définit les propriétés de chaque indicateur :
 * - Nom, label, description
 * - Plage de valeurs (min/max)
 * - Seuil par défaut pour les alertes
 * - Couleur pour les graphiques
 */
export const INDICATOR_CONFIGS: Record<string, IndicatorConfig> = {
  RSI: {
    name: 'RSI',
    label: 'RSI (Relative Strength Index)',
    description: 'Indicateur de momentum, mesure la force relative des mouvements de prix. Plage: 0-100',
    min: 0,
    max: 100,
    defaultThreshold: 70, // Seuil de surachat par défaut
    color: '#8b5cf6', // Violet
    unit: '',
  },
  SMA_20: {
    name: 'SMA_20',
    label: 'SMA 20 (Simple Moving Average)',
    description: 'Moyenne mobile simple sur 20 périodes',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#3b82f6', // Bleu
    unit: '',
  },
  SMA_50: {
    name: 'SMA_50',
    label: 'SMA 50',
    description: 'Moyenne mobile simple sur 50 périodes',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#06b6d4', // Cyan
    unit: '',
  },
  EMA_12: {
    name: 'EMA_12',
    label: 'EMA 12 (Exponential Moving Average)',
    description: 'Moyenne mobile exponentielle sur 12 périodes',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#10b981', // Vert
    unit: '',
  },
  EMA_26: {
    name: 'EMA_26',
    label: 'EMA 26',
    description: 'Moyenne mobile exponentielle sur 26 périodes',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#f59e0b', // Orange
    unit: '',
  },
  MACD: {
    name: 'MACD',
    label: 'MACD (Moving Average Convergence Divergence)',
    description: 'Indicateur de tendance et momentum',
    min: -Infinity,
    max: Infinity,
    defaultThreshold: 0,
    color: '#ef4444', // Rouge
    unit: '',
  },
  BB_UPPER: {
    name: 'BB_UPPER',
    label: 'Bollinger Bands - Upper',
    description: 'Bande supérieure des Bollinger Bands',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#6366f1', // Indigo
    unit: '',
  },
  BB_LOWER: {
    name: 'BB_LOWER',
    label: 'Bollinger Bands - Lower',
    description: 'Bande inférieure des Bollinger Bands',
    min: 0,
    max: Infinity,
    defaultThreshold: 0,
    color: '#ec4899', // Rose
    unit: '',
  },
}

// Liste des indicateurs disponibles
export const AVAILABLE_INDICATORS = Object.keys(INDICATOR_CONFIGS)

// Indicateurs recommandés pour commencer
export const RECOMMENDED_INDICATORS = ['RSI', 'SMA_20', 'EMA_12', 'MACD']

