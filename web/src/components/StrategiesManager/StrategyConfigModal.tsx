'use client'

import { useState, useEffect } from 'react'
import type { StrategyInfo, StrategyConfig } from './types'

interface StrategyConfigModalProps {
  strategy: StrategyInfo
  config: StrategyConfig
  onClose: () => void
  onSave: (params: Record<string, any>) => void
}

/**
 * Modal pour configurer les paramètres d'une stratégie
 */
export function StrategyConfigModal({
  strategy,
  config,
  onClose,
  onSave,
}: StrategyConfigModalProps) {
  const [params, setParams] = useState<Record<string, any>>(strategy.params || {})

  // Initialiser les paramètres avec les valeurs par défaut
  useEffect(() => {
    const defaultParams: Record<string, any> = {}
    config.params.forEach((param) => {
      defaultParams[param.name] = params[param.name] ?? param.default
    })
    setParams(defaultParams)
  }, [config, strategy])

  const handleParamChange = (paramName: string, value: any) => {
    setParams((prev) => ({
      ...prev,
      [paramName]: value,
    }))
  }

  const handleSave = () => {
    onSave(params)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-lg border border-slate-700 bg-slate-800 shadow-2xl">
        {/* En-tête */}
        <div className="flex items-center justify-between border-b border-slate-700 p-4">
          <div>
            <h2 className="text-xl font-bold text-white">Configuration: {config.label}</h2>
            <p className="text-sm text-slate-400">{config.description}</p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-slate-700 hover:text-white"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Contenu */}
        <div className="max-h-[60vh] space-y-4 overflow-y-auto p-4">
          {config.params.map((param) => {
            const value = params[param.name] ?? param.default

            return (
              <div key={param.name} className="space-y-2">
                <label className="block text-sm font-semibold text-slate-300">
                  {param.label}
                </label>
                {param.type === 'number' && (
                  <div className="space-y-2">
                    <input
                      type="number"
                      value={value}
                      onChange={(e) =>
                        handleParamChange(param.name, parseFloat(e.target.value) || 0)
                      }
                      min={param.min}
                      max={param.max}
                      step={param.step || 0.1}
                      className="w-full rounded-lg border border-slate-600 bg-slate-900 px-4 py-2 text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    {param.min !== undefined && param.max !== undefined && (
                      <div className="flex justify-between text-xs text-slate-400">
                        <span>Min: {param.min}</span>
                        <span>Max: {param.max}</span>
                      </div>
                    )}
                  </div>
                )}
                {param.type === 'boolean' && (
                  <button
                    onClick={() => handleParamChange(param.name, !value)}
                    className={`
                      rounded-lg px-4 py-2 text-sm font-semibold transition-colors
                      ${
                        value
                          ? 'bg-green-600 text-white'
                          : 'bg-slate-700 text-slate-300'
                      }
                    `}
                  >
                    {value ? 'Activé' : 'Désactivé'}
                  </button>
                )}
                {param.type === 'string' && param.options && (
                  <select
                    value={value}
                    onChange={(e) => handleParamChange(param.name, e.target.value)}
                    className="w-full rounded-lg border border-slate-600 bg-slate-900 px-4 py-2 text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {param.options.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            )
          })}
        </div>

        {/* Actions */}
        <div className="flex gap-3 border-t border-slate-700 p-4">
          <button
            onClick={onClose}
            className="flex-1 rounded-lg border border-slate-600 bg-slate-800 px-4 py-2 text-sm font-semibold text-slate-300 transition-colors hover:bg-slate-700 hover:text-white"
          >
            Annuler
          </button>
          <button
            onClick={handleSave}
            className="flex-1 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-700"
          >
            Sauvegarder
          </button>
        </div>
      </div>
    </div>
  )
}

