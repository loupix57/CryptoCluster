'use client'

import { useState } from 'react'

interface PricePredictionControlsProps {
  symbol: string
  exchange: string
  selectedModel: string
  models: Array<{ id: string; name: string; type: string; accuracy: number }>
  onSymbolChange?: (symbol: string) => void
  onExchangeChange?: (exchange: string) => void
  onModelChange: (modelId: string) => void
}

const SYMBOLS = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 'ADA/USDT']
const EXCHANGES = ['binance', 'coinbase', 'kraken']

/**
 * Contrôles interactifs pour Price Prediction
 */
export function PricePredictionControls({
  symbol,
  exchange,
  selectedModel,
  models,
  onSymbolChange,
  onExchangeChange,
  onModelChange,
}: PricePredictionControlsProps) {
  const [isSymbolMenuOpen, setIsSymbolMenuOpen] = useState(false)
  const [isModelMenuOpen, setIsModelMenuOpen] = useState(false)

  return (
    <>
      {/* Sélection de symbole */}
      <div className="absolute left-4 top-4 z-50">
        <div className="flex gap-2">
          {SYMBOLS.map((sym) => (
            <button
              key={sym}
              onClick={() => onSymbolChange?.(sym)}
              className={`
                rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200 border backdrop-blur-sm
                ${
                  symbol === sym
                    ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                    : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
                }
              `}
            >
              {sym.split('/')[0]}
            </button>
          ))}
        </div>
      </div>

      {/* Sélection de modèle */}
      <div className="absolute right-4 top-4 z-50">
        <div className="relative">
          <button
            onClick={() => {
              setIsModelMenuOpen(!isModelMenuOpen)
            }}
            className={`
              rounded-lg px-4 py-2 text-sm font-semibold transition-all duration-200 border backdrop-blur-sm
              ${
                isModelMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            Modèle: {models.find((m) => m.id === selectedModel)?.name || 'Sélectionner'}
          </button>

          {isModelMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setIsModelMenuOpen(false)}
              />
              <div className="absolute right-0 top-14 z-50 w-64 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-3">
                  <div className="mb-3 border-b border-slate-700 pb-2">
                    <h3 className="text-sm font-bold text-white">Modèles disponibles</h3>
                  </div>
                  <div className="space-y-1">
                    {models.map((model) => (
                      <button
                        key={model.id}
                        onClick={() => {
                          onModelChange(model.id)
                          setIsModelMenuOpen(false)
                        }}
                        className={`
                          w-full rounded-md px-3 py-2 text-left text-sm transition-colors
                          ${
                            selectedModel === model.id
                              ? 'bg-blue-600/20 text-blue-400 border border-blue-500/50'
                              : 'hover:bg-slate-700 text-slate-200'
                          }
                        `}
                      >
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="font-medium">{model.name}</p>
                            <p className="text-xs text-slate-400">Type: {model.type}</p>
                          </div>
                          <div className="text-xs text-slate-400">
                            {(model.accuracy * 100).toFixed(1)}%
                          </div>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </>
  )
}

