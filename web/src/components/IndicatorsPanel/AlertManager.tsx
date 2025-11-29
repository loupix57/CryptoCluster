'use client'

import { useState } from 'react'
import type { IndicatorAlert } from './types'
import { INDICATOR_CONFIGS, AVAILABLE_INDICATORS } from './indicatorConfigs'

interface AlertManagerProps {
  alerts: IndicatorAlert[]
  onAddAlert: (alert: Omit<IndicatorAlert, 'id' | 'triggered' | 'lastTriggered'>) => void
  onRemoveAlert: (alertId: string) => void
  onToggleAlert: (alertId: string) => void
  exchange: string
  symbol: string
}

/**
 * Composant pour gérer les alertes d'indicateurs
 */
export function AlertManager({
  alerts,
  onAddAlert,
  onRemoveAlert,
  onToggleAlert,
  exchange,
  symbol,
}: AlertManagerProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [selectedIndicator, setSelectedIndicator] = useState('RSI')
  const [condition, setCondition] = useState<'above' | 'below'>('above')
  const [threshold, setThreshold] = useState('70')

  const handleAddAlert = () => {
    const thresholdNum = parseFloat(threshold)
    if (isNaN(thresholdNum)) return

    const config = INDICATOR_CONFIGS[selectedIndicator]
    if (config && (thresholdNum < config.min || thresholdNum > config.max)) {
      alert(`Le seuil doit être entre ${config.min} et ${config.max}`)
      return
    }

    onAddAlert({
      indicator_name: selectedIndicator,
      symbol,
      exchange,
      condition,
      threshold: thresholdNum,
      active: true,
    })

    // Réinitialiser le formulaire
    setThreshold(config?.defaultThreshold?.toString() || '0')
    setIsOpen(false)
  }

  return (
    <div className="space-y-4">
      {/* Bouton pour ouvrir le formulaire */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">Alertes</h3>
        <button
          onClick={() => setIsOpen(!isOpen)}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
        >
          {isOpen ? 'Annuler' : '+ Nouvelle alerte'}
        </button>
      </div>

      {/* Formulaire d'ajout d'alerte */}
      {isOpen && (
        <div className="rounded-lg border border-slate-700 bg-slate-800 p-4">
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-300">
                Indicateur
              </label>
              <select
                value={selectedIndicator}
                onChange={(e) => {
                  setSelectedIndicator(e.target.value)
                  const config = INDICATOR_CONFIGS[e.target.value]
                  setThreshold(config?.defaultThreshold?.toString() || '0')
                }}
                className="w-full rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {AVAILABLE_INDICATORS.map((ind) => (
                  <option key={ind} value={ind}>
                    {INDICATOR_CONFIGS[ind].label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-300">
                Condition
              </label>
              <div className="flex gap-2">
                <button
                  onClick={() => setCondition('above')}
                  className={`
                    flex-1 rounded-md px-4 py-2 text-sm font-medium transition-colors
                    ${
                      condition === 'above'
                        ? 'bg-red-600 text-white'
                        : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                    }
                  `}
                >
                  Au-dessus de
                </button>
                <button
                  onClick={() => setCondition('below')}
                  className={`
                    flex-1 rounded-md px-4 py-2 text-sm font-medium transition-colors
                    ${
                      condition === 'below'
                        ? 'bg-green-600 text-white'
                        : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                    }
                  `}
                >
                  En-dessous de
                </button>
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-300">
                Seuil
              </label>
              <input
                type="number"
                value={threshold}
                onChange={(e) => setThreshold(e.target.value)}
                min={INDICATOR_CONFIGS[selectedIndicator]?.min}
                max={INDICATOR_CONFIGS[selectedIndicator]?.max}
                step="0.01"
                className="w-full rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              {INDICATOR_CONFIGS[selectedIndicator] && (
                <p className="mt-1 text-xs text-slate-400">
                  Plage: {INDICATOR_CONFIGS[selectedIndicator].min} -{' '}
                  {INDICATOR_CONFIGS[selectedIndicator].max === Infinity
                    ? '∞'
                    : INDICATOR_CONFIGS[selectedIndicator].max}
                </p>
              )}
            </div>

            <button
              onClick={handleAddAlert}
              className="w-full rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Ajouter l'alerte
            </button>
          </div>
        </div>
      )}

      {/* Liste des alertes */}
      <div className="space-y-2">
        {alerts.length === 0 ? (
          <p className="text-sm text-slate-400">Aucune alerte configurée</p>
        ) : (
          alerts.map((alert) => {
            const config = INDICATOR_CONFIGS[alert.indicator_name]
            const indicator = alert.indicator_name
            const currentValue = 0 // TODO: Récupérer depuis les indicateurs chargés

            return (
              <div
                key={alert.id}
                className={`
                  rounded-lg border p-3 transition-colors
                  ${
                    alert.triggered
                      ? 'border-red-500 bg-red-500/10'
                      : 'border-slate-700 bg-slate-800/50'
                  }
                `}
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">
                        {config?.label || indicator}
                      </span>
                      <span
                        className={`
                          rounded px-2 py-0.5 text-xs font-medium
                          ${
                            alert.active
                              ? 'bg-green-500/20 text-green-400'
                              : 'bg-slate-700 text-slate-400'
                          }
                        `}
                      >
                        {alert.active ? 'Active' : 'Inactive'}
                      </span>
                      {alert.triggered && (
                        <span className="rounded bg-red-500/20 px-2 py-0.5 text-xs font-medium text-red-400">
                          Déclenchée !
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-sm text-slate-400">
                      {alert.condition === 'above' ? 'Au-dessus de' : 'En-dessous de'}{' '}
                      <span className="font-semibold text-white">{alert.threshold}</span>
                    </p>
                    {alert.lastTriggered && (
                      <p className="mt-1 text-xs text-slate-500">
                        Dernière déclenchement:{' '}
                        {new Date(alert.lastTriggered).toLocaleString('fr-FR')}
                      </p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => onToggleAlert(alert.id)}
                      className="rounded px-2 py-1 text-xs text-slate-400 hover:text-white"
                    >
                      {alert.active ? 'Désactiver' : 'Activer'}
                    </button>
                    <button
                      onClick={() => onRemoveAlert(alert.id)}
                      className="rounded px-2 py-1 text-xs text-red-400 hover:text-red-300"
                    >
                      Supprimer
                    </button>
                  </div>
                </div>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}

