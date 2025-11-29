// Configuration des stratégies disponibles

import type { StrategyConfig } from './types'

/**
 * Configuration des stratégies de trading
 * 
 * Définit les propriétés de chaque stratégie :
 * - Nom, label, description
 * - Paramètres configurables
 * - Couleur pour l'affichage
 */
export const STRATEGY_CONFIGS: Record<string, StrategyConfig> = {
  engulfing: {
    name: 'engulfing',
    label: 'Engulfing Pattern',
    description: 'Détecte les patterns de chandelles englobantes (bullish/bearish)',
    params: [
      {
        name: 'min_body_ratio',
        label: 'Ratio corps minimum',
        type: 'number',
        default: 0.6,
        min: 0.1,
        max: 1.0,
        step: 0.1,
      },
      {
        name: 'min_engulfing_ratio',
        label: 'Ratio englobant minimum',
        type: 'number',
        default: 1.2,
        min: 1.0,
        max: 3.0,
        step: 0.1,
      },
    ],
    color: '#3b82f6', // Bleu
  },
  hammer_shooting_star: {
    name: 'hammer_shooting_star',
    label: 'Hammer / Shooting Star',
    description: 'Détecte les patterns de marteau et étoile filante',
    params: [
      {
        name: 'min_body_ratio',
        label: 'Ratio corps minimum',
        type: 'number',
        default: 0.3,
        min: 0.1,
        max: 0.5,
        step: 0.05,
      },
      {
        name: 'min_shadow_ratio',
        label: 'Ratio ombre minimum',
        type: 'number',
        default: 2.0,
        min: 1.5,
        max: 5.0,
        step: 0.1,
      },
    ],
    color: '#10b981', // Vert
  },
  three_soldiers_crows: {
    name: 'three_soldiers_crows',
    label: 'Three Soldiers / Crows',
    description: 'Détecte les patterns de trois soldiers (hausse) ou trois corbeaux (baisse)',
    params: [
      {
        name: 'min_body_ratio',
        label: 'Ratio corps minimum',
        type: 'number',
        default: 0.7,
        min: 0.5,
        max: 1.0,
        step: 0.05,
      },
      {
        name: 'min_continuation_ratio',
        label: 'Ratio continuation minimum',
        type: 'number',
        default: 0.8,
        min: 0.5,
        max: 1.0,
        step: 0.05,
      },
    ],
    color: '#f59e0b', // Orange
  },
}

// Liste des stratégies disponibles
export const AVAILABLE_STRATEGIES = Object.keys(STRATEGY_CONFIGS)

